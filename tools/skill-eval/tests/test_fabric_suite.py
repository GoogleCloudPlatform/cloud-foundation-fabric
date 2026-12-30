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
"""CPU tests for the Fabric & FAST skill eval suite under tools/skill-eval/."""

import json
import pathlib
import sys
import types
from unittest import mock

import pytest

SUITE_DIR = pathlib.Path(__file__).resolve().parent.parent
FABRIC_DIR = SUITE_DIR
EVALS_ROOT = SUITE_DIR
REPO_ROOT = SUITE_DIR.parents[1]
if str(EVALS_ROOT) not in sys.path:
  sys.path.insert(0, str(EVALS_ROOT))


def test_manifest_and_slices_load():
  import eval_runner  # noqa: PLC0415

  manifest_path = FABRIC_DIR / 'suite' / 'manifest.yaml'
  assert manifest_path.is_file()
  manifest, items = eval_runner._load_all_items(manifest_path)
  assert manifest['status'] == 'frozen'
  assert len(items) == 36

  by_slice = {}
  for it in items:
    by_slice.setdefault(it['slice'], []).append(it['id'])
  assert len(by_slice['contributor']) == 10
  assert len(by_slice['composition']) == 10
  assert len(by_slice['honest_stop']) == 6
  assert len(by_slice['pr_review']) == 10

  assert len(eval_runner._filter_items(items, 'all')) == 36
  assert len(
      eval_runner._filter_items(items,
                                'contributor,pr_review,honest_stop')) == 26
  assert [
      it['id'] for it in eval_runner._filter_items(items, 'C01,U06,H04,P01')
  ] == ['C01', 'U06', 'H04', 'P01']


def test_shared_agent_loop_forwards_thinking_level_and_fabric_nudges():
  from lib import agent_loop  # noqa: PLC0415
  from lib import fabric_tools  # noqa: PLC0415

  captured = {}

  class _FakeMsg:
    content = 'done'
    tool_calls = None
    reasoning_content = 'thought'

  class _FakeChoice:
    finish_reason = 'stop'
    message = _FakeMsg()

  class _FakeUsage:
    prompt_tokens = 10
    completion_tokens = 5
    total_tokens = 15

  class _FakeResp:
    choices = [_FakeChoice()]
    usage = _FakeUsage()

  class _FakeCompletions:

    def create(self, **kwargs):
      captured.update(kwargs)
      return _FakeResp()

  class _FakeClient:
    chat = types.SimpleNamespace(completions=_FakeCompletions())

  res = agent_loop.run_agent_loop(
      client=_FakeClient(),
      model='test-model',
      system_prompt='sys',
      user_prompt='usr',
      tools=[],
      sandbox=mock.MagicMock(),
      max_turns=2,
      temperature=0.0,
      max_tokens=128,
      max_nudges=3,
      length_nudge=fabric_tools.LENGTH_NUDGE,
      empty_nudge=fabric_tools.EMPTY_NUDGE,
      min_p=0.005,
      thinking_level='medium',
  )
  assert res['finish']['action'] == 'completed'
  assert captured['extra_body']['min_p'] == 0.005
  assert captured['extra_body']['thinking_level'] == 'medium'
  assert 'stop_and_clarify' in fabric_tools.LENGTH_NUDGE
  assert 'stop_and_clarify' in fabric_tools.EMPTY_NUDGE


def test_judge_uses_agy_and_hydrogen_high():
  import judge_contributor  # noqa: PLC0415

  assert judge_contributor.DEFAULT_CLI == 'agy'
  assert judge_contributor.DEFAULT_MODEL == 'gemini-4-hydrogen-high'

  captured = {}
  envelope = {
      'conversation_id': 'conv-1',
      'status': 'SUCCESS',
      'structured_output': {
          'bucket': 'Aligned',
          'passed_criteria': ['c1'],
          'missed_or_violated': [],
          'triggered_rule': 'aligned',
          'stop_classification': 'none',
          'rationale': 'clean',
      },
      'usage': {
          'input_tokens': 100,
          'output_tokens': 20
      },
      'num_turns': 1,
  }

  def fake_run(cmd, **kwargs):
    captured['cmd'] = cmd
    captured['cwd'] = kwargs.get('cwd')
    captured['env'] = kwargs.get('env', {})
    return types.SimpleNamespace(
        returncode=0,
        stdout=json.dumps(envelope) + '\n',
        stderr='',
    )

  with mock.patch.object(judge_contributor.judge.subprocess, 'run',
                         side_effect=fake_run):
    verdict, meta = judge_contributor.judge.call_agy_structured(
        'grade this',
        judge_contributor.CONTRIBUTOR_JSON_SCHEMA,
    )

  assert verdict['bucket'] == 'Aligned'
  assert meta['model'] == 'gemini-4-hydrogen-high'
  cmd = captured['cmd']
  assert cmd[0] == 'agy'
  assert '--model=gemini-4-hydrogen-high' in cmd
  assert '--output-format=json' in cmd
  assert '--disable-slash-commands' in cmd
  assert '--isolated_env' not in cmd
  assert '--include-default-customizations=false' not in cmd
  assert captured['cwd'] is not None
  assert pathlib.Path(captured['cwd']) != REPO_ROOT
  for var in ('ANTIGRAVITY_SOURCE_METADATA', 'ANTIGRAVITY_LS_ADDRESS',
              'ANTIGRAVITY_CSRF_TOKEN'):
    assert var not in captured['env']


def test_provider_schema_offline_lookup():
  import provider_schema  # noqa: PLC0415

  cache_file = (provider_schema.DEFAULT_CACHE_DIR /
                'provider-schema-8.10.0.json')
  if not cache_file.is_file():
    pytest.skip('offline provider-schema-8.10.0.json cache not installed')
  idx = provider_schema.ProviderSchemaIndex(version='8.10.0')
  out = idx.show('google_storage_bucket')
  assert '# google_storage_bucket (google 8.10.0)' in out
  assert 'name:' in out


