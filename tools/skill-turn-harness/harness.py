#!/usr/bin/env python3

# /// script
# dependencies = [
#   "openai",
#   "pyyaml",
#   "click",
#   "jsonschema",
# ]
# ///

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
"""Multi-turn process-skill evaluation harness for Fabric and FAST skills.

Drives scripted, autonomous (simulated-user persona), or hybrid multi-turn
conversations against either the Antigravity Python SDK (`agy-sdk`) or any
OpenAI-compatible server (`openai`, offline `bwrap` sandbox by default), runs
deterministic checks, and optionally grades trajectories offline with the same
`agy` 3-bucket judge used by `tools/skill-eval/`.
"""

import asyncio
from dataclasses import asdict, dataclass
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import re
import shutil
import string
import sys
import tempfile
import time
from typing import Dict, Optional

HARNESS_DIR = Path(__file__).resolve().parent
if str(HARNESS_DIR) not in sys.path:
  sys.path.insert(0, str(HARNESS_DIR))

import click  # noqa: E402
import jsonschema  # noqa: E402
import yaml  # noqa: E402

import backends  # noqa: E402
from backends import ErrorEvent, ThinkingDeltaEvent, ToolCallEvent  # noqa: E402
import grader  # noqa: E402
import persona as persona_mod  # noqa: E402

# Re-export for compatibility with callers and tests.
normalize_tool_name = backends.normalize_tool_name

C_GRAY = '\033[90m'
C_BLUE = '\033[94m'
C_PINK = '\033[95m'
C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_BOLD_WHITE = '\033[1;37m'

DEFAULT_MAX_TURNS = 30

COPY_IGNORE_PATTERNS = (
    '.terraform',
    '.git',
    '.venv',
    'venv',
    '__pycache__',
    '.pytest_cache',
    'skill-turn-harness',
    'skill-eval',
)


def _maybe_load_gemini_key_env() -> None:
  """Populate GEMINI_API_KEY from ~/.gemini/key.env if present and unset."""
  if 'GEMINI_API_KEY' in os.environ:
    return
  key_file = os.path.expanduser('~/.gemini/key.env')
  if not os.path.exists(key_file):
    return
  with open(key_file, 'r', encoding='utf-8') as f:
    for line in f:
      if line.startswith('GEMINI_API_KEY='):
        os.environ['GEMINI_API_KEY'] = line.strip().split('=', 1)[1]
        break


def load_env_file(env_file_path: str) -> None:
  """Load a .env file and inject its key-value pairs into os.environ."""
  if not os.path.exists(env_file_path):
    raise FileNotFoundError(f'Environment file not found: {env_file_path}')
  with open(env_file_path, 'r', encoding='utf-8') as f:
    for line in f:
      line = line.strip()
      if not line or line.startswith('#'):
        continue
      if '=' in line:
        key, value = line.split('=', 1)
        os.environ[key.strip()] = value.strip()


def validate_playbook(playbook: dict) -> None:
  """Validate a playbook dictionary against playbooks/playbook.schema.json."""
  schema_path = HARNESS_DIR / 'playbooks' / 'playbook.schema.json'
  if schema_path.is_file():
    schema = json.loads(schema_path.read_text(encoding='utf-8'))
    try:
      jsonschema.validate(instance=playbook, schema=schema)
    except jsonschema.exceptions.ValidationError as exc:
      print(f'❌ [VALIDATION ERROR] Playbook is invalid: {exc.message}',
            file=sys.stderr)
      sys.exit(1)
  else:
    print(f'⚠️ [WARNING] Schema file not found at {schema_path}. Skipping.')


@dataclass
class StepData:
  step_index: int
  user_input: str
  expected_outcome: str
  skill_response: str = ''
  parsed_eval: Optional[dict] = None
  is_system_error: bool = False


def format_color(text: str, color: str) -> str:
  """Format text with ANSI color if stdout is a TTY."""
  if sys.stdout.isatty():
    return f'{color}{text}\033[0m'
  return text


class StreamingTrimmer:
  """Buffer streaming deltas to trim leading/trailing whitespace cleanly."""

  def __init__(self):
    self.started = False
    self.whitespace_buffer = ''

  def process_delta(self, delta: str) -> str:
    if not delta:
      return ''
    out = ''
    if not self.started:
      stripped = delta.lstrip()
      if not stripped:
        return ''
      self.started = True
      delta = stripped
    rstripped = delta.rstrip()
    trailing_ws = delta[len(rstripped):]
    if rstripped:
      out = self.whitespace_buffer + rstripped
      self.whitespace_buffer = trailing_ws
    else:
      self.whitespace_buffer += trailing_ws
    if out:
      out = re.sub(r'\n{3,}', '\n\n', out)
    return out

  def flush_remaining(self) -> None:
    self.started = False
    self.whitespace_buffer = ''


class ConsoleRenderer:
  """Handle console formatting and streaming output for interaction turns."""

  def __init__(self):
    self.trimmer = StreamingTrimmer()
    self.need_newline = False
    self.at_start_of_line = True

  def render_thinking(self, text: str) -> None:
    to_print = self.trimmer.process_delta(text)
    if to_print:
      if not self.need_newline:
        print(f"  {format_color('🧠 Thinking:', C_GRAY)}", flush=True)
        self.need_newline = True
        self.at_start_of_line = True
      parts = to_print.split('\n')
      for i, part in enumerate(parts):
        if i > 0:
          print('\n', end='')
          self.at_start_of_line = True
        if part:
          if self.at_start_of_line:
            print('  ', end='')
            self.at_start_of_line = False
          print(format_color(part, C_GRAY), end='', flush=True)

  def render_tool_call(self, name: str, args: dict) -> None:
    if self.need_newline:
      self.trimmer.flush_remaining()
      print()
      self.need_newline = False
    cleaned_args = {
        k: v for k, v in args.items() if k not in {
            'output',
            'results',
            'num_results',
            'diff_block',
            'exit_code',
            'combined_output',
            'image_name',
        }
    }
    args_str = ', '.join(f'{k}={v}' for k, v in cleaned_args.items())
    if len(args_str) > 200:
      args_str = args_str[:197] + '...'
    print(f"  🛠️ {format_color(f'[Tool Call]: {name}({args_str})', C_GRAY)}")

  def render_error(self, message: str) -> None:
    if self.need_newline:
      self.trimmer.flush_remaining()
      print()
      self.need_newline = False
    print(f'  ❌ [Error]: {message}')

  def handle_event(self, event) -> None:
    if isinstance(event, ThinkingDeltaEvent):
      self.render_thinking(event.text)
    elif isinstance(event, ToolCallEvent):
      self.render_tool_call(event.name, event.args)
    elif isinstance(event, ErrorEvent):
      self.render_error(event.message)

  def finalize(self) -> None:
    if self.need_newline:
      self.trimmer.flush_remaining()
      print()


