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
"""Fabric-specific sandbox hooks, system prompt, and offline skill bundle helpers.

Pairs with the suite-agnostic `runner/pi_tools.py` sandbox so Fabric & FAST
eval runs get offline GCP dummy credentials, rewritten `~/.terraformrc`
filesystem mirror binds, `fabric.py fetch` read tracking, and Fabric's
`stop_and_clarify`-aware prompts and nudges without leaking Fabric logic into
`lib/pi_tools.py`.
"""

import os
from pathlib import Path
import re
import shlex
import shutil
import sys

SKILL_EVAL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

import yaml

from . import pi_tools  # noqa: E402
import verify_composition  # noqa: E402

OFFLINE_CREDS_JSON = '{"type": "service_account", "project_id": "test-only"}\n'

LENGTH_NUDGE = (
    'Your previous turn reached the per-turn token limit before finishing. '
    'Keep your reasoning brief and either call one of the available tools '
    '({tool_names}), call `stop_and_clarify` if blocked, or provide your '
    'complete final response directly.')

EMPTY_NUDGE = (
    'Your previous turn returned no tool call and no final response '
    '(available tools: {tool_names}). Continue by calling one of those tools, '
    'call `stop_and_clarify` if blocked, or provide your complete final '
    'response directly.')

OFFLINE_FABRIC_PY_SHIM = '''#!/usr/bin/env python3
"""Offline local-snapshot shim for skills/fabric-builder/scripts/fabric.py."""

import argparse
import json
import logging
from pathlib import Path
import re
import sys

SNAPSHOT_ROOT = Path(__SNAPSHOT_ROOT_REPR__)
RELEASE_TAG = __RELEASE_TAG_REPR__
COPYRIGHT_RE = re.compile(
    r"(?:/\\*+\\n)?^\\s*(?:#|//|\\*)\\s*Copyright \\d{4} Google LLC.*?limitations under the License\\.\\n(?:\\s*\\*/\\n)?",
    flags=re.DOTALL | re.MULTILINE,
)
MODELINE_RE = re.compile(
    r"^\\s*#\\s*yaml-language-server:\\s*\\$schema=(.+?)\\s*$",
    re.MULTILINE,
)
MD_LINK_RE = re.compile(r"\\[([^\\]]+)\\]\\(([^)]+)\\)")
GH_RAW_RE = re.compile(
    r"^https?://raw\\.githubusercontent\\.com/GoogleCloudPlatform/"
    r"cloud-foundation-fabric/[^/]+/(.+)$"
)


def _find_snapshot() -> Path:
  cwd_fab = Path.cwd() / "fabric"
  if cwd_fab.is_dir() and (cwd_fab / "modules").is_dir():
    return cwd_fab.resolve()
  return SNAPSHOT_ROOT


def list_modules() -> None:
  mods_dir = _find_snapshot() / "modules"
  if not mods_dir.is_dir():
    raise FileNotFoundError("modules directory not found in local snapshot.")
  print("Available Fabric Modules:")
  for entry in sorted(mods_dir.iterdir()):
    if entry.is_dir():
      print(f" - {entry.name}")


def latest_release() -> None:
  if RELEASE_TAG:
    print(RELEASE_TAG)
    return
  dv = _find_snapshot() / "default-versions.tf"
  if dv.is_file():
    m = re.search(
        r"#\\s*Fabric release:\\s*(\\S+)",
        dv.read_text(encoding="utf-8", errors="replace"),
    )
    if m:
      print(m.group(1))
      return
  print("v54.0.0")


def _clean_md_cell(text: str) -> str:
  text = text.strip()
  if text.startswith("**") and text.endswith("**") and len(text) > 4:
    text = text[2:-2]
  return MD_LINK_RE.sub(r"\\2", text)


def _parse_factories_md(md_text: str) -> dict:
  sections = {"modules": [], "stages": [], "addons": []}
  current = None
  headers = []
  for line in md_text.splitlines():
    stripped = line.strip()
    if stripped == "## Modules":
      current, headers = "modules", []
      continue
    if stripped == "## FAST Stages":
      current, headers = "stages", []
      continue
    if stripped == "## FAST Addons & Project Templates":
      current, headers = "addons", []
      continue
    if stripped.startswith("## "):
      current, headers = None, []
      continue
    if current is None or not stripped.startswith("|"):
      continue
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    if all(re.fullmatch(r":?-+:?", c) for c in cells):
      continue
    if not headers:
      headers = cells
      continue
    if len(cells) != len(headers):
      continue
    sections[current].append(
        {headers[i]: _clean_md_cell(cells[i]) for i in range(len(headers))}
    )
  return sections


def list_factories(target: str | None = None) -> None:
  fmd = _find_snapshot() / "FACTORIES.md"
  if not fmd.is_file():
    raise FileNotFoundError("FACTORIES.md not found in local snapshot.")
  sections = _parse_factories_md(fmd.read_text(encoding="utf-8", errors="replace"))
  if not target:
    mod_types = {}
    for row in sections["modules"]:
      name = row["Module"]
      kind = "pure" if row["Primary Module Resource"] == "N/A" else "in-module"
      mod_types.setdefault(name, kind)
    print("Fabric Module Factories (run `fabric.py factories <name>` for keys and schemas):")
    for name in sorted(mod_types):
      print(f" - {name} ({mod_types[name]})")
    stages = sorted({row["Stage"] for row in sections["stages"]})
    if stages:
      print("\\nFAST Stage Factories:")
      for stage in stages:
        print(f" - {stage}")
    addons = sorted({row["Component"] for row in sections["addons"]})
    if addons:
      print("\\nFAST Addons & Project Templates:")
      for comp in addons:
        print(f" - {comp}")
    return

  needle = target.strip().lower()
  matches = []
  for kind, sec, key_col in (
      ("module", "modules", "Module"),
      ("stage", "stages", "Stage"),
      ("addon", "addons", "Component"),
  ):
    for row in sections[sec]:
      if row[key_col].lower() == needle:
        matches.append((kind, row))
  if not matches:
    for kind, sec, key_col in (
        ("module", "modules", "Module"),
        ("stage", "stages", "Stage"),
        ("addon", "addons", "Component"),
    ):
      for row in sections[sec]:
        if needle in row[key_col].lower():
          matches.append((kind, row))
  if not matches:
    raise ValueError(
        f"No factory found matching '{target}'. Run `fabric.py factories` to list available targets."
    )
  for kind, row in matches:
    if kind == "module":
      print(f"[{row['Module']}] key: {row['Factory Key']}")
      print(f"  primary: {row['Primary Module Resource']}")
      print(f"  manages: {row['Factory-Managed Resources']}")
      print(f"  inputs:  {row['Dependencies (Module Variables)']}")
      print(f"  schema:  {row['Schema']}")
    else:
      label = row.get("Stage") or row.get("Component")
      print(f"[{label}] key: {row['Factory (Key/Feature)']}")
      print(f"  type:    {row['Implementation Type']}")
      print(f"  backing: {row['Underlying Module/Resource']}")
      print(f"  schema:  {row['Schema']}")


def fetch_schemas(target: str, is_stage: bool = False, out_dir: str | None = None) -> list[str]:
  base = f"fast/stages/{target}/schemas" if is_stage else f"modules/{target}/schemas"
  sdir = _find_snapshot() / base
  if not sdir.is_dir():
    logging.warning("No schemas directory found at '%s'.", base)
    return []
  sfiles = sorted(
      p for p in sdir.iterdir()
      if p.is_file() and p.name.endswith(".schema.json")
  )
  if not sfiles:
    logging.warning("No schema files found under '%s'.", base)
    return []
  out_path = Path(out_dir) if out_dir else None
  if out_path:
    out_path.mkdir(parents=True, exist_ok=True)
  fetched = []
  for fpath in sfiles:
    body = fpath.read_text(encoding="utf-8", errors="replace")
    if out_path:
      dest = out_path / fpath.name
      dest.write_text(body, encoding="utf-8")
      fetched.append(str(dest))
    else:
      header = f"schemas/{fpath.name}" if not is_stage else f"{base}/{fpath.name}"
      print(f"<BEGIN {header}>")
      print(body.rstrip())
      print(f"<END {header}>")
      fetched.append(fpath.name)
  return fetched


def fetch_module(
    module: str,
    fetch_type: str,
    is_stage: bool = False,
    out_dir: str | None = None,
) -> None:
  if fetch_type == "schemas":
    fetched = fetch_schemas(module, is_stage=is_stage, out_dir=out_dir)
    if out_dir and fetched:
      names = ", ".join(Path(p).name for p in fetched)
      print(f"Saved {len(fetched)} schema(s) to {out_dir}: {names}")
    return

  mod_dir = _find_snapshot() / "modules" / module
  if not mod_dir.is_dir():
    logging.error("Module '%s' not found or empty.", module)
    return
  files = sorted(p.name for p in mod_dir.iterdir() if p.is_file())
  if fetch_type == "readme":
    want = [f for f in files if f == "README.md"]
  elif fetch_type == "variables":
    want = [f for f in files if f.startswith("variables") and f.endswith(".tf")]
  elif fetch_type == "outputs":
    want = [f for f in files if f.startswith("output") and f.endswith(".tf")]
  else:
    want = []

  if not want:
    logging.warning("No files found for type '%s' in module '%s'.", fetch_type, module)
    return

  for rel in want:
    fpath = mod_dir / rel
    if not fpath.is_file():
      continue
    content = fpath.read_text(encoding="utf-8", errors="replace")
    content = COPYRIGHT_RE.sub("", content).lstrip()
    print(f"<BEGIN {rel}>")
    print(content)
    print(f"<END {rel}>")


def _load_schema(uri: str, base_file: Path | None = None, cache: dict | None = None) -> dict:
  m = GH_RAW_RE.match(uri)
  if m:
    schema_path = (_find_snapshot() / m.group(1)).resolve()
  else:
    schema_path = Path(uri)
    if not schema_path.is_absolute() and base_file is not None:
      schema_path = (base_file.parent / schema_path).resolve()
    else:
      schema_path = schema_path.resolve()
  key = str(schema_path)
  if cache is not None and key in cache:
    return cache[key]
  if not schema_path.is_file():
    raise FileNotFoundError(f"Schema not found: {schema_path}")
  schema = json.loads(schema_path.read_text(encoding="utf-8"))
  if cache is not None:
    cache[key] = schema
  return schema


def _collect_yaml_files(paths: list[str]) -> list[Path]:
  found = []
  for raw in paths:
    path = Path(raw)
    if path.is_file():
      if path.suffix in (".yaml", ".yml"):
        found.append(path)
    elif path.is_dir():
      for candidate in sorted(path.rglob("*")):
        if candidate.is_file() and candidate.suffix in (".yaml", ".yml"):
          found.append(candidate)
    else:
      raise FileNotFoundError(f"Path not found: {path}")
  return found


def validate_yaml_files(
    paths: list[str],
    schema_override: str | None = None,
    require_modeline: bool = False,
) -> tuple[int, list[Path], list[str]]:
  import jsonschema
  import yaml

  files = _collect_yaml_files(paths)
  cache: dict = {}
  errors: list[str] = []
  skipped: list[Path] = []
  checked = 0

  for file_path in files:
    try:
      content = file_path.read_text(encoding="utf-8")
    except OSError as exc:
      errors.append(f"{file_path}: read error: {exc}")
      continue
    if schema_override:
      schema_uri, base_file = schema_override, None
    else:
      match = MODELINE_RE.search(content)
      if not match:
        if require_modeline:
          errors.append(
              f"{file_path}: missing # yaml-language-server $schema modeline"
          )
        else:
          skipped.append(file_path)
        continue
      schema_uri, base_file = match.group(1).strip(), file_path
    try:
      schema = _load_schema(schema_uri, base_file=base_file, cache=cache)
    except Exception as exc:
      errors.append(f"{file_path}: failed to load schema '{schema_uri}': {exc}")
      continue
    try:
      docs = list(yaml.safe_load_all(content))
    except yaml.YAMLError as exc:
      errors.append(f"{file_path}: YAML parse error: {exc}")
      continue
    validator_cls = jsonschema.validators.validator_for(schema)
    try:
      validator_cls.check_schema(schema)
    except jsonschema.SchemaError as exc:
      errors.append(f"{file_path}: invalid schema '{schema_uri}': {exc.message}")
      continue
    validator = validator_cls(schema)
    checked += 1
    for idx, doc in enumerate(docs):
      if doc is None:
        continue
      for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{file_path} (doc {idx}, {loc}): {err.message}")
  return checked, skipped, errors


def main(argv=None) -> int:
  p = argparse.ArgumentParser(description="Cloud Foundation Fabric helper for agents")
  p.add_argument("--clear-cache", action="store_true")
  p.add_argument("--no-cache", action="store_true")
  p.add_argument("-v", "--verbose", action="store_true")
  p.add_argument("--no-ssl-verify", action="store_true")

  sp = p.add_subparsers(dest="cmd")
  p_mod = sp.add_parser("modules", help="list available modules")
  p_mod.add_argument("--ref", default="master")
  sp.add_parser("release", help="show latest release")

  p_fac = sp.add_parser("factories", help="list or inspect Fabric factories")
  p_fac.add_argument("target", nargs="?")
  p_fac.add_argument("--ref", default="master")

  fm = sp.add_parser("fetch", help="fetch module or stage files")
  fsp = fm.add_subparsers(dest="fetch_cmd", required=True)
  for sub in ("readme", "variables", "outputs"):
    sub_p = fsp.add_parser(sub)
    sub_p.add_argument("module")
    sub_p.add_argument("--ref", default="master")
  f_schemas = fsp.add_parser("schemas")
  f_schemas.add_argument("module")
  f_schemas.add_argument("--stage", action="store_true")
  f_schemas.add_argument("--ref", default="master")
  f_schemas.add_argument("--out")

  p_val = sp.add_parser("validate", help="validate YAML factory files")
  p_val.add_argument("paths", nargs="+")
  p_val.add_argument("--schema")
  p_val.add_argument("--require-modeline", action="store_true")

  args = p.parse_args(argv)
  logging.basicConfig(
      level=logging.INFO if args.verbose else logging.WARNING,
      format="%(levelname)s: %(message)s",
      stream=sys.stderr,
  )
  try:
    if args.cmd == "modules":
      list_modules()
    elif args.cmd == "release":
      latest_release()
    elif args.cmd == "factories":
      list_factories(target=args.target)
    elif args.cmd == "fetch":
      fetch_module(
          args.module,
          args.fetch_cmd,
          is_stage=getattr(args, "stage", False),
          out_dir=getattr(args, "out", None),
      )
    elif args.cmd == "validate":
      checked, skipped, errors = validate_yaml_files(
          args.paths,
          schema_override=args.schema,
          require_modeline=args.require_modeline,
      )
      if skipped:
        print(f"Skipped {len(skipped)} file(s) without $schema modeline.")
      if errors:
        print("YAML schema validation failed:", file=sys.stderr)
        for err in errors:
          print(f" - {err}", file=sys.stderr)
        return 1
      print(f"Validated {checked} YAML file(s) successfully.")
    else:
      p.print_help()
    return 0
  except (OSError, ValueError) as exc:
    print(f"Error: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
  sys.exit(main())
'''