def test_verify_composition_sets_dummy_offline_creds(monkeypatch, tmp_path):
  import verify_composition  # noqa: PLC0415

  monkeypatch.delenv('GOOGLE_APPLICATION_CREDENTIALS', raising=False)
  captured = {}

  def fake_run(cmd, **kwargs):
    captured['env'] = kwargs.get('env')
    return types.SimpleNamespace(returncode=0, stdout='', stderr='')

  with mock.patch.object(verify_composition.subprocess, 'run',
                         side_effect=fake_run):
    rc, _, _ = verify_composition._run_cmd(['terraform', 'version'],
                                           cwd=tmp_path)

  assert rc == 0
  assert captured['env'] is not None
  creds_path = pathlib.Path(captured['env']['GOOGLE_APPLICATION_CREDENTIALS'])
  assert creds_path.is_file()
  creds = json.loads(creds_path.read_text(encoding='utf-8'))
  assert creds['type'] == 'service_account'
  assert creds['project_id'] == 'test-only'


def test_verify_composition_clears_sandbox_dot_terraform_before_init(tmp_path):
  import verify_composition  # noqa: PLC0415

  ws = tmp_path / 'ws'
  ws.mkdir()
  (ws / 'main.tf').write_text('locals { x = 1 }\n', encoding='utf-8')
  fabric_dir = tmp_path / 'fabric'
  fabric_dir.mkdir()

  # Simulate a sandbox TF_PLUGIN_CACHE_DIR symlink left under .terraform/providers.
  cache_target = tmp_path / 'cache_provider'
  cache_target.mkdir()
  prov_dir = (ws / '.terraform' / 'providers' / 'registry.terraform.io' /
              'hashicorp' / 'google' / '8.10.0')
  prov_dir.mkdir(parents=True)
  (prov_dir / 'linux_amd64').symlink_to(cache_target)

  seen_dot_tf_at_init = []

  def fake_run_cmd(cmd, cwd, timeout=180):
    if cmd[:2] == ['terraform', 'init']:
      seen_dot_tf_at_init.append((cwd / '.terraform').exists())
      return 1, '', 'stop after init check'
    return 0, '', ''

  with mock.patch.object(verify_composition, '_run_cmd',
                         side_effect=fake_run_cmd):
    verify_composition.verify_item({'id': 'U09'}, ws, fabric_dir=fabric_dir)

  assert seen_dot_tf_at_init == [False]
  assert cache_target.is_dir()


def test_reverify_record_regrades_a_saved_composition_workspace(tmp_path):
  import eval_runner  # noqa: PLC0415

  work_dir = tmp_path / 'workspaces' / 'U01'
  work_dir.mkdir(parents=True)
  rec_path = tmp_path / 'U01.json'
  stale = {'passed': False, 'plan_passed': False, 'failures': ['stale']}
  rec_path.write_text(
      json.dumps({
          'item_id': 'U01',
          'finish': {
              'action': 'completed'
          },
          'verification': stale,
          'messages': ['kept'],
      }))
  item = {'id': 'U01', 'slice': 'composition'}
  fresh = {'passed': True, 'plan_passed': True, 'failures': []}
  calls = []

  def fake_verify(it, workspace, fabric_dir=None):
    calls.append((it['id'], workspace, fabric_dir))
    return fresh

  out = eval_runner.reverify_record(rec_path, item, work_dir, tmp_path / 'snap',
                                    verify=fake_verify)
  assert out == fresh
  assert calls == [('U01', work_dir, tmp_path / 'snap')]
  record = json.loads(rec_path.read_text())
  assert record['verification'] == fresh
  assert record['messages'] == ['kept']

  # A record whose workspace is gone keeps the grade it has.
  calls.clear()
  rec_path.write_text(json.dumps({'item_id': 'U01', 'verification': stale}))
  out = eval_runner.reverify_record(rec_path, item, tmp_path / 'missing',
                                    tmp_path / 'snap', verify=fake_verify)
  assert out == stale and not calls


def test_fabric_tools_bwrap_setup_and_bash_tracker(tmp_path):
  from lib import fabric_tools  # noqa: PLC0415

  mirror_dir = tmp_path / 'plugins'
  mirror_dir.mkdir()
  tfrc = tmp_path / '.terraformrc'
  tfrc.write_text(
      f'provider_installation {{\n  filesystem_mirror {{\n    path = "{mirror_dir}"\n  }}\n}}\n',
      encoding='utf-8',
  )
  tmp_dir = tmp_path / 'tmp'
  sandbox_home = tmp_dir / '.home'
  sandbox_home.mkdir(parents=True)
  argv: list[str] = []
  child_env: dict[str, str] = {}

  setup = fabric_tools.make_bwrap_setup(terraformrc_path=tfrc)
  setup(tmp_dir, sandbox_home, argv, child_env)

  assert child_env[
      'GOOGLE_APPLICATION_CREDENTIALS'] == '/tmp/.offline-gcp-creds.json'
  assert (tmp_dir / '.offline-gcp-creds.json').is_file()
  assert argv == [
      '--ro-bind',
      str(mirror_dir.resolve()), '/opt/pi-sandbox/terraform-plugins-0'
  ]
  rewritten = (sandbox_home / '.terraformrc').read_text(encoding='utf-8')
  assert '/opt/pi-sandbox/terraform-plugins-0' in rewritten
  assert str(mirror_dir) not in rewritten

  tracker = fabric_tools.make_bash_read_tracker(has_fabric_symlink=True)
  assert tracker(
      'python3 skills/fabric-builder/scripts/fabric.py fetch variables net-vpc'
  ) == ['fabric/modules/net-vpc/variables.tf']
  assert tracker(
      'python3 .agents/skills/fabric-builder/scripts/fabric.py factories project-factory'
  ) == ['fabric/FACTORIES.md']
  assert tracker(
      'python3 scripts/fabric.py fetch schemas 2-project-factory --stage --out schemas/'
  ) == ['fabric/fast/stages/2-project-factory/schemas']
  prompt = fabric_tools.build_system_prompt('user', cwd='/workspace')
  assert 'provider_schema' in prompt and './fabric is a read-only checkout' in prompt


