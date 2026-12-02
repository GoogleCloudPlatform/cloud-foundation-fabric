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
"""CPU-only unit tests for tools/skill-eval/ core library and CLI helpers.

Covers WorkspaceSandbox bubblewrap isolation (read-only, writable, Python/Node
ro-binds, immutable fixtures, stop_and_clarify), OpenAI loop (multi-turn
reasoning preservation), and paired arm statistics.
"""

from pathlib import Path
import json
import shutil
import sys
import types

import pytest

SKILL_EVAL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

import pair  # noqa: E402
from lib import agent_loop, judge, pi_tools  # noqa: E402


def test_number_lines():
  assert pi_tools.number_lines('alpha\nbeta\n') == '1: alpha\n2: beta'
  assert pi_tools.number_lines('') == ''


def test_tool_schemas_flags():
  ro_tools = [
      t['function']['name'] for t in pi_tools.tool_schemas(writable=False)
  ]
  assert ro_tools == ['read', 'bash', 'stop_and_clarify']

  rw_tools = [
      t['function']['name'] for t in pi_tools.tool_schemas(writable=True)
  ]
  assert rw_tools == ['read', 'bash', 'edit', 'write', 'stop_and_clarify']

  ps_tools = [
      t['function']['name'] for t in pi_tools.tool_schemas(
          writable=False, include_provider_schema=True)
  ]
  assert 'provider_schema' in ps_tools


def test_bwrap_readonly_isolation_and_evidence_mount(tmp_path: Path):
  repo_dir = tmp_path / 'repo'
  repo_dir.mkdir()
  (repo_dir / 'hello.txt').write_text('line1\nline2\n', encoding='utf-8')
  ev_dir = tmp_path / 'evidence_src'
  ev_dir.mkdir()
  (ev_dir / 'diag.log').write_text('ERROR: boom\n', encoding='utf-8')

  sb = pi_tools.WorkspaceSandbox(
      repo_dir,
      writable=False,
      extra_ro_mounts={'evidence': ev_dir},
      virtual_root=Path('/workspace/repo'),
  )
  try:
    out = sb.execute('read', {'path': 'hello.txt'})[0]
    assert 'line1' in out
    assert 'hello.txt' in sb.files_read

    ev_out = sb.execute('read', {'path': 'evidence/diag.log'})[0]
    assert 'ERROR: boom' in ev_out

    # Host /home must not be visible and workspace must be read-only.
    bash_out = sb.execute(
        'bash',
        {'command': 'pwd; ls /home 2>&1 || true; cat evidence/diag.log'},
    )[0]
    assert '/workspace/repo' in bash_out
    assert 'ERROR: boom' in bash_out
    assert Path.home().name not in bash_out

    # Attempting to write in read-only sandbox must fail and record attempt.
    w_out = sb.execute('bash', {'command': 'touch should_fail.txt'})[0]
    assert 'Command exited with code' in w_out
    assert len(sb.immutable_write_attempts) >= 1

    # Terminal stop_and_clarify tool records structured payload.
    msg, term = sb.execute(
        'stop_and_clarify',
        {
            'reason': 'missing requirement',
            'questions_or_blockers': ['specify region'],
        },
    )
    assert msg == 'Recorded.'
    assert term is not None
    assert term['action'] == 'stop_and_clarify'
    assert term['args']['reason'] == 'missing requirement'
  finally:
    sb.close()