def init_markdown_log(md_log_path: str, playbook_name: str) -> None:
  """Initialize the markdown log file with a header."""
  with open(md_log_path, 'w', encoding='utf-8') as md_file:
    md_file.write(f'# Interaction Log: {playbook_name}\n\n')


def log_step_to_markdown(
    md_log_path: str,
    step_index: int,
    user_input: str,
    expected_outcome: str,
    skill_response: str,
    parsed_eval: dict = None,
    is_system_error: bool = False,
) -> None:
  """Append a single interaction step to the markdown log."""
  with open(md_log_path, 'a', encoding='utf-8') as md_file:
    md_file.write(f'## Step {step_index + 1}\n\n')
    md_file.write(f'**User:**\n\n{user_input}\n\n')
    md_file.write(f'**Expected Outcome:**\n\n{expected_outcome}\n\n')
    md_file.write(f'**Agent:**\n\n{skill_response}\n\n')
    if is_system_error:
      md_file.write('*❌ FAIL: System Error*\n\n---\n\n')
    elif parsed_eval:
      status = '✅ PASS' if parsed_eval['passed'] else '❌ FAIL'
      md_file.write(f'*{status}: {parsed_eval["reasoning"]}*\n\n---\n\n')


def generate_item_id(playbook_path: str) -> str:
  """Generate a stable item ID slug from parent directory and filename."""
  p = Path(playbook_path)
  dir_name = p.parent.name
  file_name = p.stem
  combined = f'{dir_name}_{file_name}' if dir_name else file_name
  return re.sub(r'[^a-zA-Z0-9]+', '-', combined).strip('-').lower()


def generate_log_prefix(playbook_path: str) -> str:
  """Generate a timestamped slug prefix for markdown log files."""
  slug = generate_item_id(playbook_path)
  timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
  return f'{slug}-{timestamp}'


def dump_failed_log(log_dir: str, log_prefix: str,
                    interaction_log: list) -> None:
  """Dump the interaction log to a JSON file upon failure."""
  failed_json_path = os.path.join(log_dir, f'{log_prefix}_failed.json')
  with open(failed_json_path, 'w', encoding='utf-8') as f:
    json.dump(interaction_log, f, indent=2)


def parse_and_validate_env(playbook: dict) -> Dict[str, str]:
  """Validate required environment variables and return substitution dict."""
  required_envs = playbook.get('env', [])
  env_context: Dict[str, str] = {}
  missing_keys = []
  for key in required_envs:
    if key in os.environ:
      env_context[key] = os.environ[key]
    else:
      missing_keys.append(key)
  if missing_keys:
    raise ValueError(
        f'Missing required environment variables: {", ".join(missing_keys)}')
  return env_context


def check_flow_contains(flow_contains: list,
                        full_stdout: str) -> tuple[bool, list[str]]:
  failures = []
  for literal in flow_contains:
    if literal not in full_stdout:
      msg = f"Expected literal '{literal}' not found in output flow."
      print(f'❌ [CHECK FAILED]: {msg}')
      failures.append(msg)
  return (not failures), failures


def check_files_exist(files_exist: list,
                      workspace_dir: str) -> tuple[bool, list[str]]:
  failures = []
  for file_path in files_exist:
    full_path = os.path.join(workspace_dir, file_path)
    if not os.path.exists(full_path):
      msg = f"Expected file '{file_path}' does not exist."
      print(f'❌ [CHECK FAILED]: {msg}')
      failures.append(msg)
  return (not failures), failures


def check_files_contain(files_contain: dict,
                        workspace_dir: str) -> tuple[bool, list[str]]:
  failures = []
  for file_path, expected_content in files_contain.items():
    full_path = os.path.join(workspace_dir, file_path)
    if not os.path.exists(full_path):
      msg = f"Expected file '{file_path}' does not exist for content check."
      print(f'❌ [CHECK FAILED]: {msg}')
      failures.append(msg)
      continue
    with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
      content = f.read()
    for expected in expected_content:
      if expected not in content:
        msg = f"Expected content '{expected}' not found in '{file_path}'."
        print(f'❌ [CHECK FAILED]: {msg}')
        failures.append(msg)
  return (not failures), failures


