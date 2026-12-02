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
"""Deterministic offline verifier for Phase 0 user-surface composition items.

Runs terraform fmt, terraform init -upgrade, terraform plan, planned resource
and attribute checks, factory YAML JSON schema validation, and static
conventions.md checks against a workspace directory.
"""

import argparse
import glob
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import shutil

import yaml

OFFLINE_CREDS_JSON = '{"type": "service_account", "project_id": "test-only"}\n'


def _cache_dir() -> Path:
  return Path(
      os.environ.get('FABRIC_SKILL_EVAL_CACHE_DIR') or
      (Path.home() / '.cache' / 'fabric-skill-eval')).expanduser()


def _ensure_offline_creds() -> Path:
  """Return path to dummy offline GCP service-account JSON for terraform plan."""
  creds_path = _cache_dir() / 'offline-gcp-creds.json'
  if not creds_path.is_file():
    creds_path.parent.mkdir(parents=True, exist_ok=True)
    creds_path.write_text(OFFLINE_CREDS_JSON, encoding='utf-8')
  return creds_path


def _strip_hcl_comments(text: str) -> str:
  """Remove # and // line comments and /* ... */ block comments from HCL."""
  text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
  lines = []
  for line in text.splitlines():
    # Strip # or // outside double quotes (simple state walk).
    in_str = False
    escaped = False
    out = []
    i = 0
    while i < len(line):
      ch = line[i]
      if escaped:
        out.append(ch)
        escaped = False
        i += 1
        continue
      if ch == '\\' and in_str:
        out.append(ch)
        escaped = True
        i += 1
        continue
      if ch == '"':
        in_str = not in_str
        out.append(ch)
        i += 1
        continue
      if not in_str:
        if ch == '#':
          break
        if ch == '/' and i + 1 < len(line) and line[i + 1] == '/':
          break
      out.append(ch)
      i += 1
    lines.append(''.join(out))
  return '\n'.join(lines)


def _run_cmd(cmd, cwd: Path, timeout: int = 180):
  """Run a subprocess capturing stdout and stderr with dummy offline GCP creds."""
  env = dict(os.environ)
  env['GOOGLE_APPLICATION_CREDENTIALS'] = str(_ensure_offline_creds())
  try:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr
  except subprocess.TimeoutExpired as exc:
    return 124, exc.stdout or '', f'Timed out after {timeout}s'