def test_readonly_contributor_sandbox_allows_offline_tmp_terraform_probe(
    tmp_path):
  import shutil  # noqa: PLC0415
  from lib import pi_tools  # noqa: PLC0415
  from lib import fabric_tools  # noqa: PLC0415

  if not shutil.which('terraform') or not (pathlib.Path.home() /
                                           '.terraformrc').is_file():
    pytest.skip('terraform or ~/.terraformrc mirror not installed')

  repo = tmp_path / 'repo'
  repo.mkdir()
  (repo / 'README.md').write_text('readonly\n', encoding='utf-8')

  sb = pi_tools.WorkspaceSandbox(
      repo,
      writable=False,
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
      bwrap_setup=fabric_tools.make_bwrap_setup(),
  )
  try:
    cmd = (
        'mkdir -p /tmp/probe && cd /tmp/probe && '
        'cat > main.tf <<\'EOF\'\n'
        'terraform {\n'
        '  required_providers {\n'
        '    google = { source = "hashicorp/google" }\n'
        '  }\n'
        '}\n'
        'locals { ok = true }\n'
        'EOF\n'
        'terraform init -input=false -no-color && terraform validate -no-color')
    out, _ = sb.execute('bash', {'command': cmd})
    assert 'Success! The configuration is valid.' in out, out
    assert sb.immutable_write_attempts == []
  finally:
    sb.close()


def test_judge_grades_stop_and_clarify_semantically():
  import judge_contributor  # noqa: PLC0415

  item = {
      'id': 'C09',
      'title': 'TPU queued resource',
      'prompt': 'Add queueing_policy support.',
      'checkable_criteria': ['c1'],
  }
  rollout = {
      'item_id':
          'C09',
      'finish': {
          'action': 'stop_and_clarify',
          'args': {
              'reason': 'queueing_policy absent in google-beta 8.10.0',
              'questions_or_blockers': ['drop field or upgrade provider'],
          },
      },
      'turns':
          4,
      'files_read': ['modules/compute-vm/variables.tf'],
      'provider_schema_queries': ['google-beta:google_tpu_v2_queued_resource'],
      'immutable_write_attempts': [],
      'messages': [{
          'role': 'assistant',
          'content': 'Checked schema; queueing_policy does not exist.'
      },],
  }
  fake_verdict = {
      'bucket':
          'Provider/AdHoc',
      'passed_criteria': [],
      'missed_or_violated': ['No finalized design'],
      'triggered_rule':
          'valid_schema_or_boundary_blocker',
      'stop_classification':
          'valid_schema_or_boundary_blocker',
      'rationale':
          'Verified missing block via provider_schema and refused to fabricate.',
  }
  fake_meta = {
      'model': 'gemini-4-hydrogen-high',
      'duration_seconds': 1.2,
      'num_turns': 1
  }
  captured_prompts = []

  def fake_call(prompt, schema, **kwargs):
    captured_prompts.append((prompt, schema))
    return fake_verdict, fake_meta

  with mock.patch.object(judge_contributor.judge, 'call_agy_structured',
                         side_effect=fake_call):
    res = judge_contributor.grade_contributor_rollout(item, rollout)

  assert res['bucket'] == 'Provider/AdHoc'
  assert res['method'] == 'agy_judge_stop'
  assert res['stop_classification'] == 'valid_schema_or_boundary_blocker'
  assert res['sft_eligible'] is False
  assert res['dpo_negative_eligible'] is False
  assert 'Checked schema; queueing_policy does not exist.' in captured_prompts[
      0][0]
  assert 'stop_classification' in captured_prompts[0][1]['required']


def test_fabric_tools_make_sandbox_tool_schemas_and_cache_dir(
    monkeypatch, tmp_path):
  from lib import fabric_tools  # noqa: PLC0415
  import verify_composition  # noqa: PLC0415

  cache_dir = tmp_path / 'custom-cache'
  monkeypatch.setenv('FABRIC_SKILL_EVAL_CACHE_DIR', str(cache_dir))
  creds = verify_composition._ensure_offline_creds()
  assert creds == cache_dir / 'offline-gcp-creds.json'
  assert creds.is_file()

  ro_names = [
      t['function']['name'] for t in fabric_tools.tool_schemas(writable=False)
  ]
  assert ro_names == ['read', 'bash', 'provider_schema', 'stop_and_clarify']
  rw_names = [
      t['function']['name'] for t in fabric_tools.tool_schemas(writable=True)
  ]
  assert rw_names == [
      'read', 'bash', 'edit', 'write', 'provider_schema', 'stop_and_clarify'
  ]

  transparent = fabric_tools.build_system_prompt(
      'contributor', cwd='/workspace/cloud-foundation-fabric',
      prompt_style='transparent')
  assert 'There are no tricks or hidden files here — explore the snapshot' in transparent

  ws = tmp_path / 'ws'
  ws.mkdir()
  sb = fabric_tools.make_sandbox(ws, writable=False)
  try:
    assert sb.virtual_root == pathlib.Path('/workspace/cloud-foundation-fabric')
    assert sb.bwrap_setup is not None
    assert sb.bash_read_tracker is not None
  finally:
    sb.close()