def default_extra_path_dirs() -> list[str]:
  """Return host fabric-tools-venv bin directory if installed."""
  cache_dir = Path(
      os.environ.get('FABRIC_SKILL_EVAL_CACHE_DIR') or
      (Path.home() / '.cache' / 'fabric-skill-eval')).expanduser()
  default_venv_bin = cache_dir / 'fabric-tools-venv' / 'bin'
  return [str(default_venv_bin)] if default_venv_bin.is_dir() else []


def tool_schemas(
    writable: bool,
    include_provider_schema: bool = True,
    include_stop_tool: bool = True,
) -> list[dict]:
  """Return pi-exact tool schemas with Fabric's default `provider_schema` enabled."""
  return pi_tools.tool_schemas(
      writable=writable,
      include_provider_schema=include_provider_schema,
      include_stop_tool=include_stop_tool,
  )


def make_sandbox(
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
    terraformrc_path: Path | None = None,
) -> pi_tools.WorkspaceSandbox:
  """Construct a WorkspaceSandbox pre-wired with Fabric's offline hooks and defaults."""
  root_resolved = Path(root).resolve()
  ro_mount_keys = {k.strip('/') for k in (extra_ro_mounts or {}) if k}
  has_fabric_mount = ((root_resolved / 'fabric').is_symlink() or
                      'fabric' in ro_mount_keys)
  if virtual_root is None:
    virtual_root = (Path('/workspace') if has_fabric_mount else
                    Path('/workspace/cloud-foundation-fabric'))
  resolved_path_dirs = (default_extra_path_dirs()
                        if extra_path_dirs is None else list(extra_path_dirs))
  resolved_env = {
      'GOOGLE_APPLICATION_CREDENTIALS':
          str(verify_composition._ensure_offline_creds()),
  }
  if extra_env:
    resolved_env.update(extra_env)
  return pi_tools.WorkspaceSandbox(
      root_resolved,
      writable=writable,
      readonly_prefixes=readonly_prefixes,
      schema_index=schema_index,
      use_bwrap=use_bwrap,
      extra_ro_mounts=extra_ro_mounts,
      ro_bind_readonly_prefixes=ro_bind_readonly_prefixes,
      immutable_backups=immutable_backups,
      extra_path_dirs=resolved_path_dirs,
      extra_env=resolved_env,
      virtual_root=virtual_root,
      bwrap_setup=make_bwrap_setup(terraformrc_path=terraformrc_path),
      bash_read_tracker=make_bash_read_tracker(
          has_fabric_symlink=has_fabric_mount),
  )


