#!/usr/bin/env python3

# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Offline Terraform Google provider schema lookup tool and library.

Builds and caches `terraform providers schema -json` once from the host's local
filesystem mirror (`~/.terraform.d/plugins`, leaving `TF_PLUGIN_CACHE_DIR` and
`TF_CLI_CONFIG_FILE` untouched), then serves compact, token-lean schema trees
and searches for both `scripts/eval_runner.py` and standalone CLI use.
"""

import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

GOOGLE_KEY = 'registry.terraform.io/hashicorp/google'
GOOGLE_BETA_KEY = 'registry.terraform.io/hashicorp/google-beta'
DEFAULT_CACHE_DIR = Path(
    os.environ.get('FABRIC_SKILL_EVAL_CACHE_DIR') or
    (Path.home() / '.cache' / 'fabric-skill-eval'))
MIRROR_GOOGLE_INDEX = (Path.home() / '.terraform.d' / 'plugins' /
                       'registry.terraform.io' / 'hashicorp' / 'google' /
                       'index.json')
PROVIDER_DOCS_TARBALL_URL = (
    'https://github.com/hashicorp/terraform-provider-google-beta/'
    'archive/refs/tags/v{version}.tar.gz')

_HTML_DIV_RE = re.compile(r'<div\b[^>]*>.*?</div>', re.DOTALL | re.IGNORECASE)
_MD_LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')
_CALLOUT_RE = re.compile(r'^(?:~>|->|!>)\s*(.+)$')
_ARG_BULLET_RE = re.compile(r'^\*\s+`([a-zA-Z0-9_]+)`\s*-\s*(.*)$')
_NESTED_BLOCK_RE = re.compile(r'^The\s+`([a-zA-Z0-9_]+)`\s+block\s+supports',
                              re.IGNORECASE)
_IAM_DOC_SUFFIXES = (
    '_iam_member',
    '_iam_binding',
    '_iam_policy',
    '_iam_audit_config',
)
_CONSTRAINT_HINT_RE = re.compile(
    r'\b(?:possible values|valid values|cannot be changed|immutable|only\b|'
    r'must be|at most|at least|single|one\s+\w+\s+per|override|warning|note|'
    r'deprecated|recreat|organizations/|folders/|projects/|billingAccounts/|'
    r'supported values|mutually exclusive|conflict|limit|quota)\b',
    re.IGNORECASE,
)


def _version_tuple(ver: str) -> tuple[int, ...]:
  parts = []
  for tok in re.split(r'[.-]', ver):
    parts.append(int(tok) if tok.isdigit() else 0)
  return tuple(parts)


def detect_mirror_version() -> str:
  """Return the latest hashicorp/google version present in the local mirror."""
  if MIRROR_GOOGLE_INDEX.is_file():
    data = json.loads(MIRROR_GOOGLE_INDEX.read_text(encoding='utf-8'))
    versions = list((data.get('versions') or {}).keys())
    if versions:
      return sorted(versions, key=_version_tuple)[-1]
  return '8.10.0'


def ensure_schema_cache(version: str | None = None,
                        cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
  """Build or return the cached offline `terraform providers schema -json`."""
  ver = version or detect_mirror_version()
  cache_dir = Path(cache_dir).expanduser().resolve()
  cache_dir.mkdir(parents=True, exist_ok=True)
  cache_file = cache_dir / f'provider-schema-{ver}.json'
  if cache_file.is_file() and cache_file.stat().st_size > 1024:
    return cache_file

  with tempfile.TemporaryDirectory(prefix='tf-provider-schema-') as tmp:
    tmp_path = Path(tmp)
    (tmp_path / 'versions.tf').write_text(
        f'terraform {{\n'
        f'  required_providers {{\n'
        f'    google = {{\n'
        f'      source  = "hashicorp/google"\n'
        f'      version = "{ver}"\n'
        f'    }}\n'
        f'    google-beta = {{\n'
        f'      source  = "hashicorp/google-beta"\n'
        f'      version = "{ver}"\n'
        f'    }}\n'
        f'  }}\n'
        f'}}\n',
        encoding='utf-8',
    )
    init = subprocess.run(
        ['terraform', 'init', '-input=false', '-no-color'],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if init.returncode != 0:
      raise RuntimeError(
          f'terraform init failed while building provider schema ({ver}):\n'
          f'{(init.stdout + init.stderr).strip()[-2000:]}')

    dump = subprocess.run(
        ['terraform', 'providers', 'schema', '-json'],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if dump.returncode != 0:
      raise RuntimeError(f'terraform providers schema -json failed ({ver}):\n'
                         f'{(dump.stdout + dump.stderr).strip()[-2000:]}')

    tmp_out = cache_dir / f'.provider-schema-{ver}.{os.getpid()}.tmp'
    tmp_out.write_text(dump.stdout, encoding='utf-8')
    tmp_out.replace(cache_file)
  return cache_file


def _clean_md_prose(text: str, max_len: int = 900) -> str:
  """Strip HTML badges, markdown links, and boilerplate from provider docs."""
  text = _HTML_DIV_RE.sub('', text)
  # Drop "To get more information about ... * [API documentation]..." boilerplate.
  text = re.sub(
      r'To get more information about[^\n]*\n(?:\s*\*\s*\[[^\n]*\n?|\s*\n)*',
      '',
      text,
      flags=re.IGNORECASE,
  )
  text = _MD_LINK_RE.sub(r'\1', text)
  lines = []
  for raw_ln in text.splitlines():
    ln = raw_ln.strip()
    if not ln:
      continue
    if ln.startswith('!['):
      continue
    if ln.startswith('*') and ('API documentation' in ln or
                               'How-to Guides' in ln):
      continue
    m_call = _CALLOUT_RE.match(ln)
    if m_call:
      ln = m_call.group(1).strip()
    lines.append(ln)
  joined = re.sub(r'\s+', ' ', ' '.join(lines)).strip()
  if len(joined) <= max_len:
    return joined
  return joined[:max_len - 3].rstrip() + '...'


def _clean_import_section(md_text: str, max_len: int = 900) -> str:
  """Extract compact import-ID formats and examples from a `## Import` section."""
  out: list[str] = []
  in_code = False
  code_lang = ''
  for raw_ln in md_text.splitlines():
    s = raw_ln.strip()
    if s.startswith('```'):
      if not in_code:
        in_code = True
        code_lang = s[3:].strip().lower()
      else:
        in_code = False
        code_lang = ''
      continue
    if not s:
      continue
    if in_code:
      # Keep concise CLI import examples and `id = "..."` lines; drop HCL scaffolding.
      if (s.startswith(('terraform import ', '$ terraform import ', 'id =')) or
          code_lang in ('', 'shell', 'sh', 'bash')):
        cleaned = s.removeprefix('$ ').strip()
        if cleaned and not cleaned.startswith('#') and cleaned not in out:
          out.append(cleaned)
      continue
    if s.startswith(('<!--', '<div', '</div', '### ')):
      continue
    low = s.lower()
    if ('for example' in low or 'terraform v1.5' in low or
        'import block' in low and 'id' not in low or
        'using `terraform import`' in low or
        'terraform import` command' in low):
      continue
    cleaned = _clean_md_prose(s, max_len=240)
    if cleaned and cleaned not in out:
      out.append(cleaned)
  joined = ' | '.join(out)
  if len(joined) <= max_len:
    return joined
  return joined[:max_len - 3].rstrip() + '...'


def _parse_provider_markdown(md_text: str) -> dict | None:
  """Extract compact overview, notes, argument constraints, and import formats."""
  # Strip YAML frontmatter.
  body = md_text
  if body.startswith('---'):
    end_fm = body.find('\n---', 3)
    if end_fm != -1:
      body = body[end_fm + 4:]

  # Split on level-2 headings (`## ...`).
  sections: list[tuple[str, str]] = []
  cur_title = '__intro__'
  cur_lines: list[str] = []
  for line in body.splitlines():
    if line.startswith('## '):
      sections.append((cur_title, '\n'.join(cur_lines)))
      cur_title = line[3:].strip()
      cur_lines = []
    else:
      cur_lines.append(line)
  sections.append((cur_title, '\n'.join(cur_lines)))

  intro_raw = ''
  arg_ref_raw = ''
  import_raw = ''
  extra_notes: list[str] = []
  for title, content in sections:
    tlow = title.lower()
    if title == '__intro__':
      # Strip the `# google_...` H1 line itself.
      content_no_h1 = re.sub(r'^\s*#\s+[^\n]+\n?', '', content, count=1)
      intro_raw = content_no_h1
    elif tlow.startswith('argument reference'):
      arg_ref_raw = content
    elif tlow.startswith('import'):
      import_raw = content
    elif not tlow.startswith(
        ('example usage', 'timeouts', 'attributes reference')):
      # Capture any callout blocks in non-boilerplate sections.
      for ln in content.splitlines():
        m_c = _CALLOUT_RE.match(ln.strip())
        if m_c:
          cleaned = _clean_md_prose(m_c.group(1), max_len=360)
          if cleaned and cleaned not in extra_notes:
            extra_notes.append(cleaned)

  overview = _clean_md_prose(intro_raw, max_len=950)
  import_notes = _clean_import_section(import_raw) if import_raw else ''

  # Parse top-level and nested-block argument bullets in `## Argument Reference`.
  arg_notes: dict[str, str] = {}
  nested_arg_notes: dict[str, dict[str, str]] = {}
  if arg_ref_raw:
    cur_block: str | None = None
    cur_arg: str | None = None
    cur_buf: list[str] = []
    in_code = False

    def _flush_arg():
      if not cur_arg:
        return
      prose = _clean_md_prose('\n'.join(cur_buf), max_len=360)
      # Strip leading "(Required)" / "(Optional)" already shown in schema flags.
      prose = re.sub(r'^\((?:Required|Optional)(?:,\s*[^)]+)?\)\s*', '', prose)
      if not prose:
        return
      if cur_block is None:
        if len(prose) > 175 or _CONSTRAINT_HINT_RE.search(prose):
          arg_notes[cur_arg] = prose
      else:
        if _CONSTRAINT_HINT_RE.search(prose):
          nested_arg_notes.setdefault(cur_block, {})[cur_arg] = prose

    for ln in arg_ref_raw.splitlines():
      s = ln.strip()
      if s.startswith('```'):
        in_code = not in_code
        continue
      if in_code:
        continue
      s_clean = re.sub(r'^<a\b[^>]*></a>\s*', '', s)
      m_blk = _NESTED_BLOCK_RE.match(s_clean)
      if m_blk:
        _flush_arg()
        cur_block = m_blk.group(1)
        cur_arg = None
        cur_buf = []
        continue
      if s.startswith('<a name="nested_') or s_clean.startswith('The `'):
        _flush_arg()
        cur_arg = None
        cur_buf = []
        continue
      m_c = _CALLOUT_RE.match(s)
      if m_c and cur_arg is None and cur_block is None:
        cleaned = _clean_md_prose(m_c.group(1), max_len=360)
        if cleaned and cleaned not in extra_notes and cleaned not in overview:
          extra_notes.append(cleaned)
        continue
      m_arg = _ARG_BULLET_RE.match(ln)
      if m_arg:
        _flush_arg()
        cur_arg = m_arg.group(1)
        cur_buf = [m_arg.group(2)]
      elif cur_arg is not None:
        if ln.startswith('  ') or ln.startswith('\t') or not s:
          cur_buf.append(ln)
        elif s.startswith('*'):
          _flush_arg()
          cur_arg = None
          cur_buf = []
    _flush_arg()

  if not overview and not extra_notes and not arg_notes and not nested_arg_notes and not import_notes:
    return None
  entry: dict = {}
  if overview:
    entry['overview'] = overview
  if extra_notes:
    entry['notes'] = extra_notes[:4]
  if arg_notes:
    entry['args'] = arg_notes
  if nested_arg_notes:
    entry['nested_args'] = nested_arg_notes
  if import_notes:
    entry['import'] = import_notes
  return entry


def ensure_docs_cache(version: str | None = None,
                      cache_dir: Path = DEFAULT_CACHE_DIR,
                      allow_download: bool = False,
                      force: bool = False) -> Path | None:
  """Return cached upstream provider markdown docs index, building if requested."""
  ver = version or detect_mirror_version()
  cache_dir = Path(cache_dir).expanduser().resolve()
  cache_file = cache_dir / f'provider-docs-{ver}.json'
  if not force and cache_file.is_file() and cache_file.stat().st_size > 1024:
    return cache_file
  if not allow_download:
    return None

  cache_dir.mkdir(parents=True, exist_ok=True)
  url = PROVIDER_DOCS_TARBALL_URL.format(version=ver)
  req = urllib.request.Request(url,
                               headers={'User-Agent': 'fabric-skill-eval/1.0'})
  with urllib.request.urlopen(req, timeout=120) as resp:
    tar_bytes = resp.read()

  resources: dict[str, dict] = {}
  data_sources: dict[str, dict] = {}
  with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode='r:gz') as tf:
    for member in tf.getmembers():
      if not member.isfile() or not member.name.endswith('.html.markdown'):
        continue
      parts = Path(member.name).parts
      if len(parts) < 5 or parts[-4:-1] not in (('website', 'docs', 'r'),
                                                ('website', 'docs', 'd')):
        continue
      kind_dir = parts[-2]
      stem = parts[-1][:-len('.html.markdown')]
      tf_name = stem if stem.startswith('google_') else f'google_{stem}'
      fobj = tf.extractfile(member)
      if fobj is None:
        continue
      parsed = _parse_provider_markdown(fobj.read().decode(
          'utf-8', errors='replace'))
      if not parsed:
        continue
      if kind_dir == 'r':
        resources[tf_name] = parsed
      else:
        data_sources[tf_name] = parsed

  payload = {
      'version': ver,
      'source': url,
      'resources': resources,
      'data_sources': data_sources,
  }
  tmp_out = cache_dir / f'.provider-docs-{ver}.{os.getpid()}.tmp'
  tmp_out.write_text(
      json.dumps(payload, separators=(',', ':'), sort_keys=True),
      encoding='utf-8',
  )
  tmp_out.replace(cache_file)
  return cache_file


def _fmt_type(t) -> str:
  if isinstance(t, str):
    return t
  if isinstance(t, list) and len(t) == 2:
    kind, inner = t
    if kind in ('list', 'set', 'map'):
      return f'{kind}({_fmt_type(inner)})'
    if kind == 'object' and isinstance(inner, dict):
      fields = ', '.join(
          f'{k}: {_fmt_type(v)}' for k, v in sorted(inner.items()))
      return f'object({{{fields}}})'
    if kind == 'tuple' and isinstance(inner, list):
      return f'tuple([{", ".join(_fmt_type(v) for v in inner)}])'
  return json.dumps(t)


def _clean_desc(desc: str | None, max_len: int = 180) -> str:
  if not desc:
    return ''
  one_line = re.sub(r'\s+', ' ', desc).strip()
  if len(one_line) <= max_len:
    return one_line
  return one_line[:max_len - 3].rstrip() + '...'


def _attr_flags(attr: dict) -> str:
  flags = []
  for key in ('required', 'optional', 'computed', 'write_only', 'sensitive',
              'deprecated'):
    if attr.get(key):
      flags.append(key)
  return ','.join(flags)


def _nesting_label(btype: dict) -> str:
  mode = btype.get('nesting_mode', 'list')
  parts = [mode]
  if btype.get('min_items'):
    parts.append(f'min={btype["min_items"]}')
  if btype.get('max_items'):
    parts.append(f'max={btype["max_items"]}')
  return ', '.join(parts)


def _navigate_block(root_block: dict,
                    block_path: str | None) -> tuple[dict | None, str | None]:
  if not block_path:
    return root_block, None
  cur = root_block
  walked = []
  for seg in [s.strip() for s in block_path.split('.') if s.strip()]:
    btypes = cur.get('block_types') or {}
    if seg in btypes:
      cur = btypes[seg]['block']
      walked.append(seg)
      continue
    # Also support nested_type attributes (Terraform Plugin Framework).
    attrs = cur.get('attributes') or {}
    if seg in attrs and isinstance(attrs[seg].get('nested_type'), dict):
      cur = attrs[seg]['nested_type']
      walked.append(seg)
      continue
    avail = sorted(btypes.keys())
    return None, (
        f'Block "{seg}" not found under "{ ".".join(walked) or "<root>" }". '
        f'Available blocks: {", ".join(avail) or "(none)"}')
  return cur, None


def _render_block(
    block: dict, prefix_path: str, include_timeouts: bool = False,
    max_lines: int = 220, arg_docs: dict[str, str] | None = None,
    nested_arg_docs: dict[str, dict[str, str]] | None = None) -> list[str]:
  lines: list[str] = []
  cur_block_name = prefix_path.split('.')[-1] if prefix_path else ''
  active_arg_docs = (nested_arg_docs.get(cur_block_name) if
                     (prefix_path and nested_arg_docs) else arg_docs)
  attrs = block.get('attributes') or {}
  for name in sorted(attrs.keys()):
    attr = attrs[name]
    flags = _attr_flags(attr)
    if 'nested_type' in attr:
      nt = attr['nested_type']
      tstr = f'nested({nt.get("nesting_mode", "single")})'
    else:
      tstr = _fmt_type(attr.get('type', 'any'))
    desc = _clean_desc(attr.get('description'))
    if active_arg_docs and name in active_arg_docs:
      doc_desc = active_arg_docs[name]
      if len(doc_desc) > len(desc):
        desc = doc_desc
    line = f'  {name}: {tstr} [{flags}]'
    if desc:
      line += f' — {desc}'
    lines.append(line)

  btypes = block.get('block_types') or {}
  for name in sorted(btypes.keys()):
    if name == 'timeouts' and not include_timeouts:
      continue
    btype = btypes[name]
    sub = btype.get('block') or {}
    sub_attrs = sorted((sub.get('attributes') or {}).keys())
    sub_blocks = sorted(k for k in (sub.get('block_types') or {}).keys()
                        if include_timeouts or k != 'timeouts')
    child_path = f'{prefix_path}.{name}' if prefix_path else name
    lines.append(f'  block {name} ({_nesting_label(btype)}):')
    # Expand small blocks inline; collapse large/nested ones with block_path hint.
    if len(sub_attrs) + len(sub_blocks) <= 8 and not sub_blocks:
      sub_doc_map = (nested_arg_docs or {}).get(name) or {}
      for ak in sub_attrs:
        av = sub['attributes'][ak]
        af = _attr_flags(av)
        at = _fmt_type(av.get('type', 'any'))
        ad = _clean_desc(av.get('description'), max_len=140)
        if ak in sub_doc_map and len(sub_doc_map[ak]) > len(ad):
          ad = sub_doc_map[ak]
        sline = f'    {ak}: {at} [{af}]'
        if ad:
          sline += f' — {ad}'
        lines.append(sline)
    else:
      summary = []
      if sub_attrs:
        shown = ', '.join(sub_attrs[:12])
        more = f' (+{len(sub_attrs) - 12} more)' if len(sub_attrs) > 12 else ''
        summary.append(f'attrs=[{shown}{more}]')
      if sub_blocks:
        summary.append(f'blocks=[{", ".join(sub_blocks[:12])}]')
      lines.append(
          f'    {"; ".join(summary)} (pass block_path="{child_path}" to expand)'
      )

  if len(lines) > max_lines:
    omitted = len(lines) - max_lines
    lines = lines[:max_lines] + [
        f'  ... ({omitted} more lines omitted; pass block_path to narrow)'
    ]
  return lines


class ProviderSchemaIndex:
  """In-memory index over offline `hashicorp/google` and `google-beta` schemas."""

  def __init__(self, version: str | None = None,
               cache_dir: Path = DEFAULT_CACHE_DIR):
    self.version = version or detect_mirror_version()
    self.cache_dir = Path(cache_dir).expanduser().resolve()
    self.cache_file = ensure_schema_cache(self.version,
                                          cache_dir=self.cache_dir)
    raw = json.loads(self.cache_file.read_text(encoding='utf-8'))
    ps = raw.get('provider_schemas') or {}
    self.ga = ps.get(GOOGLE_KEY) or {}
    self.beta = ps.get(GOOGLE_BETA_KEY) or {}
    self.docs_file = ensure_docs_cache(self.version, cache_dir=self.cache_dir,
                                       allow_download=False)
    self.docs_resources: dict[str, dict] = {}
    self.docs_data_sources: dict[str, dict] = {}
    if self.docs_file is not None:
      raw_docs = json.loads(self.docs_file.read_text(encoding='utf-8'))
      self.docs_resources = raw_docs.get('resources') or {}
      self.docs_data_sources = raw_docs.get('data_sources') or {}

  def _bucket(self, provider: str, kind: str) -> dict:
    src = self.beta if provider == 'google-beta' else self.ga
    key = 'data_source_schemas' if kind == 'data_source' else 'resource_schemas'
    return src.get(key) or {}

  def search(self, pattern: str, kind: str = 'both', limit: int = 40) -> str:
    try:
      rx = re.compile(pattern, re.IGNORECASE)
    except re.error:
      rx = re.compile(re.escape(pattern), re.IGNORECASE)

    kinds = ['resource', 'data_source'] if kind == 'both' else [kind]
    hits: list[str] = []
    for k in kinds:
      ga_names = set(self._bucket('google', k).keys())
      beta_names = set(self._bucket('google-beta', k).keys())
      for name in sorted(ga_names | beta_names):
        if rx.search(name):
          tag = 'google' if name in ga_names else 'google-beta'
          if name in ga_names and name in beta_names:
            tag = 'google,google-beta'
          prefix = 'data.' if k == 'data_source' else ''
          hits.append(f'{prefix}{name} [{tag}]')
          if len(hits) >= limit:
            hits.append(f'... (truncated at {limit} matches; refine pattern)')
            return '\n'.join(hits)
    return '\n'.join(
        hits) if hits else f'(no provider schemas matching "{pattern}")'

  def _lookup_doc(self, res_name: str, kind: str) -> dict:
    bucket = (self.docs_data_sources
              if kind == 'data_source' else self.docs_resources)
    doc = bucket.get(res_name)
    if doc:
      return doc
    if kind != 'data_source':
      for suf in _IAM_DOC_SUFFIXES:
        if res_name.endswith(suf):
          family = res_name[:-len(suf)] + '_iam'
          if family in bucket:
            return bucket[family]
    return {}

  def show(self, resource: str, provider: str = 'google',
           kind: str = 'resource', block_path: str | None = None,
           include_timeouts: bool = False) -> str:
    res_name = resource.strip()
    if res_name.startswith('data.'):
      kind = 'data_source'
      res_name = res_name[5:]

    resolved_provider = provider
    schema = self._bucket(provider, kind).get(res_name)
    note = ''
    if schema is None and provider == 'google':
      beta_schema = self._bucket('google-beta', kind).get(res_name)
      if beta_schema is not None:
        schema = beta_schema
        resolved_provider = 'google-beta'
        note = ' [google-beta only]'
    if schema is None:
      return (
          f'Error: {kind} "{res_name}" not found in hashicorp/google or '
          f'hashicorp/google-beta ({self.version}). Try search="<keyword>".')

    root_block = schema.get('block') or {}
    target_block, err = _navigate_block(root_block, block_path)
    if err:
      return f'Error: {err}'
    assert target_block is not None

    header_path = f'.{block_path}' if block_path else ''
    prefix = 'data.' if kind == 'data_source' else ''
    lines = [
        f'# {prefix}{res_name}{header_path} '
        f'({resolved_provider} {self.version}){note}'
    ]
    doc_entry = self._lookup_doc(res_name, kind)
    if not block_path and doc_entry:
      if doc_entry.get('overview'):
        lines.append(f'Docs: {doc_entry["overview"]}')
      for note_txt in doc_entry.get('notes') or []:
        lines.append(f'Note: {note_txt}')
    lines.extend(
        _render_block(
            target_block,
            prefix_path=block_path or '',
            include_timeouts=include_timeouts,
            arg_docs=doc_entry.get('args') if not block_path else None,
            nested_arg_docs=doc_entry.get('nested_args'),
        ))
    if not block_path and doc_entry.get('import'):
      lines.append(f'Import: {doc_entry["import"]}')

    # Surface beta-only additions when inspecting a GA resource.
    if resolved_provider == 'google':
      beta_schema = self._bucket('google-beta', kind).get(res_name)
      if beta_schema:
        beta_block, _ = _navigate_block(
            beta_schema.get('block') or {}, block_path)
        if beta_block:
          ga_attrs = set((target_block.get('attributes') or {}).keys())
          beta_attrs = set((beta_block.get('attributes') or {}).keys())
          ga_blocks = set((target_block.get('block_types') or {}).keys())
          beta_blocks = set((beta_block.get('block_types') or {}).keys())
          extra_attrs = sorted(beta_attrs - ga_attrs)
          extra_blocks = sorted(beta_blocks - ga_blocks)
          extras = extra_attrs + [f'block:{b}' for b in extra_blocks]
          if extras:
            lines.append(f'Note: google-beta adds: {", ".join(extras[:20])}'
                         f'{" (+more)" if len(extras) > 20 else ""} '
                         f'(pass provider="google-beta" to inspect)')

    return '\n'.join(lines)


def main():
  parser = argparse.ArgumentParser(
      description='Offline Terraform Google provider schema lookup.')
  parser.add_argument('--version', default=None,
                      help='Provider version (default: latest in mirror).')
  sub = parser.add_subparsers(dest='cmd', required=True)

  p_search = sub.add_parser('search', help='Search resource/data source names.')
  p_search.add_argument('pattern')
  p_search.add_argument('--kind', choices=['resource', 'data_source', 'both'],
                        default='both')
  p_search.add_argument('--limit', type=int, default=40)

  p_show = sub.add_parser('show',
                          help='Show schema for a resource/data source.')
  p_show.add_argument('resource')
  p_show.add_argument('--provider', choices=['google', 'google-beta'],
                      default='google')
  p_show.add_argument('--kind', choices=['resource', 'data_source'],
                      default='resource')
  p_show.add_argument('--block-path', default=None)
  p_show.add_argument('--include-timeouts', action='store_true')

  p_docs = sub.add_parser(
      'build-docs', help=
      'Download and cache compact upstream markdown docs for a provider version.'
  )
  p_docs.add_argument('--cache-dir', default=None)
  p_docs.add_argument('--force', action='store_true',
                      help='Rebuild cache even if it already exists.')

  args = parser.parse_args()
  if args.cmd == 'build-docs':
    cdir = Path(args.cache_dir) if args.cache_dir else DEFAULT_CACHE_DIR
    out = ensure_docs_cache(version=args.version, cache_dir=cdir,
                            allow_download=True, force=args.force)
    assert out is not None
    data = json.loads(out.read_text(encoding='utf-8'))
    print(
        f'Cached {out} ({out.stat().st_size / 1024 / 1024:.2f} MB; '
        f'{len(data["resources"])} resources, {len(data["data_sources"])} data sources)'
    )
    return

  idx = ProviderSchemaIndex(version=args.version)
  if args.cmd == 'search':
    print(idx.search(args.pattern, kind=args.kind, limit=args.limit))
  else:
    print(
        idx.show(
            args.resource,
            provider=args.provider,
            kind=args.kind,
            block_path=args.block_path,
            include_timeouts=args.include_timeouts,
        ))


if __name__ == '__main__':
  main()