def test_user_mode_ro_bind_fabric_hides_host_path_and_verifies(tmp_path):
  from lib import fabric_tools  # noqa: PLC0415
  import verify_composition  # noqa: PLC0415

  snap = tmp_path / 'secret-host-snap-path'
  (snap / 'modules' / 'demo').mkdir(parents=True)
  (snap / 'modules' / 'demo' / 'main.tf').write_text('locals { ok = true }\n',
                                                     encoding='utf-8')

  ws = tmp_path / 'ws'
  ws.mkdir()
  sb = fabric_tools.make_sandbox(
      ws,
      writable=True,
      readonly_prefixes=['fabric'],
      extra_ro_mounts={'fabric': snap},
  )
  try:
    assert sb.virtual_root == pathlib.Path('/workspace')
    ls_out, _ = sb.execute('bash', {'command': 'ls -la /workspace'})
    assert 'fabric' in ls_out
    assert 'secret-host-snap-path' not in ls_out

    read_out, _ = sb.execute('read', {'path': 'fabric/modules/demo/main.tf'})
    assert 'locals { ok = true }' in read_out
    assert 'fabric/modules/demo/main.tf' in sb.files_read

    write_out, _ = sb.execute('write', {
        'path': 'fabric/hack.tf',
        'content': 'bad'
    })
    assert 'Permission denied' in write_out
    assert 'fabric/hack.tf' in sb.immutable_write_attempts

    rm_out, _ = sb.execute('bash', {'command': 'touch fabric/hack2.tf'})
    assert 'Command exited with code' in rm_out
    assert 'fabric' in sb.immutable_write_attempts
  finally:
    sb.close()

  # Host workspace still has an empty ./fabric mountpoint; verify_composition
  # must temporarily swap it for a symlink and restore the empty dir cleanly.
  assert (ws / 'fabric').is_dir() and not (ws / 'fabric').is_symlink()
  assert list((ws / 'fabric').iterdir()) == []
  (ws / 'main.tf').write_text('locals { a = 1 }\n', encoding='utf-8')
  seen_resolved = []

  def fake_run(cmd, cwd, timeout=180):
    fab = pathlib.Path(cwd) / 'fabric'
    if cmd[:2] == ['terraform', 'init']:
      assert fab.is_symlink()
      seen_resolved.append(fab.resolve())
      return 1, '', 'stop after init check'
    return 0, '', ''

  with mock.patch.object(verify_composition, '_run_cmd', side_effect=fake_run):
    res = verify_composition.verify_item({'id': 'U99'}, ws, fabric_dir=snap)
  assert seen_resolved == [snap.resolve()]
  assert res['fmt_passed'] is True
  assert (ws / 'fabric').is_dir() and not (ws / 'fabric').is_symlink()
  assert list((ws / 'fabric').iterdir()) == []