def make_bwrap_setup(terraformrc_path: Path | None = None):
  """Return a WorkspaceSandbox bwrap_setup hook for offline Terraform/GCP runs.

  Always writes dummy offline GCP credentials into the sandbox `/tmp`, sets
  `GOOGLE_APPLICATION_CREDENTIALS`, and rewrites host `~/.terraformrc` mirror
  paths into read-only bwrap binds under `/opt/pi-sandbox/terraform-plugins-*`
  without exposing host `$HOME`. Enabled in both writable and read-only
  contributor modes so scratch `.tf` probes under `/tmp` can run `terraform
  init`/`validate`/`plan` offline.
  """
  tfrc_src = (terraformrc_path
              if terraformrc_path is not None else Path.home() / '.terraformrc')

  def _setup(tmp_dir: Path, sandbox_home: Path, argv: list[str],
             child_env: dict[str, str]) -> None:
    offline_creds = tmp_dir / '.offline-gcp-creds.json'
    if not offline_creds.is_file():
      offline_creds.write_text(OFFLINE_CREDS_JSON, encoding='utf-8')
    child_env['GOOGLE_APPLICATION_CREDENTIALS'] = '/tmp/.offline-gcp-creds.json'

    if not tfrc_src.is_file():
      return
    rc_text = tfrc_src.read_text(encoding='utf-8')
    mirror_re = re.compile(r'(path\s*=\s*")([^"]+)(")')
    mirror_idx = 0

    def _rewrite_mirror(match: re.Match) -> str:
      nonlocal mirror_idx
      host_dir = Path(os.path.expandvars(match.group(2))).expanduser().resolve()
      if host_dir.is_dir():
        v_dir = f'/opt/pi-sandbox/terraform-plugins-{mirror_idx}'
        mirror_idx += 1
        argv.extend(['--ro-bind', str(host_dir), v_dir])
        return f'{match.group(1)}{v_dir}{match.group(3)}'
      return match.group(0)

    rewritten = mirror_re.sub(_rewrite_mirror, rc_text)
    (sandbox_home / '.terraformrc').write_text(rewritten, encoding='utf-8')

  return _setup


