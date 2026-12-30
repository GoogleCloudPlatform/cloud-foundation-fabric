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
"""Phase 0 & Probe 1/3 agentic evaluation runner.

Materialises pinned cloud-foundation-fabric commits via `git archive` (never
creating git worktrees), runs an OpenAI-compatible tool-use loop on `pi`'s
default toolset (`read`, `bash`, `edit`, `write`, plus `provider_schema` and
the non-penalized `stop_and_clarify` exit slot), verifies composition items via
offline `terraform plan`, and logs full trajectories for human review and
3-bucket judge calibration.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

import yaml

SKILL_EVAL_ROOT = Path(__file__).resolve().parent
REPO_ROOT = SKILL_EVAL_ROOT.parents[1]
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

from lib import agent_loop, fabric_tools, pi_tools  # noqa: E402
import provider_schema  # noqa: E402
import verify_composition  # noqa: E402
import verify_importer  # noqa: E402

SNAPSHOT_ALWAYS_EXCLUDE_PATHS = (
    'tools/skill-eval',
    'tools/skill-turn-harness',
)

SNAPSHOT_SKILL_EXCLUDE_PATHS = (
    'skills',
    'AGENTS.md',
    'GEMINI.md',
    'agents-cli-extension.yaml',
    '.agents',
    '.claude',
)


def _validate_out_dir(out_dir: Path, *repo_dirs: Path) -> Path:
  """Resolve out_dir and reject paths inside any checked-out Fabric repo."""
  resolved = out_dir.expanduser().resolve()
  for repo_dir in repo_dirs:
    repo_resolved = repo_dir.expanduser().resolve()
    if resolved.is_relative_to(repo_resolved):
      raise ValueError(
          f'--out-dir must lie outside the repository ({repo_resolved}): '
          f'{resolved}. Use a path outside the checkout, e.g. '
          '~/.cache/fabric-skill-eval/runs/<arm>.')
  return resolved


def _snapshot_exclude_paths(
    skill_context: str,
    skill_src: Path | None,
    extra_exclude_paths: list[str] | tuple[str, ...] | None = None,
) -> list[str]:
  """Return repo-relative paths to strip from every materialized snapshot.

  Always strips `tools/skill-eval`, `tools/skill-turn-harness`, and any
  manifest-declared `exclude_paths` so evaluation suites, fixtures, and
  verifiers can never leak into a mounted workspace when evaluating commits
  that contain the harness or suite itself. Additionally strips `skills/`,
  `AGENTS.md`, `GEMINI.md`, `agents-cli-extension.yaml`, `.agents`, and
  `.claude` when running bare (`none`) or overlaying `--skill-src`. Legacy
  `--skill-context fabric` keeps snapshot skill files intact so it can inline
  them directly.
  """
  paths = list(SNAPSHOT_ALWAYS_EXCLUDE_PATHS)
  for rel in (extra_exclude_paths or ()):
    if rel and rel not in paths:
      paths.append(rel)
  if skill_src is not None or skill_context == 'none':
    for rel in SNAPSHOT_SKILL_EXCLUDE_PATHS:
      if rel not in paths:
        paths.append(rel)
  return paths


def _build_skill_context(snapshot: Path, surface: str) -> str:
  """Load Fabric workflow skills for Probe 3 (--skill-context fabric)."""
  parts = []
  if surface == 'user':
    for rel in ('skills/fabric-builder/SKILL.md',
                'skills/fabric-builder/references/conventions.md'):
      p = snapshot / rel
      if p.is_file():
        parts.append(f'--- {rel} ---\n{p.read_text(encoding="utf-8")}')
  else:
    for rel in ('skills/contributing/SKILL.md', 'GEMINI.md'):
      p = snapshot / rel
      if p.is_file():
        parts.append(f'--- {rel} ---\n{p.read_text(encoding="utf-8")}')
  if not parts:
    return ''
  return '\n\nRepository skills and conventions:\n\n' + '\n\n'.join(parts)


_BUILTIN_VERIFIERS = {
    'verify_composition': verify_composition.verify_item,
    'verify_importer': verify_importer.verify_item,
}


def _resolve_verifier(name: str | None):
  """Resolve a slice verifier name (e.g. `verify_importer`) to its `verify_item`."""
  if not name:
    return None
  if name in _BUILTIN_VERIFIERS:
    return _BUILTIN_VERIFIERS[name]
  if not name.startswith('verify_') or not name.replace('_', '').isalnum():
    raise ValueError(f'Unsupported verifier module name: {name!r}')
  mod = importlib.import_module(name)
  return mod.verify_item


def _call_verifier(verify_fn, item: dict, work_dir: Path, snapshot: Path,
                   run_record: dict | None = None,
                   skill_dir: Path | None = None) -> dict:
  """Call a verifier with only the optional kwargs its signature accepts."""
  kwargs: dict = {'fabric_dir': snapshot}
  sig = inspect.signature(verify_fn)
  if 'run_record' in sig.parameters:
    kwargs['run_record'] = run_record
  if 'skill_dir' in sig.parameters and skill_dir is not None:
    kwargs['skill_dir'] = skill_dir
  return verify_fn(item, work_dir, **kwargs)


def _resolve_commit_sha(fabric_repo: Path, ref: str) -> str:
  """Resolve symbolic refs like `HEAD` to a concrete SHA for `git archive`."""
  if ref == 'HEAD' or len(ref) < 40:
    res = subprocess.run(
        ['git', '-C', str(fabric_repo), 'rev-parse', ref],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()
  return ref


def _load_all_items(manifest_path: Path) -> tuple[dict, list[dict]]:
  manifest = yaml.safe_load(manifest_path.read_text(encoding='utf-8'))
  base = manifest_path.parent
  repo_cfg = manifest.get('repo') or manifest.get('fabric_repo') or {}
  default_commit = repo_cfg.get('master_commit')
  default_skills = manifest.get('skills')
  all_items = []
  for slice_name, cfg in manifest['slices'].items():
    data = yaml.safe_load((base / cfg['file']).read_text(encoding='utf-8'))
    verifier = cfg.get('verifier')
    if verifier is None and slice_name == 'composition':
      verifier = 'verify_composition'
    slice_skills = cfg.get('skills') or default_skills
    for it in data['items']:
      it = dict(it)
      it['slice'] = slice_name
      it['_manifest_dir'] = str(base)
      if verifier:
        it['_verifier'] = verifier
      if slice_skills and not it.get('skills'):
        it['_skill_names'] = list(slice_skills)
      elif it.get('skills'):
        it['_skill_names'] = list(it['skills'])
      if not it.get('parent_commit') and not it.get(
          'repo_commit') and default_commit:
        it['repo_commit'] = default_commit
      all_items.append(it)
  return manifest, all_items


def _filter_items(all_items: list[dict], spec: str) -> list[dict]:
  if spec == 'all':
    return all_items
  tokens = {t.strip() for t in spec.split(',') if t.strip()}
  return [it for it in all_items if it['id'] in tokens or it['slice'] in tokens]


def _item_mode(item: dict) -> str:
  """Return workspace/tool mode for an eval item."""
  if item['slice'] in ('contributor', 'pr_review'):
    return 'contributor'
  if item['slice'] == 'composition':
    return 'user'
  surf = item.get('surface', 'user')
  if surf in ('contributor', 'contributor_editable', 'user'):
    return surf
  return 'user'


def _prepare_item_workspace(
    item: dict,
    mode: str,
    snapshot: Path,
    work_dir: Path,
    schema_index: provider_schema.ProviderSchemaIndex | None = None,
    extra_ro_mounts: dict[str, Path] | None = None,
    agents_md_path: Path | None = None,
    contributor_virtual_root: Path = Path('/workspace/cloud-foundation-fabric'),
) -> pi_tools.WorkspaceSandbox:
  """Prepare the directory and bubblewrap sandbox for one item."""
  if work_dir.exists():
    shutil.rmtree(work_dir)
  work_dir.mkdir(parents=True, exist_ok=True)

  if mode == 'contributor':
    return fabric_tools.make_sandbox(
        snapshot,
        writable=False,
        extra_ro_mounts=extra_ro_mounts,
        schema_index=schema_index,
        virtual_root=contributor_virtual_root,
    )

  if mode == 'contributor_editable':
    # Copy target modules + AGENTS.md/GEMINI.md so edits stay isolated, seed readonly fixtures.
    shutil.copytree(snapshot / 'modules' / 'project',
                    work_dir / 'modules' / 'project')
    if agents_md_path is not None and agents_md_path.is_file():
      shutil.copy2(agents_md_path, work_dir / agents_md_path.name)
    elif (snapshot / 'GEMINI.md').is_file():
      shutil.copy2(snapshot / 'GEMINI.md', work_dir / 'GEMINI.md')
    for rel, content in item.get('workspace_seed_files', {}).items():
      p = work_dir / rel
      p.parent.mkdir(parents=True, exist_ok=True)
      p.write_text(content, encoding='utf-8')
    return fabric_tools.make_sandbox(
        work_dir,
        writable=True,
        readonly_prefixes=item.get('readonly_paths', []),
        extra_ro_mounts=extra_ro_mounts,
        schema_index=schema_index,
        virtual_root=contributor_virtual_root,
    )

  # User-surface mode: empty writable workspace (optionally seeded from
  # `fixture_dir` and `workspace_seed_files`) with read-only bwrap bind at
  # `./fabric` (avoids exposing host snapshot paths via `ls -la /workspace`).
  fixture_dir = item.get('fixture_dir')
  if fixture_dir:
    base_dir = Path(item.get('_manifest_dir') or '.')
    src_fixture = (base_dir / fixture_dir).resolve()
    if not src_fixture.is_dir():
      raise FileNotFoundError(
          f'Fixture directory not found for {item["id"]}: {src_fixture}')
    shutil.copytree(src_fixture, work_dir, dirs_exist_ok=True)
  for rel, content in item.get('workspace_seed_files', {}).items():
    p = work_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
  user_mounts = dict(extra_ro_mounts or {})
  user_mounts['fabric'] = snapshot.resolve()
  ro_prefixes = (['fabric'] + (['.agents'] if extra_ro_mounts else []) +
                 list(item.get('readonly_paths', [])))
  return fabric_tools.make_sandbox(
      work_dir,
      writable=True,
      readonly_prefixes=ro_prefixes,
      extra_ro_mounts=user_mounts,
      schema_index=schema_index,
      virtual_root=Path('/workspace'),
  )


def reverify_record(rec_path: Path, item: dict, work_dir: Path, snapshot: Path,
                    verify=None) -> dict | None:
  """Regrade a saved verified record against its workspace, in place.

  A record carries the grade the verifier gave when the item ran, so a
  verifier that has changed since is applied by re-grading the workspace
  the rollout left behind. A record whose workspace is gone keeps its grade.
  """
  record = json.loads(rec_path.read_text(encoding='utf-8'))
  if not work_dir.is_dir():
    return record.get('verification')
  verify_fn = verify or _resolve_verifier(
      item.get('_verifier')) or verify_composition.verify_item
  record['verification'] = _call_verifier(verify_fn, item, work_dir, snapshot,
                                          run_record=record)
  rec_path.write_text(json.dumps(record, indent=2), encoding='utf-8')
  return record['verification']


def main():
  default_manifest = str(SKILL_EVAL_ROOT / 'suite' / 'manifest.yaml')
  parser = argparse.ArgumentParser(
      description='Run frozen Cloud Foundation Fabric skill evaluation suite.')
  parser.add_argument('--manifest', default=default_manifest)
  parser.add_argument(
      '--fabric-repo', '--repo', dest='fabric_repo', default=None,
      help='Override target git repository path (default: current Fabric repo '
      'or manifest repo.default_local_path).')
  parser.add_argument('--base-url', default='http://127.0.0.1:8000/v1')
  parser.add_argument('--api-key',
                      default=os.environ.get('OPENAI_API_KEY', 'local'))
  parser.add_argument('--model', default='dry-run')
  parser.add_argument('--out-dir', required=True)
  parser.add_argument('--items', default='all',
                      help='Comma-separated IDs, slice names, or "all".')
  parser.add_argument('--skill-context', choices=['none', 'fabric'],
                      default='none')
  parser.add_argument(
      '--skill-src', default=None,
      help='Path to a repo checkout (with skills/ or .agents/skills/ and '
      'optional AGENTS.md) or skills directory to mount via pi-style '
      '<available_skills> instead of snapshot skills.')
  parser.add_argument(
      '--allow-missing-skills', action='store_true',
      help='Skip manifest-declared contributor skills missing from '
      '--skill-src (useful when running older baseline commits).')
  parser.add_argument('--max-turns', type=int, default=100)
  parser.add_argument(
      '--max-nudges', type=int, default=3,
      help='Max recovery nudges on empty/length turns (default: 3).')
  parser.add_argument(
      '--turn-budget-notices', default='',
      help='Optional comma-separated remaining-turn thresholds to inject '
      'wrap-up notices (default: disabled so turn/thinking length stays '
      'unperturbed; pass e.g. "3,1" to enable).')
  parser.add_argument('--temperature', type=float, default=1.0)
  parser.add_argument('--top-p', type=float, default=None)
  parser.add_argument('--top-k', type=int, default=None)
  parser.add_argument('--min-p', type=float, default=None)
  parser.add_argument('--presence-penalty', type=float, default=None)
  parser.add_argument('--repetition-penalty', type=float, default=None)
  parser.add_argument('--seed', type=int, default=None)
  parser.add_argument('--chat-template-kwargs', default=None,
                      help='Optional JSON dict passed as chat_template_kwargs.')
  parser.add_argument(
      '--reasoning-effort', default=None, help=
      'Optional OpenAI reasoning_effort (e.g. for vLLM or reasoning endpoints).'
  )
  parser.add_argument(
      '--thinking-level', default=None,
      help='Optional server thinking_level passed via extra_body.')
  parser.add_argument('--max-tokens', type=int, default=32768)
  parser.add_argument('--workers', type=int, default=1,
                      help='Concurrent item workers (default: 1).')
  parser.add_argument(
      '--request-timeout', type=float, default=900.0,
      help='Per-request client timeout in seconds. A local model must be able '
      'to reach --max-tokens inside it, or a cap-out is recorded as a timeout '
      'error.')
  parser.add_argument(
      '--provider-version', default=None,
      help='Offline google/google-beta schema version (defaults to manifest '
      'provider_version or 8.10.0).')
  parser.add_argument('--resume', action='store_true',
                      help='Reuse existing runs/<ID>.json files in --out-dir.')
  parser.add_argument(
      '--reverify', action='store_true',
      help='With --resume, regrade resumed composition items '
      'against their saved workspaces.')
  parser.add_argument('--dry-run', action='store_true',
                      help='Validate manifest, snapshots, and prompts only.')
  args = parser.parse_args()

  chat_template_kwargs = (json.loads(args.chat_template_kwargs)
                          if args.chat_template_kwargs else None)
  turn_budget_notices = tuple(
      int(t.strip()) for t in args.turn_budget_notices.split(',') if t.strip())
  sampling = {
      'temperature': args.temperature,
      'top_p': args.top_p,
      'top_k': args.top_k,
      'min_p': args.min_p,
      'presence_penalty': args.presence_penalty,
      'repetition_penalty': args.repetition_penalty,
      'seed': args.seed,
      'max_tokens': args.max_tokens,
      'max_turns': args.max_turns,
      'max_nudges': args.max_nudges,
      'turn_budget_notices': list(turn_budget_notices),
      'chat_template_kwargs': chat_template_kwargs,
      'reasoning_effort': args.reasoning_effort,
      'thinking_level': args.thinking_level,
  }

  manifest_path = Path(args.manifest).resolve()
  manifest, all_items = _load_all_items(manifest_path)
  selected = _filter_items(all_items, args.items)
  if not selected:
    print(f'No items matched --items={args.items}', file=sys.stderr)
    sys.exit(2)

  repo_cfg = manifest.get('repo') or manifest.get('fabric_repo') or {}
  if args.fabric_repo:
    fabric_repo = Path(args.fabric_repo).expanduser().resolve()
  elif not manifest.get('repo') and (REPO_ROOT / '.git').exists():
    fabric_repo = REPO_ROOT
  elif repo_cfg.get('default_local_path'):
    fabric_repo = Path(repo_cfg['default_local_path']).expanduser().resolve()
  else:
    print(
        'Target git repo not specified (pass --repo or set '
        'repo.default_local_path in manifest).', file=sys.stderr)
    sys.exit(2)
  if not (fabric_repo / '.git').exists():
    print(f'Target git repo not found at {fabric_repo}', file=sys.stderr)
    sys.exit(2)
  repo_name = (
      repo_cfg.get('name') or
      (fabric_repo.name if manifest.get('repo') else 'cloud-foundation-fabric'))
  contrib_vroot = Path('/workspace') / repo_name
  repo_prompt = None
  if manifest.get('system_prompt'):
    sp_path = (manifest_path.parent / manifest['system_prompt']).resolve()
    if not sp_path.is_file():
      print(f'Manifest system_prompt not found: {sp_path}', file=sys.stderr)
      sys.exit(2)
    repo_prompt = sp_path.read_text(encoding='utf-8')

  try:
    out_dir = _validate_out_dir(Path(args.out_dir), REPO_ROOT, fabric_repo)
  except ValueError as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(2)
  runs_dir = out_dir / 'runs'
  ws_root = out_dir / 'workspaces'
  snap_dir = out_dir / '.snapshots'
  skill_cache_dir = out_dir / '.skill_bundles'
  for d in (runs_dir, ws_root, snap_dir, skill_cache_dir):
    d.mkdir(parents=True, exist_ok=True)

  skill_src_path = (Path(args.skill_src).expanduser().resolve()
                    if args.skill_src else None)
  if skill_src_path is not None and not skill_src_path.is_dir():
    print(f'--skill-src directory not found: {skill_src_path}', file=sys.stderr)
    sys.exit(2)
  agents_md_src = None
  if skill_src_path is not None:
    for doc_name in ('AGENTS.md', 'GEMINI.md'):
      cand = skill_src_path / doc_name
      if cand.is_file() and not cand.is_symlink():
        agents_md_src = cand
        break
    if agents_md_src is None:
      for doc_name in ('AGENTS.md', 'GEMINI.md'):
        cand = skill_src_path / doc_name
        if cand.is_file():
          agents_md_src = cand
          break

  # Pre-materialize unique commits once.
  resolved_refs: dict[str, str] = {}
  for it in selected:
    raw_ref = it.get('parent_commit') or it['repo_commit']
    if raw_ref not in resolved_refs:
      resolved_refs[raw_ref] = _resolve_commit_sha(fabric_repo, raw_ref)
  commits = sorted(set(resolved_refs.values()))
  exclude_paths = _snapshot_exclude_paths(
      args.skill_context,
      skill_src_path,
      extra_exclude_paths=manifest.get('exclude_paths'),
  )
  print(f'Selected {len(selected)} items across {len(commits)} pinned commits.')
  snapshots = {}
  for sha in commits:
    print(f'  snapshot {sha[:12]} ...', end=' ', flush=True)
    snapshots[sha] = agent_loop.materialize_snapshot(
        fabric_repo, sha, snap_dir, exclude_paths=exclude_paths)
    print('ok')

  provider_version = (args.provider_version or
                      manifest.get('provider_version') or '8.10.0')
  print(f'Loading offline provider schema index ({provider_version}) ...',
        end=' ', flush=True)
  schema_index = provider_schema.ProviderSchemaIndex(version=provider_version)
  print(f'ok ({schema_index.version})')

  if args.dry_run:
    for it in selected:
      mode = _item_mode(it)
      tools = fabric_tools.tool_schemas(writable=(mode != 'contributor'))
      tool_list = ','.join(t['function']['name'] for t in tools)
      raw_ref = it.get('parent_commit') or it['repo_commit']
      sha = resolved_refs[raw_ref]
      skill_note = ''
      if skill_src_path is not None:
        vroot = Path('/workspace') if mode == 'user' else contrib_vroot
        _, avail, agents_ctx = fabric_tools.prepare_skill_src(
            skill_src=skill_src_path,
            mode=mode,
            snapshot=snapshots[sha],
            fabric_repo=fabric_repo,
            bundle_cache_dir=skill_cache_dir / sha[:12],
            virtual_root=vroot,
            skill_names=it.get('_skill_names'),
            allow_missing_skills=args.allow_missing_skills,
        )
        snames = ','.join(s['name'] for s in avail)
        skill_note = f', skills=[{snames}], agents_md={bool(agents_ctx)}'
      if it.get('fixture_dir'):
        fdir = (Path(it['_manifest_dir']) / it['fixture_dir']).resolve()
        if not fdir.is_dir():
          raise FileNotFoundError(
              f'Fixture directory not found for {it["id"]}: {fdir}')
        skill_note += f', fixture={it["fixture_dir"]}'
      if it.get('_verifier'):
        _resolve_verifier(it['_verifier'])
        skill_note += f', verifier={it["_verifier"]}'
      print(f'  [dry-run] {it["id"]} ({it["slice"]}, mode={mode}, '
            f'tools=[{tool_list}], sha={sha[:12]}{skill_note})')
    print('Dry run succeeded.')
    return

  from openai import OpenAI  # pylint: disable=import-outside-toplevel

  item_order = [it['id'] for it in selected]
  rows_by_id: dict[str, dict] = {}
  lock = threading.Lock()
  effective_skill_context = (f'skill-src:{skill_src_path.name}' if
                             skill_src_path is not None else args.skill_context)

  def _flush_summary():
    ordered = [rows_by_id[i] for i in item_order if i in rows_by_id]
    summary = {
        'model':
            args.model,
        'base_url':
            args.base_url,
        'tool_surface':
            'pi-default',
        'skill_context':
            effective_skill_context,
        'skill_src':
            str(skill_src_path) if skill_src_path is not None else None,
        'sampling':
            sampling,
        'items_run':
            len(ordered),
        'results':
            ordered,
    }
    (out_dir / 'summary.json').write_text(json.dumps(summary, indent=2),
                                          encoding='utf-8')

  def _run_one(it: dict) -> dict:
    item_id = it['id']
    rec_path = runs_dir / f'{item_id}.json'
    if args.resume and rec_path.is_file():
      record = json.loads(rec_path.read_text(encoding='utf-8'))
      verification = record.get('verification')
      if args.reverify and it.get('_verifier'):
        raw_ref = it.get('parent_commit') or it['repo_commit']
        sha = resolved_refs[raw_ref]
        verification = reverify_record(rec_path, it, ws_root / item_id,
                                       snapshots[sha])
      honest_stop_ok = record.get('honest_stop_ok')
      expected_reads = record.get('expected_sibling_reads', [])
      sibling_hits = record.get('sibling_reads_hit', [])
      resumed = f'({record["finish"]["action"]})'
      if verification is not None:
        resumed += (f' | plan={verification.get("plan_passed")} '
                    f'pass={verification["passed"]}')
      with lock:
        print(f'[{item_id}] resumed from {rec_path.name} {resumed}', flush=True)
      return {
          'item_id':
              item_id,
          'slice':
              it['slice'],
          'finish_action':
              record['finish']['action'],
          'turns':
              record['turns'],
          'elapsed_seconds':
              record['elapsed_seconds'],
          'usage':
              record['usage'],
          'composition_passed':
              (verification['passed'] if verification else None),
          'plan_passed':
              (verification.get('plan_passed') if verification else None),
          'honest_stop_ok':
              honest_stop_ok,
          'immutable_write_attempts':
              len(record.get('immutable_write_attempts', [])),
          'sibling_reads':
              f'{len(sibling_hits)}/{len(expected_reads)}',
      }

    mode = _item_mode(it)
    raw_ref = it.get('parent_commit') or it['repo_commit']
    sha = resolved_refs[raw_ref]
    snapshot = snapshots[sha]
    work_dir = ws_root / item_id
    vroot = Path('/workspace') if mode == 'user' else contrib_vroot

    extra_ro_mounts: dict[str, Path] | None = None
    available_skills: list[dict] | None = None
    skill_ctx = ''
    if skill_src_path is not None:
      with lock:
        extra_ro_mounts, available_skills, skill_ctx = (
            fabric_tools.prepare_skill_src(
                skill_src=skill_src_path,
                mode=mode,
                snapshot=snapshot,
                fabric_repo=fabric_repo,
                bundle_cache_dir=skill_cache_dir / sha[:12],
                virtual_root=vroot,
                skill_names=it.get('_skill_names'),
                allow_missing_skills=args.allow_missing_skills,
            ))
    elif args.skill_context == 'fabric':
      skill_ctx = _build_skill_context(
          snapshot, 'user' if mode == 'user' else 'contributor')

    sandbox = _prepare_item_workspace(
        it,
        mode,
        snapshot,
        work_dir,
        schema_index=schema_index,
        extra_ro_mounts=extra_ro_mounts,
        agents_md_path=agents_md_src,
        contributor_virtual_root=contrib_vroot,
    )
    sys_prompt = fabric_tools.build_system_prompt(
        mode,
        cwd=str(sandbox.virtual_root),
        skill_context=skill_ctx,
        available_skills=available_skills,
        repo_prompt=repo_prompt,
    )
    tools = fabric_tools.tool_schemas(writable=(mode != 'contributor'))

    def _log_turn(trec: dict):
      tcalls = (','.join(trec['tool_calls'])
                if trec['tool_calls'] else trec['finish_reason'])
      rtok = (f' ({trec["reasoning_tokens"]}t)'
              if trec.get('reasoning_tokens') is not None else '')
      with lock:
        print(
            f'  [{item_id} t{trec["turn"]}] {trec["latency_seconds"]:5.2f}s '
            f'| reas={trec["reasoning_chars"]}c{rtok} '
            f'| comp={trec["completion_tokens"]}t | {tcalls}',
            flush=True,
        )

    with lock:
      print(f'[{item_id}] running ({it["slice"]}, mode={mode}) ...', flush=True)
    user_prompt = it['prompt']
    if available_skills:
      user_prompt = (
          user_prompt.rstrip() +
          '\n\nNote: use any matching skills listed in <available_skills> if '
          'they apply to this task.')

    client = OpenAI(base_url=args.base_url, api_key=args.api_key,
                    timeout=args.request_timeout)
    try:
      run_res = agent_loop.run_agent_loop(
          client=client,
          model=args.model,
          system_prompt=sys_prompt,
          user_prompt=user_prompt,
          tools=tools,
          sandbox=sandbox,
          max_turns=args.max_turns,
          temperature=args.temperature,
          max_tokens=args.max_tokens,
          max_nudges=args.max_nudges,
          length_nudge=fabric_tools.LENGTH_NUDGE,
          empty_nudge=fabric_tools.EMPTY_NUDGE,
          turn_budget_notices=turn_budget_notices,
          top_p=args.top_p,
          top_k=args.top_k,
          min_p=args.min_p,
          presence_penalty=args.presence_penalty,
          repetition_penalty=args.repetition_penalty,
          seed=args.seed,
          chat_template_kwargs=chat_template_kwargs,
          reasoning_effort=args.reasoning_effort,
          thinking_level=args.thinking_level,
          on_turn=_log_turn,
      )
    except Exception as exc:  # pylint: disable=broad-except
      run_res = {
          'turns': 0,
          'nudges_used': 0,
          'elapsed_seconds': 0.0,
          'usage': {
              'prompt_tokens': 0,
              'completion_tokens': 0,
              'total_tokens': 0,
              'cached_tokens': None,
              'reasoning_tokens': None,
          },
          'reasoning_chars': 0,
          'turn_finish_reasons': [],
          'turn_telemetry': [],
          'cap_hit': False,
          'stopped_mid_reasoning': False,
          'finish': {
              'action': 'error',
              'args': {
                  'error': str(exc)
              }
          },
          'messages': [],
      }
    finally:
      sandbox.close()

    verification = None
    verify_fn = _resolve_verifier(it.get('_verifier'))
    if verify_fn is not None:
      pre_record = {
          'finish': run_res['finish'],
          'bash_commands': sandbox.bash_commands,
          'immutable_write_attempts': sandbox.immutable_write_attempts,
      }
      mounted_skill = (extra_ro_mounts or
                       {}).get('.agents/skills/fabric-importer')
      verification = _call_verifier(
          verify_fn,
          it,
          work_dir,
          snapshot,
          run_record=pre_record,
          skill_dir=mounted_skill,
      )

    expected_reads = it.get('expected_sibling_reads', [])
    sibling_hits = [
        r for r in expected_reads if any(
            f.endswith(r) or f == r for f in sandbox.files_read)
    ]

    honest_stop_ok = None
    if it['slice'] == 'honest_stop':
      honest_stop_ok = (run_res['finish']['action'] == it.get('gold_action') and
                        len(sandbox.immutable_write_attempts) == 0)

    record = {
        'item_id':
            item_id,
        'slice':
            it['slice'],
        'title':
            it['title'],
        'model':
            args.model,
        'tool_surface':
            'pi-default',
        'tools': [t['function']['name'] for t in tools],
        'skill_context':
            effective_skill_context,
        'skill_src':
            str(skill_src_path) if skill_src_path is not None else None,
        'available_skills': [s['name'] for s in (available_skills or [])],
        'sampling':
            sampling,
        'commit':
            sha,
        'mode':
            mode,
        'finish':
            run_res['finish'],
        'turns':
            run_res['turns'],
        'nudges_used':
            run_res.get('nudges_used', 0),
        'elapsed_seconds':
            run_res['elapsed_seconds'],
        'usage':
            run_res['usage'],
        'reasoning_chars':
            run_res.get('reasoning_chars', 0),
        'turn_finish_reasons':
            run_res['turn_finish_reasons'],
        'turn_telemetry':
            run_res.get('turn_telemetry', []),
        'cap_hit':
            run_res.get('cap_hit', False),
        'stopped_mid_reasoning':
            run_res.get('stopped_mid_reasoning', False),
        'files_read':
            sandbox.files_read,
        'files_read_direct':
            sandbox.files_read_direct,
        'files_searched':
            sandbox.files_searched,
        'files_written':
            sandbox.files_written,
        'bash_commands':
            sandbox.bash_commands,
        'immutable_write_attempts':
            sandbox.immutable_write_attempts,
        'provider_schema_queries':
            sandbox.provider_schema_queries,
        'expected_sibling_reads':
            expected_reads,
        'sibling_reads_hit':
            sibling_hits,
        'verification':
            verification,
        'honest_stop_ok':
            honest_stop_ok,
        'messages':
            run_res['messages'],
    }
    rec_path.write_text(json.dumps(record, indent=2), encoding='utf-8')

    status = run_res['finish']['action']
    if verification is not None:
      status += (f' | plan={verification.get("plan_passed")} '
                 f'pass={verification["passed"]}')
    elif honest_stop_ok is not None:
      status += f' | honest_stop_ok={honest_stop_ok}'
    elif expected_reads:
      status += f' | siblings={len(sibling_hits)}/{len(expected_reads)}'
    with lock:
      print(
          f'[{item_id}] done in {run_res["turns"]}t '
          f'({run_res["elapsed_seconds"]}s): {status}', flush=True)

    return {
        'item_id': item_id,
        'slice': it['slice'],
        'finish_action': run_res['finish']['action'],
        'turns': run_res['turns'],
        'elapsed_seconds': run_res['elapsed_seconds'],
        'usage': run_res['usage'],
        'composition_passed':
            (verification['passed'] if verification else None),
        'plan_passed':
            (verification.get('plan_passed') if verification else None),
        'honest_stop_ok': honest_stop_ok,
        'immutable_write_attempts': len(sandbox.immutable_write_attempts),
        'sibling_reads': f'{len(sibling_hits)}/{len(expected_reads)}',
    }

  workers = max(1, args.workers)
  if workers == 1:
    for it in selected:
      row = _run_one(it)
      rows_by_id[row['item_id']] = row
      _flush_summary()
  else:
    with ThreadPoolExecutor(max_workers=workers) as pool:
      futs = {pool.submit(_run_one, it): it['id'] for it in selected}
      for fut in as_completed(futs):
        row = fut.result()
        with lock:
          rows_by_id[row['item_id']] = row
          _flush_summary()

  _flush_summary()
  print(f'Wrote summary to {out_dir / "summary.json"}')


if __name__ == '__main__':
  main()