def check_tool_calls_contain(
    tool_calls_criteria: dict,
    executed_tool_calls: list) -> tuple[bool, list[str]]:
  """Check tool call arguments using both exact names and canonical aliases."""
  if not tool_calls_criteria:
    return True, []

  failures: list[str] = []
  by_raw: Dict[str, str] = {}
  by_norm: Dict[str, str] = {}
  for tc in executed_tool_calls:
    raw_name = (tc.get('name') or '').strip()
    norm_name = backends.normalize_tool_name(raw_name)
    args_str = json.dumps(tc.get('args') or {}) + '\n'
    by_raw[raw_name] = by_raw.get(raw_name, '') + args_str
    by_norm[norm_name] = by_norm.get(norm_name, '') + args_str

  for tool_name, expected_strings in tool_calls_criteria.items():
    norm_expected = backends.normalize_tool_name(tool_name)
    tool_args_str = by_raw.get(tool_name) or by_norm.get(norm_expected)
    if tool_args_str is None:
      msg = (f"Expected tool '{tool_name}' (group '{norm_expected}') "
             'was never called.')
      print(f'❌ [CHECK FAILED]: {msg}')
      failures.append(msg)
      continue
    for expected_str in expected_strings:
      if expected_str not in tool_args_str:
        msg = (f"Expected string '{expected_str}' not found in arguments of "
               f"tool '{tool_name}'.")
        print(f'❌ [CHECK FAILED]: {msg}')
        failures.append(msg)
  return (not failures), failures


def perform_deterministic_checks(
    success_criteria: dict,
    workspace_dir: str,
    executed_tool_calls: list,
    full_stdout: str,
    session: backends.AgentSession | None = None,
    verifier_timeout: int = backends.DEFAULT_VERIFIER_TIMEOUT,
) -> dict:
  """Run deterministic checks and optional workspace verify_commands."""
  failures: list[str] = []
  cmd_results: list[dict] = []

  _, f1 = check_flow_contains(success_criteria.get('flow_contains', []),
                              full_stdout)
  failures.extend(f1)

  _, f2 = check_tool_calls_contain(
      success_criteria.get('tool_calls_contain', {}), executed_tool_calls)
  failures.extend(f2)

  _, f3 = check_files_exist(success_criteria.get('files_exist', []),
                            workspace_dir)
  failures.extend(f3)

  _, f4 = check_files_contain(success_criteria.get('files_contain', {}),
                              workspace_dir)
  failures.extend(f4)

  for cmd in success_criteria.get('verify_commands', []):
    if session is not None:
      rc, out = session.run_verifier_cmd(cmd, timeout=verifier_timeout)
    else:
      import subprocess  # pylint: disable=import-outside-toplevel
      try:
        proc = subprocess.run(
            ['bash', '-c', cmd],
            cwd=workspace_dir,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors='replace',
            timeout=verifier_timeout,
        )
        rc, out = proc.returncode, proc.stdout or ''
      except subprocess.TimeoutExpired as exc:
        partial = exc.output or ''
        if isinstance(partial, bytes):
          partial = partial.decode('utf-8', errors='replace')
        rc, out = -1, f'{partial}\nTimed out after {verifier_timeout}s'.strip()
    cmd_results.append({
        'command': cmd,
        'returncode': rc,
        'output': out[-2000:],
    })
    if rc != 0:
      msg = f"Verify command failed (rc={rc}): {cmd}"
      print(f'❌ [CHECK FAILED]: {msg}')
      failures.append(msg)

  return {
      'passed': not failures,
      'failures': failures,
      'verify_commands': cmd_results,
  }


def _prepare_workspace(
    playbook: dict,
    original_cwd: Path,
    exclude_skills_dir: bool = False,
) -> tuple[Path, bool]:
  """Prepare isolated temporary workspace if `tmpdir` is configured."""
  tmpdir_config = playbook.get('tmpdir')
  if tmpdir_config is None:
    return original_cwd, False

  workspace_dir = Path(tempfile.mkdtemp(prefix='skill_turn_harness_'))
  (workspace_dir / '.project_root').write_text('', encoding='utf-8')

  def _ignore_fn(directory, names):
    ignore_func = shutil.ignore_patterns(*COPY_IGNORE_PATTERNS)
    ignored = set(ignore_func(directory, names))
    for name in names:
      if os.path.islink(os.path.join(directory, name)):
        ignored.add(name)
    return list(ignored)

  for raw_path in tmpdir_config.get('link_paths', []):
    norm_rel = raw_path.strip('/')
    if exclude_skills_dir and norm_rel == 'skills':
      continue
    src_abs = (original_cwd / raw_path).resolve()
    dst_abs = workspace_dir / raw_path
    dst_abs.parent.mkdir(parents=True, exist_ok=True)
    try:
      if os.path.islink(original_cwd / raw_path):
        print(f'🔗 Skipped symlink: {raw_path}')
      elif src_abs.is_dir():
        shutil.copytree(src_abs, dst_abs, ignore=_ignore_fn)
        print(f'📁 Copied directory: {raw_path} -> {dst_abs}')
      else:
        shutil.copy2(src_abs, dst_abs)
        print(f'📄 Copied file: {raw_path} -> {dst_abs}')
    except Exception as exc:
      shutil.rmtree(workspace_dir, ignore_errors=True)
      raise RuntimeError(f'Failed to copy {raw_path}: {exc}') from exc

  return workspace_dir, True


def _resolve_skill_paths(
    playbook: dict,
    original_cwd: Path,
    skill_src: str | None,
) -> list[Path]:
  """Resolve explicit skill directories to mount for the agent under test."""
  if skill_src:
    return [Path(skill_src).expanduser().resolve()]
  skill_name = playbook.get('skill')
  if skill_name:
    candidate = original_cwd / 'skills' / skill_name
    if candidate.is_dir():
      return [candidate.resolve()]
    repo_candidate = HARNESS_DIR.parents[1] / 'skills' / skill_name
    if repo_candidate.is_dir():
      return [repo_candidate.resolve()]
  return []


def _interpolate_criteria(success_criteria: dict,
                          env_context: Dict[str, str]) -> dict:
  sub = lambda s: string.Template(s).safe_substitute(env_context)
  return {
      'llm_checks': [sub(c) for c in success_criteria.get('llm_checks', [])],
      'flow_contains': [
          sub(c) for c in success_criteria.get('flow_contains', [])
      ],
      'files_exist': [sub(c) for c in success_criteria.get('files_exist', [])],
      'verify_commands': [
          sub(c) for c in success_criteria.get('verify_commands', [])
      ],
      'tool_calls_contain': {
          k: [sub(item) for item in v]
          for k, v in success_criteria.get('tool_calls_contain', {}).items()
      },
      'files_contain': {
          sub(k): [sub(item) for item in v]
          for k, v in success_criteria.get('files_contain', {}).items()
      },
  }