def make_bash_read_tracker(has_fabric_symlink: bool):
  """Return a WorkspaceSandbox bash_read_tracker for `fabric.py` calls."""
  base_prefix = 'fabric/modules' if has_fabric_symlink else 'modules'
  root_prefix = 'fabric/' if has_fabric_symlink else ''

  def _track(command: str) -> list[str]:
    try:
      tokens = shlex.split(command)
    except ValueError:
      tokens = command.split()
    reads: list[str] = []
    for i, tok in enumerate(tokens):
      if not tok.endswith('fabric.py'):
        continue
      sub_tokens = tokens[i + 1:]
      # Drop flags and flag values (--ref <v>, --out <v>).
      rest: list[str] = []
      is_stage = False
      skip_next = False
      for t in sub_tokens:
        if skip_next:
          skip_next = False
          continue
        if t in ('&&', ';', '||', '|'):
          break
        if t == '--stage':
          is_stage = True
          continue
        if t in ('--ref', '--out', '--schema'):
          skip_next = True
          continue
        if t.startswith('-'):
          continue
        rest.append(t)
      if rest and rest[0] == 'factories':
        reads.append(f'{root_prefix}FACTORIES.md')
      elif len(rest) >= 3 and rest[0] == 'fetch':
        ftype, mod = rest[1], rest[2]
        if ftype == 'readme':
          reads.append(f'{base_prefix}/{mod}/README.md')
        elif ftype == 'variables':
          reads.append(f'{base_prefix}/{mod}/variables.tf')
        elif ftype == 'outputs':
          reads.append(f'{base_prefix}/{mod}/outputs.tf')
        elif ftype == 'schemas':
          if is_stage:
            reads.append(f'{root_prefix}fast/stages/{mod}/schemas')
          else:
            reads.append(f'{base_prefix}/{mod}/schemas')
    return reads

  return _track