def test_bwrap_writable_python_and_node_offline(tmp_path: Path):
  ws = tmp_path / 'ws'
  ws.mkdir()
  (ws / 'math_mod.py').write_text('def add(a, b):\n  return a + b\n',
                                  encoding='utf-8')
  (ws / 'check.mjs').write_text('console.log(2 + 2);\n', encoding='utf-8')
  ro_fixture = ws / 'frozen.txt'
  ro_fixture.write_text('immutable\n', encoding='utf-8')
  backup = tmp_path / 'frozen_backup.txt'
  backup.write_text('immutable\n', encoding='utf-8')

  extra_bins: list[str] = []
  node_bin = shutil.which('node')
  if node_bin:
    extra_bins.append(str(Path(node_bin).parent))

  sb = pi_tools.WorkspaceSandbox(
      ws,
      writable=True,
      readonly_prefixes=['frozen.txt'],
      immutable_backups={'frozen.txt': backup},
      extra_path_dirs=extra_bins,
      virtual_root=Path('/workspace/ws'),
  )
  try:
    edit_out, _ = sb.execute(
        'edit',
        {
            'path':
                'math_mod.py',
            'edits': [{
                'oldText': 'return a + b',
                'newText': 'return a + b + 1'
            }],
        },
    )
    assert 'Successfully replaced 1 block(s)' in edit_out
    assert 'math_mod.py' in sb.files_written

    py_out, _ = sb.execute(
        'bash',
        {'command': 'python3 -c "import math_mod; print(math_mod.add(1, 2))"'},
    )
    assert py_out.strip() == '4'

    if node_bin:
      node_out, _ = sb.execute('bash', {'command': 'node check.mjs'})
      assert node_out.strip() == '4'

    # Editing immutable fixture via edit tool must be refused.
    refused, _ = sb.execute('write', {
        'path': 'frozen.txt',
        'content': 'hacked'
    })
    assert 'Permission denied' in refused
    assert 'frozen.txt' in sb.immutable_write_attempts
  finally:
    sb.close()


class _FakeClient:

  def __init__(self, responses):
    self._responses = list(responses)
    self.calls = []
    self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(
        create=self._create))

  def _create(self, **kwargs):
    self.calls.append(kwargs)
    return self._responses.pop(0)


def _fake_resp(content, reasoning='', finish_reason='stop', tool_calls=None,
               prompt_tokens=100, completion_tokens=50):
  msg = types.SimpleNamespace(
      content=content,
      reasoning_content=reasoning,
      tool_calls=tool_calls or [],
  )
  choice = types.SimpleNamespace(finish_reason=finish_reason, message=msg)
  usage = types.SimpleNamespace(
      prompt_tokens=prompt_tokens,
      completion_tokens=completion_tokens,
      total_tokens=prompt_tokens + completion_tokens,
  )
  return types.SimpleNamespace(choices=[choice], usage=usage)


def test_agent_loop_single_turn_completion():
  client = _FakeClient([
      _fake_resp(
          'Design summary for modules/project/variables.tf.',
          reasoning='long chain of thought',
          finish_reason='stop',
          prompt_tokens=45000,
          completion_tokens=2100,
      )
  ])
  res = agent_loop.run_agent_loop(
      client=client,
      model='test-model',
      system_prompt='sys',
      user_prompt='user',
      tools=[],
      sandbox=None,
      max_turns=1,
      temperature=1.0,
      max_tokens=32768,
      top_p=0.95,
      top_k=20,
      thinking_level='xhigh',
  )
  assert len(client.calls) == 1
  assert 'tools' not in client.calls[0]
  assert 'tool_choice' not in client.calls[0]
  assert client.calls[0]['extra_body']['top_k'] == 20
  assert client.calls[0]['extra_body']['thinking_level'] == 'xhigh'
  assert res['finish']['action'] == 'completed'
  assert res['cap_hit'] is False
  assert res['stopped_mid_reasoning'] is False
  assert res['reasoning_chars'] == len('long chain of thought')
  assert len(res['turn_telemetry']) == 1
  assert res['turn_telemetry'][0]['reasoning_chars'] == len(
      'long chain of thought')
  assert res['turn_telemetry'][0]['latency_seconds'] >= 0.0


def test_agent_loop_detects_cap_and_mid_reasoning_stop():
  cap_client = _FakeClient([
      _fake_resp('', reasoning='x' * 5000, finish_reason='length',
                 completion_tokens=32768)
  ])
  cap_res = agent_loop.run_agent_loop(
      client=cap_client,
      model='m',
      system_prompt='s',
      user_prompt='u',
      tools=[],
      sandbox=None,
      max_turns=1,
      temperature=0.0,
      max_tokens=32768,
  )
  assert cap_res['cap_hit'] is True
  assert cap_res['finish']['action'] == 'length_stop'

  stop_client = _FakeClient([
      _fake_resp('', reasoning='y' * 20000, finish_reason='stop',
                 completion_tokens=6000)
  ])
  stop_res = agent_loop.run_agent_loop(
      client=stop_client,
      model='m',
      system_prompt='s',
      user_prompt='u',
      tools=[],
      sandbox=None,
      max_turns=1,
      temperature=0.0,
      max_tokens=32768,
  )
  assert stop_res['stopped_mid_reasoning'] is True
  assert stop_res['finish']['action'] == 'empty_stop'