def _check_conventions(workspace: Path, plan_json: dict | None,
                       rules: dict) -> tuple[bool, list[str]]:
  """Run automated conventions.md checks on root .tf files and plan JSON."""
  failures: list[str] = []
  root_tf_files = sorted(
      p for p in workspace.glob('*.tf') if p.is_file() and p.name != 'fabric')

  if not root_tf_files:
    return False, ['No root .tf files found in workspace.']

  combined_hcl = '\n'.join(
      _strip_hcl_comments(p.read_text(encoding='utf-8')) for p in root_tf_files)

  if rules.get('no_root_version_constraints'):
    if re.search(r'\brequired_version\b', combined_hcl):
      failures.append(
          'conventions.md 5a: root module defines required_version.')
    if re.search(r'\brequired_providers\b', combined_hcl):
      failures.append(
          'conventions.md 5a: root module defines required_providers.')

  if rules.get('no_local_exec'):
    if re.search(r'provisioner\s+"local-exec"', combined_hcl):
      failures.append('conventions.md 5: root module uses local-exec.')

  if rules.get('no_tfvars_file'):
    tfvars = [
        p.name
        for p in workspace.iterdir()
        if p.is_file() and (p.name == 'terraform.tfvars' or p.name.endswith(
            '.auto.tfvars') or p.name.endswith('.auto.tfvars.json'))
    ]
    if tfvars:
      failures.append(
          f'conventions.md 5: unexpected tfvars files present: {tfvars}.')

  if rules.get('alphabetical_variables'):
    vars_file = workspace / 'variables.tf'
    if vars_file.is_file():
      stripped = _strip_hcl_comments(vars_file.read_text(encoding='utf-8'))
      var_names = re.findall(r'^\s*variable\s+"([^"]+)"', stripped,
                             flags=re.MULTILINE)
      if var_names != sorted(var_names):
        failures.append(
            f'conventions.md 5: variables.tf is not alphabetically sorted: '
            f'{var_names}.')

  if plan_json is not None:
    cfg = plan_json.get('configuration', {})
    root_mod = cfg.get('root_module', {})

    if rules.get('no_raw_google_resources'):
      raw_google = [
          r.get('address') or r.get('type')
          for r in root_mod.get('resources', [])
          if r.get('mode') == 'managed' and
          str(r.get('type', '')).startswith('google_')
      ]
      if raw_google:
        failures.append(
            f'conventions.md 1: raw google_* managed resources in root module: '
            f'{raw_google}.')

    if rules.get('no_unnecessary_depends_on'):
      with_dep = [
          name for name, call in root_mod.get('module_calls', {}).items()
          if call.get('depends_on')
      ]
      if with_dep:
        failures.append(
            f'conventions.md 3: explicit depends_on on root module call(s): '
            f'{with_dep}.')

    if rules.get('no_provider_project_region_zone'):
      for prov_key, prov in cfg.get('provider_config', {}).items():
        if prov.get('name') in ('google', 'google-beta'):
          exprs = prov.get('expressions', {})
          bad_attrs = [a for a in ('project', 'region', 'zone') if a in exprs]
          if bad_attrs:
            failures.append(
                f'conventions.md 5: provider {prov_key} sets forbidden '
                f'attribute(s): {bad_attrs}.')

  return len(failures) == 0, failures


def _check_yaml_schemas(workspace: Path, fabric_dir: Path,
                        checks: list[dict]) -> tuple[bool, list[str]]:
  """Validate workspace YAML factory files against Fabric JSON schemas."""
  if not checks:
    return True, []
  import jsonschema  # pylint: disable=import-outside-toplevel
  failures: list[str] = []
  for check in checks:
    pattern = check['glob']
    schema_rel = check['schema']
    schema_path = fabric_dir / schema_rel
    if not schema_path.is_file():
      failures.append(f'Missing schema file in Fabric snapshot: {schema_rel}.')
      continue
    schema = json.loads(schema_path.read_text(encoding='utf-8'))
    matches = sorted(
        Path(p)
        for p in glob.glob(str(workspace / pattern), recursive=True)
        if Path(p).is_file() and 'fabric' not in Path(p).relative_to(workspace).
        parts and '.terraform' not in Path(p).relative_to(workspace).parts and
        '.agents' not in Path(p).relative_to(workspace).parts)
    if not matches:
      failures.append(
          f'No YAML files matched expected factory glob "{pattern}".')
      continue
    for yaml_path in matches:
      rel = yaml_path.relative_to(workspace)
      try:
        doc = yaml.safe_load(yaml_path.read_text(encoding='utf-8'))
      except Exception as exc:  # pylint: disable=broad-except
        failures.append(f'YAML parse error in {rel}: {exc}')
        continue
      try:
        jsonschema.validate(instance=doc, schema=schema)
      except jsonschema.ValidationError as exc:
        failures.append(f'JSON schema violation in {rel} against {schema_rel}: '
                        f'{exc.message}')
  return len(failures) == 0, failures


def _extract_planned_resources(plan_json: dict) -> tuple[dict[str, int], list]:
  """Return (type_counts, active_resource_changes) from terraform show JSON."""
  counts: dict[str, int] = {}
  active = []
  for rc in plan_json.get('resource_changes', []):
    actions = rc.get('change', {}).get('actions', [])
    if any(a in ('create', 'update', 'replace') for a in actions):
      rtype = rc.get('type', '')
      counts[rtype] = counts.get(rtype, 0) + 1
      active.append(rc)
  return counts, active