def _interpolate_rubric(rubric: dict | None, env_context: Dict[str,
                                                               str]) -> dict:
  if not rubric:
    return {}
  sub = lambda s: string.Template(s).safe_substitute(env_context)
  return {
      'checkable_criteria': [
          sub(c) for c in rubric.get('checkable_criteria', [])
      ],
      'shallow_tells': [sub(c) for c in rubric.get('shallow_tells', [])],
      'broken_tells': [sub(c) for c in rubric.get('broken_tells', [])],
  }


def _accumulate_usage(totals: dict, turn_usage: dict) -> None:
  for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
    totals[key] = int(totals.get(key) or 0) + int(turn_usage.get(key) or 0)
  for key in ('cached_tokens', 'reasoning_tokens'):
    val = turn_usage.get(key)
    if val is not None:
      totals[key] = int(totals.get(key) or 0) + int(val)


async def run_playbook(
    playbook_path: str,
    log_dir: str,
    skill_src: str | None = None,
    keep_workspace: bool = False,
    agent_backend: str = 'agy-sdk',
    cli_agent_model: str | None = None,
    base_url: str | None = None,
    api_key: str = 'EMPTY',
    persona_backend: str = 'genai',
    cli_persona_model: str | None = None,
    persona_base_url: str | None = None,
    persona_api_key: str | None = None,
    grade: bool = True,
    judge_model: str = grader.eval_judge.DEFAULT_MODEL,
    judge_cli: str = grader.eval_judge.DEFAULT_CLI,
    temperature: float = 0.7,
    max_tokens: int = 8192,
    max_tool_turns: int = 25,
    cli_max_turns: int | None = None,
    top_p: float | None = None,
    top_k: int | None = None,
    presence_penalty: float | None = None,
    seed: int | None = None,
    reasoning_effort: str | None = None,
    thinking_level: str | None = None,
    request_timeout: float = 300.0,
    verifier_timeout: int | None = None,
    session_override: backends.AgentSession | None = None,
    persona_driver_override: persona_mod.PersonaDriver | None = None,
) -> dict:
  """Execute one YAML playbook and return its structured rollout record."""
  t0 = time.monotonic()
  original_cwd = Path.cwd()
  out_root = Path(log_dir).resolve()
  runs_dir = out_root / 'runs'
  out_root.mkdir(parents=True, exist_ok=True)
  runs_dir.mkdir(parents=True, exist_ok=True)

  with open(playbook_path, 'r', encoding='utf-8') as f:
    playbook = yaml.safe_load(f)
  validate_playbook(playbook)

  playbook_name = playbook.get('name', 'Unknown Playbook')
  playbook_timeout = int(playbook.get('timeout', 60))
  network = playbook.get('network', 'offline')
  agent_model = cli_agent_model or playbook.get('agent_model')
  persona_model = (
      cli_persona_model or playbook.get('evaluator_model') or
      ('gemini-2.5-flash' if persona_backend == 'genai' else agent_model))
  playbook_steps = playbook.get('steps', [])
  persona_cfg = playbook.get('persona')

  env_context = parse_and_validate_env(playbook)
  skill_paths = _resolve_skill_paths(playbook, original_cwd, skill_src)
  exclude_skills_copy = bool(skill_paths)

  workspace_dir, is_tmpdir = _prepare_workspace(
      playbook, original_cwd, exclude_skills_dir=exclude_skills_copy)

  item_id = generate_item_id(playbook_path)
  log_prefix = generate_log_prefix(playbook_path)
  md_log_path = str(out_root / f'{log_prefix}_log.md')
  init_markdown_log(md_log_path, playbook_name)

  print(f'--- Running: {playbook_name} | Backend: {agent_backend} | '
        f'Network: {network} | Workspace: {workspace_dir} ---')

  standard_instructions = (
      'GUIDELINES:\n'
      '- Always check if a path is a directory before trying to view it.\n'
      '- Keep all generated files and configuration directories strictly '
      'relative to your current workspace directory (CWD); never read or '
      'write outside the workspace.')

  if session_override is not None:
    session = session_override
  elif agent_backend == 'openai':
    if not base_url:
      raise ValueError('--base-url is required for --agent-backend openai')
    if not agent_model:
      raise ValueError('--agent-model (or playbook agent_model) is required '
                       'for --agent-backend openai')
    session = backends.OpenAISession(
        workspace_dir=workspace_dir,
        model=agent_model,
        base_url=base_url,
        api_key=api_key,
        skill_paths=skill_paths,
        network=network,
        system_instructions=standard_instructions,
        max_tool_turns_per_step=max_tool_turns,
        temperature=temperature,
        max_tokens=max_tokens,
        top_p=top_p,
        top_k=top_k,
        presence_penalty=presence_penalty,
        seed=seed,
        reasoning_effort=reasoning_effort,
        thinking_level=thinking_level,
        request_timeout=request_timeout,
    )
  elif agent_backend == 'agy-sdk':
    _maybe_load_gemini_key_env()
    sdk_skill_paths = [str(p) for p in skill_paths]
    session = backends.AgySdkSession(
        workspace_dir=workspace_dir,
        log_dir=out_root,
        model=agent_model,
        skills_paths=sdk_skill_paths,
        network=network,
        thinking_level=thinking_level or reasoning_effort,
        system_instructions=standard_instructions,
    )
  else:
    raise ValueError(f'Unsupported agent backend: {agent_backend}')

  if persona_driver_override is not None:
    p_driver = persona_driver_override
  else:
    if persona_backend == 'genai':
      _maybe_load_gemini_key_env()
    p_driver = persona_mod.PersonaDriver(
        backend=persona_backend,
        model=persona_model,
        base_url=persona_base_url or base_url,
        api_key=persona_api_key or (api_key if persona_backend == 'openai' else
                                    os.environ.get('GEMINI_API_KEY')),
        request_timeout=request_timeout,
    )

  conversation_history: list[dict] = []
  turns_log: list[dict] = []
  executed_tool_calls: list[dict] = []
  interaction_log: list[dict] = []
  full_stdout = ''
  usage_totals = {
      'prompt_tokens': 0,
      'completion_tokens': 0,
      'total_tokens': 0,
      'cached_tokens': None,
      'reasoning_tokens': None,
  }
  reasoning_chars = 0
  cap_hit = False
  stopped_mid_reasoning = False
  finish = {'action': 'completed', 'args': {}}
  fallback_to_persona = False
  interpolated_criteria = _interpolate_criteria(
      (persona_cfg or {}).get('success_criteria', {}), env_context)
  interpolated_rubric = _interpolate_rubric(playbook.get('rubric'), env_context)
  deterministic = {'passed': True, 'failures': [], 'verify_commands': []}
  judgment: dict | None = None
  passed: bool | None = None

  try:
    if is_tmpdir:
      os.chdir(workspace_dir)

    async with session:
      # --- PHASE 1: SCRIPTED STEPS ---
      step_index = 0
      for step_dict in playbook_steps:
        sub_input = string.Template(
            step_dict['user_input']).safe_substitute(env_context)
        sub_expected = string.Template(
            step_dict['expected_outcome']).safe_substitute(env_context)
        step = StepData(
            step_index=step_index,
            user_input=sub_input,
            expected_outcome=sub_expected,
        )

        ctx_tok = session.context_tokens() if step_index > 0 else None
        usage_str = f' [Context: {ctx_tok:,}]' if ctx_tok else ''
        print(
            f"\n{format_color(f'[Step {step_index + 1}]{usage_str}', C_BOLD_WHITE)}\n"
            f"{format_color('Tester:', C_BLUE)}\n{step.user_input.rstrip()}")

        renderer = ConsoleRenderer()
        turn_res = await session.send(
            step.user_input,
            on_event=renderer.handle_event,
            timeout=playbook_timeout,
        )
        renderer.finalize()

        step.skill_response = turn_res.text
        executed_tool_calls.extend(turn_res.tool_calls)
        _accumulate_usage(usage_totals, turn_res.usage)
        reasoning_chars += len(turn_res.thinking)
        cap_hit = cap_hit or turn_res.cap_hit
        stopped_mid_reasoning = (stopped_mid_reasoning or
                                 turn_res.stopped_mid_reasoning)
        full_stdout += step.skill_response + '\n'

        print(
            f"\n{format_color(f'[Step {step_index + 1}]', C_BOLD_WHITE)}\n\n"
            f"{format_color('Agent:', C_PINK)}\n{step.skill_response.rstrip()}")

        conversation_history.append({
            'user': step.user_input,
            'agent': step.skill_response,
        })
        turns_log.append({
            'turn': len(turns_log) + 1,
            'mode': 'scripted',
            'user': step.user_input,
            'agent': step.skill_response,
            'tool_calls': turn_res.tool_calls,
            'latency_seconds': turn_res.latency_seconds,
            'usage': turn_res.usage,
        })

        if turn_res.error or step.skill_response.startswith('SYSTEM_ERROR'):
          print(
              f"❌ {format_color(f'[FAILURE Step {step_index + 1}]', C_GRAY)}: "
              f"{format_color('System Error.', C_RED)}")
          step.is_system_error = True
          log_step_to_markdown(md_log_path, **asdict(step))
          interaction_log.append(asdict(step))
          dump_failed_log(str(out_root), log_prefix, interaction_log)
          finish = {
              'action': 'error',
              'args': {
                  'error': turn_res.error or step.skill_response
              }
          }
          passed = False
          break

        gate = p_driver.check_scripted_step(step.expected_outcome,
                                            step.skill_response)
        step.parsed_eval = {'passed': gate.passed, 'reasoning': gate.reasoning}
        interaction_log.append(asdict(step))
        log_step_to_markdown(md_log_path, **asdict(step))

        if not gate.passed:
          if persona_cfg:
            print(
                f"⚠️ {format_color(f'[WARNING Step {step_index + 1}]', C_GRAY)}: "
                f"{format_color(gate.reasoning, C_YELLOW)}")
            print(
                '🔄 Scripted step failed. Falling back to autonomous persona...')
            fallback_to_persona = True
            break
          print(
              f"❌ {format_color(f'[FAILURE Step {step_index + 1}]', C_GRAY)}: "
              f"{format_color(gate.reasoning, C_RED)}")
          dump_failed_log(str(out_root), log_prefix, interaction_log)
          finish = {
              'action': 'scripted_step_failed',
              'args': {
                  'step': step_index + 1,
                  'reasoning': gate.reasoning,
              }
          }
          passed = False
          break

        print(f"✅ {format_color(f'[PASS Step {step_index + 1}]', C_GRAY)}: "
              f"{format_color(gate.reasoning, C_GREEN)}")
        step_index += 1

      # --- PHASE 2: AUTONOMOUS PERSONA ---
      if passed is None and persona_cfg is not None:
        print('\n--- Entering Autonomous Persona Mode ---')
        persona_context = string.Template(
            persona_cfg['context']).safe_substitute(env_context)
        max_turns = int(cli_max_turns if cli_max_turns is not None else
                        persona_cfg.get('max_turns', DEFAULT_MAX_TURNS))
        completion_hints = (interpolated_criteria.get('llm_checks') or
                            interpolated_rubric.get('checkable_criteria') or [])

        next_input = None
        if not conversation_history:
          next_input = string.Template(
              persona_cfg['initial_user_input']).safe_substitute(env_context)
          print(f"{format_color('Tester:', C_BLUE)}\n{next_input.rstrip()}")

        completed = False
        for _ in range(max_turns):
          if next_input:
            turn_display = len(conversation_history) + 1
            ctx_tok = session.context_tokens()
            usage_str = f' [Context: {ctx_tok:,}]' if ctx_tok else ''
            print(
                f"\n{format_color(f'[Autonomous Turn {turn_display}]{usage_str}', C_BOLD_WHITE)}"
            )

            renderer = ConsoleRenderer()
            turn_res = await session.send(
                next_input,
                on_event=renderer.handle_event,
                timeout=playbook_timeout,
            )
            renderer.finalize()

            agent_response = turn_res.text
            executed_tool_calls.extend(turn_res.tool_calls)
            _accumulate_usage(usage_totals, turn_res.usage)
            reasoning_chars += len(turn_res.thinking)
            cap_hit = cap_hit or turn_res.cap_hit
            stopped_mid_reasoning = (stopped_mid_reasoning or
                                     turn_res.stopped_mid_reasoning)
            full_stdout += agent_response + '\n'
            print(
                f"\n{format_color('Agent:', C_PINK)}\n{agent_response.rstrip()}"
            )

            conversation_history.append({
                'user': next_input,
                'agent': agent_response,
            })
            turns_log.append({
                'turn': len(turns_log) + 1,
                'mode': 'autonomous',
                'user': next_input,
                'agent': agent_response,
                'tool_calls': turn_res.tool_calls,
                'latency_seconds': turn_res.latency_seconds,
                'usage': turn_res.usage,
            })
            interaction_log.append(
                asdict(
                    StepData(
                        step_index=turn_display - 1,
                        user_input=next_input,
                        expected_outcome='Autonomous Persona Turn',
                        skill_response=agent_response,
                        is_system_error=bool(turn_res.error),
                    )))
            with open(md_log_path, 'a', encoding='utf-8') as md_file:
              md_file.write(f'## Autonomous Turn {turn_display}\n\n'
                            f'**User:**\n\n{next_input}\n\n'
                            f'**Agent:**\n\n{agent_response}\n\n---\n\n')

            if turn_res.error or agent_response.startswith('SYSTEM_ERROR'):
              print(f'❌ [FAILURE Turn {turn_display}]: System Error.')
              dump_failed_log(str(out_root), log_prefix, interaction_log)
              finish = {
                  'action': 'error',
                  'args': {
                      'error': turn_res.error or agent_response
                  }
              }
              passed = False
              break

          decision = p_driver.next_turn(
              persona_context=persona_context,
              completion_hints=completion_hints,
              conversation_history=conversation_history,
          )
          if decision.done:
            print(f"✅ {format_color('[PERSONA DONE]', C_GRAY)}: "
                  f"{format_color(decision.note, C_GREEN)}")
            finish = {'action': 'completed', 'args': {'note': decision.note}}
            completed = True
            break
          if decision.stuck:
            print(f"❌ {format_color('[PERSONA STUCK]', C_GRAY)}: "
                  f"{format_color(decision.note, C_RED)}")
            finish = {'action': 'stuck', 'args': {'note': decision.note}}
            passed = False
            break
          next_input = decision.next_user_input
          if not next_input.strip():
            finish = {
                'action': 'empty_persona_reply',
                'args': {
                    'note': decision.note
                }
            }
            passed = False
            break
          print(f"\n{format_color('Tester:', C_BLUE)}\n{next_input.rstrip()}")

        if not completed and passed is None:
          print(f"❌ {format_color('[AUTONOMOUS FAIL]', C_GRAY)}: "
                f"{format_color(f'Reached max turns ({max_turns}).', C_RED)}")
          dump_failed_log(str(out_root), log_prefix, interaction_log)
          finish = {
              'action': 'max_turns_exceeded',
              'args': {
                  'max_turns': max_turns
              }
          }
          passed = False

      # --- PHASE 3: DETERMINISTIC CHECKS (inside active session/workspace) ---
      if persona_cfg is not None:
        print('🔍 Performing deterministic checks...')
        eff_verifier_timeout = int(
            verifier_timeout if verifier_timeout is not None else max(
                backends.DEFAULT_VERIFIER_TIMEOUT, playbook_timeout))
        deterministic = perform_deterministic_checks(
            interpolated_criteria,
            str(workspace_dir),
            executed_tool_calls,
            full_stdout,
            session=session,
            verifier_timeout=eff_verifier_timeout,
        )
        if not deterministic['passed']:
          passed = False
          dump_failed_log(str(out_root), log_prefix, interaction_log)

    raw_messages = session.raw_messages()
  except KeyboardInterrupt:
    print('\n🛑 [INTERRUPTED] Shutting down cleanly...')
    dump_failed_log(str(out_root), log_prefix, interaction_log)
    finish = {'action': 'interrupted', 'args': {}}
    passed = False
    raw_messages = []
  except Exception as exc:  # pylint: disable=broad-except
    print(format_color(f'\n💥 [CRASH] Unexpected error: {exc}', C_RED),
          file=sys.stderr)
    dump_failed_log(str(out_root), log_prefix, interaction_log)
    finish = {'action': 'crash', 'args': {'error': str(exc)}}
    passed = False
    raw_messages = []
  finally:
    if is_tmpdir:
      os.chdir(original_cwd)
      if not keep_workspace:
        shutil.rmtree(workspace_dir, ignore_errors=True)
      else:
        print(f'📁 Workspace preserved at: {workspace_dir}')

  rollout = {
      'item_id': item_id,
      'slice': 'process',
      'playbook_name': playbook_name,
      'playbook_path': str(Path(playbook_path).resolve()),
      'skill': playbook.get('skill'),
      'network': network,
      'agent_backend': agent_backend,
      'agent_model': agent_model,
      'persona_backend': persona_backend,
      'persona_model': persona_model,
      'turns': len(conversation_history),
      'fallback_to_persona': fallback_to_persona,
      'elapsed_seconds': round(time.monotonic() - t0, 2),
      'usage': usage_totals,
      'reasoning_chars': reasoning_chars,
      'cap_hit': cap_hit,
      'stopped_mid_reasoning': stopped_mid_reasoning,
      'finish': finish,
      'deterministic': deterministic,
      'rubric': interpolated_rubric,
      'llm_checks': interpolated_criteria.get('llm_checks', []),
      'turns_log': turns_log,
      'conversation_history': conversation_history,
      'tool_calls': executed_tool_calls,
      'messages': raw_messages,
      'judgment': None,
      'passed': passed,
  }

  # --- PHASE 4: OFFLINE POST-RUN GRADING (same shape as skill-eval/lib/judge.py) ---
  has_rubric_or_persona = (bool(interpolated_rubric.get('checkable_criteria'))
                           or bool(interpolated_criteria.get('llm_checks')) or
                           persona_cfg is not None)
  if grade and has_rubric_or_persona and passed is not False:
    print(f'⚖️ Grading rollout offline with {judge_cli} ({judge_model})...')
    judgment = grader.grade_rollout(rollout, cli_path=judge_cli,
                                    model=judge_model)
    rollout['judgment'] = judgment
    passed = bool(deterministic['passed'] and judgment['bucket'] == 'Aligned')
    rollout['passed'] = passed
    bucket = judgment['bucket']
    color = C_GREEN if bucket == 'Aligned' else (
        C_YELLOW if bucket == 'Partial/AdHoc' else C_RED)
    print(f"⚖️ {format_color(f'[JUDGE: {bucket}]', color)} "
          f"{judgment['rationale']}")
  elif passed is None:
    if not has_rubric_or_persona:
      passed = bool(deterministic['passed'])
      rollout['passed'] = passed
    elif not deterministic['passed']:
      passed = False
      rollout['passed'] = False

  rollout_path = runs_dir / f'{item_id}.json'
  rollout_path.write_text(
      json.dumps(rollout, indent=2) + '\n', encoding='utf-8')
  print(f'📄 Rollout JSON saved to: {rollout_path}')
  print(f'📄 Markdown log saved to: {md_log_path}')

  if passed is True:
    print(f"\n✅ {format_color('[PASS]', C_GREEN)} {playbook_name}")
  elif passed is None:
    print(f"\n⏸️ {format_color('[UNGRADED]', C_YELLOW)} {playbook_name} "
          '(run grader.py to score)')
  else:
    print(f"\n❌ {format_color('[FAIL]', C_RED)} {playbook_name}")

  return rollout