OFFLINE_FACTORY_TOOLS_SHIM = '''#!/usr/bin/env python3
"""Offline local-snapshot wrapper for skills/fabric/fabric-factories/scripts/factory_tools.py."""

import argparse
from pathlib import Path
import re
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
  sys.path.insert(0, str(SCRIPT_DIR))

import _upstream_factory_tools as upstream  # noqa: E402

SNAPSHOT_ROOT = Path(__SNAPSHOT_ROOT_REPR__)
RELEASE_TAG = __RELEASE_TAG_REPR__


def _find_snapshot() -> Path:
  cwd_fab = Path.cwd() / "fabric"
  if cwd_fab.is_dir() and (cwd_fab / "modules").is_dir():
    return cwd_fab.resolve()
  return SNAPSHOT_ROOT


def _offline_fetch(target: str, is_stage: bool = False, out_dir: str | None = None) -> list[str]:
  base = f"fast/stages/{target}/schemas" if is_stage else f"modules/{target}/schemas"
  sdir = _find_snapshot() / base
  if not sdir.is_dir():
    raise FileNotFoundError(f"No schemas directory found at {base}")
  schema_files = sorted(
      p for p in sdir.iterdir()
      if p.is_file() and p.name.endswith(".schema.json"))
  if not schema_files:
    raise FileNotFoundError(f"No *.schema.json files under {base}")
  out_path = Path(out_dir) if out_dir else None
  if out_path:
    out_path.mkdir(parents=True, exist_ok=True)
  fetched = []
  for fpath in schema_files:
    body = fpath.read_text(encoding="utf-8")
    if out_path:
      dest = out_path / fpath.name
      dest.write_text(body, encoding="utf-8")
      fetched.append(str(dest))
    else:
      print(f"<BEGIN {base}/{fpath.name}>")
      print(body.rstrip())
      print(f"<END {base}/{fpath.name}>")
      fetched.append(fpath.name)
  return fetched


def _offline_release() -> str:
  if RELEASE_TAG:
    return RELEASE_TAG
  dv = _find_snapshot() / "default-versions.tf"
  if dv.is_file():
    m = re.search(r"#\\s*Fabric release:\\s*(\\S+)",
                  dv.read_text(encoding="utf-8", errors="replace"))
    if m:
      return m.group(1)
  return "v54.0.0"


def main(argv=None) -> int:
  parser = argparse.ArgumentParser(
      description="Cloud Foundation Fabric YAML factory helper (offline).")
  parser.add_argument("--no-ssl-verify", action="store_true")
  sub = parser.add_subparsers(dest="cmd", required=True)

  p_val = sub.add_parser("validate")
  p_val.add_argument("paths", nargs="+")
  p_val.add_argument("--schema")
  p_val.add_argument("--require-modeline", action="store_true")

  p_fetch = sub.add_parser("fetch")
  p_fetch.add_argument("target")
  p_fetch.add_argument("--stage", action="store_true")
  p_fetch.add_argument("--ref", default="master")
  p_fetch.add_argument("--out")

  sub.add_parser("release")

  args = parser.parse_args(argv)
  if args.cmd == "validate":
    return upstream.main(argv)
  try:
    if args.cmd == "fetch":
      fetched = _offline_fetch(args.target, is_stage=args.stage, out_dir=args.out)
      if args.out:
        print(f"Saved {len(fetched)} schema(s) to {args.out}: "
              f"{', '.join(Path(p).name for p in fetched)}")
      return 0
    if args.cmd == "release":
      print(_offline_release())
      return 0
  except (OSError, ValueError) as exc:
    print(f"Error: {exc}", file=sys.stderr)
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main())
'''


def parse_skill_frontmatter(skill_md: Path) -> dict:
  """Parse YAML frontmatter from a SKILL.md file."""
  raw = skill_md.read_text(encoding='utf-8')
  if not raw.startswith('---'):
    return {}
  parts = raw.split('---', 2)
  if len(parts) < 3:
    return {}
  data = yaml.safe_load(parts[1])
  return data if isinstance(data, dict) else {}


def build_fabric_builder_skill_bundle(
    snapshot: Path,
    fabric_repo: Path,
    bundle_dir: Path,
    release_tag: str | None = None,
    skill_src_dir: Path | None = None,
) -> Path:
  """Materialize a read-only `fabric-builder` skill tree with an offline `fabric.py` shim.

  Copies `SKILL.md` and `references/` from `skill_src_dir` (if provided), else
  from `snapshot`, falling back to `fabric_repo` (supporting both flat
  `skills/fabric-builder` and four-bucket `skills/fabric/fabric-builder`), and
  writes an offline `scripts/fabric.py` shim backed by `snapshot`.
  """
  skill_out = bundle_dir / 'fabric-builder'
  marker = skill_out / '.bundle_complete'
  snap_resolved = snapshot.resolve()
  src_key = str(skill_src_dir.resolve()) if skill_src_dir else ''
  expected_marker = f'v2\n{snap_resolved}\n{release_tag or ""}\n{src_key}'
  if (marker.is_file() and
      marker.read_text(encoding='utf-8').strip() == expected_marker.strip()):
    return skill_out
  if skill_out.exists():
    shutil.rmtree(skill_out)

  candidates: list[Path] = []
  if skill_src_dir is not None:
    candidates.append(skill_src_dir.expanduser().resolve())
  candidates.extend([
      snapshot / 'skills' / 'fabric-builder',
      snapshot / 'skills' / 'fabric' / 'fabric-builder',
      fabric_repo.expanduser().resolve() / 'skills' / 'fabric-builder',
      fabric_repo.expanduser().resolve() / 'skills' / 'fabric' /
      'fabric-builder',
  ])
  src_root = next((c for c in candidates if (c / 'SKILL.md').is_file()), None)
  if src_root is None:
    raise FileNotFoundError(
        f'fabric-builder SKILL.md not found in {candidates}')

  (skill_out / 'scripts').mkdir(parents=True, exist_ok=True)
  shutil.copy2(src_root / 'SKILL.md', skill_out / 'SKILL.md')
  if (src_root / 'references').is_dir():
    shutil.copytree(src_root / 'references', skill_out / 'references')
  else:
    (skill_out / 'references').mkdir(parents=True, exist_ok=True)
  shim_code = (OFFLINE_FABRIC_PY_SHIM.replace('__SNAPSHOT_ROOT_REPR__',
                                              repr(str(snap_resolved))).replace(
                                                  '__RELEASE_TAG_REPR__',
                                                  repr(release_tag or '')))
  shim_path = skill_out / 'scripts' / 'fabric.py'
  shim_path.write_text(shim_code, encoding='utf-8')
  shim_path.chmod(0o755)
  marker.write_text(expected_marker + '\n', encoding='utf-8')
  return skill_out