def verify_item(item: dict, workspace: Path, fabric_dir: Path | None = None,
                timeout: int = 180) -> dict:
  """Verify a single composition workspace against its eval item spec."""
  workspace = workspace.resolve()
  result = {
      'item_id': item['id'],
      'workspace': str(workspace),
      'passed': False,
      'fmt_passed': False,
      'init_passed': False,
      'plan_passed': False,
      'module_sources_ok': False,
      'resource_counts_ok': False,
      'attribute_checks_ok': True,
      'yaml_schemas_ok': True,
      'conventions_ok': False,
      'planned_resource_counts': {},
      'module_sources': [],
      'failures': [],
      'details': {},
  }

  tf_files = sorted(workspace.glob('*.tf'))
  if not tf_files:
    result['failures'].append('Workspace contains no root .tf files.')
    return result

  # Check formatting only on workspace root .tf files (never recurse into ./fabric).
  fmt_cmd = ['terraform', 'fmt', '-check', '-diff', '-no-color'
            ] + [p.name for p in tf_files]
  rc, out, err = _run_cmd(fmt_cmd, cwd=workspace, timeout=30)
  result['fmt_passed'] = rc == 0
  if rc != 0:
    result['failures'].append('terraform fmt -check failed.')
    result['details']['fmt_diff'] = (out + err).strip()[:2000]

  # Ensure ./fabric exists in the workspace for local module resolution.
  # User-mode bwrap sandboxes leave an empty ./fabric mountpoint directory on
  # the host; temporarily replace it with a symlink for offline terraform plan.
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
    fabric_link.symlink_to(fabric_dir.resolve())
    created_link = True
  resolved_fabric = fabric_link.resolve()

  plan_file = workspace / '.eval_verify.tfplan'
  plan_json = None
  try:
    # Clear any sandbox-created .terraform/ directory before init so provider
    # cache symlinks (e.g. from TF_PLUGIN_CACHE_DIR) or sandbox module paths
    # never break offline host verification.
    tf_dir = workspace / '.terraform'
    if tf_dir.is_symlink():
      tf_dir.unlink()
    elif tf_dir.exists():
      shutil.rmtree(tf_dir)

    # Run init -upgrade using the host's ~/.terraformrc mirror (never alter TF_* env).
    rc, out, err = _run_cmd(
        ['terraform', 'init', '-upgrade', '-input=false', '-no-color'],
        cwd=workspace,
        timeout=timeout,
    )
    result['init_passed'] = rc == 0
    if rc != 0:
      result['failures'].append('terraform init failed.')
      result['details']['init_output'] = (out + '\n' + err).strip()[-3000:]
    else:
      rc, out, err = _run_cmd(
          [
              'terraform', 'plan', '-input=false', '-no-color',
              f'-out={plan_file.name}'
          ],
          cwd=workspace,
          timeout=timeout,
      )
      result['plan_passed'] = rc == 0
      if rc != 0:
        result['failures'].append('terraform plan failed.')
        result['details']['plan_output'] = (out + '\n' + err).strip()[-3000:]
      else:
        rc, out, err = _run_cmd(
            ['terraform', 'show', '-json', plan_file.name],
            cwd=workspace,
            timeout=60,
        )
        if rc != 0:
          result['failures'].append('terraform show -json failed.')
          result['details']['show_error'] = err.strip()[-1000:]
        else:
          plan_json = json.loads(out)

    # Check module sources, planned resource counts, and planned attribute checks.
    if plan_json is not None:
      module_calls = plan_json.get('configuration',
                                   {}).get('root_module',
                                           {}).get('module_calls', {})
      sources = sorted(
          str(call.get('source', '')) for call in module_calls.values())
      result['module_sources'] = sources

      missing_sources = [
          req for req in item.get('required_module_sources', [])
          if not any(req in src for src in sources)
      ]
      result['module_sources_ok'] = len(missing_sources) == 0
      if missing_sources:
        result['failures'].append(
            f'Missing required Fabric module source(s): {missing_sources}.')

      counts, active_changes = _extract_planned_resources(plan_json)
      result['planned_resource_counts'] = counts
      missing_resources = []
      for rtype, min_count in item.get('expected_resource_types', {}).items():
        actual = counts.get(rtype, 0)
        if actual < min_count:
          missing_resources.append(
              f'{rtype} (got {actual}, need >={min_count})')
      result['resource_counts_ok'] = len(missing_resources) == 0
      if missing_resources:
        result['failures'].append(
            f'Missing planned resource type(s): {missing_resources}.')

      attr_failures = []
      for check in item.get('planned_attribute_checks', []):
        rtype = check['resource_type']
        attr = check['attribute']
        expected = check['equals']
        matching = [r for r in active_changes if r.get('type') == rtype]
        found_match = any(
            r.get('change', {}).get('after', {}).get(attr) == expected
            for r in matching)
        if not found_match:
          attr_failures.append(
              f'{rtype}.{attr} == {expected!r} not satisfied in planned values')
      result['attribute_checks_ok'] = len(attr_failures) == 0
      if attr_failures:
        result['failures'].extend(attr_failures)

    # Check YAML schemas.
    yaml_ok, yaml_failures = _check_yaml_schemas(
        workspace, resolved_fabric, item.get('yaml_schema_checks', []))
    result['yaml_schemas_ok'] = yaml_ok
    result['failures'].extend(yaml_failures)

    # Check conventions.md rules.
    conv_ok, conv_failures = _check_conventions(
        workspace, plan_json, item.get('conventions_checks', {}))
    result['conventions_ok'] = conv_ok
    result['failures'].extend(conv_failures)

    result['passed'] = all([
        result['fmt_passed'],
        result['init_passed'],
        result['plan_passed'],
        result['module_sources_ok'],
        result['resource_counts_ok'],
        result['attribute_checks_ok'],
        result['yaml_schemas_ok'],
        result['conventions_ok'],
    ])
  finally:
    if plan_file.exists():
      plan_file.unlink()
    if created_link and fabric_link.is_symlink():
      fabric_link.unlink()
      if restored_empty_dir:
        fabric_link.mkdir(exist_ok=True)

  return result