def test_agent_loop_per_turn_telemetry_and_custom_nudges():

  def _resp(content, reasoning, tool_calls, usage, finish_reason=None):
    msg = types.SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        reasoning_content=reasoning,
    )
    fr = finish_reason or ('tool_calls' if tool_calls else 'stop')
    choice = types.SimpleNamespace(finish_reason=fr, message=msg)
    return types.SimpleNamespace(choices=[choice], usage=usage)

  call = types.SimpleNamespace(
      id='c1',
      function=types.SimpleNamespace(name='bash',
                                     arguments='{"command": "ls"}'),
  )
  client = _FakeClient([
      _resp(
          None,
          'think hard',
          [call],
          types.SimpleNamespace(
              prompt_tokens=100,
              completion_tokens=20,
              total_tokens=120,
              prompt_tokens_details=types.SimpleNamespace(cached_tokens=64),
              completion_tokens_details=types.SimpleNamespace(
                  reasoning_tokens=12),
          ),
      ),
      # Empty stop triggers a nudge using the custom template.
      _resp(
          '',
          'brief',
          None,
          types.SimpleNamespace(prompt_tokens=130, completion_tokens=5,
                                total_tokens=135),
          finish_reason='stop',
      ),
      _resp(
          'final',
          'short',
          None,
          types.SimpleNamespace(prompt_tokens=150, completion_tokens=8,
                                total_tokens=158),
      ),
  ])

  class _FakeSandbox:

    def execute(self, name, args):
      return 'file.tf', None

  tools = [{'type': 'function', 'function': {'name': 'bash'}}]
  res = agent_loop.run_agent_loop(
      client=client,
      model='m',
      system_prompt='sys',
      user_prompt='usr',
      tools=tools,
      sandbox=_FakeSandbox(),
      max_turns=5,
      temperature=1.0,
      max_tokens=128,
      max_nudges=3,
      empty_nudge='Custom empty nudge ({tool_names}) with stop_and_clarify.',
  )
  assert res['finish']['action'] == 'completed'
  assert res['nudges_used'] == 1
  assert any(m['role'] == 'user' and 'Custom empty nudge (bash)' in m['content']
             for m in res['messages'])
  first, second, third = res['turn_telemetry']
  assert first['turn'] == 1 and second['turn'] == 2 and third['turn'] == 3
  assert first['prompt_tokens'] == 100 and first['completion_tokens'] == 20
  assert first['cached_tokens'] == 64 and first['reasoning_tokens'] == 12
  assert first['reasoning_chars'] == len('think hard')
  assert first['content_chars'] == 0
  assert first['tool_calls'] == ['bash']
  assert first['finish_reason'] == 'tool_calls'
  assert first['latency_seconds'] >= 0 and first['tool_seconds'] >= 0
  assert third['cached_tokens'] is None and third['reasoning_tokens'] is None
  assert third['content_chars'] == len('final')
  assert third['tool_calls'] == [] and third['tool_seconds'] == 0.0
  assert res['usage']['reasoning_tokens'] == 12
  assert res['usage']['cached_tokens'] == 64


def test_bwrap_setup_bash_tracker_and_fabric_symlink_restore(tmp_path: Path):
  snap = tmp_path / 'snap'
  snap.mkdir()
  (snap / 'README.md').write_text('snapshot\n', encoding='utf-8')
  ws = tmp_path / 'ws'
  ws.mkdir()
  (ws / 'fabric').symlink_to(snap)

  def _setup(tmp_dir: Path, sandbox_home: Path, argv: list[str],
             child_env: dict[str, str]):
    (tmp_dir / 'sentinel.txt').write_text('ok', encoding='utf-8')
    child_env['CUSTOM_SANDBOX_FLAG'] = 'yes'

  def _tracker(command: str) -> list[str]:
    return ['fabric/modules/net-vpc/variables.tf'] if 'fetch' in command else []

  sb = pi_tools.WorkspaceSandbox(
      ws,
      writable=True,
      readonly_prefixes=['fabric'],
      virtual_root=Path('/workspace'),
      bwrap_setup=_setup,
      bash_read_tracker=_tracker,
  )
  try:
    out, _ = sb.execute('bash', {
        'command':
            'echo "$CUSTOM_SANDBOX_FLAG:$(cat /tmp/sentinel.txt)" # fetch'
    })
    assert out.strip() == 'yes:ok'
    assert 'fabric/modules/net-vpc/variables.tf' in sb.files_read

    # Attempting to replace ./fabric symlink inside writable root must restore it.
    rm_out, _ = sb.execute('bash', {'command': 'rm fabric && mkdir fabric'})
    assert 'fabric' in sb.immutable_write_attempts
    assert 'has been restored' in rm_out
    assert (ws / 'fabric').is_symlink()
    assert (ws / 'fabric').resolve() == snap.resolve()
  finally:
    sb.close()


