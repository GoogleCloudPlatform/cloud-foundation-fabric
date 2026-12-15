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
"""Unit tests for the multi-turn skill-turn-harness."""

import asyncio
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
import types
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

from click.testing import CliRunner
import pytest
import yaml

HARNESS_DIR = Path(__file__).resolve().parents[1]
SKILL_EVAL_DIR = HARNESS_DIR.parent / 'skill-eval'
for p in (str(HARNESS_DIR), str(SKILL_EVAL_DIR)):
  if p not in sys.path:
    sys.path.insert(0, p)

import backends  # noqa: E402
import grader  # noqa: E402
import harness  # noqa: E402
import pair as eval_pair  # noqa: E402
import persona as persona_mod  # noqa: E402


class _FakeUsage:

  def __init__(self, prompt_tokens=100, completion_tokens=40):
    self.prompt_tokens = prompt_tokens
    self.completion_tokens = completion_tokens
    self.total_tokens = prompt_tokens + completion_tokens
    self.prompt_tokens_details = None
    self.completion_tokens_details = None


class _FakeFunction:

  def __init__(self, name, arguments):
    self.name = name
    self.arguments = arguments


class _FakeToolCall:

  def __init__(self, call_id, name, arguments):
    self.id = call_id
    self.function = _FakeFunction(name, arguments)


class _FakeMessage:

  def __init__(self, content=None, tool_calls=None, reasoning_content=''):
    self.content = content
    self.tool_calls = tool_calls or []
    self.reasoning_content = reasoning_content


class _FakeChoice:

  def __init__(self, message, finish_reason='stop'):
    self.message = message
    self.finish_reason = finish_reason


class _FakeResponse:

  def __init__(self, message, finish_reason='stop', prompt_tokens=100):
    self.choices = [_FakeChoice(message, finish_reason)]
    self.usage = _FakeUsage(prompt_tokens=prompt_tokens)


class _ScriptedOpenAIClient:
  """Fake OpenAI client returning a pre-scripted sequence of responses."""

  def __init__(self, responses):
    self._responses = list(responses)
    self.recorded_messages = []
    self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(
        create=self._create))

  def _create(self, **kwargs):
    self.recorded_messages.append(
        json.loads(json.dumps(kwargs.get('messages', []))))
    if not self._responses:
      raise RuntimeError('No more scripted fake responses')
    return self._responses.pop(0)


# --- Phase A: Helpers, Schema & Normalization ---


def test_parse_and_validate_env(monkeypatch):
  playbook = {'env': ['TEST_KEY']}
  monkeypatch.delenv('TEST_KEY', raising=False)
  with pytest.raises(ValueError,
                     match='Missing required environment variables: TEST_KEY'):
    harness.parse_and_validate_env(playbook)

  monkeypatch.setenv('TEST_KEY', '123')
  result = harness.parse_and_validate_env(playbook)
  assert result['TEST_KEY'] == '123'


def test_step_data_serialization():
  step = harness.StepData(
      step_index=0,
      user_input='hello',
      expected_outcome='greet back',
      skill_response='hi',
      parsed_eval={
          'passed': True,
          'reasoning': 'ok'
      },
      is_system_error=False,
  )
  d = asdict(step)
  assert d['step_index'] == 0
  assert d['parsed_eval']['passed'] is True


def test_load_env_file(tmp_path):
  env_file = tmp_path / '.env'
  env_file.write_text('FOO=bar\n# comment\nBAZ=qux=123\n', encoding='utf-8')
  harness.load_env_file(str(env_file))
  assert os.environ.get('FOO') == 'bar'
  assert os.environ.get('BAZ') == 'qux=123'


def test_markdown_logging(tmp_path):
  log_file = tmp_path / 'test_log.md'
  harness.init_markdown_log(str(log_file), 'Test Playbook')
  harness.log_step_to_markdown(
      md_log_path=str(log_file),
      step_index=0,
      user_input='input 1',
      expected_outcome='outcome 1',
      skill_response='response 1',
      parsed_eval={
          'passed': True,
          'reasoning': 'Good job'
      },
  )
  content = log_file.read_text(encoding='utf-8')
  assert '# Interaction Log: Test Playbook' in content
  assert '## Step 1' in content
  assert '✅ PASS: Good job' in content