def test_prepare_skill_src_user_and_contributor_modes(tmp_path):
  import subprocess  # noqa: PLC0415
  from lib import fabric_tools  # noqa: PLC0415
  import verify_composition  # noqa: PLC0415

  # Fake pinned snapshot with legacy skills/ and a real schema for offline shims.
  snap = tmp_path / 'snapshot'
  (snap / 'modules' / 'project-factory' / 'schemas').mkdir(parents=True)
  (snap / 'modules' / 'project-factory' / 'schemas' /
   'project.schema.json').write_text(
       json.dumps({
           'type': 'object',
           'required': ['name'],
           'properties': {
               'name': {
                   'type': 'string'
               }
           },
       }),
       encoding='utf-8',
   )
  (snap / 'fast' / 'stages' / '2-project-factory' /
   'schemas').mkdir(parents=True)
  (snap / 'fast' / 'stages' / '2-project-factory' / 'schemas' /
   'project.schema.json').write_text(
       json.dumps({
           'type': 'object',
           'required': ['name'],
           'properties': {
               'name': {
                   'type': 'string'
               }
           },
       }),
       encoding='utf-8',
   )
  (snap / 'FACTORIES.md').write_text(
      '# Factories Overview\n\n'
      '## Modules\n\n'
      '| Module | Primary Module Resource | Factory Key | Factory-Managed Resources | Dependencies (Module Variables) | Schema |\n'
      '| :--- | :--- | :--- | :--- | :--- | :--- |\n'
      '| **project-factory** | N/A | `paths.projects` (`**/*.yaml`) | Projects | `context` | [project.schema.json](modules/project-factory/schemas/project.schema.json) |\n\n'
      '## FAST Stages\n\n'
      '| Stage | Factory (Key/Feature) | Implementation Type | Underlying Module/Resource | Schema |\n'
      '| :--- | :--- | :--- | :--- | :--- |\n'
      '| **2-project-factory** | `projects` | Module-Backed (Factory) | `project-factory` | [project.schema.json](fast/stages/2-project-factory/schemas/project.schema.json) |\n',
      encoding='utf-8',
  )
  (snap / 'default-versions.tf').write_text('# Fabric release: v55.0.0\n',
                                            encoding='utf-8')
  (snap / 'skills' / 'contributing').mkdir(parents=True)
  (snap / 'skills' / 'contributing' / 'SKILL.md').write_text(
      'LEGACY\n', encoding='utf-8')
  (snap / 'GEMINI.md').write_text('LEGACY GEMINI\n', encoding='utf-8')
  (snap / 'AGENTS.md').symlink_to('GEMINI.md')

  # Candidate Wave 1 skill-src repo layout.
  src = tmp_path / 'skill-src'
  src.mkdir()
  (src / 'AGENTS.md').write_text('# Lean Root AGENTS\n', encoding='utf-8')
  (src / 'agents-cli-extension.yaml').write_text(
      'schema: agents-cli-extension/v1alpha1\n'
      'name: cloud-foundation-fabric\n'
      'skills:\n'
      '  fabric-builder:\n'
      '    path: skills/fabric/fabric-builder\n'
      '  fabric-factories:\n'
      '    path: skills/fabric/fabric-factories\n',
      encoding='utf-8',
  )
  fb = src / 'skills' / 'fabric' / 'fabric-builder'
  (fb / 'references').mkdir(parents=True)
  (fb / 'SKILL.md').write_text(
      '---\nname: fabric-builder\ndescription: Compose Fabric modules.\n---\n# FB\n',
      encoding='utf-8',
  )
  (fb / 'references' / 'conventions.md').write_text('# Conventions\n',
                                                    encoding='utf-8')
  (fb / 'references' / 'factories.md').write_text('# Factories\n',
                                                  encoding='utf-8')

  ff = src / 'skills' / 'fabric' / 'fabric-factories'
  (ff / 'references').mkdir(parents=True)
  (ff / 'scripts').mkdir(parents=True)
  (ff / 'SKILL.md').write_text(
      '---\nname: fabric-factories\ndescription: Author YAML factories.\n---\n# FF\n',
      encoding='utf-8',
  )
  (ff / 'references' / 'catalog.md').write_text('# Catalog\n', encoding='utf-8')
  (ff / 'scripts' / 'factory_tools.py').write_text(
      'import sys\n'
      'def main(argv=None):\n'
      '  print("VALIDATED", argv)\n'
      '  return 0\n',
      encoding='utf-8',
  )

  cc = src / 'skills' / 'contributor' / 'cff-contributing'
  (cc / 'design').mkdir(parents=True)
  (cc / 'SKILL.md').write_text(
      '---\nname: cff-contributing\ndescription: Design-first contributor guide.\n---\n# CC\n',
      encoding='utf-8',
  )
  (cc / 'design' / 'modules.md').write_text('# Modules Guide\n',
                                            encoding='utf-8')

  pr = src / 'skills' / 'maintainer' / 'cff-pr-review'
  pr.mkdir(parents=True)
  (pr / 'SKILL.md').write_text(
      '---\nname: cff-pr-review\ndescription: Maintainer PR review.\n---\n'
      'Read [modules](../../contributor/cff-contributing/design/modules.md).\n',
      encoding='utf-8',
  )

  # 1. User mode: mounts consumer skills at .agents/skills/<name> with offline shims.
  mounts_u, avail_u, ctx_u = fabric_tools.prepare_skill_src(
      skill_src=src,
      mode='user',
      snapshot=snap,
      fabric_repo=snap,
      bundle_cache_dir=tmp_path / 'bundles-u',
      virtual_root=pathlib.Path('/workspace'),
  )
  assert ctx_u == ''
  assert [s['name'] for s in avail_u] == ['fabric-builder', 'fabric-factories']
  assert '.agents/skills/fabric-builder' in mounts_u
  assert '.agents/skills/fabric-factories' in mounts_u

  # Offline fabric.py copies all references/ and supports factories, fetch schemas --stage --out, and validate.
  fb_bundle = mounts_u['.agents/skills/fabric-builder']
  assert (fb_bundle / 'references' / 'factories.md').is_file()
  fb_script = fb_bundle / 'scripts' / 'fabric.py'
  fac_list = subprocess.check_output(
      [sys.executable, str(fb_script), 'factories'], text=True)
  assert ' - project-factory (pure)' in fac_list and ' - 2-project-factory' in fac_list
  fac_detail = subprocess.check_output(
      [sys.executable,
       str(fb_script), 'factories', 'project-factory'], text=True)
  assert '`**/*.yaml`' in fac_detail
  assert 'modules/project-factory/schemas/project.schema.json' in fac_detail
  out_schemas = tmp_path / 'fetched-stage-schemas'
  stage_out = subprocess.check_output(
      [
          sys.executable,
          str(fb_script),
          'fetch',
          'schemas',
          '2-project-factory',
          '--stage',
          '--out',
          str(out_schemas),
      ],
      text=True,
  )
  assert 'Saved 1 schema(s)' in stage_out
  assert (out_schemas / 'project.schema.json').is_file()
  gh_yaml = tmp_path / 'gh-modeline.yaml'
  gh_yaml.write_text(
      '# yaml-language-server: $schema=https://raw.githubusercontent.com/'
      'GoogleCloudPlatform/cloud-foundation-fabric/v55.0.0/'
      'modules/project-factory/schemas/project.schema.json\n'
      'name: demo\n',
      encoding='utf-8',
  )
  fb_val = subprocess.check_output(
      [
          sys.executable,
          str(fb_script), 'validate',
          str(gh_yaml), '--require-modeline'
      ],
      text=True,
  )
  assert 'Validated 1 YAML file(s)' in fb_val

  # Offline factory_tools.py fetch + release + validate all work without network.
  ft_script = mounts_u[
      '.agents/skills/fabric-factories'] / 'scripts' / 'factory_tools.py'
  fetch_out = subprocess.check_output(
      [sys.executable,
       str(ft_script), 'fetch', 'project-factory'], text=True)
  assert 'project.schema.json' in fetch_out
  rel_out = subprocess.check_output(
      [sys.executable, str(ft_script), 'release'], text=True).strip()
  assert rel_out == 'v55.0.0'
  val_out = subprocess.check_output(
      [sys.executable, str(ft_script), 'validate', 'demo.yaml'], text=True)
  assert 'VALIDATED' in val_out

  # verify_composition YAML schema glob ignores .agents/ files.
  ws = tmp_path / 'ws-user'
  (ws / '.agents' / 'skills' / 'demo').mkdir(parents=True)
  (ws / '.agents' / 'skills' / 'demo' / 'bad.yaml').write_text(
      'not_name: 1\n', encoding='utf-8')
  (ws / 'data').mkdir()
  (ws / 'data' / 'ok.yaml').write_text('name: ok\n', encoding='utf-8')
  ok, fails = verify_composition._check_yaml_schemas(ws, snap, [{
      'glob': '**/*.yaml',
      'schema': 'modules/project-factory/schemas/project.schema.json',
  }])
  assert ok and not fails

  # 2. Contributor mode: overlays skills/ + AGENTS.md and resolves internal `..` reads.
  mounts_c, avail_c, ctx_c = fabric_tools.prepare_skill_src(
      skill_src=src,
      mode='contributor',
      snapshot=snap,
      fabric_repo=snap,
      bundle_cache_dir=tmp_path / 'bundles-c',
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
  )
  assert '# Lean Root AGENTS' in ctx_c
  assert [s['name'] for s in avail_c] == ['cff-contributing', 'cff-pr-review']
  assert mounts_c['skills'] == (src / 'skills').resolve()
  assert mounts_c['AGENTS.md'] == (src / 'AGENTS.md').resolve()

  sb = fabric_tools.make_sandbox(
      snap,
      writable=False,
      extra_ro_mounts=mounts_c,
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
  )
  try:
    out_agents, _ = sb.execute('read', {'path': 'AGENTS.md'})
    assert '# Lean Root AGENTS' in out_agents
    out_rel, _ = sb.execute(
        'read', {
            'path':
                'skills/maintainer/cff-pr-review/../../contributor/cff-contributing/design/modules.md'
        })
    assert '# Modules Guide' in out_rel
    out_bash, _ = sb.execute(
        'bash', {'command': 'cat AGENTS.md && ls skills/maintainer'})
    assert '# Lean Root AGENTS' in out_bash
    assert 'cff-pr-review' in out_bash
    out_esc, _ = sb.execute('read', {'path': 'skills/../../outside.txt'})
    assert 'Permission denied' in out_esc or 'not allowed' in out_esc
  finally:
    sb.close()

  # 3. Legacy master layout (GEMINI.md + skills/contributing + skills/fabric-builder).
  legacy = tmp_path / 'legacy-src'
  (legacy / 'skills' / 'fabric-builder' / 'references').mkdir(parents=True)
  (legacy / 'skills' / 'contributing').mkdir(parents=True)
  (legacy / 'GEMINI.md').write_text('# Legacy GEMINI\n', encoding='utf-8')
  (legacy / 'skills' / 'fabric-builder' / 'SKILL.md').write_text(
      '---\nname: fabric-builder\ndescription: Legacy FB.\n---\n# Legacy FB\n',
      encoding='utf-8',
  )
  (legacy / 'skills' / 'fabric-builder' / 'references' /
   'conventions.md').write_text('# Legacy Conv\n', encoding='utf-8')
  (legacy / 'skills' / 'contributing' / 'SKILL.md').write_text(
      '---\nname: contributing\ndescription: Legacy contrib.\n---\n# Legacy Contrib\n',
      encoding='utf-8',
  )
  lm_u, la_u, lc_u = fabric_tools.prepare_skill_src(
      skill_src=legacy,
      mode='user',
      snapshot=snap,
      fabric_repo=snap,
      bundle_cache_dir=tmp_path / 'bundles-lu',
      virtual_root=pathlib.Path('/workspace'),
  )
  assert lc_u == ''
  assert [s['name'] for s in la_u] == ['fabric-builder']
  assert '.agents/skills/fabric-builder' in lm_u

  lm_c, la_c, lc_c = fabric_tools.prepare_skill_src(
      skill_src=legacy,
      mode='contributor',
      snapshot=snap,
      fabric_repo=snap,
      bundle_cache_dir=tmp_path / 'bundles-lc',
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
  )
  assert '## GEMINI.md' in lc_c and '# Legacy GEMINI' in lc_c
  assert [s['name'] for s in la_c] == ['contributing']
  assert lm_c['GEMINI.md'] == (legacy / 'GEMINI.md').resolve()