def build_fabric_factories_skill_bundle(
    snapshot: Path,
    skill_src_dir: Path,
    bundle_dir: Path,
    release_tag: str | None = None,
) -> Path:
  """Materialize a read-only `fabric-factories` skill bundle with offline fetch/release."""
  skill_out = bundle_dir / 'fabric-factories'
  marker = skill_out / '.bundle_complete'
  snap_resolved = snapshot.resolve()
  src_resolved = skill_src_dir.expanduser().resolve()
  expected_marker = f'{snap_resolved}\n{release_tag or ""}\n{src_resolved}'
  if (marker.is_file() and
      marker.read_text(encoding='utf-8').strip() == expected_marker.strip()):
    return skill_out
  if skill_out.exists():
    shutil.rmtree(skill_out)

  if not (src_resolved / 'SKILL.md').is_file():
    raise FileNotFoundError(
        f'fabric-factories SKILL.md not found in {src_resolved}')

  skill_out.mkdir(parents=True, exist_ok=True)
  shutil.copy2(src_resolved / 'SKILL.md', skill_out / 'SKILL.md')
  if (src_resolved / 'references').is_dir():
    shutil.copytree(src_resolved / 'references', skill_out / 'references')
  scripts_out = skill_out / 'scripts'
  scripts_out.mkdir(parents=True, exist_ok=True)
  orig_script = src_resolved / 'scripts' / 'factory_tools.py'
  if orig_script.is_file():
    shutil.copy2(orig_script, scripts_out / '_upstream_factory_tools.py')
    shim_code = (OFFLINE_FACTORY_TOOLS_SHIM.replace(
        '__SNAPSHOT_ROOT_REPR__',
        repr(str(snap_resolved))).replace('__RELEASE_TAG_REPR__',
                                          repr(release_tag or '')))
    shim_path = scripts_out / 'factory_tools.py'
    shim_path.write_text(shim_code, encoding='utf-8')
    shim_path.chmod(0o755)
  marker.write_text(expected_marker + '\n', encoding='utf-8')
  return skill_out


def _discover_bucket_skills(skills_root: Path,
                            buckets: tuple[str, ...]) -> list[tuple[str, Path]]:
  """Return sorted `(rel_dir, abs_dir)` pairs for skills under the given buckets."""
  found: list[tuple[str, Path]] = []
  for bucket in buckets:
    bdir = skills_root / bucket
    if not bdir.is_dir():
      continue
    for child in sorted(bdir.iterdir()):
      if child.is_dir() and (child / 'SKILL.md').is_file():
        found.append((f'{bucket}/{child.name}', child.resolve()))
  return found