def test_tool_call_alias_normalization():
  calls = [
      {
          'name': 'bash',
          'args': {
              'command': 'gcloud organizations add-iam-policy-binding 123'
          }
      },
      {
          'name': 'write',
          'args': {
              'path': 'output.txt',
              'content': 'Hello World'
          }
      },
  ]
  # Legacy Antigravity names match OpenAI tool calls.
  ok, failures = harness.check_tool_calls_contain(
      {
          'run_shell_command': ['gcloud organizations add-iam-policy-binding'],
          'edit_file': ['output.txt'],
      },
      calls,
  )
  assert ok and not failures

  # Canonical group names also match.
  ok2, failures2 = harness.check_tool_calls_contain(
      {
          'shell': ['gcloud organizations'],
          'write': ['output.txt'],
      },
      calls,
  )
  assert ok2 and not failures2


def test_all_repo_playbooks_validate_against_schema():
  for root in (HARNESS_DIR / 'playbooks', HARNESS_DIR / 'test' / 'fixtures'):
    for pb_file in harness.discover_playbooks(str(root)):
      pb = yaml.safe_load(pb_file.read_text(encoding='utf-8'))
      harness.validate_playbook(pb)


# --- Phase B: Backend-Agnostic Persona Driver ---


def test_persona_driver_openai_parses_fenced_json():
  fake_client = _ScriptedOpenAIClient([
      _FakeResponse(
          _FakeMessage(
              content='```json\n{"done": false, "stuck": false, '
              '"next_user_input": "Standard GCP", "note": "answered env"}\n```')
      )
  ])
  driver = persona_mod.PersonaDriver(
      backend='openai',
      model='test-model',
      base_url='http://127.0.0.1:8000/v1',
      client=fake_client,
  )
  dec = driver.next_turn(
      persona_context='Target is Standard GCP.',
      completion_hints=['Final wrap-up'],
      conversation_history=[{
          'user': 'Hi',
          'agent': 'Standard GCP or GCD?'
      }],
  )
  assert dec.done is False
  assert dec.stuck is False
  assert dec.next_user_input == 'Standard GCP'


def test_persona_driver_genai_step_gate():
  fake_genai = MagicMock()
  fake_resp = MagicMock()
  fake_resp.text = '{"passed": true, "reasoning": "Asked for env"}'
  fake_genai.models.generate_content.return_value = fake_resp

  fake_google = types.ModuleType('google')
  fake_genai_mod = types.ModuleType('google.genai')
  fake_types_mod = types.ModuleType('google.genai.types')
  fake_types_mod.GenerateContentConfig = lambda **kw: kw
  fake_genai_mod.types = fake_types_mod
  fake_google.genai = fake_genai_mod

  with patch.dict(
      sys.modules,
      {
          'google': fake_google,
          'google.genai': fake_genai_mod,
          'google.genai.types': fake_types_mod,
      },
  ):
    driver = persona_mod.PersonaDriver(
        backend='genai',
        model='gemini-2.5-flash',
        client=fake_genai,
    )
    gate = driver.check_scripted_step('Ask for target environment',
                                      'Choose Standard GCP or GCD.')
  assert gate.passed is True
  assert 'env' in gate.reasoning


# --- Phase C: OpenAI Multi-Turn Session + Real Offline bwrap Sandbox ---


