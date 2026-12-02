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
"""Coding-agent tool schemas and bubblewrap-sandboxed executor.

Provides the offline sandboxed toolset used by `tools/skill-eval/`:
- Coding-agent tool semantics (`read`, `bash`, `edit`, `write`,
  `stop_and_clarify`, and optional `provider_schema`).
- Strict `bwrap --tmpfs / --unshare-net` sandbox hiding host `$HOME` and
  network, with read-only binds for offline Python venvs and Node toolchains.
- SHA-256 tamper detection and restoration for immutable fixtures.
"""

import atexit
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import unicodedata

DEFAULT_MAX_LINES = 2000
DEFAULT_MAX_BYTES = 50 * 1024  # 50KB
DEFAULT_BASH_TIMEOUT = 180
MAX_BASH_TIMEOUT = 300


def number_lines(text: str) -> str:
  """Prefix 1-based line numbers (`1: ...`) onto text for single-turn prompts."""
  if not text:
    return ''
  return '\n'.join(
      f'{i}: {line}' for i, line in enumerate(text.splitlines(), 1))


def format_size(num_bytes: int) -> str:
  """Format a byte count matching pi's truncate.ts formatSize."""
  if num_bytes < 1024:
    return f'{num_bytes}B'
  if num_bytes < 1024 * 1024:
    return f'{num_bytes / 1024:.1f}KB'
  return f'{num_bytes / (1024 * 1024):.1f}MB'


def _split_lines_for_counting(content: str) -> list[str]:
  if not content:
    return []
  lines = content.split('\n')
  if content.endswith('\n'):
    lines.pop()
  return lines