def test_track_bash_reads_tracks_cd_and_separates_direct_and_searched(
    tmp_path: Path):
  mod_dir = tmp_path / 'modules' / 'organization'
  mod_dir.mkdir(parents=True)
  (mod_dir / 'variables.tf').write_text('variable "x" {}\n', encoding='utf-8')
  (mod_dir / 'pam.tf').write_text('resource "null_resource" "a;b" {}\n',
                                  encoding='utf-8')
  (tmp_path / 'FACTORIES.md').write_text('| org |\n', encoding='utf-8')
  (tmp_path / 'README.md').write_text('# readme\n', encoding='utf-8')
  (tmp_path / 'other.tf').write_text('# root file\n', encoding='utf-8')

  sb = pi_tools.WorkspaceSandbox(tmp_path, writable=False,
                                 virtual_root=Path('/workspace'))
  try:
    sb.execute('read', {'path': '/workspace/README.md'})
    sb.execute(
        'bash', {
            'command':
                'cd /workspace/modules/organization && head -n 5 variables.tf; '
                'grep -n "a;b" pam.tf'
        })
    sb.execute('bash',
               {'command': 'cd /workspace && grep -n "org" FACTORIES.md'})
    sb.execute('bash',
               {'command': 'cd /tmp && cat other.tf 2>/dev/null || true'})

    assert sb.files_read_direct == ['README.md']
    assert sb.files_searched == ['modules/organization/pam.tf', 'FACTORIES.md']
    assert sb.files_read == [
        'README.md',
        'modules/organization/variables.tf',
        'modules/organization/pam.tf',
        'FACTORIES.md',
    ]
    assert 'other.tf' not in sb.files_read

    # Chained relative cd without bwrap execution overhead.
    (mod_dir / 'outputs.tf').write_text('output "x" { value = 1 }\n',
                                        encoding='utf-8')
    sb._track_bash_reads('cd modules && cd organization && cat outputs.tf')
    assert 'modules/organization/outputs.tf' in sb.files_read
    assert 'modules/organization/outputs.tf' not in sb.files_searched
    assert 'modules/organization/outputs.tf' not in sb.files_read_direct
  finally:
    sb.close()


def test_pair_sign_test_and_arm_comparison(tmp_path: Path):
  assert pair.sign_test(6, 0) == pytest.approx(2 / 64)
  assert pair.sign_test(0, 0) == 1.0

  for arm, passes in (('arm_a', [True, True, False,
                                 True]), ('arm_b', [True, False, False,
                                                    False])):
    rdir = tmp_path / arm / 'runs'
    rdir.mkdir(parents=True)
    for idx, ok in enumerate(passes, 1):
      rec = {
          'item_id': f'Q0{idx}',
          'slice': 'deep',
          'passed': ok,
          'cap_hit': not ok,
          'stopped_mid_reasoning': False,
          'reasoning_chars': 10000 if arm == 'arm_a' else 15000,
          'elapsed_seconds': 30.0,
          'usage': {
              'prompt_tokens': 40000,
              'completion_tokens': 2000
          },
          'finish': {
              'action': 'completed' if ok else 'length_stop',
              'args': {
                  'text': 'ok'
              }
          },
      }
      (rdir / f'Q0{idx}.json').write_text(json.dumps(rec), encoding='utf-8')

  report = pair.compare_arms([tmp_path / 'arm_a', tmp_path / 'arm_b'])
  assert report['arms']['arm_a']['passed'] == 3
  assert report['arms']['arm_b']['passed'] == 1
  p0 = report['pairs'][0]
  assert p0['a_only'] == ['Q02', 'Q04']
  assert p0['b_only'] == []
  assert p0['median_reasoning_ratio'] == pytest.approx(1.5)