def test_openai_session_multiturn_persistence_and_sandbox(tmp_path):
  skill_dir = tmp_path / 'my-skill'
  skill_dir.mkdir()
  (skill_dir / 'SKILL.md').write_text(
      '---\nname: my-skill\ndescription: Test process skill\n---\n# My Skill\n',
      encoding='utf-8',
  )
  ws = tmp_path / 'ws'
  ws.mkdir()

  fake_client = _ScriptedOpenAIClient([
      # User turn 1: agent reads SKILL.md, then asks user a question.
      _FakeResponse(
          _FakeMessage(
              content='',
              reasoning_content='Checking skill first.',
              tool_calls=[
                  _FakeToolCall(
                      'tc1',
                      'read',
                      json.dumps({'path': '.agents/skills/my-skill/SKILL.md'}),
                  )
              ],
          ),
          prompt_tokens=150,
      ),
      _FakeResponse(
          _FakeMessage(content='What filename should I create?'),
          prompt_tokens=220,
      ),
      # User turn 2: agent writes file and confirms.
      _FakeResponse(
          _FakeMessage(
              content='',
              tool_calls=[
                  _FakeToolCall(
                      'tc2',
                      'write',
                      json.dumps({
                          'path': 'out.txt',
                          'content': 'hello offline\n'
                      }),
                  )
              ],
          ),
          prompt_tokens=300,
      ),
      _FakeResponse(
          _FakeMessage(content='Created out.txt as requested.'),
          prompt_tokens=340,
      ),
  ])

  async def _run():
    session = backends.OpenAISession(
        workspace_dir=ws,
        model='local-test-model',
        base_url='http://127.0.0.1:8000/v1',
        skill_paths=[skill_dir],
        network='offline',
        client=fake_client,
    )
    async with session:
      r1 = await session.send('Start my-skill')
      r2 = await session.send('Create out.txt')
      rc, out = session.run_verifier_cmd('grep -q "hello offline" out.txt')
      return r1, r2, rc, out, session.context_tokens(), session.raw_messages()

  r1, r2, rc, _, ctx_tok, raw_msgs = asyncio.run(_run())
  assert 'filename' in r1.text
  assert r1.tool_calls[0]['name'] == 'read'
  assert 'Created out.txt' in r2.text
  assert (ws / 'out.txt').read_text(encoding='utf-8') == 'hello offline\n'
  assert rc == 0
  assert ctx_tok == 340
  # Second turn carried forward turn 1's messages (persistent conversation).
  assert len(fake_client.recorded_messages) == 4
  assert any(
      m.get('role') == 'user' and m.get('content') == 'Start my-skill'
      for m in fake_client.recorded_messages[2])
  assert '<available_skills>' in raw_msgs[0]['content']
  assert 'my-skill' in raw_msgs[0]['content']


# --- Phase D: Harness Orchestration, Grader & pair.py Compatibility ---