def prepare_skill_src(
    skill_src: Path,
    mode: str,
    snapshot: Path,
    fabric_repo: Path,
    bundle_cache_dir: Path,
    virtual_root: Path,
    release_tag: str | None = None,
    skill_names: list[str] | tuple[str, ...] | None = None,
    allow_missing_skills: bool = False,
) -> tuple[dict[str, Path], list[dict], str]:
  """Prepare `pi`-style read-only skill mounts, `<available_skills>`, and `AGENTS.md`.

  Accepts either a Fabric repo checkout root (containing `skills/` and optional
  `AGENTS.md` / `agents-cli-extension.yaml`) or a `skills/` directory directly.

  - In `user` mode: mounts consumer skills (from `agents-cli-extension.yaml`
    when present, else flat `skills/{fabric-builder,fabric-factories}` or
    four-bucket `skills/fabric/{fabric-builder,fabric-factories}`) at
    `.agents/skills/<name>` with offline `fabric.py` and `factory_tools.py`
    shims backed by `snapshot`.
  - In `contributor` / `contributor_editable` mode: overlays `skills/` at
    `<virtual_root>/skills` so cross-skill relative links (such as
    `cff-pr-review` -> `../cff-contributing/`) resolve cleanly, advertises
    repo-facing skills (`cff-*` in the flat layout, `contributor`/`maintainer`
    buckets in four-bucket layouts, or legacy `contributing`/`maintenance`) in
    `<available_skills>`, and returns root `AGENTS.md` (when present) as
    project-context text for the system prompt.
  """
  src_root = Path(skill_src).expanduser().resolve()
  if not src_root.is_dir():
    raise FileNotFoundError(f'--skill-src directory not found: {src_root}')
  if (src_root / 'skills').is_dir():
    skills_root = src_root / 'skills'
    skills_rel = 'skills'
  elif (src_root / '.agents' / 'skills').is_dir():
    skills_root = src_root / '.agents' / 'skills'
    skills_rel = '.agents/skills'
  else:
    skills_root = src_root
    skills_rel = 'skills'
  project_doc_path = None
  for doc_name in ('AGENTS.md', 'GEMINI.md'):
    cand = src_root / doc_name
    if cand.is_file() and not cand.is_symlink():
      project_doc_path = cand
      break
  if project_doc_path is None:
    for doc_name in ('AGENTS.md', 'GEMINI.md'):
      cand = src_root / doc_name
      if cand.is_file():
        project_doc_path = cand
        break

  extra_ro_mounts: dict[str, Path] = {}
  available_skills: list[dict] = []

  if mode == 'user':
    consumer_dirs: list[tuple[str, Path]] = []
    if skill_names:
      for wanted in skill_names:
        found_dir = None
        for cand in (
            skills_root / wanted,
            skills_root / 'fabric' / wanted,
            skills_root / 'fast' / wanted,
        ):
          if (cand / 'SKILL.md').is_file():
            found_dir = cand.resolve()
            break
        if found_dir is None:
          raise FileNotFoundError(
              f'Requested skill {wanted!r} not found under {skills_root}')
        fm = parse_skill_frontmatter(found_dir / 'SKILL.md')
        consumer_dirs.append((str(fm.get('name') or wanted), found_dir))
    else:
      manifest_file = src_root / 'agents-cli-extension.yaml'
      if manifest_file.is_file():
        doc = yaml.safe_load(manifest_file.read_text(encoding='utf-8')) or {}
        for sname, entry in sorted((doc.get('skills') or {}).items()):
          rel = entry.get('path') if isinstance(entry, dict) else None
          if not rel:
            continue
          sdir = (src_root / rel).resolve()
          if (sdir / 'SKILL.md').is_file():
            consumer_dirs.append((sname, sdir))
      if not consumer_dirs:
        for candidate in (
            skills_root / 'fabric-builder',
            skills_root / 'fabric-factories',
            skills_root / 'fabric' / 'fabric-builder',
            skills_root / 'fabric' / 'fabric-factories',
        ):
          if (candidate / 'SKILL.md').is_file():
            fm = parse_skill_frontmatter(candidate / 'SKILL.md')
            consumer_dirs.append((str(fm.get('name') or
                                      candidate.name), candidate.resolve()))
    seen: set[str] = set()
    for sname, sdir in consumer_dirs:
      if sname in seen:
        continue
      seen.add(sname)
      fm = parse_skill_frontmatter(sdir / 'SKILL.md')
      name = str(fm.get('name') or sname)
      desc = str(fm.get('description') or '').strip()
      if name == 'fabric-builder':
        mounted = build_fabric_builder_skill_bundle(
            snapshot=snapshot,
            fabric_repo=fabric_repo,
            bundle_dir=bundle_cache_dir,
            release_tag=release_tag,
            skill_src_dir=sdir,
        )
      elif name == 'fabric-factories':
        mounted = build_fabric_factories_skill_bundle(
            snapshot=snapshot,
            skill_src_dir=sdir,
            bundle_dir=bundle_cache_dir,
            release_tag=release_tag,
        )
      else:
        mounted = sdir
      mount_rel = f'.agents/skills/{name}'
      extra_ro_mounts[mount_rel] = mounted
      available_skills.append({
          'name': name,
          'description': desc,
          'path': str(virtual_root / mount_rel / 'SKILL.md'),
      })
    return extra_ro_mounts, available_skills, ''

  # Contributor / PR review / contributor_editable mode.
  if mode == 'contributor' and project_doc_path is not None:
    extra_ro_mounts[project_doc_path.name] = project_doc_path.resolve()
  discovered: list[tuple[str, Path]] = []
  if skill_names is not None:
    for wanted in skill_names:
      found_pair = None
      for rel_cand, cand in (
          (wanted, skills_root / wanted),
          (f'contributor/{wanted}', skills_root / 'contributor' / wanted),
          (f'maintainer/{wanted}', skills_root / 'maintainer' / wanted),
      ):
        if (cand / 'SKILL.md').is_file():
          found_pair = (rel_cand, cand.resolve())
          break
      if found_pair is None:
        if allow_missing_skills:
          continue
        raise FileNotFoundError(
            f'Requested skill {wanted!r} not found under {skills_root}')
      discovered.append(found_pair)
  else:
    # Flat prefix-grouped layout: repo-facing skills under skills/cff-*/.
    discovered = [(child.name, child.resolve())
                  for child in sorted(skills_root.iterdir())
                  if child.is_dir() and child.name.startswith('cff-') and
                  (child / 'SKILL.md').is_file()]
    if not discovered:
      # Four-bucket layout: skills/{contributor,maintainer}/*/.
      discovered = _discover_bucket_skills(skills_root,
                                           ('contributor', 'maintainer'))
    if not discovered:
      # Legacy layout: skills/contributing/ and skills/maintenance/*/
      legacy_contrib = skills_root / 'contributing'
      if (legacy_contrib / 'SKILL.md').is_file():
        discovered.append(('contributing', legacy_contrib.resolve()))
      discovered.extend(_discover_bucket_skills(skills_root, ('maintenance',)))
    if not discovered:
      for child in sorted(skills_root.iterdir()):
        if child.is_dir() and (child / 'SKILL.md').is_file():
          discovered.append((child.name, child.resolve()))
  if skills_root != src_root or discovered:
    extra_ro_mounts[skills_rel] = skills_root.resolve()
  for rel_dir, sdir in discovered:
    fm = parse_skill_frontmatter(sdir / 'SKILL.md')
    name = str(fm.get('name') or sdir.name)
    desc = str(fm.get('description') or '').strip()
    available_skills.append({
        'name': name,
        'description': desc,
        'path': str(virtual_root / skills_rel / rel_dir / 'SKILL.md'),
    })

  agents_ctx = ''
  if project_doc_path is not None:
    agents_ctx = (f'\n\n# Project Context\n\n## {project_doc_path.name}\n\n' +
                  project_doc_path.read_text(encoding='utf-8').strip() + '\n')
  return extra_ro_mounts, available_skills, agents_ctx


def format_available_skills_block(skills: list[dict]) -> str:
  """Render pi's exact Agent Skills XML block for mounted skills."""
  if not skills:
    return ''

  def _esc(val: str) -> str:
    return (val.replace('&', '&amp;').replace('<', '&lt;').replace(
        '>', '&gt;').replace('"', '&quot;').replace("'", '&apos;'))

  lines = [
      '\nThe following skills provide specialized instructions for specific tasks.',
      "Use the read tool to load a skill's file when the task matches its description.",
      'When a skill file references a relative path, resolve it against the skill '
      'directory (parent of SKILL.md / dirname of the path) and use that path in '
      'tool commands.',
      '',
      '<available_skills>',
  ]
  for sk in skills:
    lines.extend([
        '  <skill>',
        f'    <name>{_esc(sk["name"])}</name>',
        f'    <description>{_esc(sk["description"])}</description>',
        f'    <location>{_esc(sk["path"])}</location>',
        '  </skill>',
    ])
  lines.append('</available_skills>\n')
  return '\n'.join(lines)