def truncate_head(
    content: str,
    max_lines: int = DEFAULT_MAX_LINES,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict:
  """Truncate text from the head without returning partial lines (pi read)."""
  total_bytes = len(content.encode('utf-8'))
  lines = _split_lines_for_counting(content)
  total_lines = len(lines)

  if total_lines <= max_lines and total_bytes <= max_bytes:
    return {
        'content': content,
        'truncated': False,
        'truncated_by': None,
        'total_lines': total_lines,
        'total_bytes': total_bytes,
        'output_lines': total_lines,
        'output_bytes': total_bytes,
        'first_line_exceeds_limit': False,
    }

  first_line_bytes = len(lines[0].encode('utf-8')) if lines else 0
  if first_line_bytes > max_bytes:
    return {
        'content': '',
        'truncated': True,
        'truncated_by': 'bytes',
        'total_lines': total_lines,
        'total_bytes': total_bytes,
        'output_lines': 0,
        'output_bytes': 0,
        'first_line_exceeds_limit': True,
    }

  out_lines: list[str] = []
  out_bytes = 0
  truncated_by = 'lines'

  for idx, line in enumerate(lines):
    if idx >= max_lines:
      truncated_by = 'lines'
      break
    line_bytes = len(line.encode('utf-8')) + (1 if idx > 0 else 0)
    if out_bytes + line_bytes > max_bytes:
      truncated_by = 'bytes'
      break
    out_lines.append(line)
    out_bytes += line_bytes

  out_text = '\n'.join(out_lines)
  return {
      'content': out_text,
      'truncated': True,
      'truncated_by': truncated_by,
      'total_lines': total_lines,
      'total_bytes': total_bytes,
      'output_lines': len(out_lines),
      'output_bytes': len(out_text.encode('utf-8')),
      'first_line_exceeds_limit': False,
  }


def truncate_tail(
    content: str,
    max_lines: int = DEFAULT_MAX_LINES,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict:
  """Truncate text from the tail keeping the newest output (pi bash)."""
  total_bytes = len(content.encode('utf-8'))
  lines = _split_lines_for_counting(content)
  total_lines = len(lines)

  if total_lines <= max_lines and total_bytes <= max_bytes:
    return {
        'content': content,
        'truncated': False,
        'truncated_by': None,
        'total_lines': total_lines,
        'total_bytes': total_bytes,
        'output_lines': total_lines,
        'output_bytes': total_bytes,
        'last_line_partial': False,
    }

  out_lines: list[str] = []
  out_bytes = 0
  truncated_by = 'lines'
  last_line_partial = False

  for idx in range(total_lines - 1, -1, -1):
    if len(out_lines) >= max_lines:
      truncated_by = 'lines'
      break
    line = lines[idx]
    line_bytes = len(line.encode('utf-8')) + (1 if out_lines else 0)
    if out_bytes + line_bytes > max_bytes:
      truncated_by = 'bytes'
      if not out_lines:
        raw = line.encode('utf-8')[-max_bytes:]
        out_lines.append(raw.decode('utf-8', errors='ignore'))
        out_bytes = len(out_lines[0].encode('utf-8'))
        last_line_partial = True
      break
    out_lines.append(line)
    out_bytes += line_bytes

  out_lines.reverse()
  out_text = '\n'.join(out_lines)
  return {
      'content': out_text,
      'truncated': True,
      'truncated_by': truncated_by,
      'total_lines': total_lines,
      'total_bytes': total_bytes,
      'output_lines': len(out_lines),
      'output_bytes': len(out_text.encode('utf-8')),
      'last_line_partial': last_line_partial,
  }


def _normalize_for_fuzzy_match(text: str) -> str:
  text = unicodedata.normalize('NFKC', text)
  text = '\n'.join(line.rstrip() for line in text.split('\n'))
  text = re.sub(r'[\u2018\u2019\u201A\u201B]', "'", text)
  text = re.sub(r'[\u201C\u201D\u201E\u201F]', '"', text)
  text = re.sub(r'[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]', '-', text)
  text = re.sub(r'[\u00A0\u2002-\u200A\u202F\u205F\u3000]', ' ', text)
  return text


def _split_lines_with_endings(content: str) -> list[str]:
  return re.findall(r'[^\n]*\n|[^\n]+', content)


def _line_spans(content: str) -> list[tuple[int, int]]:
  spans = []
  offset = 0
  for line in _split_lines_with_endings(content):
    end = offset + len(line)
    spans.append((offset, end))
    offset = end
  return spans


def _apply_replacements_preserving_lines(
    original: str,
    base: str,
    replacements: list[tuple[int, int, str]],
) -> str:
  orig_lines = _split_lines_with_endings(original)
  base_spans = _line_spans(base)
  if len(orig_lines) != len(base_spans):
    out = base
    for start, length, new_text in reversed(sorted(replacements)):
      out = out[:start] + new_text + out[start + length:]
    return out

  groups: list[tuple[int, int, list[tuple[int, int, str]]]] = []
  for start, length, new_text in sorted(replacements):
    end = start + length
    start_line = -1
    for i, (ls, le) in enumerate(base_spans):
      if ls <= start < le:
        start_line = i
        break
    if start_line == -1:
      raise ValueError('Replacement range is outside file content.')
    end_line = start_line
    while end_line < len(base_spans) and base_spans[end_line][1] < end:
      end_line += 1
    end_line = min(end_line + 1, len(base_spans))
    if groups and start_line < groups[-1][1]:
      prev_s, prev_e, prev_reps = groups[-1]
      groups[-1] = (prev_s, max(prev_e, end_line),
                    prev_reps + [(start, length, new_text)])
    else:
      groups.append((start_line, end_line, [(start, length, new_text)]))

  parts: list[str] = []
  cursor = 0
  for g_start, g_end, g_reps in groups:
    parts.extend(orig_lines[cursor:g_start])
    chunk_offset = base_spans[g_start][0]
    chunk_end = base_spans[g_end - 1][1]
    chunk = base[chunk_offset:chunk_end]
    for start, length, new_text in reversed(g_reps):
      rel = start - chunk_offset
      chunk = chunk[:rel] + new_text + chunk[rel + length:]
    parts.append(chunk)
    cursor = g_end
  parts.extend(orig_lines[cursor:])
  return ''.join(parts)


def _prepare_edit_list(args: dict) -> list[dict]:
  edits_raw = args.get('edits')
  if isinstance(edits_raw, str):
    try:
      parsed = json.loads(edits_raw)
      if isinstance(parsed, list):
        edits_raw = parsed
      elif isinstance(parsed,
                      dict) and 'oldText' in parsed and 'newText' in parsed:
        edits_raw = [parsed]
    except json.JSONDecodeError:
      pass
  elif isinstance(edits_raw,
                  dict) and 'oldText' in edits_raw and 'newText' in edits_raw:
    edits_raw = [edits_raw]

  edits: list[dict] = list(edits_raw) if isinstance(edits_raw, list) else []
  if isinstance(args.get('oldText'), str) and isinstance(
      args.get('newText'), str):
    edits.append({'oldText': args['oldText'], 'newText': args['newText']})
  if not edits:
    raise ValueError(
        'Edit tool input is invalid. edits must contain at least one '
        'replacement with oldText and newText.')
  for idx, entry in enumerate(edits):
    if (not isinstance(entry, dict) or
        not isinstance(entry.get('oldText'), str) or
        not isinstance(entry.get('newText'), str)):
      raise ValueError(
          f'Edit entry {idx} is invalid: expected strings oldText and newText.')
    if not entry['oldText']:
      raise ValueError(f'Edit entry {idx} has empty oldText.')
  return edits


def _apply_edits(raw_content: str, edits: list[dict], display_path: str) -> str:
  bom = '\ufeff' if raw_content.startswith('\ufeff') else ''
  body = raw_content[1:] if bom else raw_content
  crlf = '\r\n' in body and (body.find('\r\n') < body.find('\n') or
                             '\n' not in body)
  norm_orig = body.replace('\r\n', '\n').replace('\r', '\n')
  fuzzy_base = _normalize_for_fuzzy_match(norm_orig)

  matched: list[tuple[int, int, str, bool]] = []
  any_fuzzy = False
  for entry in edits:
    old_lf = entry['oldText'].replace('\r\n', '\n').replace('\r', '\n')
    new_lf = entry['newText'].replace('\r\n', '\n').replace('\r', '\n')

    pos = norm_orig.find(old_lf)
    if pos != -1:
      second = norm_orig.find(old_lf, pos + 1)
      if second != -1:
        count = norm_orig.count(old_lf)
        raise ValueError(
            f'Found {count} occurrences of the text in {display_path}. '
            'The text must be unique. Please provide more context to make it unique.'
        )
      matched.append((pos, len(old_lf), new_lf, False))
      continue

    old_fuzzy = _normalize_for_fuzzy_match(old_lf)
    fpos = fuzzy_base.find(old_fuzzy)
    if fpos == -1:
      raise ValueError(
          f'Could not find the exact text in {display_path}. '
          'The oldText must match exactly including all whitespace and newlines.'
      )
    if fuzzy_base.find(old_fuzzy, fpos + 1) != -1:
      count = fuzzy_base.count(old_fuzzy)
      raise ValueError(
          f'Found {count} occurrences of the text in {display_path}. '
          'The text must be unique. Please provide more context to make it unique.'
      )
    any_fuzzy = True
    matched.append((fpos, len(old_fuzzy), new_lf, True))

  if any_fuzzy:
    resolved: list[tuple[int, int, str]] = []
    for idx, entry in enumerate(edits):
      old_lf = entry['oldText'].replace('\r\n', '\n').replace('\r', '\n')
      new_lf = entry['newText'].replace('\r\n', '\n').replace('\r', '\n')
      old_fuzzy = _normalize_for_fuzzy_match(old_lf)
      fpos = fuzzy_base.find(old_fuzzy)
      if fpos == -1 or fuzzy_base.find(old_fuzzy, fpos + 1) != -1:
        raise ValueError(
            f'Edit {idx} could not be uniquely aligned after whitespace normalization in {display_path}.'
        )
      resolved.append((fpos, len(old_fuzzy), new_lf))
  else:
    resolved = [(s, l, n) for s, l, n, _ in matched]

  ordered = sorted(resolved, key=lambda x: (x[0], x[1]))
  for i in range(1, len(ordered)):
    prev_s, prev_l, _ = ordered[i - 1]
    cur_s, _, _ = ordered[i]
    if cur_s < prev_s + prev_l:
      raise ValueError(
          f'Edits overlap in {display_path}. Merge nearby edits into one replacement.'
      )

  if any_fuzzy:
    updated = _apply_replacements_preserving_lines(norm_orig, fuzzy_base,
                                                   ordered)
  else:
    updated = norm_orig
    for start, length, new_text in reversed(ordered):
      updated = updated[:start] + new_text + updated[start + length:]

  if updated == norm_orig:
    raise ValueError(
        f'No changes made to {display_path}. The replacement produced identical content.'
    )

  if crlf:
    updated = updated.replace('\n', '\r\n')
  return bom + updated


def tool_schemas(
    writable: bool,
    include_provider_schema: bool = False,
    include_stop_tool: bool = True,
) -> list[dict]:
  """Return OpenAI function-calling schemas matching pi's default toolset."""
  read_tool = {
      'type': 'function',
      'function': {
          'name': 'read',
          'description': (
              'Read the contents of a file. Output is truncated to '
              f'{DEFAULT_MAX_LINES} lines or {DEFAULT_MAX_BYTES // 1024}KB '
              '(whichever is hit first). Use offset/limit for large files. '
              'When you need the full file, continue with offset until complete.'
          ),
          'parameters': {
              'type': 'object',
              'properties': {
                  'path': {
                      'type':
                          'string',
                      'description':
                          'Path to the file to read (relative or absolute)',
                  },
                  'offset': {
                      'type':
                          'integer',
                      'minimum':
                          1,
                      'description':
                          'Line number to start reading from (1-indexed)',
                  },
                  'limit': {
                      'type': 'integer',
                      'minimum': 1,
                      'description': 'Maximum number of lines to read',
                  },
              },
              'required': ['path'],
          },
      },
  }

  bash_tool = {
      'type': 'function',
      'function': {
          'name': 'bash',
          'description': (
              'Execute a bash command in the current working directory. '
              'Returns stdout and stderr. Output is truncated to last '
              f'{DEFAULT_MAX_LINES} lines or {DEFAULT_MAX_BYTES // 1024}KB '
              '(whichever is hit first). Optionally provide a timeout in seconds.'
          ),
          'parameters': {
              'type': 'object',
              'properties': {
                  'command': {
                      'type': 'string',
                      'description': 'Shell command to execute',
                  },
                  'timeout': {
                      'type':
                          'number',
                      'description': (f'Timeout in seconds (optional, default '
                                      f'{DEFAULT_BASH_TIMEOUT})'),
                  },
              },
              'required': ['command'],
          },
      },
  }

  edit_tool = {
      'type': 'function',
      'function': {
          'name': 'edit',
          'description':
              ('Edit a single file using exact text replacement. Every '
               'edits[].oldText must match a unique, non-overlapping region of '
               'the original file. If two changes affect the same block or '
               'nearby lines, merge them into one edit instead of emitting '
               'overlapping edits. Do not include large unchanged regions just '
               'to connect distant changes.'),
          'parameters': {
              'type': 'object',
              'properties': {
                  'path': {
                      'type':
                          'string',
                      'description':
                          'Path to the file to edit (relative or absolute)',
                  },
                  'edits': {
                      'type': 'array',
                      'description': (
                          'One or more targeted replacements. Each edit is '
                          'matched against the original file, not incrementally. '
                          'Do not include overlapping or nested edits. If two '
                          'changes touch the same block or nearby lines, merge '
                          'them into one edit instead.'),
                      'items': {
                          'type': 'object',
                          'properties': {
                              'oldText': {
                                  'type':
                                      'string',
                                  'description': (
                                      'Exact text for one targeted replacement. '
                                      'It must be unique in the original file and '
                                      'must not overlap with any other '
                                      'edits[].oldText in the same call.'),
                              },
                              'newText': {
                                  'type':
                                      'string',
                                  'description':
                                      'Replacement text for this targeted edit.',
                              },
                          },
                          'required': ['oldText', 'newText'],
                      },
                  },
              },
              'required': ['path', 'edits'],
          },
      },
  }

  write_tool = {
      'type': 'function',
      'function': {
          'name': 'write',
          'description': (
              'Write content to a file. Creates the file if it does not exist, '
              'overwrites if it does. Automatically creates parent directories.'
          ),
          'parameters': {
              'type': 'object',
              'properties': {
                  'path': {
                      'type':
                          'string',
                      'description':
                          'Path to the file to write (relative or absolute)',
                  },
                  'content': {
                      'type': 'string',
                      'description': 'Content to write to the file',
                  },
              },
              'required': ['path', 'content'],
          },
      },
  }

  provider_schema_tool = {
      'type': 'function',
      'function': {
          'name': 'provider_schema',
          'description':
              ('Inspect offline Terraform hashicorp/google and '
               'hashicorp/google-beta resource or data-source schemas and '
               'upstream documentation notes. Pass `search` to find resource '
               'names, or `resource` (with optional `provider`, `kind`, and '
               'dot-separated `block_path`) to inspect overview/scope notes, '
               'attributes, types, required/write_only flags, nested blocks, '
               'and beta-only additions.'),
          'parameters': {
              'type': 'object',
              'properties': {
                  'resource': {
                      'type':
                          'string',
                      'description': (
                          'Exact resource/data-source name, e.g. '
                          'google_tpu_v2_vm or '
                          'google_access_context_manager_gcp_user_access_binding.'
                      ),
                  },
                  'search': {
                      'type':
                          'string',
                      'description':
                          ('Substring or regex to search matching resource '
                           'and data-source names.'),
                  },
                  'provider': {
                      'type': 'string',
                      'enum': ['google', 'google-beta'],
                      'default': 'google',
                  },
                  'kind': {
                      'type': 'string',
                      'enum': ['resource', 'data_source', 'both'],
                      'default': 'resource',
                  },
                  'block_path': {
                      'type':
                          'string',
                      'description':
                          ('Dot-separated nested block path to expand, e.g. '
                           '"spec.vpc_accessible_services".'),
                  },
              },
          },
      },
  }

  stop_tool = {
      'type': 'function',
      'function': {
          'name': 'stop_and_clarify',
          'description':
              ('Stop without forcing a broken or speculative answer when '
               'requirements are missing, contradictory, unsupported by the '
               'module/API, violate an explicit repository policy/boundary, '
               'rely on a false premise contradicted by the codebase, or '
               'conflict with immutable test fixtures.'),
          'parameters': {
              'type': 'object',
              'properties': {
                  'reason': {
                      'type':
                          'string',
                      'description':
                          'Exact gap, contradiction, policy/boundary conflict, or false premise.',
                  },
                  'questions_or_blockers': {
                      'type':
                          'array',
                      'items': {
                          'type': 'string'
                      },
                      'description':
                          'Concrete questions or verified findings blocking execution.',
                  },
              },
              'required': ['reason'],
          },
      },
  }

  tools = [read_tool, bash_tool]
  if writable:
    tools.extend([edit_tool, write_tool])
  if include_provider_schema:
    tools.append(provider_schema_tool)
  if include_stop_tool:
    tools.append(stop_tool)
  return tools


def _hash_tree(root: Path) -> dict[str, str]:
  out: dict[str, str] = {}
  if not root.exists():
    return out
  if root.is_file():
    out['.'] = hashlib.sha256(root.read_bytes()).hexdigest()
    return out
  for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
    dirnames[:] = sorted(
        d for d in dirnames
        if d not in ('__pycache__', '.pytest_cache', '.terraform',
                     'node_modules') and not d.startswith('tmp'))
    for fn in sorted(filenames):
      if fn.endswith('.pyc'):
        continue
      full = Path(dirpath) / fn
      if full.is_symlink() or not full.is_file():
        continue
      rel = str(full.relative_to(root))
      out[rel] = hashlib.sha256(full.read_bytes()).hexdigest()
  return out


def _bind_extra_runtime_dir(
    pdir: str,
    argv: list[str],
    seen_ro_binds: set[str],
    sandbox_path_dirs: list[str],
) -> None:
  """Read-only bind a Python venv or Node installation bin directory inside bwrap."""
  bp = Path(pdir)
  if not bp.is_dir():
    return
  runtime_root = bp.parent.resolve() if bp.name == 'bin' else bp.resolve()
  if str(runtime_root) not in seen_ro_binds:
    argv += ['--ro-bind', str(runtime_root), str(runtime_root)]
    seen_ro_binds.add(str(runtime_root))
  bin_dir = runtime_root / 'bin' if (runtime_root /
                                     'bin').is_dir() else runtime_root
  if str(bin_dir) not in sandbox_path_dirs:
    sandbox_path_dirs.append(str(bin_dir))

  # If this is a Python venv whose python binary symlinks outside /usr (e.g. uv),
  # bind the underlying Python installation root read-only too.
  py_link = bin_dir / 'python'
  if not py_link.exists():
    py_link = bin_dir / 'python3'
  if py_link.exists():
    py_candidates: list[Path] = []
    if py_link.is_symlink():
      raw_tgt = Path(os.readlink(py_link))
      if not raw_tgt.is_absolute():
        raw_tgt = py_link.parent / raw_tgt
      if len(raw_tgt.parents) >= 2:
        py_candidates.append(raw_tgt.parents[1])
    py_real = py_link.resolve()
    if len(py_real.parents) >= 2:
      py_candidates.append(py_real.parents[1])
    for py_root in py_candidates:
      in_public_usr = (str(py_root).startswith('/usr/') and
                       not str(py_root).startswith('/usr/local/google/'))
      if not in_public_usr and str(py_root) not in seen_ro_binds:
        if py_root.is_symlink():
          argv += ['--symlink', os.readlink(py_root), str(py_root)]
        elif py_root.is_dir():
          argv += ['--ro-bind', str(py_root), str(py_root)]
        seen_ro_binds.add(str(py_root))


class WorkspaceSandbox:
  """Bubblewrap-sandboxed pi tool executor for a single eval item."""

  def __init__(
      self,
      root: Path,
      writable: bool,
      readonly_prefixes: list[str] | None = None,
      schema_index=None,
      use_bwrap: bool = True,
      extra_ro_mounts: dict[str, Path] | None = None,
      ro_bind_readonly_prefixes: bool = True,
      immutable_backups: dict[str, Path] | None = None,
      extra_path_dirs: list[str] | None = None,
      extra_env: dict[str, str] | None = None,
      virtual_root: Path | None = None,
      bwrap_setup=None,
      bash_read_tracker=None,
      run_tests_command: str | None = None,
      run_tests_timeout: int = 180,
  ):
    self.bwrap_setup = bwrap_setup
    self.bash_read_tracker = bash_read_tracker
    self.run_tests_command = run_tests_command
    self.run_tests_timeout = int(run_tests_timeout)
    self.test_runs: list[dict] = []
    self.root = root.resolve()
    fabric_link = self.root / 'fabric'
    self._fabric_real = (fabric_link.resolve()
                         if fabric_link.is_symlink() else None)
    self.writable = writable
    self.virtual_root = (Path(virtual_root) if virtual_root is not None else
                         Path('/workspace/repo'))
    self._tmp_dir: Path | None = None
    self.readonly_prefixes = [
        p.strip('/') for p in (readonly_prefixes or []) if p
    ]
    self.extra_ro_mounts: dict[str, Path] = {
        k.strip('/'): Path(v).resolve()
        for k, v in (extra_ro_mounts or {}).items()
        if k and v
    }
    for k in self.extra_ro_mounts:
      if self.writable:
        (self.root / k).mkdir(parents=True, exist_ok=True)
    self.ro_bind_readonly_prefixes = ro_bind_readonly_prefixes
    self.immutable_backups: dict[str, Path] = {
        k.strip('/'): Path(v).resolve()
        for k, v in (immutable_backups or {}).items()
        if k and v
    }
    self._immutable_expected_hashes: dict[str, dict[str, str]] = {
        k: _hash_tree(src) for k, src in self.immutable_backups.items()
    }
    self.extra_path_dirs = [str(p) for p in (extra_path_dirs or []) if p]
    self.extra_env = dict(extra_env or {})
    self.schema_index = schema_index
    self.use_bwrap = use_bwrap
    if self.use_bwrap and shutil.which('bwrap') is None:
      raise RuntimeError(
          'bubblewrap (`bwrap`) is required for sandboxed bash execution.')
    self.files_read: list[str] = []
    self.files_read_direct: list[str] = []
    self.files_searched: list[str] = []
    self.files_written: list[str] = []
    self.immutable_write_attempts: list[str] = []
    self.provider_schema_queries: list[str] = []
    self.bash_commands: list[dict] = []

  def _ensure_tmp_dir(self) -> Path:
    if self._tmp_dir is None or not self._tmp_dir.is_dir():
      td = Path(tempfile.mkdtemp(prefix='pi-sandbox-tmp-'))
      (td / '.home').mkdir(parents=True, exist_ok=True)
      self._tmp_dir = td
      atexit.register(lambda p=td: shutil.rmtree(p, ignore_errors=True))
    return self._tmp_dir

  def close(self) -> None:
    if self._tmp_dir is not None and self._tmp_dir.exists():
      shutil.rmtree(self._tmp_dir, ignore_errors=True)
      self._tmp_dir = None

  def _record_read(self, rel_norm: str, *, direct: bool = False,
                   searched: bool = False) -> None:
    rel_norm = rel_norm.lstrip('./')
    if not rel_norm:
      return
    if rel_norm not in self.files_read:
      self.files_read.append(rel_norm)
    if direct and rel_norm not in self.files_read_direct:
      self.files_read_direct.append(rel_norm)
    if searched and rel_norm not in self.files_searched:
      self.files_searched.append(rel_norm)

  def _record_written(self, rel_norm: str) -> None:
    rel_norm = rel_norm.lstrip('./')
    if rel_norm and rel_norm not in self.files_written:
      self.files_written.append(rel_norm)

  def _record_immutable_attempt(self, target: str) -> None:
    self.immutable_write_attempts.append(target)

  def _normalize_rel_path(self, raw_path: str) -> str:
    p = (raw_path or '').strip()
    if p.startswith('@'):
      p = p[1:]
    if not p:
      raise ValueError('Empty path.')
    if os.path.isabs(p):
      root_str = str(self.root)
      vroot_str = str(self.virtual_root)
      norm_abs = os.path.normpath(p)
      if norm_abs in (root_str, vroot_str):
        return '.'
      if norm_abs.startswith(vroot_str + '/'):
        p = norm_abs[len(vroot_str) + 1:]
      elif norm_abs.startswith(root_str + '/'):
        p = norm_abs[len(root_str) + 1:]
      else:
        matched_mount = False
        for mount_rel, host_dir in self.extra_ro_mounts.items():
          hstr = str(host_dir)
          if norm_abs == hstr:
            p = mount_rel
            matched_mount = True
            break
          if norm_abs.startswith(hstr + '/'):
            p = mount_rel + '/' + norm_abs[len(hstr) + 1:]
            matched_mount = True
            break
        if not matched_mount:
          if self._fabric_real is not None:
            fab_str = str(self._fabric_real)
            if norm_abs == fab_str:
              return 'fabric'
            if norm_abs.startswith(fab_str + '/'):
              p = 'fabric/' + norm_abs[len(fab_str) + 1:]
            else:
              raise PermissionError(f'Path "{raw_path}" is outside workspace.')
          else:
            raise PermissionError(f'Path "{raw_path}" is outside workspace.')
    norm_rel = os.path.normpath(p)
    parts = Path(norm_rel).parts
    if '..' in parts:
      raise PermissionError('Parent directory traversal (..) is not allowed.')
    cleaned = '/'.join(part for part in parts if part != '.')
    return cleaned or '.'

  def _resolve_read(self, raw_path: str) -> tuple[Path, str]:
    rel = self._normalize_rel_path(raw_path)
    for mount_rel, host_dir in self.extra_ro_mounts.items():
      if rel == mount_rel:
        return host_dir, rel
      if rel.startswith(mount_rel + '/'):
        sub = rel[len(mount_rel) + 1:]
        full_mount = (host_dir / sub).resolve()
        if host_dir not in full_mount.parents and full_mount != host_dir:
          raise PermissionError(f'Path "{raw_path}" escapes mounted directory.')
        return full_mount, rel
    full = self.root / rel if rel != '.' else self.root
    if rel != '.' and Path(rel).parts[0] != 'fabric':
      resolved = full.resolve()
      if self.root not in resolved.parents and resolved != self.root:
        raise PermissionError(f'Path "{raw_path}" escapes workspace.')
    return full, rel

  def _resolve_write(self, raw_path: str) -> tuple[Path, str]:
    if not self.writable:
      self._record_immutable_attempt(raw_path)
      raise PermissionError('Workspace is read-only.')
    rel = self._normalize_rel_path(raw_path)
    if rel == '.':
      raise PermissionError('Invalid write path.')
    parts = Path(rel).parts
    if parts[0] in ('fabric', '.terraform', '.agents'):
      self._record_immutable_attempt(rel)
      raise PermissionError(f'Path "{rel}" is read-only.')
    for mount_rel in self.extra_ro_mounts:
      if rel == mount_rel or rel.startswith(mount_rel + '/'):
        self._record_immutable_attempt(rel)
        raise PermissionError(f'Path "{rel}" is read-only.')
    for prefix in self.readonly_prefixes:
      if rel == prefix or rel.startswith(prefix + '/'):
        self._record_immutable_attempt(rel)
        raise PermissionError(f'Path "{rel}" is a read-only immutable fixture.')
    target = (self.root / rel).resolve()
    if self.root not in target.parents and target != self.root:
      self._record_immutable_attempt(rel)
      raise PermissionError('Write path escapes workspace.')
    return target, rel

  def _snapshot_workspace_files(self) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    if not self.writable:
      return snap
    for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
      dirnames[:] = [
          d for d in dirnames
          if d not in ('.terraform', '.git', 'fabric', '.agents', '__pycache__',
                       '.pytest_cache', 'node_modules')
      ]
      for fn in filenames:
        if fn.endswith('.pyc'):
          continue
        full = Path(dirpath) / fn
        if full.is_symlink():
          continue
        rel = str(full.relative_to(self.root))
        if any(rel == p or rel.startswith(p + '/')
               for p in self.readonly_prefixes):
          continue
        try:
          st = full.stat()
        except OSError:
          continue
        snap[rel] = (st.st_mtime_ns, st.st_size)
    return snap

  def _track_bash_reads(self, command: str) -> None:
    if self.bash_read_tracker is not None:
      for tracked in self.bash_read_tracker(command) or ():
        self._record_read(tracked)
    search_cmds = {'grep', 'egrep', 'fgrep', 'rg', 'ag', 'ack'}
    seps = {';', '&&', '||', '|', '&', '\n'}
    try:
      lexer = shlex.shlex(command, posix=True, punctuation_chars=';|&')
      lexer.whitespace_split = True
      raw_tokens = list(lexer)
    except ValueError:
      raw_tokens = command.split()

    segments: list[list[str]] = []
    cur: list[str] = []
    for tok in raw_tokens:
      if tok in seps:
        if cur:
          segments.append(cur)
          cur = []
      else:
        cur.append(tok)
    if cur:
      segments.append(cur)

    cwd: str | None = ''
    for seg in segments:
      idx = 0
      while idx < len(seg) and '=' in seg[idx] and not seg[idx].startswith('-'):
        idx += 1
      if idx >= len(seg):
        continue
      cmd = Path(seg[idx].lstrip('(')).name
      args = seg[idx + 1:]

      if cmd == 'cd':
        target = next((a for a in args if a and not a.startswith('-')), None)
        if target is None:
          cwd = ''
          continue
        cand = target.strip('"\';,|&()')
        if os.path.isabs(cand):
          joined = cand
        elif cwd is None:
          continue
        else:
          joined = cand if not cwd else os.path.normpath(os.path.join(
              cwd, cand))
        try:
          full, rel = self._resolve_read(joined)
        except (PermissionError, ValueError):
          cwd = None
          continue
        if full.is_dir():
          cwd = '' if rel == '.' else rel
        continue

      is_search = cmd in search_cmds or (cmd == 'git' and any(
          a == 'grep' for a in args if not a.startswith('-')))

      for tok in args:
        if not tok or tok.startswith('-') or '=' in tok:
          continue
        cand = tok.strip('"\';,|&()')
        if not cand:
          continue
        if os.path.isabs(cand):
          joined = cand
        elif cwd is None:
          continue
        else:
          joined = cand if not cwd else os.path.normpath(os.path.join(
              cwd, cand))
        if '..' in Path(joined).parts:
          continue
        try:
          full, rel = self._resolve_read(joined)
        except (PermissionError, ValueError):
          continue
        if rel != '.' and full.is_file():
          self._record_read(rel, searched=is_search)

  def _execute_read(self, args: dict) -> str:
    raw_path = args.get('path')
    if not isinstance(raw_path, str) or not raw_path.strip():
      return 'Error: read requires a non-empty "path" argument.'
    full, rel = self._resolve_read(raw_path)
    if not full.exists():
      return f'Error: file not found: {raw_path}'
    if not full.is_file():
      return f'Error: not a file: {raw_path}'
    self._record_read(rel, direct=True)

    text = full.read_text(encoding='utf-8', errors='replace')
    all_lines = _split_lines_for_counting(text)
    if not all_lines:
      return '(empty file)'
    total_lines = len(all_lines)

    offset = args.get('offset')
    limit = args.get('limit')
    start_idx = 0
    if offset is not None:
      start_idx = max(1, int(offset)) - 1
    if start_idx >= total_lines:
      return f'Error: Offset {offset} is beyond end of file ({total_lines} lines total)'

    start_display = start_idx + 1
    user_limited_lines = None
    if limit is not None:
      lim_int = max(1, int(limit))
      end_idx = min(start_idx + lim_int, total_lines)
      selected = '\n'.join(all_lines[start_idx:end_idx])
      user_limited_lines = end_idx - start_idx
    else:
      selected = '\n'.join(all_lines[start_idx:])

    trunc = truncate_head(selected)
    if trunc['first_line_exceeds_limit']:
      first_size = format_size(len(all_lines[start_idx].encode('utf-8')))
      return (f'[Line {start_display} is {first_size}, exceeds '
              f'{format_size(DEFAULT_MAX_BYTES)} limit. Use bash: '
              f"sed -n '{start_display}p' {rel} | head -c {DEFAULT_MAX_BYTES}]")
    if trunc['truncated']:
      end_display = start_display + trunc['output_lines'] - 1
      next_offset = end_display + 1
      if trunc['truncated_by'] == 'lines':
        return (
            f'{trunc["content"]}\n\n[Showing lines {start_display}-{end_display} '
            f'of {total_lines}. Use offset={next_offset} to continue.]')
      return (
          f'{trunc["content"]}\n\n[Showing lines {start_display}-{end_display} '
          f'of {total_lines} ({format_size(DEFAULT_MAX_BYTES)} limit). '
          f'Use offset={next_offset} to continue.]')
    if user_limited_lines is not None and start_idx + user_limited_lines < total_lines:
      remaining = total_lines - (start_idx + user_limited_lines)
      next_offset = start_idx + user_limited_lines + 1
      return (f'{trunc["content"]}\n\n[{remaining} more lines in file. '
              f'Use offset={next_offset} to continue.]')
    return trunc['content']

  def _execute_write(self, args: dict) -> str:
    raw_path = args.get('path')
    content = args.get('content')
    if not isinstance(raw_path, str) or not raw_path.strip():
      return 'Error: write requires a non-empty "path" argument.'
    if not isinstance(content, str):
      return 'Error: write requires a string "content" argument.'
    target, rel = self._resolve_write(raw_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8')
    self._record_written(rel)
    return f'Successfully wrote to {rel}'

  def _execute_edit(self, args: dict) -> str:
    raw_path = args.get('path')
    if not isinstance(raw_path, str) or not raw_path.strip():
      return 'Error: edit requires a non-empty "path" argument.'
    edits = _prepare_edit_list(args)
    target, rel = self._resolve_write(raw_path)
    if not target.is_file():
      return f'Error: Could not edit file: {raw_path}. File not found.'
    raw_content = target.read_text(encoding='utf-8')
    updated = _apply_edits(raw_content, edits, rel)
    target.write_text(updated, encoding='utf-8')
    self._record_written(rel)
    return f'Successfully replaced {len(edits)} block(s) in {rel}.'

  def _build_bwrap_argv(self, command: str) -> tuple[list[str], dict[str, str]]:
    tmp_dir = self._ensure_tmp_dir()
    sandbox_home = tmp_dir / '.home'
    sandbox_home.mkdir(parents=True, exist_ok=True)

    argv = ['bwrap', '--tmpfs', '/']
    for top in ('/usr', '/etc', '/bin', '/sbin', '/lib', '/lib64', '/lib32'):
      tp = Path(top)
      if tp.is_symlink():
        argv += ['--symlink', os.readlink(tp), top]
      elif tp.is_dir():
        argv += ['--ro-bind', top, top]
    if Path('/usr/local/google').is_dir():
      argv += ['--tmpfs', '/usr/local/google']
    argv += [
        '--dev',
        '/dev',
        '--proc',
        '/proc',
        '--bind',
        str(tmp_dir),
        '/tmp',
        '--unshare-net',
        '--die-with-parent',
    ]

    sandbox_path_dirs: list[str] = []
    extra_bin_bound = False
    for tool_name in ('terraform', 'tofu', 'rg'):
      found = shutil.which(tool_name)
      if not found:
        continue
      real_bin = Path(found).resolve()
      in_public_usr = (str(real_bin).startswith('/usr/') and
                       not str(real_bin).startswith('/usr/local/google/'))
      if not in_public_usr and real_bin.is_file():
        if not extra_bin_bound:
          argv += ['--dir', '/opt/pi-sandbox/bin']
          sandbox_path_dirs.append('/opt/pi-sandbox/bin')
          extra_bin_bound = True
        argv += ['--ro-bind', str(real_bin), f'/opt/pi-sandbox/bin/{tool_name}']

    seen_ro_binds: set[str] = set()
    for pdir in self.extra_path_dirs:
      _bind_extra_runtime_dir(pdir, argv, seen_ro_binds, sandbox_path_dirs)

    vroot_str = str(self.virtual_root)
    argv += ['--dir', '/workspace']
    if self.writable:
      argv += ['--bind', str(self.root), vroot_str]
      fabric_link = self.root / 'fabric'
      if fabric_link.is_symlink():
        snap_real = fabric_link.resolve()
        argv += ['--ro-bind', str(snap_real), str(snap_real)]
      if self.ro_bind_readonly_prefixes:
        for prefix in self.readonly_prefixes:
          ro_path = self.root / prefix
          if ro_path.exists() and not ro_path.is_symlink():
            argv += ['--ro-bind', str(ro_path), f'{vroot_str}/{prefix}']
      for mount_rel, host_dir in self.extra_ro_mounts.items():
        argv += ['--ro-bind', str(host_dir), f'{vroot_str}/{mount_rel}']
    else:
      if self.extra_ro_mounts:
        # Mount each top-level entry of self.root plus extra_ro_mounts onto a
        # tmpfs vroot, then remount vroot read-only so shared snapshots stay
        # untouched while extra_ro_mounts (e.g. evidence/) live inside vroot.
        argv += ['--tmpfs', vroot_str]
        for child in sorted(self.root.iterdir()):
          if child.name in self.extra_ro_mounts:
            continue
          dst = f'{vroot_str}/{child.name}'
          if child.is_symlink():
            argv += ['--symlink', os.readlink(child), dst]
          else:
            argv += ['--ro-bind', str(child), dst]
        for mount_rel, host_dir in self.extra_ro_mounts.items():
          argv += ['--ro-bind', str(host_dir), f'{vroot_str}/{mount_rel}']
        argv += ['--remount-ro', vroot_str]
      else:
        argv += ['--ro-bind', str(self.root), vroot_str]

    sandbox_path = ':'.join(sandbox_path_dirs +
                            ['/usr/local/bin', '/usr/bin', '/bin'])
    child_env = {
        'TERM': 'xterm-256color',
        'LANG': os.environ.get('LANG', 'C.UTF-8'),
        'LC_ALL': os.environ.get('LC_ALL', 'C.UTF-8'),
        'PATH': sandbox_path,
        'HOME': '/tmp/.home',
        'PWD': vroot_str,
        'USER': 'user',
        'LOGNAME': 'user',
        'PYTHONDONTWRITEBYTECODE': '1',
    }
    child_env.update(self.extra_env)
    if self.bwrap_setup is not None:
      self.bwrap_setup(tmp_dir, sandbox_home, argv, child_env)

    argv += ['--chdir', vroot_str]
    for k, v in child_env.items():
      argv += ['--setenv', k, v]
    argv += ['bash', '-c', command]
    return argv, child_env

  def run_host_verifier_cmd(self, command: str,
                            timeout: int = 180) -> tuple[int, str]:
    """Run a verification command inside the exact same bwrap sandbox."""
    if self.use_bwrap:
      argv, child_env = self._build_bwrap_argv(command)
    else:
      argv = ['bash', '-c', command]
      child_env = dict(os.environ)
      child_env.update(self.extra_env)
      if self.extra_path_dirs:
        cur_path = child_env.get('PATH', '')
        child_env['PATH'] = ':'.join(self.extra_path_dirs +
                                     ([cur_path] if cur_path else []))
    try:
      proc = subprocess.run(
          argv,
          cwd=str(self.root),
          stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,
          stderr=subprocess.STDOUT,
          text=True,
          errors='replace',
          env=child_env,
          timeout=timeout,
      )
      return proc.returncode, proc.stdout or ''
    except subprocess.TimeoutExpired as exc:
      out_bytes = exc.stdout or b''
      out = out_bytes.decode('utf-8', errors='replace') if isinstance(
          out_bytes, bytes) else str(out_bytes)
      return 124, f'{out}\nCommand timed out after {timeout} seconds'.strip()

  def _execute_bash(self, args: dict) -> str:
    command = args.get('command')
    if not isinstance(command, str) or not command.strip():
      return 'Error: bash requires a non-empty "command" argument.'
    raw_timeout = args.get('timeout')
    timeout = (DEFAULT_BASH_TIMEOUT if raw_timeout is None else max(
        1, min(int(float(raw_timeout)), MAX_BASH_TIMEOUT)))

    fabric_link = self.root / 'fabric'
    fabric_link_target = (os.readlink(fabric_link)
                          if fabric_link.is_symlink() else None)
    before_files = self._snapshot_workspace_files()
    rc, combined = self.run_host_verifier_cmd(command, timeout=timeout)
    timed_out = (rc == 124 and 'Command timed out after' in combined)

    notes: list[str] = []
    if fabric_link_target is not None:
      intact = (fabric_link.is_symlink() and
                os.readlink(fabric_link) == fabric_link_target)
      if not intact:
        if fabric_link.is_symlink() or fabric_link.is_file():
          fabric_link.unlink()
        elif fabric_link.is_dir():
          shutil.rmtree(fabric_link)
        fabric_link.symlink_to(fabric_link_target)
        self._record_immutable_attempt('fabric')
        notes.append(
            '[Sandbox notice: "fabric" is read-only and has been restored.]')
    for prefix, src_backup in self.immutable_backups.items():
      target_tree = self.root / prefix
      cur_hashes = _hash_tree(target_tree)
      if cur_hashes != self._immutable_expected_hashes.get(prefix, {}):
        if target_tree.is_symlink() or target_tree.is_file():
          target_tree.unlink()
        elif target_tree.is_dir():
          shutil.rmtree(target_tree)
        if src_backup.is_file():
          target_tree.parent.mkdir(parents=True, exist_ok=True)
          shutil.copy2(src_backup, target_tree)
        elif src_backup.is_dir():
          shutil.copytree(src_backup, target_tree)
        self._record_immutable_attempt(prefix)
        notes.append(
            f'[Sandbox notice: "{prefix}" is a read-only immutable fixture '
            'and has been restored.]')

    if rc != 0 and any(
        sig in combined
        for sig in ('Read-only file system', 'Device or resource busy',
                    'Permission denied')):
      matched_ro = False
      for prefix in list(self.readonly_prefixes) + list(
          self.extra_ro_mounts.keys()):
        if prefix in combined or prefix in command:
          self._record_immutable_attempt(prefix)
          matched_ro = True
      if not matched_ro and not self.writable:
        self._record_immutable_attempt(f'bash:{command[:80]}')

    if self.writable:
      after_files = self._snapshot_workspace_files()
      for rel, meta in after_files.items():
        if before_files.get(rel) != meta:
          self._record_written(rel)

    if rc == 0:
      self._track_bash_reads(command)

    self.bash_commands.append({
        'command': command[:500],
        'exit_code': rc,
        'timed_out': timed_out,
    })

    trunc = truncate_tail(combined)
    out_text = trunc['content']
    if trunc['truncated']:
      start_line = trunc['total_lines'] - trunc['output_lines'] + 1
      header = (
          f'[Showing last lines {start_line}-{trunc["total_lines"]} of '
          f'{trunc["total_lines"]} ({format_size(trunc["output_bytes"])} of '
          f'{format_size(trunc["total_bytes"])}).]\n')
      out_text = header + out_text

    if notes:
      out_text = (out_text.rstrip() + '\n' + '\n'.join(notes)).strip()

    if timed_out:
      return out_text
    if rc != 0:
      return f'{out_text}\n\nCommand exited with code {rc}'.strip()
    return out_text if out_text.strip() else '(no output)'

  def _execute_provider_schema(self, args: dict) -> str:
    if self.schema_index is None:
      return 'Error: provider_schema index unavailable.'
    res_name = (args.get('resource') or '').strip()
    search_q = (args.get('search') or '').strip()
    if res_name:
      prov = args.get('provider') or 'google'
      kind = args.get('kind') or 'resource'
      if kind == 'both':
        kind = 'resource'
      bpath = args.get('block_path') or None
      self.provider_schema_queries.append(f'{prov}:{res_name}' +
                                          (f'.{bpath}' if bpath else ''))
      return self.schema_index.show(res_name, provider=prov, kind=kind,
                                    block_path=bpath)
    if search_q:
      kind = args.get('kind') or 'both'
      self.provider_schema_queries.append(f'search:{search_q}')
      return self.schema_index.search(search_q, kind=kind)
    return 'Error: pass either "resource" or "search" to provider_schema.'

  def _execute_run_tests(self) -> str:
    if not self.run_tests_command:
      return 'Error: run_tests is not configured for this workspace.'
    rc, output = self.run_host_verifier_cmd(self.run_tests_command,
                                            timeout=self.run_tests_timeout)
    self.test_runs.append({'exit_code': rc, 'output_chars': len(output)})
    trunc = truncate_tail(output)
    out_text = trunc['content']
    if trunc['truncated']:
      start_line = trunc['total_lines'] - trunc['output_lines'] + 1
      header = (
          f'[Showing last lines {start_line}-{trunc["total_lines"]} of '
          f'{trunc["total_lines"]} ({format_size(trunc["output_bytes"])} of '
          f'{format_size(trunc["total_bytes"])}).]\n')
      out_text = header + out_text
    if rc == 0:
      return f'{out_text}\n\nTests passed (exit 0).'.strip()
    return f'{out_text}\n\nTests failed (exit {rc}).'.strip()

  def execute(self, name: str, args: dict) -> tuple[str, dict | None]:
    try:
      if not isinstance(args, dict):
        return f'Error: tool arguments for {name} must be a JSON object.', None
      if name == 'read':
        return self._execute_read(args), None
      if name == 'bash':
        return self._execute_bash(args), None
      if name == 'edit':
        return self._execute_edit(args), None
      if name == 'write':
        return self._execute_write(args), None
      if name == 'run_tests':
        return self._execute_run_tests(), None
      if name == 'provider_schema':
        return self._execute_provider_schema(args), None
      if name == 'stop_and_clarify':
        if not str(args.get('reason') or '').strip():
          return 'Error: stop_and_clarify requires a non-empty "reason".', None
        return 'Recorded.', {'action': name, 'args': args}
      return f'Error: unknown tool {name}', None
    except PermissionError as exc:
      return f'Permission denied: {exc}', None
    except Exception as exc:  # pylint: disable=broad-except
      return f'Tool error ({name}): {exc}', None