class _FakeAgentSession(backends.AgentSession):

  def __init__(self, replies, workspace_dir: Path):
    self._replies = list(replies)
    self._workspace_dir = workspace_dir
    self.sent_inputs = []

  async def send(self, user_input, on_event=None, timeout=None):
    self.sent_inputs.append(user_input)
    reply = self._replies.pop(0)
    if callable(reply):
      return reply(self._workspace_dir)
    return reply

  def run_verifier_cmd(self, command, timeout=180):
    import subprocess  # pylint: disable=import-outside-toplevel
    proc = subprocess.run(
        ['bash', '-c', command],
        cwd=str(self._workspace_dir),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return proc.returncode, proc.stdout or ''


def test_run_playbook_autonomous_with_offline_grader_and_pair(tmp_path):
  pb_file = tmp_path / 'demo.yaml'
  pb_file.write_text(
      yaml.safe_dump({
          'name': 'Demo Autonomous Process',
          'network': 'offline',
          'rubric': {
              'checkable_criteria': [
                  'Asked before writing.',
                  'Wrote result.txt cleanly.',
              ]
          },
          'persona': {
              'initial_user_input': 'Start demo',
              'context': 'Answer ok when asked.',
              'max_turns': 4,
              'success_criteria': {
                  'llm_checks': ['Confirmed file created'],
                  'files_exist': ['result.txt'],
                  'files_contain': {
                      'result.txt': ['done']
                  },
                  'tool_calls_contain': {
                      'shell': ['echo ok']
                  },
                  'verify_commands': ['test -s result.txt'],
              },
          },
      }),
      encoding='utf-8',
  )

  work_cwd = tmp_path / 'work'
  work_cwd.mkdir()

  def _turn2(ws: Path) -> backends.TurnResult:
    (ws / 'result.txt').write_text('done\n', encoding='utf-8')
    return backends.TurnResult(
        text='Confirmed: result.txt created.',
        tool_calls=[{
            'name': 'bash',
            'args': {
                'command': 'echo ok'
            }
        }],
        usage={
            'prompt_tokens': 120,
            'completion_tokens': 30,
            'total_tokens': 150,
            'cached_tokens': None,
            'reasoning_tokens': None,
        },
    )

  fake_session = _FakeAgentSession(
      [
          backends.TurnResult(text='Shall I proceed?'),
          _turn2,
      ],
      workspace_dir=work_cwd,
  )
  fake_persona_client = _ScriptedOpenAIClient([
      _FakeResponse(
          _FakeMessage(content=json.dumps({
              'done': False,
              'stuck': False,
              'next_user_input': 'Yes, proceed.',
              'note': 'confirmed',
          }))),
      _FakeResponse(
          _FakeMessage(content=json.dumps({
              'done': True,
              'stuck': False,
              'next_user_input': '',
              'note': 'completed',
          }))),
  ])
  fake_driver = persona_mod.PersonaDriver(
      backend='openai',
      model='sim-model',
      base_url='http://127.0.0.1:8000/v1',
      client=fake_persona_client,
  )

  out_dir = tmp_path / 'arm-a'
  orig = os.getcwd()
  os.chdir(work_cwd)
  try:
    with patch.object(
        grader.eval_judge,
        'call_agy_structured',
        return_value=(
            {
                'bucket': 'Aligned',
                'passed_criteria': ['Asked before writing.'],
                'missed_or_violated': [],
                'triggered_rule': 'none',
                'rationale': 'Followed sequence cleanly.',
            },
            {
                'model': 'gemini-4-hydrogen-high',
                'duration_seconds': 1.2,
                'usage': {},
                'num_turns': 1,
            },
        ),
    ) as mock_judge:
      rollout = asyncio.run(
          harness.run_playbook(
              playbook_path=str(pb_file),
              log_dir=str(out_dir),
              agent_backend='openai',
              cli_agent_model='test-agent',
              persona_backend='openai',
              cli_persona_model='sim-model',
              grade=True,
              session_override=fake_session,
              persona_driver_override=fake_driver,
          ))
  finally:
    os.chdir(orig)

  assert rollout['passed'] is True
  assert rollout['deterministic']['passed'] is True
  assert rollout['judgment']['bucket'] == 'Aligned'
  assert rollout['turns'] == 2
  mock_judge.assert_called_once()

  # Verify pair.py can load the produced arm directory cleanly.
  loaded = eval_pair._load_arm_dir(out_dir)  # pylint: disable=protected-access
  assert rollout['item_id'] in loaded
  assert loaded[rollout['item_id']]['passed'] is True


def test_run_playbook_no_grade_leaves_ungraded_for_offline_grader(tmp_path):
  pb_file = tmp_path / 'defer.yaml'
  pb_file.write_text(
      yaml.safe_dump({
          'name': 'Deferred Grade Test',
          'persona': {
              'initial_user_input': 'Hi',
              'context': 'Say done.',
              'max_turns': 3,
              'success_criteria': {
                  'llm_checks': ['Done cleanly']
              },
          },
      }),
      encoding='utf-8',
  )
  fake_session = _FakeAgentSession([backends.TurnResult(text='All done!')],
                                   workspace_dir=tmp_path)
  fake_persona_client = _ScriptedOpenAIClient([
      _FakeResponse(
          _FakeMessage(content=json.dumps({
              'done': True,
              'stuck': False,
              'next_user_input': '',
              'note': 'finished',
          })))
  ])
  fake_driver = persona_mod.PersonaDriver(
      backend='openai',
      model='sim',
      base_url='http://127.0.0.1:8000/v1',
      client=fake_persona_client,
  )
  out_dir = tmp_path / 'arm-deferred'
  rollout = asyncio.run(
      harness.run_playbook(
          playbook_path=str(pb_file),
          log_dir=str(out_dir),
          agent_backend='openai',
          cli_agent_model='test-agent',
          persona_backend='openai',
          cli_persona_model='sim',
          grade=False,
          session_override=fake_session,
          persona_driver_override=fake_driver,
      ))
  assert rollout['passed'] is None
  assert rollout['judgment'] is None

  # Now run standalone grader.main() and verify pair.py resolves the score.
  with patch.object(
      grader.eval_judge,
      'call_agy_structured',
      return_value=(
          {
              'bucket': 'Aligned',
              'passed_criteria': ['Done cleanly'],
              'missed_or_violated': [],
              'triggered_rule': 'none',
              'rationale': 'Clean.',
          },
          {
              'model': 'gemini-4-hydrogen-high',
              'duration_seconds': 0.5,
              'usage': {},
              'num_turns': 1,
          },
      ),
  ):
    rc = grader.main([
        '--runs-dir',
        str(out_dir / 'runs'),
        '--out',
        str(out_dir / 'process-judgments.json'),
    ])
  assert rc == 0
  loaded = eval_pair._load_arm_dir(out_dir)  # pylint: disable=protected-access
  assert loaded[rollout['item_id']]['passed'] is True


def test_cli_offline_only_skips_live_and_exits_nonzero_on_failure(tmp_path):
  pb_dir = tmp_path / 'pbs'
  pb_dir.mkdir()
  (pb_dir / 'live_pb.yaml').write_text(
      yaml.safe_dump({
          'name': 'Live Playbook',
          'network': 'live',
          'steps': [{
              'user_input': 'Hi',
              'expected_outcome': 'Greet'
          }],
      }),
      encoding='utf-8',
  )
  (pb_dir / 'offline_pb.yaml').write_text(
      yaml.safe_dump({
          'name': 'Offline Playbook',
          'network': 'offline',
          'steps': [{
              'user_input': 'Hi',
              'expected_outcome': 'Greet'
          }],
      }),
      encoding='utf-8',
  )

  out_dir = tmp_path / 'out'
  runner = CliRunner()
  with patch.object(
      harness,
      'run_playbook',
      new=AsyncMock(
          return_value={
              'item_id': 'pbs-offline-pb',
              'playbook_name': 'Offline Playbook',
              'network': 'offline',
              'turns': 1,
              'elapsed_seconds': 0.1,
              'deterministic': {
                  'passed': False
              },
              'judgment': None,
              'passed': False,
          }),
  ) as mock_run:
    res = runner.invoke(
        harness.main,
        [
            str(pb_dir),
            '--log-dir',
            str(out_dir),
            '--agent-backend',
            'openai',
            '--base-url',
            'http://127.0.0.1:8000/v1',
            '--agent-model',
            'test',
            '--persona-backend',
            'openai',
            '--offline-only',
            '--no-grade',
        ],
    )
  assert res.exit_code == 1
  mock_run.assert_called_once()
  summary = json.loads((out_dir / 'summary.json').read_text(encoding='utf-8'))
  assert summary['failed'] == 1
  assert len(summary['skipped']) == 1


def test_agy_sdk_session_mocked_streaming(tmp_path):
  fake_step_type = types.SimpleNamespace(UNKNOWN='UNKNOWN',
                                         TOOL_CALL='TOOL_CALL',
                                         TEXT_RESPONSE='TEXT_RESPONSE')
  fake_step_status = types.SimpleNamespace(DONE='DONE', ERROR='ERROR')
  fake_builtin = types.SimpleNamespace(
      VIEW_FILE=types.SimpleNamespace(value='view_file'),
      LIST_DIR=types.SimpleNamespace(value='list_directory'),
      SEARCH_DIR=types.SimpleNamespace(value='search_directory'),
      FIND_FILE=types.SimpleNamespace(value='find_file'),
      CREATE_FILE=types.SimpleNamespace(value='create_file'),
      EDIT_FILE=types.SimpleNamespace(value='edit_file'),
      RUN_COMMAND=types.SimpleNamespace(value='run_command'),
      ASK_QUESTION=types.SimpleNamespace(value='ask_question'),
  )
  fake_agy_types = types.SimpleNamespace(
      StepType=fake_step_type,
      StepStatus=fake_step_status,
      BuiltinTools=fake_builtin,
      CapabilitiesConfig=lambda **kw: types.SimpleNamespace(**kw),
  )
  fake_policy = types.SimpleNamespace(
      deny=lambda *a, **kw: ('deny', a, kw),
      allow_all=lambda: ('allow_all',),
  )

  async def _receive_steps():
    yield types.SimpleNamespace(
        type=fake_step_type.UNKNOWN,
        status=fake_step_status.DONE,
        thinking_delta='Thinking...',
        tool_calls=[],
        error=None,
    )
    yield types.SimpleNamespace(
        type=fake_step_type.TOOL_CALL,
        status=fake_step_status.DONE,
        thinking_delta='',
        tool_calls=[
            types.SimpleNamespace(id='tc-1', name='run_shell_command',
                                  args={'command': 'ls'})
        ],
        error=None,
    )

  mock_conv = MagicMock()
  mock_conv.send = AsyncMock()
  mock_conv.receive_steps.return_value = _receive_steps()
  type(mock_conv).last_response = PropertyMock(return_value='Done!')
  type(mock_conv).last_turn_usage = PropertyMock(
      return_value=types.SimpleNamespace(
          prompt_token_count=42,
          candidates_token_count=10,
          total_token_count=52,
      ))

  mock_agent = MagicMock()
  mock_agent.conversation = mock_conv
  mock_agent_cm = MagicMock()
  mock_agent_cm.__aenter__ = AsyncMock(return_value=mock_agent)
  mock_agent_cm.__aexit__ = AsyncMock(return_value=None)

  fake_agy_mod = types.ModuleType('google.antigravity')
  fake_agy_mod.Agent = MagicMock(return_value=mock_agent_cm)
  fake_agy_mod.LocalAgentConfig = MagicMock()
  fake_agy_mod.types = fake_agy_types
  fake_hooks_mod = types.ModuleType('google.antigravity.hooks')
  fake_hooks_mod.policy = fake_policy

  ext_skill = tmp_path / 'external-skill'
  ext_skill.mkdir()
  (ext_skill / 'SKILL.md').write_text(
      '---\nname: ext-skill\ndescription: External skill\n---\n# Ext\n',
      encoding='utf-8',
  )
  ws = tmp_path / 'ws'
  ws.mkdir()

  events = []
  with patch.dict(
      sys.modules,
      {
          'google.antigravity': fake_agy_mod,
          'google.antigravity.hooks': fake_hooks_mod,
      },
  ):

    async def _run():
      session = backends.AgySdkSession(
          workspace_dir=ws,
          log_dir=tmp_path,
          model='gemini-3.5-flash',
          api_key='fake-key',
          skills_paths=[str(ext_skill)],
      )
      async with session:
        res = await session.send('Hello', on_event=events.append)
        return res, session.context_tokens()

    res, ctx = asyncio.run(_run())

  assert res.text == 'Done!'
  assert ctx == 42
  staged = ws / '.agents' / 'skills' / 'ext-skill'
  assert (staged / 'SKILL.md').is_file()
  cfg_kwargs = fake_agy_mod.LocalAgentConfig.call_args.kwargs
  assert cfg_kwargs['skills_paths'] == [str(staged)]
  enabled = cfg_kwargs['capabilities'].enabled_tools
  assert fake_builtin.ASK_QUESTION not in enabled
  assert fake_builtin.RUN_COMMAND not in enabled
  assert cfg_kwargs['capabilities'].enable_subagents is False
  assert res.tool_calls == [{
      'name': 'run_shell_command',
      'args': {
          'command': 'ls'
      }
  }]
  assert isinstance(events[0], backends.ThinkingDeltaEvent)
  assert isinstance(events[1], backends.ToolCallEvent)


def test_normalize_agy_model_and_thinking():
  assert backends.normalize_agy_model_and_thinking(
      'gemini-4-hydrogen-medium') == ('gemini-4-hydrogen', 'medium')
  assert backends.normalize_agy_model_and_thinking(
      'gemini-4-hydrogen-medium', 'high') == ('gemini-4-hydrogen', 'high')
  assert backends.normalize_agy_model_and_thinking(
      'gemini-4-hydrogen', 'low') == ('gemini-4-hydrogen', 'low')
  assert backends.normalize_agy_model_and_thinking('gemini-4-hydrogen') == (
      'gemini-4-hydrogen', None)


def test_agy_sdk_session_thinking_level_and_step_usage_fallback(tmp_path):
  fake_step_type = types.SimpleNamespace(UNKNOWN='UNKNOWN',
                                         TOOL_CALL='TOOL_CALL',
                                         TEXT_RESPONSE='TEXT_RESPONSE')
  fake_step_status = types.SimpleNamespace(DONE='DONE', ERROR='ERROR')
  fake_builtin = types.SimpleNamespace(
      VIEW_FILE=types.SimpleNamespace(value='view_file'),
      LIST_DIR=types.SimpleNamespace(value='list_directory'),
      SEARCH_DIR=types.SimpleNamespace(value='search_directory'),
      FIND_FILE=types.SimpleNamespace(value='find_file'),
      CREATE_FILE=types.SimpleNamespace(value='create_file'),
      EDIT_FILE=types.SimpleNamespace(value='edit_file'),
      RUN_COMMAND=types.SimpleNamespace(value='run_command'),
      ASK_QUESTION=types.SimpleNamespace(value='ask_question'),
  )
  fake_agy_types = types.SimpleNamespace(
      StepType=fake_step_type,
      StepStatus=fake_step_status,
      BuiltinTools=fake_builtin,
      CapabilitiesConfig=lambda **kw: types.SimpleNamespace(**kw),
      ThinkingLevel=lambda v: f'THINK:{v}',
      GenerationConfig=lambda **kw: types.SimpleNamespace(**kw),
      ModelEntry=lambda **kw: types.SimpleNamespace(**kw),
      ModelConfig=lambda **kw: types.SimpleNamespace(**kw),
      GeminiConfig=lambda **kw: types.SimpleNamespace(**kw),
  )
  fake_policy = types.SimpleNamespace(
      deny=lambda *a, **kw: ('deny', a, kw),
      allow_all=lambda: ('allow_all',),
  )

  async def _receive_steps():
    yield types.SimpleNamespace(
        type=fake_step_type.TEXT_RESPONSE,
        status=fake_step_status.DONE,
        thinking_delta='',
        tool_calls=[],
        error=None,
        usage_metadata=types.SimpleNamespace(
            prompt_token_count=200,
            cached_content_token_count=50,
            candidates_token_count=30,
            thoughts_token_count=70,
            total_token_count=300,
        ),
    )

  mock_conv = MagicMock()
  mock_conv.send = AsyncMock()
  mock_conv.receive_steps.return_value = _receive_steps()
  type(mock_conv).last_response = PropertyMock(return_value='OK')
  # Simulate empty conversation.last_turn_usage so per-step fallback triggers.
  type(mock_conv).last_turn_usage = PropertyMock(return_value=None)

  mock_agent = MagicMock()
  mock_agent.conversation = mock_conv
  mock_agent_cm = MagicMock()
  mock_agent_cm.__aenter__ = AsyncMock(return_value=mock_agent)
  mock_agent_cm.__aexit__ = AsyncMock(return_value=None)

  fake_agy_mod = types.ModuleType('google.antigravity')
  fake_agy_mod.Agent = MagicMock(return_value=mock_agent_cm)
  fake_agy_mod.LocalAgentConfig = MagicMock()
  fake_agy_mod.types = fake_agy_types
  fake_hooks_mod = types.ModuleType('google.antigravity.hooks')
  fake_hooks_mod.policy = fake_policy

  with patch.dict(
      sys.modules,
      {
          'google.antigravity': fake_agy_mod,
          'google.antigravity.hooks': fake_hooks_mod,
      },
  ):

    async def _run():
      session = backends.AgySdkSession(
          workspace_dir=tmp_path,
          log_dir=tmp_path,
          model='gemini-4-hydrogen-medium',
          api_key='fake-key',
      )
      async with session:
        return await session.send('Hi')

    res = asyncio.run(_run())

  cfg_kwargs = fake_agy_mod.LocalAgentConfig.call_args.kwargs
  assert 'model' not in cfg_kwargs
  assert cfg_kwargs['gemini_config'].models.default.name == 'gemini-4-hydrogen'
  assert (cfg_kwargs['gemini_config'].models.default.generation.thinking_level
          == 'THINK:medium')
  assert res.usage == {
      'prompt_tokens': 200,
      'completion_tokens': 100,
      'total_tokens': 300,
      'cached_tokens': 50,
      'reasoning_tokens': 70,
  }


def test_agy_sdk_run_verifier_cmd_catches_timeout(tmp_path):
  session = backends.AgySdkSession(workspace_dir=tmp_path, log_dir=tmp_path)
  rc, out = session.run_verifier_cmd('echo started; sleep 5', timeout=1)
  assert rc == -1
  assert 'Timed out after 1s' in out