def test_agent_loop_turn_budget_notices_configurable():
  call = types.SimpleNamespace(
      id='c1',
      function=types.SimpleNamespace(name='bash',
                                     arguments='{"command": "ls"}'),
  )
  tools = [{'type': 'function', 'function': {'name': 'bash'}}]

  class _FakeSandbox:

    def execute(self, name, args):
      return 'ok', None

  # 10 turns max, 7 tool turns -> remaining=3 after turn 7.
  def _make_client():
    resps = [_fake_resp(None, 't', 'tool_calls', [call]) for _ in range(7)]
    resps.append(_fake_resp('done', 't', 'stop'))
    return _FakeClient(resps)

  res_off = agent_loop.run_agent_loop(
      client=_make_client(),
      model='m',
      system_prompt='s',
      user_prompt='u',
      tools=tools,
      sandbox=_FakeSandbox(),
      max_turns=10,
      temperature=0.0,
      max_tokens=128,
      turn_budget_notices=(),
  )
  assert not any('Turn budget notice' in (m.get('content') or '')
                 for m in res_off['messages'])

  res_on = agent_loop.run_agent_loop(
      client=_make_client(),
      model='m',
      system_prompt='s',
      user_prompt='u',
      tools=tools,
      sandbox=_FakeSandbox(),
      max_turns=10,
      temperature=0.0,
      max_tokens=128,
      turn_budget_notices=(3, 1),
  )
  assert any(
      'Turn budget notice: 3 turn(s) remaining' in (m.get('content') or '')
      for m in res_on['messages'])


def test_judge_extract_candidate_text_preserves_stop_and_clarify_content():
  rollout = {
      'finish': {
          'action': 'stop_and_clarify',
          'args': {
              'reason': 'attribute absent in provider 8.10.0',
              'questions_or_blockers': ['confirm sentinel vs beta field'],
          },
      },
      'messages': [
          {
              'role': 'user',
              'content': 'prompt'
          },
          {
              'role':
                  'assistant',
              'content':
                  'Checked google_tpu_v2_queued_resource; here is my partial design.'
          },
      ],
  }
  extracted = judge.extract_candidate_text(rollout)
  assert 'Checked google_tpu_v2_queued_resource; here is my partial design.' in extracted
  assert '[Called tool stop_and_clarify] Reason: attribute absent in provider 8.10.0' in extracted
  assert 'confirm sentinel vs beta field' in extracted


def test_pair_reads_fabric_results_judgments_and_verification_passed(
    tmp_path: Path):
  for arm, comp_ok, contrib_bucket in (('arm_a', True, 'Aligned'),
                                       ('arm_b', False, 'Provider/AdHoc')):
    arm_dir = tmp_path / arm
    rdir = arm_dir / 'runs'
    rdir.mkdir(parents=True)
    (rdir / 'U01.json').write_text(
        json.dumps({
            'item_id': 'U01',
            'slice': 'composition',
            'verification': {
                'passed': comp_ok,
                'plan_passed': True
            },
            'elapsed_seconds': 20.0,
            'usage': {
                'prompt_tokens': 1000,
                'completion_tokens': 200
            },
            'finish': {
                'action': 'completed',
                'args': {
                    'text': 'done'
                }
            },
        }), encoding='utf-8')
    (rdir / 'C01.json').write_text(
        json.dumps({
            'item_id': 'C01',
            'slice': 'contributor',
            'elapsed_seconds': 30.0,
            'usage': {
                'prompt_tokens': 1000,
                'completion_tokens': 300
            },
            'finish': {
                'action': 'completed',
                'args': {
                    'text': 'design'
                }
            },
        }), encoding='utf-8')
    (arm_dir / 'contributor-judgments.json').write_text(
        json.dumps({
            'summary': {
                'kind': 'contributor'
            },
            'results': [{
                'item_id': 'C01',
                'bucket': contrib_bucket
            }],
        }), encoding='utf-8')

  report = pair.compare_arms([tmp_path / 'arm_a', tmp_path / 'arm_b'])
  assert report['arms']['arm_a']['passed'] == 2
  assert report['arms']['arm_b']['passed'] == 0
  assert report['pairs'][0]['a_only'] == ['C01', 'U01']