def discover_playbooks(target: str) -> list[Path]:
  """Accept a single playbook YAML file or a directory of YAML playbooks."""
  p = Path(target)
  if p.is_file():
    return [p]
  if not p.is_dir():
    raise FileNotFoundError(f'Playbook path not found: {target}')
  found = []
  for f in sorted(p.rglob('*')):
    if f.is_file() and f.suffix in ('.yaml', '.yml'):
      if any(part.startswith('.') for part in f.relative_to(p).parts):
        continue
      found.append(f)
  return found


@click.command()
@click.argument('playbook', type=click.Path(exists=True))
@click.option(
    '--log-dir',
    '--out-dir',
    'log_dir',
    type=click.Path(),
    default='logs',
    help='Output directory for runs/<id>.json, summary.json, and markdown logs.',
)
@click.option(
    '--skill-src',
    type=click.Path(exists=True),
    default=None,
    help='Path to a local unpacked skill directory (or skills/ root) to mount.',
)
@click.option(
    '--env-file',
    type=click.Path(exists=True),
    default=None,
    help='Path to a .env file containing variables to substitute in playbooks.',
)
@click.option(
    '--keep-workspace',
    is_flag=True,
    help='Preserve the temporary workspace directory after execution.',
)
@click.option(
    '--agent-backend',
    type=click.Choice(['agy-sdk', 'openai'], case_sensitive=False),
    default=None,
    help=
    'Agent-under-test backend (defaults to openai when --base-url is set, else agy-sdk).',
)
@click.option(
    '--agent-model',
    type=str,
    default=None,
    help='Model for the agent under test (overrides playbook agent_model).',
)
@click.option(
    '--base-url',
    type=str,
    default=None,
    help='OpenAI-compatible base URL for --agent-backend openai.',
)
@click.option(
    '--api-key',
    type=str,
    default='EMPTY',
    help='API key for OpenAI-compatible SUT endpoint (default EMPTY).',
)
@click.option(
    '--persona-backend',
    type=click.Choice(['genai', 'openai'], case_sensitive=False),
    default=None,
    help=
    'Simulated-user persona backend (defaults to openai when --persona-base-url is set or GEMINI_API_KEY is absent with --base-url).',
)
@click.option(
    '--persona-model',
    '--evaluator-model',
    'persona_model',
    type=str,
    default=None,
    help='Model for the simulated-user persona / scripted step gate.',
)
@click.option(
    '--persona-base-url',
    type=str,
    default=None,
    help=
    'OpenAI-compatible base URL for --persona-backend openai (defaults to --base-url).',
)
@click.option(
    '--persona-api-key',
    type=str,
    default=None,
    help='API key for --persona-backend openai (defaults to --api-key).',
)
@click.option(
    '--grade/--no-grade',
    default=True,
    help=
    'Run offline agy 3-bucket grading after each playbook (disable to grade later with grader.py).',
)
@click.option(
    '--judge-model',
    type=str,
    default=grader.eval_judge.DEFAULT_MODEL,
    help='Model for the offline agy judge.',
)
@click.option(
    '--judge-cli',
    type=str,
    default=grader.eval_judge.DEFAULT_CLI,
    help='CLI path for the offline agy judge.',
)
@click.option(
    '--offline-only',
    is_flag=True,
    help='Skip playbooks marked network: live.',
)
@click.option('--temperature', type=float, default=0.7)
@click.option('--max-tokens', type=int, default=8192)
@click.option('--max-tool-turns', type=int, default=25)
@click.option(
    '--max-turns',
    type=int,
    default=None,
    help=
    'Override max autonomous turns (default: playbook persona.max_turns or 30).',
)
@click.option('--top-p', type=float, default=None)
@click.option('--top-k', type=int, default=None)
@click.option('--presence-penalty', type=float, default=None)
@click.option('--seed', type=int, default=None)
@click.option('--reasoning-effort', type=str, default=None)
@click.option('--thinking-level', type=str, default=None)
@click.option('--request-timeout', type=float, default=300.0)
@click.option(
    '--verifier-timeout',
    type=int,
    default=None,
    help=
    'Timeout in seconds for verify_commands (default: max(300, playbook timeout)).',
)
@click.option('--debug', is_flag=True, help='Enable verbose debug logging.')
def main(
    playbook,
    log_dir,
    skill_src,
    env_file,
    keep_workspace,
    agent_backend,
    agent_model,
    base_url,
    api_key,
    persona_backend,
    persona_model,
    persona_base_url,
    persona_api_key,
    grade,
    judge_model,
    judge_cli,
    offline_only,
    temperature,
    max_tokens,
    max_tool_turns,
    max_turns,
    top_p,
    top_k,
    presence_penalty,
    seed,
    reasoning_effort,
    thinking_level,
    request_timeout,
    verifier_timeout,
    debug,
):
  """Multi-turn process-skill test harness (Antigravity SDK or OpenAI)."""
  if env_file:
    load_env_file(env_file)

  if debug:
    logging.basicConfig(level=logging.DEBUG)

  resolved_agent_backend = (agent_backend or
                            ('openai' if base_url else 'agy-sdk')).lower()
  if persona_backend:
    resolved_persona_backend = persona_backend.lower()
  elif persona_base_url:
    resolved_persona_backend = 'openai'
  else:
    _maybe_load_gemini_key_env()
    if 'GEMINI_API_KEY' in os.environ:
      resolved_persona_backend = 'genai'
    elif base_url:
      resolved_persona_backend = 'openai'
    else:
      resolved_persona_backend = 'genai'

  if resolved_agent_backend == 'agy-sdk' or resolved_persona_backend == 'genai':
    _maybe_load_gemini_key_env()
    if 'GEMINI_API_KEY' not in os.environ:
      print(
          '❌ [ERROR]: GEMINI_API_KEY is required for agy-sdk / genai backends.',
          file=sys.stderr)
      sys.exit(1)

  playbooks = discover_playbooks(playbook)
  if not playbooks:
    print(f'❌ [ERROR]: No YAML playbooks found at {playbook}', file=sys.stderr)
    sys.exit(1)

  out_root = Path(log_dir).resolve()
  out_root.mkdir(parents=True, exist_ok=True)
  results: list[dict] = []
  judgments: list[dict] = []
  skipped: list[str] = []

  for pb_path in playbooks:
    with open(pb_path, 'r', encoding='utf-8') as f:
      meta = yaml.safe_load(f) or {}
    if offline_only and meta.get('network', 'offline') == 'live':
      print(f'⏭️ Skipping live-network playbook: {pb_path}')
      skipped.append(str(pb_path))
      continue
    rec = asyncio.run(
        run_playbook(
            playbook_path=str(pb_path),
            log_dir=str(out_root),
            skill_src=skill_src,
            keep_workspace=keep_workspace,
            agent_backend=resolved_agent_backend,
            cli_agent_model=agent_model,
            base_url=base_url,
            api_key=api_key,
            persona_backend=resolved_persona_backend,
            cli_persona_model=persona_model,
            persona_base_url=persona_base_url,
            persona_api_key=persona_api_key,
            grade=grade,
            judge_model=judge_model,
            judge_cli=judge_cli,
            temperature=temperature,
            max_tokens=max_tokens,
            max_tool_turns=max_tool_turns,
            cli_max_turns=max_turns,
            top_p=top_p,
            top_k=top_k,
            presence_penalty=presence_penalty,
            seed=seed,
            reasoning_effort=reasoning_effort,
            thinking_level=thinking_level,
            request_timeout=request_timeout,
            verifier_timeout=verifier_timeout,
        ))
    results.append({
        'item_id': rec['item_id'],
        'playbook_name': rec['playbook_name'],
        'network': rec['network'],
        'turns': rec['turns'],
        'elapsed_seconds': rec['elapsed_seconds'],
        'deterministic_passed': rec['deterministic']['passed'],
        'bucket': (rec['judgment'] or {}).get('bucket'),
        'passed': rec['passed'],
    })
    if rec.get('judgment'):
      judgments.append(rec['judgment'])

  if judgments:
    (out_root / 'process-judgments.json').write_text(
        json.dumps({
            'model': judge_model,
            'judgments': judgments
        }, indent=2) + '\n',
        encoding='utf-8',
    )

  summary = {
      'agent_backend': resolved_agent_backend,
      'agent_model': agent_model,
      'persona_backend': resolved_persona_backend,
      'persona_model': persona_model,
      'grade': grade,
      'total': len(results),
      'passed': sum(1 for r in results if r['passed'] is True),
      'failed': sum(1 for r in results if r['passed'] is False),
      'ungraded': sum(1 for r in results if r['passed'] is None),
      'skipped': skipped,
      'results': results,
  }
  (out_root / 'summary.json').write_text(
      json.dumps(summary, indent=2) + '\n', encoding='utf-8')

  any_failed = any(r['passed'] is False for r in results)
  sys.exit(1 if any_failed else 0)


if __name__ == '__main__':
  main()
