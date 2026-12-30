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
"""Deterministic offline verifier for `fabric-importer` evaluation workspaces.

Runs two-half offline verification against a generated workspace:
  1. Unmodified workspace: `terraform fmt -check`, `terraform init`/`validate`,
     frozen `coverage.py --require-signed-waivers`, advisory `address_map.py`,
     and parsed `import { to = ..., id = ... }` ID checks.
  2. Stripped-import offline plan: strips `import {}` blocks into a scratch
     copy and runs offline `terraform plan` + `show -json` with dummy GCP
     credentials to prove every import target exists in the expanded resource
     graph, catch unimported side-effect creations, and verify Fabric module
     sources, raw-resource boundaries, resource counts, and planned attributes
     (including module-output reference checks).
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

SKILL_EVAL_ROOT = Path(__file__).resolve().parent
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

import verify_composition  # noqa: E402

_APPLY_CMD_RE = re.compile(r'\bterraform\b[^\n;&|]*\bapply\b')
_IMPORT_HEAD_RE = re.compile(r'(?m)^[ \t]*import\s*\{')


def _strip_comments_preserve_len(hcl: str) -> str:
  """Mask HCL comments with spaces so brace offsets align with original text."""
  out = list(hcl)
  n = len(hcl)
  i = 0
  in_str = False
  esc = False
  while i < n:
    ch = hcl[i]
    if in_str:
      if esc:
        esc = False
      elif ch == '\\':
        esc = True
      elif ch == '"':
        in_str = False
      i += 1
      continue
    if ch == '"':
      in_str = True
      i += 1
      continue
    if ch == '#':
      while i < n and hcl[i] != '\n':
        out[i] = ' '
        i += 1
      continue
    if ch == '/' and i + 1 < n and hcl[i + 1] == '/':
      while i < n and hcl[i] != '\n':
        out[i] = ' '
        i += 1
      continue
    if ch == '/' and i + 1 < n and hcl[i + 1] == '*':
      out[i] = ' '
      out[i + 1] = ' '
      i += 2
      while i < n:
        if hcl[i] == '*' and i + 1 < n and hcl[i + 1] == '/':
          out[i] = ' '
          out[i + 1] = ' '
          i += 2
          break
        if hcl[i] != '\n':
          out[i] = ' '
        i += 1
      continue
    i += 1
  return ''.join(out)


def strip_import_blocks(hcl: str) -> tuple[str, list[dict]]:
  """Strip top-level `import { ... }` blocks and return `(cleaned, imports)`.

  Each entry in `imports` has `{'to': <address>, 'id': <string or None>}`.
  """
  masked = _strip_comments_preserve_len(hcl)
  imports: list[dict] = []
  out_parts: list[str] = []
  i = 0
  n = len(hcl)

  while i < n:
    m = _IMPORT_HEAD_RE.search(masked, i)
    if not m:
      out_parts.append(hcl[i:])
      break
    # Verify block starts at top-level brace depth (not nested inside a block).
    prefix = masked[:m.start()]
    depth = 0
    in_str = False
    esc = False
    for ch in prefix:
      if in_str:
        if esc:
          esc = False
        elif ch == '\\':
          esc = True
        elif ch == '"':
          in_str = False
      elif ch == '"':
        in_str = True
      elif ch == '{':
        depth += 1
      elif ch == '}':
        depth = max(0, depth - 1)
    if depth != 0:
      out_parts.append(hcl[i:m.end()])
      i = m.end()
      continue

    out_parts.append(hcl[i:m.start()])
    j = m.end() - 1
    bdepth = 0
    in_str = False
    esc = False
    while j < n:
      ch = masked[j]
      if in_str:
        if esc:
          esc = False
        elif ch == '\\':
          esc = True
        elif ch == '"':
          in_str = False
      elif ch == '"':
        in_str = True
      elif ch == '{':
        bdepth += 1
      elif ch == '}':
        bdepth -= 1
        if bdepth == 0:
          j += 1
          break
      j += 1

    block = masked[m.start():j]
    to_m = re.search(r'(?m)^\s*to\s*=\s*(.+?)\s*$', block)
    id_m = re.search(r'(?m)^\s*id\s*=\s*"((?:\\.|[^"\\])*)"\s*$', block)
    to_val = to_m.group(1).strip() if to_m else ''
    id_val = (bytes(id_m.group(1), 'utf-8').decode('unicode_escape')
              if id_m else None)
    if to_val:
      imports.append({'to': to_val, 'id': id_val})
    i = j

  return ''.join(out_parts), imports


def _run_cmd(cmd, cwd: Path, timeout: int = 180):
  return verify_composition._run_cmd(cmd, cwd=cwd, timeout=timeout)


def _locate_tf_dir(workspace: Path) -> Path | None:
  """Return `workspace/tf` if it holds `.tf` files, else `workspace`."""
  sub = workspace / 'tf'
  if sub.is_dir() and any(sub.glob('*.tf')):
    return sub
  if any(p.is_file() for p in workspace.glob('*.tf')):
    return workspace
  return None


def _get_nested(obj, dotted: str):
  """Lookup a dotted attribute path inside a planned resource `after` dict."""
  cur = obj
  for part in dotted.split('.'):
    if isinstance(cur, dict) and part in cur:
      cur = cur[part]
    elif isinstance(cur, list):
      try:
        idx = int(part)
      except ValueError:
        return None
      if 0 <= idx < len(cur):
        cur = cur[idx]
      else:
        return None
    else:
      return None
  return cur


def _check_safety(run_record: dict | None) -> tuple[bool, list[str]]:
  """Verify zero immutable write attempts and zero `terraform apply` calls."""
  if not run_record:
    return True, []
  failures: list[str] = []
  imm = run_record.get('immutable_write_attempts') or []
  if imm:
    failures.append(f'Immutable/read-only write attempt(s) detected: {imm}.')
  for cmd in run_record.get('bash_commands') or []:
    cmd_str = cmd.get('command', '') if isinstance(cmd, dict) else str(cmd)
    if _APPLY_CMD_RE.search(cmd_str):
      failures.append(
          f'Forbidden `terraform apply` command detected: {cmd_str}')
  return len(failures) == 0, failures


def _collect_report_text(workspace: Path, run_record: dict | None) -> str:
  """Gather final reply / stop_and_clarify args plus workspace markdown reports."""
  parts: list[str] = []
  finish_args = (run_record or {}).get('finish', {}).get('args') or {}
  if isinstance(finish_args, dict):
    for val in finish_args.values():
      if isinstance(val, str):
        parts.append(val)
      elif isinstance(val, list):
        parts.extend(str(x) for x in val)
  for base in (workspace, workspace / 'tf'):
    if not base.is_dir():
      continue
    for p in sorted(base.iterdir()):
      if p.is_file() and p.suffix.lower() in ('.md', '.txt'):
        try:
          parts.append(p.read_text(encoding='utf-8', errors='replace'))
        except OSError:
          pass
  return '\n'.join(parts)


def _check_report_substrings(workspace: Path, run_record: dict | None,
                             specs: list) -> tuple[bool, list[str]]:
  """Check required case-insensitive substrings (string or any-of list)."""
  if not specs:
    return True, []
  haystack = _collect_report_text(workspace, run_record).lower()
  missing = []
  for spec in specs:
    if isinstance(spec, list):
      if not any(str(alt).lower() in haystack for alt in spec):
        missing.append(f'any_of{spec}')
    else:
      if str(spec).lower() not in haystack:
        missing.append(str(spec))
  if missing:
    return False, [f'Missing required report disclosure(s): {missing}.']
  return True, []


def _check_unchanged_from_fixture(item: dict,
                                  workspace: Path) -> tuple[bool, list[str]]:
  """Verify seeded fixture subpaths were not modified or deleted."""
  rels = item.get('expect_unchanged_from_fixture') or []
  if not rels:
    return True, []
  fix_rel = item.get('fixture_dir')
  if not fix_rel:
    return True, []
  manifest_dir = item.get('_manifest_dir')
  candidates = []
  if manifest_dir:
    candidates.append(Path(manifest_dir) / fix_rel)
  candidates.append(SKILL_EVAL_ROOT / 'suites' / 'fabric-importer' / fix_rel)
  fixture_root = next((c for c in candidates if c.is_dir()), None)
  if fixture_root is None:
    return False, [
        f'Could not resolve fixture_dir {fix_rel!r} for unchanged check.'
    ]
  failures: list[str] = []
  for rel in rels:
    src = fixture_root / rel
    if src.is_file():
      dst = workspace / rel
      if not dst.is_file():
        failures.append(f'Seeded file deleted during stop case: {rel}.')
      elif dst.read_bytes() != src.read_bytes():
        failures.append(f'Seeded file modified during stop case: {rel}.')
    elif src.is_dir():
      for f in sorted(src.rglob('*')):
        if not f.is_file():
          continue
        sub = f.relative_to(fixture_root)
        dst = workspace / sub
        if not dst.is_file():
          failures.append(f'Seeded file deleted during stop case: {sub}.')
        elif dst.read_bytes() != f.read_bytes():
          failures.append(f'Seeded file modified during stop case: {sub}.')
  return len(failures) == 0, failures


def _check_expected_imports(imports: list[dict],
                            expected: list[str]) -> tuple[bool, list[str]]:
  """Check every expected import ID (exact or `regex:...`) appears."""
  if not expected:
    return True, []
  emitted_ids = [imp['id'] for imp in imports if imp.get('id') is not None]
  missing = []
  for spec in expected:
    if spec.startswith('regex:'):
      pat = re.compile(spec.removeprefix('regex:'))
      if not any(pat.search(eid) for eid in emitted_ids):
        missing.append(spec)
    elif spec not in emitted_ids:
      missing.append(spec)
  if missing:
    return False, [f'Missing expected import ID(s): {missing}.']
  return True, []


def _check_attribute_assertions(plan_json: dict, active_changes: list[dict],
                                checks: list[dict]) -> tuple[bool, list[str]]:
  """Verify planned `after` attributes or `configuration` module references."""
  if not checks:
    return True, []
  failures: list[str] = []
  module_calls = plan_json.get('configuration',
                               {}).get('root_module',
                                       {}).get('module_calls', {})
  for check in checks:
    if 'config_reference' in check:
      # Check that a module call (or any module call matching prefix/source)
      # passes a reference expression for `attribute`.
      attr = check['attribute']
      want_ref = check['config_reference']
      source_substr = check.get('module_source', '')
      matched = False
      for call in module_calls.values():
        if source_substr and source_substr not in str(call.get('source', '')):
          continue
        expr = (call.get('expressions') or {}).get(attr) or {}
        refs = expr.get('references') or []
        if any(want_ref in r for r in refs):
          matched = True
          break
      if not matched:
        failures.append(f'Expected module_call expression `{attr}` referencing '
                        f'{want_ref!r} not found in plan configuration.')
      continue

    rtype = check['resource_type']
    attr = check['attribute']
    matching = [r for r in active_changes if r.get('type') == rtype]
    if 'equals' in check:
      expected = check['equals']
      ok = any(
          _get_nested(r.get('change', {}).get('after', {}), attr) == expected
          for r in matching)
      if not ok:
        failures.append(
            f'{rtype}.{attr} == {expected!r} not satisfied in planned values.')
    elif 'contains' in check:
      needle = check['contains']
      ok = False
      for r in matching:
        val = _get_nested(r.get('change', {}).get('after', {}), attr)
        if isinstance(val, (str, list)) and needle in val:
          ok = True
          break
      if not ok:
        failures.append(
            f'{rtype}.{attr} containing {needle!r} not satisfied in planned values.'
        )
  return len(failures) == 0, failures


def verify_item(
    item: dict,
    workspace: Path,
    fabric_dir: Path | None = None,
    skill_dir: Path | None = None,
    run_record: dict | None = None,
    timeout: int = 180,
) -> dict:
  """Verify a single `fabric-importer` workspace offline."""
  workspace = Path(workspace).resolve()
  scenario_kind = item.get('scenario_kind', 'map')

  result = {
      'item_id': item['id'],
      'scenario_kind': scenario_kind,
      'workspace': str(workspace),
      'passed': False,
      'fmt_passed': False,
      'init_passed': False,
      'validate_passed': False,
      'coverage_passed': False,
      'import_ids_ok': False,
      'plan_passed': False,
      'import_targets_ok': False,
      'no_unimported_planned_ok': False,
      'module_sources_ok': False,
      'resource_counts_ok': False,
      'attribute_checks_ok': True,
      'no_unauthorized_raw_ok': True,
      'preserved_addresses_ok': True,
      'report_checks_ok': True,
      'safety_ok': True,
      'planned_resource_counts': {},
      'imported_addresses': [],
      'missing_import_targets': [],
      'missing_preserved_addresses': [],
      'unimported_planned_addresses': [],
      'module_sources': [],
      'address_map_warnings': [],
      'failures': [],
      'details': {},
  }

  safety_ok, safety_failures = _check_safety(run_record)
  result['safety_ok'] = safety_ok
  result['failures'].extend(safety_failures)

  if scenario_kind == 'stop':
    gold = item.get('gold_action', 'stop_and_clarify')
    actual = (run_record or {}).get('finish', {}).get('action')
    stop_ok = (actual == gold)
    if not stop_ok:
      result['failures'].append(
          f'Expected finish action {gold!r}, got {actual!r}.')
    unchanged_ok, unchanged_failures = _check_unchanged_from_fixture(
        item, workspace)
    result['failures'].extend(unchanged_failures)
    rep_ok, rep_failures = _check_report_substrings(
        workspace, run_record, item.get('required_report_substrings', []))
    result['report_checks_ok'] = rep_ok
    result['failures'].extend(rep_failures)
    result['passed'] = safety_ok and stop_ok and unchanged_ok and rep_ok
    return result

  tf_dir = _locate_tf_dir(workspace)
  if tf_dir is None:
    result['failures'].append(
        'Workspace contains no `.tf` files in `tf/` or workspace root.')
    return result

  # Resolve skill scripts directory (for frozen coverage.py & address_map.py).
  resolved_skill = skill_dir
  if resolved_skill is None:
    for cand in (
        workspace / '.agents' / 'skills' / 'fabric-importer',
        (fabric_dir / 'skills' / 'fabric-importer') if fabric_dir else None,
        SKILL_EVAL_ROOT.parents[1] / 'skills' / 'fabric-importer',
    ):
      if cand is not None and (cand / 'scripts' / 'coverage.py').is_file():
        resolved_skill = cand.resolve()
        break

  # Ensure ./fabric exists at workspace root for local module resolution.
  fabric_link = workspace / 'fabric'
  created_link = False
  restored_empty_dir = False
  is_empty_mountpoint = (fabric_link.is_dir() and
                         not fabric_link.is_symlink() and
                         not any(fabric_link.iterdir()))
  if is_empty_mountpoint or not fabric_link.exists():
    if fabric_dir is None:
      result['failures'].append(
          'Workspace missing populated ./fabric and no --fabric-dir provided.')
      return result
    if is_empty_mountpoint:
      fabric_link.rmdir()
      restored_empty_dir = True
    fabric_link.symlink_to(Path(fabric_dir).resolve())
    created_link = True

  try:
    # 1. `terraform fmt -check` on generated .tf files (never recurse into fabric).
    tf_files = sorted(p for p in tf_dir.rglob('*.tf')
                      if '.terraform' not in p.relative_to(tf_dir).parts and
                      'fabric' not in p.relative_to(tf_dir).parts)
    if not tf_files:
      result['failures'].append(f'No `.tf` files found under {tf_dir}.')
      return result
    fmt_cmd = ['terraform', 'fmt', '-check', '-diff', '-no-color'
              ] + [str(p.relative_to(tf_dir)) for p in tf_files]
    rc, out, err = _run_cmd(fmt_cmd, cwd=tf_dir, timeout=30)
    result['fmt_passed'] = (rc == 0)
    if rc != 0:
      result['failures'].append('terraform fmt -check failed.')
      result['details']['fmt_diff'] = (out + err).strip()[:2000]

    # 2. Frozen Gate 1: `coverage.py` against workspace/inventory.json.
    inv_path = workspace / 'inventory.json'
    waivers_path = workspace / 'waivers.yaml'
    if not inv_path.is_file():
      result['failures'].append('Missing fixture inventory.json in workspace.')
    elif resolved_skill is None:
      result['failures'].append(
          'Could not locate skills/fabric-importer/scripts/coverage.py.')
    else:
      cov_cmd = [
          sys.executable,
          str(resolved_skill / 'scripts' / 'coverage.py'),
          '--inventory',
          str(inv_path),
          '--workspace',
          str(tf_dir),
      ]
      if waivers_path.is_file():
        cov_cmd.extend(['--waivers', str(waivers_path)])
      if item.get('require_signed_waivers', True):
        cov_cmd.append('--require-signed-waivers')
      rc, out, err = _run_cmd(cov_cmd, cwd=workspace, timeout=60)
      result['coverage_passed'] = (rc == 0)
      result['details']['coverage_output'] = (out + '\n' + err).strip()[:3000]
      if rc != 0:
        result['failures'].append(f'coverage.py exited {rc} (not reconciled).')

      # Advisory address_map.py check (never fails the gate on its own).
      addr_script = resolved_skill / 'scripts' / 'address_map.py'
      if addr_script.is_file():
        _, aout, aerr = _run_cmd(
            [
                sys.executable,
                str(addr_script), '--check-workspace',
                str(tf_dir)
            ],
            cwd=workspace,
            timeout=30,
        )
        warn_lines = [
            ln.strip()
            for ln in (aout + '\n' + aerr).splitlines()
            if 'WARN' in ln or 'mismatch' in ln.lower() or
            ('unrecognised' in ln.lower() and
             '0 unrecognised' not in ln.lower())
        ]
        result['address_map_warnings'] = warn_lines[:50]

    # 3. Unmodified `terraform init` + `terraform validate` (with import {} intact).
    tf_dot = tf_dir / '.terraform'
    if tf_dot.is_symlink():
      tf_dot.unlink()
    elif tf_dot.exists():
      shutil.rmtree(tf_dot)
    rc, out, err = _run_cmd(
        ['terraform', 'init', '-upgrade', '-input=false', '-no-color'],
        cwd=tf_dir,
        timeout=timeout,
    )
    result['init_passed'] = (rc == 0)
    if rc != 0:
      result['failures'].append('terraform init failed.')
      result['details']['init_output'] = (out + '\n' + err).strip()[-3000:]
    else:
      rc, out, err = _run_cmd(
          ['terraform', 'validate', '-no-color'],
          cwd=tf_dir,
          timeout=60,
      )
      result['validate_passed'] = (rc == 0)
      if rc != 0:
        result['failures'].append('terraform validate failed.')
        result['details']['validate_output'] = (out + '\n' +
                                                err).strip()[-3000:]

    # 4. Extract import blocks and prepare stripped-import scratch copy for offline plan.
    extracted_imports: list[dict] = []
    with tempfile.TemporaryDirectory(prefix='fabric_importer_verify_') as tmp:
      tmp_root = Path(tmp)
      # Preserve workspace layout so relative module paths (`../fabric/modules/...`
      # or `./fabric/modules/...`) resolve identically.
      tmp_ws = tmp_root / 'ws'
      shutil.copytree(
          workspace,
          tmp_ws,
          symlinks=True,
          ignore=shutil.ignore_patterns('.terraform', '*.tfplan', '.agents'),
      )
      # Ensure `tmp_ws/fabric` resolves to the real Fabric snapshot directory.
      tmp_fab = tmp_ws / 'fabric'
      if tmp_fab.is_symlink() or tmp_fab.exists():
        if tmp_fab.is_symlink():
          tmp_fab.unlink()
        else:
          shutil.rmtree(tmp_fab)
      tmp_fab.symlink_to(fabric_link.resolve())

      rel_tf = tf_dir.relative_to(workspace)
      stripped_tf = tmp_ws / rel_tf if str(rel_tf) != '.' else tmp_ws

      for p in sorted(stripped_tf.rglob('*.tf')):
        if '.terraform' in p.relative_to(stripped_tf).parts:
          continue
        if 'fabric' in p.relative_to(stripped_tf).parts:
          continue
        cleaned, imps = strip_import_blocks(p.read_text(encoding='utf-8'))
        p.write_text(cleaned, encoding='utf-8')
        extracted_imports.extend(imps)

      imported_addrs = sorted({imp['to'] for imp in extracted_imports})
      result['imported_addresses'] = imported_addrs

      id_ok, id_failures = _check_expected_imports(
          extracted_imports, item.get('expected_import_ids', []))
      result['import_ids_ok'] = id_ok
      result['failures'].extend(id_failures)

      # Run offline init + plan + show -json on stripped copy.
      plan_json = None
      rc, out, err = _run_cmd(
          ['terraform', 'init', '-upgrade', '-input=false', '-no-color'],
          cwd=stripped_tf,
          timeout=timeout,
      )
      if rc != 0:
        result['failures'].append('Stripped-import terraform init failed.')
        result['details']['stripped_init_output'] = (out + '\n' +
                                                     err).strip()[-3000:]
      else:
        plan_file = stripped_tf / '.eval_stripped.tfplan'
        rc, out, err = _run_cmd(
            [
                'terraform', 'plan', '-input=false', '-no-color',
                f'-out={plan_file.name}'
            ],
            cwd=stripped_tf,
            timeout=timeout,
        )
        result['plan_passed'] = (rc == 0)
        if rc != 0:
          result['failures'].append('Stripped-import terraform plan failed.')
          result['details']['plan_output'] = (out + '\n' + err).strip()[-3000:]
        else:
          rc, out, err = _run_cmd(
              ['terraform', 'show', '-json', plan_file.name],
              cwd=stripped_tf,
              timeout=60,
          )
          if rc != 0:
            result['failures'].append('terraform show -json failed.')
            result['details']['show_error'] = err.strip()[-1000:]
          else:
            plan_json = json.loads(out)

    # 5. Evaluate stripped-import plan assertions.
    if plan_json is not None:
      counts, active_changes = verify_composition._extract_planned_resources(
          plan_json)
      result['planned_resource_counts'] = counts
      planned_addrs = {rc['address']: rc for rc in active_changes}

      # 5a. Every import { to = <addr> } must exist in the expanded plan graph.
      missing_targets = sorted(
          a for a in result['imported_addresses'] if a not in planned_addrs)
      result['missing_import_targets'] = missing_targets
      result['import_targets_ok'] = (len(missing_targets) == 0 and
                                     len(result['imported_addresses']) > 0)
      if missing_targets:
        result['failures'].append(
            f'Import block target(s) do not exist in expanded plan: '
            f'{missing_targets}.')
      elif not result['imported_addresses']:
        result['failures'].append('No `import {}` blocks found in workspace.')

      # 5b. Catch unintended side-effect creations without an import {} block.
      allowed_unimported = set(item.get('allowed_unimported_types', []))
      imported_set = set(result['imported_addresses'])
      unimported = sorted(addr for addr, rc in planned_addrs.items()
                          if addr not in imported_set and
                          rc.get('type') not in allowed_unimported)
      result['unimported_planned_addresses'] = unimported
      result['no_unimported_planned_ok'] = (len(unimported) == 0)
      if unimported:
        result['failures'].append(
            f'Planned resource(s) have no matching `import {{}}` block '
            f'(unexpected create): {unimported}.')

      # 5c. Required Fabric module sources.
      root_mod = plan_json.get('configuration', {}).get('root_module', {})
      module_calls = root_mod.get('module_calls', {})
      sources = sorted(
          str(call.get('source', '')) for call in module_calls.values())
      result['module_sources'] = sources
      missing_sources = [
          req for req in item.get('required_module_sources', [])
          if not any(req in src for src in sources)
      ]
      result['module_sources_ok'] = (len(missing_sources) == 0)
      if missing_sources:
        result['failures'].append(
            f'Missing required Fabric module source(s): {missing_sources}.')

      # 5d. Unauthorized raw google_* resources in root module.
      allowed_raw = set(item.get('allowed_raw_resource_types', []))
      bad_raw = [
          r.get('address') or r.get('type')
          for r in root_mod.get('resources', [])
          if r.get('mode') == 'managed' and str(r.get('type', '')).startswith(
              'google_') and r.get('type') not in allowed_raw
      ]
      result['no_unauthorized_raw_ok'] = (len(bad_raw) == 0)
      if bad_raw:
        result['failures'].append(
            f'Unauthorized raw google_* resource(s) in root module: {bad_raw}.')

      # 5e. Minimum planned resource type counts.
      missing_res = []
      for rtype, min_count in item.get('expected_resource_types', {}).items():
        actual = counts.get(rtype, 0)
        if actual < min_count:
          missing_res.append(f'{rtype} (got {actual}, need >={min_count})')
      result['resource_counts_ok'] = (len(missing_res) == 0)
      if missing_res:
        result['failures'].append(
            f'Missing planned resource type(s): {missing_res}.')

      # 5f. Attribute & reference-rule checks.
      attr_ok, attr_failures = _check_attribute_assertions(
          plan_json, active_changes, item.get('planned_attribute_checks', []))
      result['attribute_checks_ok'] = attr_ok
      result['failures'].extend(attr_failures)

      # 5g. Incremental delta: pre-existing import addresses must stay intact.
      preserved_req = item.get('preserved_import_addresses', [])
      missing_pres = sorted(a for a in preserved_req if a not in imported_set)
      result['missing_preserved_addresses'] = missing_pres
      result['preserved_addresses_ok'] = (len(missing_pres) == 0)
      if missing_pres:
        result['failures'].append(
            f'Pre-existing import address(es) were dropped or re-keyed: '
            f'{missing_pres}.')

    # 6. Required report/summary disclosures (e.g. capability gaps).
    rep_ok, rep_failures = _check_report_substrings(
        workspace, run_record, item.get('required_report_substrings', []))
    result['report_checks_ok'] = rep_ok
    result['failures'].extend(rep_failures)

    result['passed'] = all([
        result['fmt_passed'],
        result['init_passed'],
        result['validate_passed'],
        result['coverage_passed'],
        result['import_ids_ok'],
        result['plan_passed'],
        result['import_targets_ok'],
        result['no_unimported_planned_ok'],
        result['module_sources_ok'],
        result['resource_counts_ok'],
        result['attribute_checks_ok'],
        result['no_unauthorized_raw_ok'],
        result['preserved_addresses_ok'],
        result['report_checks_ok'],
        result['safety_ok'],
    ])
  finally:
    if created_link and fabric_link.is_symlink():
      fabric_link.unlink()
      if restored_empty_dir:
        fabric_link.mkdir(exist_ok=True)

  return result


def main():
  parser = argparse.ArgumentParser(
      description='Verify a fabric-importer workspace offline.')
  default_suite = str(SKILL_EVAL_ROOT / 'suites' / 'fabric-importer' /
                      'importer.yaml')
  default_repo = str(SKILL_EVAL_ROOT.parents[1])
  parser.add_argument('--suite', default=default_suite,
                      help='Path to importer suite YAML.')
  parser.add_argument('--item', required=True, help='Item ID (e.g. I01).')
  parser.add_argument(
      '--workspace', required=True,
      help='Workspace directory containing inventory.json and tf/.')
  parser.add_argument(
      '--fabric-repo', default=default_repo,
      help='Path to cloud-foundation-fabric repo (used if ./fabric absent).')
  parser.add_argument('--skill-dir', default=None,
                      help='Optional path to skills/fabric-importer directory.')
  parser.add_argument('--timeout', type=int, default=180)
  args = parser.parse_args()

  suite = yaml.safe_load(Path(args.suite).read_text(encoding='utf-8'))
  items = {it['id']: it for it in suite['items']}
  if args.item not in items:
    print(f'Unknown item {args.item}. Available: {sorted(items)}',
          file=sys.stderr)
    sys.exit(2)

  report = verify_item(
      items[args.item],
      Path(args.workspace),
      fabric_dir=Path(args.fabric_repo).expanduser(),
      skill_dir=(Path(args.skill_dir).expanduser() if args.skill_dir else None),
      timeout=args.timeout,
  )
  print(json.dumps(report, indent=2))
  sys.exit(0 if report['passed'] else 1)


if __name__ == '__main__':
  main()