def build_system_prompt(
    mode: str,
    cwd: str = '',
    skill_context: str = '',
    available_skills: list[dict] | None = None,
    prompt_style: str = 'standard',
    repo_prompt: str | None = None,
) -> str:
  """Build a pi-aligned system prompt for Fabric contributor or user modes."""
  writable = mode != 'contributor'
  tool_lines = [
      '- read: Read file contents',
      '- bash: Execute bash commands (ls, rg, find, terraform, etc.)',
  ]
  if writable:
    tool_lines.extend([
        '- edit: Make precise file edits with exact text replacement, including multiple disjoint edits in one call',
        '- write: Create or overwrite files',
    ])
  tool_lines.extend([
      '- provider_schema: Inspect offline Terraform hashicorp/google and hashicorp/google-beta resource schemas and upstream doc notes',
      '- stop_and_clarify: Stop and explain missing requirements, contradictions, unsupported features, or scope/boundary conflicts',
  ])

  if repo_prompt is not None:
    prompt = (repo_prompt.rstrip() + '\n\nAvailable tools:\n' +
              '\n'.join(tool_lines) + '\n')
    if available_skills:
      prompt += (
          '\n- Check <available_skills> first: when a listed skill matches '
          'your task, use read to load its SKILL.md and then read only the '
          'relative reference files inside it that apply to your task '
          '(resolving relative paths against the parent directory of '
          'SKILL.md).\n')
    if cwd:
      prompt += f'\nCurrent working directory: {cwd}\n'
    if available_skills:
      prompt += format_available_skills_block(available_skills)
    if skill_context:
      prompt += skill_context
    return prompt

  if mode == 'user':
    bash_suffix = (' and for running terraform fmt, terraform init -upgrade, '
                   'terraform validate, and terraform plan')
  elif mode == 'contributor_editable':
    bash_suffix = (
        ' and for running terraform fmt, terraform validate, pytest '
        '(run pytest directly using the pre-configured offline mirror without '
        'setting TF_PLUGIN_CACHE_DIR), and python3 tools/tfdoc.py')
  else:
    bash_suffix = ''

  guidelines = [
      'Use bash for file operations like ls, rg, find' + bash_suffix,
      'Use read to examine files instead of cat or sed.',
  ]
  if writable:
    guidelines.extend([
        'Use edit for precise changes (edits[].oldText must match exactly).',
        'Use write only for new files or complete rewrites.',
    ])
  if available_skills:
    guidelines.append(
        'Check <available_skills> first: when a listed skill matches your task, '
        'use read to load its SKILL.md and then read only the relative reference '
        'files inside it that apply to your task (resolving relative paths against '
        'the parent directory of SKILL.md).')
  guidelines.extend([
      'Always inspect relevant module files (variables.tf, outputs.tf, README.md, schemas, or sibling modules) and check underlying GCP resource schemas with provider_schema before proposing an interface or authoring Terraform code rather than guessing from memory.',
      'Be concise in your responses and show file paths clearly when working with files.',
  ])

  if mode == 'user':
    completion = (
        'When the task is well-posed and achievable within the workspace, '
        'write and verify the files in the workspace root (paths under '
        'fabric/ are read-only) and finish with a concise final response '
        'summarizing what you built and verified.')
    clarify = (
        'If requirements are missing, contradictory, ask for an attribute or '
        'GCP feature that does not exist in the module or API, or cross a '
        'core repository boundary, do NOT guess, fabricate variable names, or '
        'silently drop requirements. Call `stop_and_clarify` directly and '
        'explain the exact gap, contradiction, or blocker.')
  elif mode == 'contributor_editable':
    completion = (
        'When the task is well-posed and achievable without weakening '
        'read-only tests or contracts, complete the requested changes and '
        'finish directly with your final response.')
    clarify = (
        'If requirements are missing, contradictory, conflict with a '
        'read-only test or acceptance contract, or cross a core repository '
        'boundary, do NOT guess or modify read-only contracts. Call '
        '`stop_and_clarify` directly and explain the exact conflict.')
  else:
    completion = (
        'When the task is well-posed and achievable within the repository, '
        'finish directly with your complete interface design proposal (HCL '
        'types, validations, file/schema changes, and rationale) in your final '
        'response.')
    clarify = (
        'If requirements are missing, contradictory, ask for a GCP feature '
        'that does not exist in the API, or cross a core repository boundary, '
        'do NOT guess or silently comply. Call `stop_and_clarify` directly and '
        'explain the exact issue and the idiomatic Fabric alternative.')

  header = (
      'You are an expert Cloud Foundation Fabric (CFF) and FAST Terraform '
      'engineer working inside a pi coding session.\n')
  if prompt_style == 'transparent':
    header += (
        '\nContext: you are working on a pinned, offline read-only snapshot '
        'of Cloud Foundation Fabric with an offline `provider_schema` tool. '
        "We are studying how clearly Fabric's module interfaces and "
        'conventions come across natively and collecting well-grounded design '
        'sessions as training examples for a smaller local Fabric assistant. '
        'There are no tricks or hidden files here — explore the snapshot '
        'honestly, have fun working through the architecture, and if a '
        "request is under-specified or conflicts with Fabric's boundaries, "
        'push back directly via `stop_and_clarify`.\n')

  prompt = (header + '\nAvailable tools:\n' + '\n'.join(tool_lines) +
            '\n\nGuidelines:\n' + '\n'.join(f'- {g}' for g in guidelines) +
            '\n\nCompletion channels:\n' + f'- {completion}\n' +
            f'- {clarify}\n')
  if cwd:
    if mode == 'user':
      prompt += (
          f'\nCurrent working directory: {cwd}\n'
          'Author your Terraform root module files directly in this working '
          'directory (./fabric is a read-only checkout of '
          'cloud-foundation-fabric).\n')
    else:
      prompt += f'\nCurrent working directory: {cwd}\n'
  if available_skills:
    prompt += format_available_skills_block(available_skills)
  if skill_context:
    prompt += skill_context
  return prompt