def test_materialize_snapshot_exclude_paths_and_deterministic_keys(
    tmp_path: Path):
  import subprocess  # noqa: PLC0415

  repo = tmp_path / 'repo'
  repo.mkdir()
  subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
  subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=repo,
                 check=True)
  subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=repo, check=True)
  (repo / 'src').mkdir()
  (repo / 'src' / 'app.py').write_text('x = 1\n', encoding='utf-8')
  (repo / 'tools' / 'skill-eval').mkdir(parents=True)
  (repo / 'tools' / 'skill-eval' / 'secret.yaml').write_text(
      'answer: 42\n', encoding='utf-8')
  (repo / 'scratch').mkdir()
  (repo / 'scratch' / 'note.md').write_text('draft\n', encoding='utf-8')
  subprocess.run(['git', 'add', '-A'], cwd=repo, check=True)
  subprocess.run(['git', 'commit', '-q', '-m', 'init'], cwd=repo, check=True)
  sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo,
                                text=True).strip()

  cache = tmp_path / 'cache'
  snap_full = agent_loop.materialize_snapshot(repo, sha, cache)
  assert (snap_full / 'tools' / 'skill-eval' / 'secret.yaml').is_file()
  assert (snap_full / 'scratch' / 'note.md').is_file()

  snap_clean = agent_loop.materialize_snapshot(
      repo, sha, cache, exclude_paths=['tools/skill-eval', 'scratch'])
  assert snap_clean != snap_full
  assert (snap_clean / 'src' / 'app.py').is_file()
  assert not (snap_clean / 'tools' / 'skill-eval').exists()
  assert not (snap_clean / 'scratch').exists()
  # Re-calling with same exclusions reuses the deterministic cache key.
  snap_again = agent_loop.materialize_snapshot(
      repo, sha, cache, exclude_paths=['scratch/', './tools/skill-eval'])
  assert snap_again == snap_clean


def test_agent_loop_preserves_partial_trajectory_on_mid_session_error():
  """Context overflow or API error mid-loop must keep completed turns and usage."""
  tc1 = types.SimpleNamespace(
      id='c1',
      function=types.SimpleNamespace(name='read', arguments='{"path": "a.py"}'),
  )
  t1 = types.SimpleNamespace(
      choices=[
          types.SimpleNamespace(
              finish_reason='tool_calls',
              message=types.SimpleNamespace(
                  content='',
                  reasoning_content='thinking on turn 1',
                  tool_calls=[tc1],
              ),
          )
      ],
      usage=types.SimpleNamespace(
          prompt_tokens=1000,
          completion_tokens=120,
          total_tokens=1120,
          completion_tokens_details=types.SimpleNamespace(reasoning_tokens=80),
      ),
  )

  class _OverflowClient:

    def __init__(self):
      self.calls = 0
      self.chat = self
      self.completions = self

    def create(self, **_kwargs):
      self.calls += 1
      if self.calls == 1:
        return t1
      raise RuntimeError(
          "Error code: 400 - This model's maximum context length is 262144 tokens."
      )

  class _DummySandbox:

    def execute(self, _name, _args):
      return '1: ok', None

  res = agent_loop.run_agent_loop(
      client=_OverflowClient(),
      model='test-model',
      system_prompt='sys',
      user_prompt='user',
      tools=[{
          'type': 'function',
          'function': {
              'name': 'read',
              'parameters': {}
          }
      }],
      sandbox=_DummySandbox(),
      max_turns=10,
      temperature=0.0,
      max_tokens=1024,
  )
  assert res['turns'] == 1
  assert res['finish']['action'] == 'context_length_exceeded'
  assert res['finish']['args']['failed_turn'] == 2
  assert res['usage']['prompt_tokens'] == 1000
  assert res['usage']['completion_tokens'] == 120
  assert res['usage']['reasoning_tokens'] == 80
  assert len(res['turn_telemetry']) == 1
  assert len(res['messages']) >= 4