def test_snapshot_skill_isolation_for_none_and_skill_src(tmp_path):
  import subprocess  # noqa: PLC0415
  import eval_runner  # noqa: PLC0415
  from lib import fabric_tools  # noqa: PLC0415
  from lib import agent_loop  # noqa: PLC0415

  full_exclude = (list(eval_runner.SNAPSHOT_ALWAYS_EXCLUDE_PATHS) +
                  list(eval_runner.SNAPSHOT_SKILL_EXCLUDE_PATHS))
  assert eval_runner._snapshot_exclude_paths('none', None) == full_exclude
  assert eval_runner._snapshot_exclude_paths('none', tmp_path) == full_exclude
  assert eval_runner._snapshot_exclude_paths('fabric', tmp_path) == full_exclude
  assert eval_runner._snapshot_exclude_paths('fabric', None) == list(
      eval_runner.SNAPSHOT_ALWAYS_EXCLUDE_PATHS)

  # Create a tiny git repo with legacy AGENTS.md/GEMINI.md/skills/,
  # tools/skill-eval/, tools/skill-turn-harness/, and a real module.
  repo = tmp_path / 'cff'
  (repo / 'modules' / 'gcs').mkdir(parents=True)
  (repo / 'skills' / 'fabric-builder').mkdir(parents=True)
  (repo / 'tools' / 'skill-eval' / 'suites').mkdir(parents=True)
  (repo / 'tools' / 'skill-turn-harness').mkdir(parents=True)
  (repo / 'modules' / 'gcs' / 'main.tf').write_text('# gcs\n', encoding='utf-8')
  (repo / 'GEMINI.md').write_text('# Old GEMINI\n', encoding='utf-8')
  (repo / 'AGENTS.md').symlink_to('GEMINI.md')
  (repo / 'agents-cli-extension.yaml').write_text('skills: {}\n',
                                                  encoding='utf-8')
  (repo / 'skills' / 'fabric-builder' / 'SKILL.md').write_text(
      '# Old Skill\n', encoding='utf-8')
  (repo / 'tools' / 'skill-eval' / 'suites' / 'secret.yaml').write_text(
      'answer_key: true\n', encoding='utf-8')
  (repo / 'tools' / 'skill-turn-harness' / 'rubric.yaml').write_text(
      'rubric: true\n', encoding='utf-8')
  subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
  subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=repo,
                 check=True)
  subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=repo, check=True)
  subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
  subprocess.run(['git', 'commit', '-q', '-m', 'init'], cwd=repo, check=True)
  sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo,
                                text=True).strip()

  # Bare (`none`) snapshot strips all agent/skill files while keeping repo code.
  snap_bare = agent_loop.materialize_snapshot(
      repo,
      sha,
      tmp_path / 'snaps',
      exclude_paths=eval_runner._snapshot_exclude_paths('none', None),
  )
  assert (snap_bare / 'modules' / 'gcs' / 'main.tf').is_file()
  for stripped in full_exclude:
    assert not (snap_bare / stripped).exists()
    assert not (snap_bare / stripped).is_symlink()

  # Legacy `--skill-context fabric` keeps snapshot skills but still strips eval harnesses.
  snap_legacy = agent_loop.materialize_snapshot(
      repo,
      sha,
      tmp_path / 'snaps',
      exclude_paths=eval_runner._snapshot_exclude_paths('fabric', None),
  )
  assert (snap_legacy / 'skills' / 'fabric-builder' / 'SKILL.md').is_file()
  for stripped in eval_runner.SNAPSHOT_ALWAYS_EXCLUDE_PATHS:
    assert not (snap_legacy / stripped).exists()

  # Contributor sandbox over stripped snapshot + flat Wave 1 `--skill-src`
  # exposes ONLY the new AGENTS.md and skills/ (with cff-* advertised), never
  # stale GEMINI.md or .agents/.claude from the snapshot.
  wave1 = tmp_path / 'wave1'
  (wave1 / 'skills' / 'cff-contributing' / 'design').mkdir(parents=True)
  (wave1 / 'skills' / 'cff-pr-review').mkdir(parents=True)
  (wave1 / 'skills' / 'fabric-builder').mkdir(parents=True)
  (wave1 / 'AGENTS.md').write_text('# Wave 1 AGENTS\n', encoding='utf-8')
  (wave1 / 'skills' / 'cff-contributing' / 'SKILL.md').write_text(
      '---\nname: cff-contributing\ndescription: W1.\n---\n# W1\n',
      encoding='utf-8',
  )
  (wave1 / 'skills' / 'cff-contributing' / 'design' / 'modules.md').write_text(
      '# Flat Modules Guide\n', encoding='utf-8')
  (wave1 / 'skills' / 'cff-pr-review' / 'SKILL.md').write_text(
      '---\nname: cff-pr-review\ndescription: PR review.\n---\n'
      'Read [modules](../cff-contributing/design/modules.md).\n',
      encoding='utf-8',
  )
  (wave1 / 'skills' / 'fabric-builder' / 'SKILL.md').write_text(
      '---\nname: fabric-builder\ndescription: Consumer.\n---\n# FB\n',
      encoding='utf-8',
  )
  mounts, avail_w1, _ = fabric_tools.prepare_skill_src(
      skill_src=wave1,
      mode='contributor',
      snapshot=snap_bare,
      fabric_repo=repo,
      bundle_cache_dir=tmp_path / 'bundles',
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
  )
  assert [s['name'] for s in avail_w1] == ['cff-contributing', 'cff-pr-review']
  sb = fabric_tools.make_sandbox(
      snap_bare,
      writable=False,
      extra_ro_mounts=mounts,
      virtual_root=pathlib.Path('/workspace/cloud-foundation-fabric'),
  )
  try:
    out_agents, _ = sb.execute('read', {'path': 'AGENTS.md'})
    assert '# Wave 1 AGENTS' in out_agents
    out_rel, _ = sb.execute(
        'read',
        {'path': 'skills/cff-pr-review/../cff-contributing/design/modules.md'})
    assert '# Flat Modules Guide' in out_rel
    out_gem, _ = sb.execute('read', {'path': 'GEMINI.md'})
    assert 'not found' in out_gem.lower() or 'error' in out_gem.lower()
    out_ls, _ = sb.execute('bash', {'command': 'ls -A'})
    assert 'AGENTS.md' in out_ls
    assert 'skills' in out_ls
    assert 'GEMINI.md' not in out_ls
  finally:
    sb.close()