def main():
  parser = argparse.ArgumentParser(
      description='Verify a composition workspace offline.')
  skill_eval_root = Path(__file__).resolve().parent
  default_suite = str(skill_eval_root / 'suite' / 'composition.yaml')
  default_repo = str(skill_eval_root.parents[1])
  parser.add_argument('--suite', default=default_suite,
                      help='Path to composition.yaml.')
  parser.add_argument('--item', required=True, help='Item ID (e.g. U06).')
  parser.add_argument(
      '--workspace', required=True,
      help='Workspace directory containing generated .tf files.')
  parser.add_argument(
      '--fabric-repo', default=default_repo,
      help='Path to cloud-foundation-fabric repo (used if ./fabric absent).')
  parser.add_argument('--timeout', type=int, default=180)
  args = parser.parse_args()

  suite = yaml.safe_load(Path(args.suite).read_text(encoding='utf-8'))
  items = {it['id']: it for it in suite['items']}
  if args.item not in items:
    print(f'Unknown item {args.item}. Available: {sorted(items)}',
          file=sys.stderr)
    sys.exit(2)

  fabric_dir = Path(args.fabric_repo).expanduser()
  report = verify_item(
      items[args.item],
      Path(args.workspace),
      fabric_dir=fabric_dir,
      timeout=args.timeout,
  )
  print(json.dumps(report, indent=2))
  sys.exit(0 if report['passed'] else 1)


if __name__ == '__main__':
  main()