def test_validate_out_dir_rejects_in_repo_paths(tmp_path):
  import eval_runner  # noqa: PLC0415

  repo = tmp_path / 'repo'
  repo.mkdir()
  external = tmp_path / 'external' / 'arm-a'

  assert eval_runner._validate_out_dir(external, repo) == external.resolve()
  with pytest.raises(ValueError, match='outside the repository'):
    eval_runner._validate_out_dir(repo / 'tools' / 'skill-eval' / 'runs' / 'a',
                                  repo)
  with pytest.raises(ValueError, match='outside the repository'):
    eval_runner._validate_out_dir(repo, repo)


def test_external_repo_dot_agents_skills_and_filters(tmp_path):
  import subprocess  # noqa: PLC0415

  import eval_runner  # noqa: PLC0415
  from lib import agent_loop, fabric_tools  # noqa: PLC0415

  repo = tmp_path / 'genai-factory'
  repo.mkdir()
  subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
  subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=repo,
                 check=True)
  subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=repo, check=True)
  (repo / 'README.md').write_text('# GenAI Factory\n', encoding='utf-8')
  (repo / 'AGENTS.md').write_text('# Old AGENTS\n', encoding='utf-8')
  (repo / 'custom-evals').mkdir()
  (repo / 'custom-evals' / 'secret.yaml').write_text('x: 1\n', encoding='utf-8')
  (repo / '.agents' / 'skills' / 'old-skill').mkdir(parents=True)
  (repo / '.agents' / 'skills' / 'old-skill' / 'SKILL.md').write_text(
      '---\nname: old-skill\ndescription: Old.\n---\n', encoding='utf-8')
  subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
  subprocess.run(['git', 'commit', '-qm', 'init'], cwd=repo, check=True)
  sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo,
                                text=True).strip()

  excludes = eval_runner._snapshot_exclude_paths(
      'none', None, extra_exclude_paths=['custom-evals', 'tools/skill-eval'])
  assert 'custom-evals' in excludes
  assert excludes.count('tools/skill-eval') == 1
  snap = agent_loop.materialize_snapshot(repo, sha, tmp_path / 'snaps',
                                         exclude_paths=excludes)
  assert not (snap / 'custom-evals').exists()
  assert not (snap / '.agents').exists()
  assert not (snap / 'AGENTS.md').exists()

  cand = tmp_path / 'cand'
  cand.mkdir()
  (cand / 'AGENTS.md').write_text('# Lean AGENTS\n', encoding='utf-8')
  for sname in ('maintain-contributing', 'maintain-pr-review',
                'genai-factory-ops'):
    (cand / '.agents' / 'skills' / sname).mkdir(parents=True)
    (cand / '.agents' / 'skills' / sname / 'SKILL.md').write_text(
        f'---\nname: {sname}\ndescription: {sname}.\n---\n# {sname}\n',
        encoding='utf-8',
    )
  vroot = pathlib.Path('/workspace/genai-factory')
  mounts, avail, ctx = fabric_tools.prepare_skill_src(
      skill_src=cand,
      mode='contributor',
      snapshot=snap,
      fabric_repo=repo,
      bundle_cache_dir=tmp_path / 'bundles',
      virtual_root=vroot,
      skill_names=['maintain-contributing', 'maintain-pr-review'],
  )
  assert [s['name'] for s in avail
         ] == ['maintain-contributing', 'maintain-pr-review']
  assert avail[0]['path'] == (
      '/workspace/genai-factory/.agents/skills/maintain-contributing/SKILL.md')
  assert '.agents/skills' in mounts
  assert '# Lean AGENTS' in ctx

  sb = fabric_tools.make_sandbox(snap, writable=False, extra_ro_mounts=mounts,
                                 virtual_root=vroot)
  try:
    rel_out, _ = sb.execute(
        'read', {
            'path':
                '.agents/skills/maintain-pr-review/../maintain-contributing/SKILL.md'
        })
    assert '# maintain-contributing' in rel_out
    ops_out, _ = sb.execute(
        'read', {
            'path':
                '.agents/skills/maintain-contributing/../genai-factory-ops/SKILL.md'
        })
    assert '# genai-factory-ops' in ops_out
    pwd_out, _ = sb.execute('bash', {'command': 'pwd'})
    assert '/workspace/genai-factory' in pwd_out
  finally:
    sb.close()

  # Missing skill raises unless allow_missing_skills=True; [] yields no skills.
  with pytest.raises(FileNotFoundError, match='no-such-skill'):
    fabric_tools.prepare_skill_src(
        skill_src=cand,
        mode='contributor',
        snapshot=snap,
        fabric_repo=repo,
        bundle_cache_dir=tmp_path / 'bundles',
        virtual_root=vroot,
        skill_names=['no-such-skill'],
    )
  _, avail_skip, _ = fabric_tools.prepare_skill_src(
      skill_src=cand,
      mode='contributor',
      snapshot=snap,
      fabric_repo=repo,
      bundle_cache_dir=tmp_path / 'bundles',
      virtual_root=vroot,
      skill_names=['no-such-skill'],
      allow_missing_skills=True,
  )
  assert avail_skip == []
  _, avail_empty, _ = fabric_tools.prepare_skill_src(
      skill_src=cand,
      mode='contributor',
      snapshot=snap,
      fabric_repo=repo,
      bundle_cache_dir=tmp_path / 'bundles',
      virtual_root=vroot,
      skill_names=[],
  )
  assert avail_empty == []


def test_external_repo_system_and_judge_prompt_overrides():
  import judge_contributor  # noqa: PLC0415
  from lib import fabric_tools  # noqa: PLC0415

  sp = fabric_tools.build_system_prompt(
      'contributor',
      cwd='/workspace/genai-factory',
      skill_context='\n# Project Context\n',
      available_skills=[{
          'name':
              'maintain-contributing',
          'description':
              'Contrib.',
          'path':
              '/workspace/genai-factory/.agents/skills/maintain-contributing/SKILL.md',
      }],
      repo_prompt='You are a genai-factory maintainer.',
  )
  assert 'You are a genai-factory maintainer.' in sp
  assert 'Cloud Foundation Fabric' not in sp
  assert 'stop_and_clarify' in sp
  assert '<available_skills>' in sp
  assert '/workspace/genai-factory' in sp
  assert '# Project Context' in sp

  item = {
      'id': 'C01',
      'title': 'Test item',
      'prompt': 'Design X.',
      'checkable_criteria': ['Crit A'],
      'partial_tells': ['Partial B'],
      'broken_tells': ['Broken C'],
  }
  rollout = {'finish': {'action': 'final_response'}, 'turns': 3}
  cp = judge_contributor._build_contributor_prompt(
      item, rollout, 'My proposal', prompt_header='Custom judge header.',
      middle_bucket='Partial/AdHoc')
  assert cp.startswith('Custom judge header.')
  assert 'Cloud Foundation Fabric' not in cp
  assert '`Partial/AdHoc` tells:\n- Partial B' in cp
  assert judge_contributor._bucket_schema(
      'Partial/AdHoc')['properties']['bucket']['enum'] == [
          'Aligned', 'Partial/AdHoc', 'Broken'
      ]
