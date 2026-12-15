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
"""Pluggable agent-under-test (SUT) session backends for skill-turn-harness.

Supports both the Antigravity Python SDK (`agy-sdk`) and any OpenAI-compatible
chat-completions endpoint (`openai`, reusing `tools/skill-eval/lib/`).
"""

import asyncio
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Callable

SKILL_EVAL_DIR = Path(__file__).resolve().parents[1] / 'skill-eval'
if str(SKILL_EVAL_DIR) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_DIR))

from lib import agent_loop  # noqa: E402
from lib import fabric_tools  # noqa: E402
from lib import pi_tools  # noqa: E402


@dataclass
class ThinkingDeltaEvent:
  text: str


@dataclass
class ToolCallEvent:
  name: str
  args: dict


@dataclass
class ErrorEvent:
  message: str


@dataclass
class TurnResult:
  text: str = ''
  tool_calls: list[dict] = field(default_factory=list)
  thinking: str = ''
  usage: dict = field(
      default_factory=lambda: {
          'prompt_tokens': 0,
          'completion_tokens': 0,
          'total_tokens': 0,
          'cached_tokens': None,
          'reasoning_tokens': None,
      })
  latency_seconds: float = 0.0
  internal_turns: int = 1
  error: str | None = None
  cap_hit: bool = False
  stopped_mid_reasoning: bool = False


TOOL_GROUPS: dict[str, set[str]] = {
    'shell': {'bash', 'run_shell_command', 'run_command', 'shell'},
    'write': {
        'write',
        'write_file',
        'write_to_file',
        'edit',
        'edit_file',
        'replace_file_content',
        'multi_replace_file_content',
        'replace',
    },
    'read': {'read', 'read_file', 'view_file'},
    'list': {'list_dir', 'list_directory', 'find_by_name'},
    'search': {'grep_search', 'search_directory', 'rg'},
}

TOOL_TO_GROUP: dict[str, str] = {
    alias: group for group, aliases in TOOL_GROUPS.items() for alias in aliases
}


def normalize_tool_name(name: str) -> str:
  """Map backend-specific tool names onto canonical cross-backend groups."""
  low = (name or '').strip().lower()
  return TOOL_TO_GROUP.get(low, low)


def _view_file_directory_check(args: dict) -> bool:
  """Predicate to check if the target of view_file is actually a directory."""
  path = args.get('AbsolutePath') or args.get('file_path') or args.get('path')
  if path:
    return os.path.isdir(path)
  return False


def discover_skills(skill_paths: list[Path],
                    workspace_dir: Path | None = None) -> list[dict]:
  """Discover SKILL.md entries from explicit skill directories or roots.

  Each entry returned contains `name`, `description`, and `dir` (resolved Path).
  """
  found: list[dict] = []
  seen: set[str] = set()

  def _add_skill_dir(sdir: Path) -> None:
    skill_md = sdir / 'SKILL.md'
    if not skill_md.is_file():
      return
    fm = fabric_tools.parse_skill_frontmatter(skill_md)
    name = str(fm.get('name') or sdir.name)
    if name in seen:
      return
    seen.add(name)
    found.append({
        'name': name,
        'description': str(fm.get('description') or '').strip(),
        'dir': sdir.resolve(),
    })

  for raw in skill_paths:
    p = raw.expanduser().resolve()
    if (p / 'SKILL.md').is_file():
      _add_skill_dir(p)
    elif p.is_dir():
      skills_sub = p / 'skills'
      scan_root = skills_sub if skills_sub.is_dir() else p
      for child in sorted(scan_root.iterdir()):
        if child.is_dir():
          _add_skill_dir(child)

  if not found and workspace_dir is not None:
    ws_skills = workspace_dir / 'skills'
    if ws_skills.is_dir():
      for child in sorted(ws_skills.iterdir()):
        if child.is_dir():
          _add_skill_dir(child)

  return found


def build_dialogue_system_prompt(
    cwd: str,
    available_skills: list[dict],
    extra_instructions: str = '',
) -> str:
  """Build a lean multi-turn system prompt for OpenAI-compatible SUT runs."""
  lines = [
      'You are a Cloud Foundation Fabric (CFF) and FAST assistant working '
      'interactively with a user inside a local workspace.',
      '',
      'Available tools:',
      '- read: Read file contents',
      '- bash: Execute shell commands in the workspace',
      '- edit: Make precise file edits with exact text replacement',
      '- write: Create or overwrite files',
      '',
      'Guidelines:',
      '- Keep all generated files and configuration directories strictly '
      'relative to the current working directory (CWD); never read or write '
      'outside the workspace.',
      '- Use read to inspect files and bash for directory listing or commands.',
      '- Check <available_skills> first: when a skill matches the request, '
      'read its SKILL.md and follow its workflow, step order, and reference '
      'documents strictly.',
      '- When you need user input or confirmation, ask clearly in your '
      'assistant response and stop without calling further tools so the user '
      'can reply on the next turn.',
      '',
      f'Current working directory: {cwd}',
  ]
  if extra_instructions:
    lines.extend(['', extra_instructions.strip()])
  prompt = '\n'.join(lines) + '\n'
  if available_skills:
    prompt += fabric_tools.format_available_skills_block(available_skills)
  return prompt


DEFAULT_VERIFIER_TIMEOUT = 300
_AGY_THINKING_SUFFIXES = ('minimal', 'low', 'medium', 'high')


def normalize_agy_model_and_thinking(
    model: str | None,
    thinking_level: str | None = None,
) -> tuple[str | None, str | None]:
  """Strip -minimal/-low/-medium/-high suffix for Gemini v1beta API models."""
  resolved_thinking = (thinking_level or '').strip().lower() or None
  if not model:
    return model, resolved_thinking
  low = model.strip()
  for suffix in _AGY_THINKING_SUFFIXES:
    tag = f'-{suffix}'
    if low.lower().endswith(tag) and len(low) > len(tag):
      if resolved_thinking is None:
        resolved_thinking = suffix
      return low[:-len(tag)], resolved_thinking
  return low, resolved_thinking


class AgentSession:
  """Abstract stateful multi-turn agent-under-test session."""

  async def __aenter__(self) -> 'AgentSession':
    return self

  async def __aexit__(self, exc_type, exc, tb) -> None:
    return None

  async def send(
      self,
      user_input: str,
      on_event: Callable[[Any], None] | None = None,
      timeout: int | None = None,
  ) -> TurnResult:
    raise NotImplementedError

  def context_tokens(self) -> int | None:
    return None

  def raw_messages(self) -> list[dict]:
    return []

  def run_verifier_cmd(
      self, command: str,
      timeout: int = DEFAULT_VERIFIER_TIMEOUT) -> tuple[int, str]:
    raise NotImplementedError


class AgySdkSession(AgentSession):
  """Antigravity Python SDK (`google-antigravity`) SUT backend."""

  def __init__(
      self,
      workspace_dir: Path,
      log_dir: Path,
      model: str | None = None,
      api_key: str | None = None,
      skills_paths: list[str] | None = None,
      network: str = 'offline',
      thinking_level: str | None = None,
      system_instructions: str = '',
  ):
    self.workspace_dir = Path(workspace_dir).resolve()
    self.log_dir = Path(log_dir).resolve()
    self.model, self.thinking_level = normalize_agy_model_and_thinking(
        model, thinking_level)
    self.api_key = api_key or os.environ.get('GEMINI_API_KEY')
    self.skills_paths = list(skills_paths or [])
    self.network = network
    self.system_instructions = system_instructions
    self._agent_cm = None
    self._agent = None
    self._agy_types = None

  async def __aenter__(self) -> 'AgySdkSession':
    try:
      from google.antigravity import Agent, LocalAgentConfig  # pylint: disable=import-outside-toplevel
      from google.antigravity import types as agy_types  # pylint: disable=import-outside-toplevel
      from google.antigravity.hooks import policy  # pylint: disable=import-outside-toplevel
    except ImportError as exc:
      raise RuntimeError(
          'google-antigravity SDK is not installed; install it or pass '
          '--agent-backend openai') from exc

    self._agy_types = agy_types
    staged_skill_paths: list[str] = []
    if self.skills_paths:
      import shutil  # pylint: disable=import-outside-toplevel
      discovered = discover_skills([Path(p) for p in self.skills_paths])
      for sk in discovered:
        src_dir = sk['dir']
        if self.workspace_dir in src_dir.parents or src_dir == self.workspace_dir:
          staged_skill_paths.append(str(src_dir))
          continue
        dst_dir = self.workspace_dir / '.agents' / 'skills' / sk['name']
        if dst_dir.exists():
          shutil.rmtree(dst_dir)
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src_dir, dst_dir)
        staged_skill_paths.append(str(dst_dir))

    enabled_tools = [
        agy_types.BuiltinTools.VIEW_FILE,
        agy_types.BuiltinTools.LIST_DIR,
        agy_types.BuiltinTools.SEARCH_DIR,
        agy_types.BuiltinTools.FIND_FILE,
        agy_types.BuiltinTools.CREATE_FILE,
        agy_types.BuiltinTools.EDIT_FILE,
    ]
    if self.network == 'live':
      enabled_tools.append(agy_types.BuiltinTools.RUN_COMMAND)

    capabilities = agy_types.CapabilitiesConfig(
        enable_subagents=False,
        enabled_tools=enabled_tools,
    )

    policies = [
        policy.deny(
            agy_types.BuiltinTools.VIEW_FILE.value,
            when=_view_file_directory_check,
            name=('Rejection: Path is a directory, not a file. '
                  'Use list_directory to inspect it.'),
        ),
        policy.deny(
            agy_types.BuiltinTools.ASK_QUESTION.value,
            name='Interactive question tool disabled in harness; ask in text.',
        ),
    ]
    if self.network == 'live':
      policies.append(policy.allow_all())
    else:
      policies.extend([
          policy.deny(
              agy_types.BuiltinTools.RUN_COMMAND.value,
              name='Shell execution disabled in offline mode.',
          ),
          policy.allow_all(),
      ])

    config_kwargs: dict[str, Any] = {
        'skills_paths': staged_skill_paths,
        'capabilities': capabilities,
        'policies': policies,
        'workspaces': [str(self.workspace_dir)],
        'save_dir': str(self.log_dir),
        'system_instructions': self.system_instructions,
    }
    if (self.thinking_level and self.model and
        hasattr(agy_types, 'GeminiConfig') and
        hasattr(agy_types, 'ThinkingLevel')):
      config_kwargs['gemini_config'] = agy_types.GeminiConfig(
          api_key=self.api_key,
          models=agy_types.ModelConfig(default=agy_types.ModelEntry(
              name=self.model,
              generation=agy_types.GenerationConfig(
                  thinking_level=agy_types.ThinkingLevel(self.thinking_level)),
          )),
      )
    else:
      config_kwargs['model'] = self.model
      config_kwargs['api_key'] = self.api_key

    config = LocalAgentConfig(**config_kwargs)
    self._agent_cm = Agent(config)
    self._agent = await self._agent_cm.__aenter__()
    return self

  async def __aexit__(self, exc_type, exc, tb) -> None:
    if self._agent_cm is not None:
      await self._agent_cm.__aexit__(exc_type, exc, tb)
      self._agent_cm = None
      self._agent = None

  def context_tokens(self) -> int | None:
    if self._agent is None:
      return None
    try:
      usage = self._agent.conversation.last_turn_usage
      if usage and usage.prompt_token_count is not None:
        return int(usage.prompt_token_count)
    except Exception:  # pylint: disable=broad-except
      pass
    return None

  @staticmethod
  def _usage_from_metadata(usage) -> dict:
    out: dict[str, int | None] = {
        'prompt_tokens': 0,
        'completion_tokens': 0,
        'total_tokens': 0,
        'cached_tokens': None,
        'reasoning_tokens': None,
    }
    if usage is None:
      return out
    pt = getattr(usage, 'prompt_token_count', None)
    ct = getattr(usage, 'candidates_token_count', None)
    tt = getattr(usage, 'thoughts_token_count', None)
    cc = getattr(usage, 'cached_content_token_count', None)
    tot = getattr(usage, 'total_token_count', None)
    out['prompt_tokens'] = int(pt or 0)
    if cc is not None:
      out['cached_tokens'] = int(cc)
    if tt is not None:
      out['reasoning_tokens'] = int(tt)
    out['completion_tokens'] = int(ct or 0) + int(tt or 0)
    out['total_tokens'] = int(tot or
                              (out['prompt_tokens'] + out['completion_tokens']))
    return out

  def _extract_usage(self) -> dict:
    if self._agent is None:
      return self._usage_from_metadata(None)
    try:
      return self._usage_from_metadata(self._agent.conversation.last_turn_usage)
    except Exception:  # pylint: disable=broad-except
      return self._usage_from_metadata(None)

  async def send(
      self,
      user_input: str,
      on_event: Callable[[Any], None] | None = None,
      timeout: int | None = None,
  ) -> TurnResult:
    assert self._agent is not None
    agy_types = self._agy_types
    t0 = time.monotonic()
    tool_calls: list[dict] = []
    thinking_parts: list[str] = []
    printed_calls: set[str] = set()
    step_usage: dict[str, int | None] = {
        'prompt_tokens': 0,
        'completion_tokens': 0,
        'total_tokens': 0,
        'cached_tokens': None,
        'reasoning_tokens': None,
    }
    saw_step_usage = False

    async def _run() -> str:
      nonlocal saw_step_usage
      await self._agent.conversation.send(user_input)
      async for step_obj in self._agent.conversation.receive_steps():
        if step_obj.thinking_delta:
          thinking_parts.append(step_obj.thinking_delta)
          if on_event is not None:
            on_event(ThinkingDeltaEvent(text=step_obj.thinking_delta))
        if step_obj.type == agy_types.StepType.TOOL_CALL:
          for tc in step_obj.tool_calls:
            if tc.id not in printed_calls:
              printed_calls.add(tc.id)
              tc_rec = {'name': tc.name, 'args': dict(tc.args)}
              tool_calls.append(tc_rec)
              if on_event is not None:
                on_event(ToolCallEvent(name=tc.name, args=dict(tc.args)))
        if step_obj.status == agy_types.StepStatus.ERROR:
          if on_event is not None:
            on_event(ErrorEvent(message=step_obj.error or 'Unknown step error'))
        um = getattr(step_obj, 'usage_metadata', None)
        if um is not None:
          su = self._usage_from_metadata(um)
          if su['total_tokens'] or su['prompt_tokens'] or su[
              'completion_tokens']:
            saw_step_usage = True
            for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
              step_usage[k] = int(step_usage[k] or 0) + int(su[k] or 0)
            for k in ('cached_tokens', 'reasoning_tokens'):
              if su[k] is not None:
                step_usage[k] = int(step_usage[k] or 0) + int(su[k])
      return self._agent.conversation.last_response or ''

    try:
      if timeout:
        text = await asyncio.wait_for(_run(), timeout=timeout)
      else:
        text = await _run()
      conv_usage = self._extract_usage()
      final_usage = conv_usage if (
          conv_usage['total_tokens'] or conv_usage['prompt_tokens'] or
          conv_usage['completion_tokens']) else (
              step_usage if saw_step_usage else conv_usage)
      return TurnResult(
          text=text,
          tool_calls=tool_calls,
          thinking=''.join(thinking_parts),
          usage=final_usage,
          latency_seconds=round(time.monotonic() - t0, 2),
      )
    except asyncio.TimeoutError:
      return TurnResult(
          text=f'SYSTEM_ERROR: Timeout ({timeout}s)',
          tool_calls=tool_calls,
          thinking=''.join(thinking_parts),
          latency_seconds=round(time.monotonic() - t0, 2),
          error=f'Timeout after {timeout}s',
      )
    except Exception as exc:  # pylint: disable=broad-except
      return TurnResult(
          text=f'SYSTEM_ERROR: {exc}',
          tool_calls=tool_calls,
          thinking=''.join(thinking_parts),
          latency_seconds=round(time.monotonic() - t0, 2),
          error=str(exc),
      )

  def run_verifier_cmd(
      self, command: str,
      timeout: int = DEFAULT_VERIFIER_TIMEOUT) -> tuple[int, str]:
    import subprocess  # pylint: disable=import-outside-toplevel
    env = dict(os.environ)
    if sys.prefix != sys.base_prefix:
      venv_bin = str(Path(sys.executable).resolve().parent)
      env['PATH'] = venv_bin + ':' + env.get('PATH', '')
    try:
      proc = subprocess.run(
          ['bash', '-c', command],
          cwd=str(self.workspace_dir),
          stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,
          stderr=subprocess.STDOUT,
          text=True,
          errors='replace',
          env=env,
          timeout=timeout,
      )
      return proc.returncode, proc.stdout or ''
    except subprocess.TimeoutExpired as exc:
      partial = exc.output or ''
      if isinstance(partial, bytes):
        partial = partial.decode('utf-8', errors='replace')
      return -1, f'{partial}\nTimed out after {timeout}s'.strip()


class OpenAISession(AgentSession):
  """OpenAI-compatible SUT session reusing `tools/skill-eval/lib/`."""

  def __init__(
      self,
      workspace_dir: Path,
      model: str,
      base_url: str,
      api_key: str = 'EMPTY',
      skill_paths: list[Path] | None = None,
      network: str = 'offline',
      system_instructions: str = '',
      max_tool_turns_per_step: int = 25,
      temperature: float = 0.7,
      max_tokens: int = 8192,
      top_p: float | None = None,
      top_k: int | None = None,
      presence_penalty: float | None = None,
      seed: int | None = None,
      reasoning_effort: str | None = None,
      thinking_level: str | None = None,
      request_timeout: float = 300.0,
      client=None,
  ):
    self.workspace_dir = Path(workspace_dir).resolve()
    self.model = model
    self.base_url = base_url
    self.api_key = api_key
    self.skill_paths = list(skill_paths or [])
    self.network = network
    self.system_instructions = system_instructions
    self.max_tool_turns_per_step = max_tool_turns_per_step
    self.temperature = temperature
    self.max_tokens = max_tokens
    self.top_p = top_p
    self.top_k = top_k
    self.presence_penalty = presence_penalty
    self.seed = seed
    self.reasoning_effort = reasoning_effort
    self.thinking_level = thinking_level
    self.request_timeout = request_timeout
    self._injected_client = client
    self._client = None
    self._sandbox: pi_tools.WorkspaceSandbox | None = None
    self._tools: list[dict] = []
    self._system_prompt: str = ''
    self._messages: list[dict] = []
    self._last_prompt_tokens: int | None = None

  async def __aenter__(self) -> 'OpenAISession':
    if self._injected_client is not None:
      self._client = self._injected_client
    else:
      try:
        from openai import OpenAI  # pylint: disable=import-outside-toplevel
      except ImportError as exc:
        raise RuntimeError(
            'openai package is not installed; install openai or run via uv'
        ) from exc
      self._client = OpenAI(
          base_url=self.base_url,
          api_key=self.api_key,
          timeout=self.request_timeout,
      )

    use_bwrap = (self.network != 'live')
    virtual_root = Path('/workspace') if use_bwrap else self.workspace_dir
    discovered = discover_skills(self.skill_paths,
                                 workspace_dir=self.workspace_dir)
    extra_ro_mounts: dict[str, Path] = {}
    available_skills: list[dict] = []
    for sk in discovered:
      mount_rel = f'.agents/skills/{sk["name"]}'
      extra_ro_mounts[mount_rel] = sk['dir']
      loc = (str(virtual_root / mount_rel /
                 'SKILL.md') if use_bwrap else str(sk['dir'] / 'SKILL.md'))
      available_skills.append({
          'name': sk['name'],
          'description': sk['description'],
          'path': loc,
      })

    extra_path_dirs = list(fabric_tools.default_extra_path_dirs())
    if sys.prefix != sys.base_prefix:
      venv_bin = str(Path(sys.executable).parent)
      if venv_bin not in extra_path_dirs:
        extra_path_dirs.append(venv_bin)

    self._sandbox = pi_tools.WorkspaceSandbox(
        root=self.workspace_dir,
        writable=True,
        use_bwrap=use_bwrap,
        extra_ro_mounts=extra_ro_mounts,
        extra_path_dirs=extra_path_dirs,
        virtual_root=virtual_root,
        bwrap_setup=fabric_tools.make_bwrap_setup() if use_bwrap else None,
    )
    self._tools = pi_tools.tool_schemas(
        writable=True,
        include_provider_schema=False,
        include_stop_tool=False,
    )
    self._system_prompt = build_dialogue_system_prompt(
        cwd=str(virtual_root),
        available_skills=available_skills,
        extra_instructions=self.system_instructions,
    )
    self._messages = [{'role': 'system', 'content': self._system_prompt}]
    return self

  async def __aexit__(self, exc_type, exc, tb) -> None:
    self._sandbox = None

  def context_tokens(self) -> int | None:
    return self._last_prompt_tokens

  def raw_messages(self) -> list[dict]:
    return list(self._messages)

  async def send(
      self,
      user_input: str,
      on_event: Callable[[Any], None] | None = None,
      timeout: int | None = None,
  ) -> TurnResult:
    assert self._client is not None and self._sandbox is not None
    t0 = time.monotonic()
    tool_calls: list[dict] = []

    def _on_tool_call(name: str, args: dict) -> None:
      tool_calls.append({'name': name, 'args': dict(args)})
      if on_event is not None:
        on_event(ToolCallEvent(name=name, args=dict(args)))

    prev_len = len(self._messages)

    def _run_sync() -> dict:
      return agent_loop.run_agent_loop(
          client=self._client,
          model=self.model,
          system_prompt='',
          user_prompt=user_input,
          tools=self._tools,
          sandbox=self._sandbox,
          max_turns=self.max_tool_turns_per_step,
          temperature=self.temperature,
          max_tokens=self.max_tokens,
          top_p=self.top_p,
          top_k=self.top_k,
          presence_penalty=self.presence_penalty,
          seed=self.seed,
          reasoning_effort=self.reasoning_effort,
          thinking_level=self.thinking_level,
          messages=self._messages,
          on_tool_call=_on_tool_call,
      )

    try:
      if timeout:
        res = await asyncio.wait_for(asyncio.to_thread(_run_sync),
                                     timeout=timeout)
      else:
        res = await asyncio.to_thread(_run_sync)
    except asyncio.TimeoutError:
      return TurnResult(
          text=f'SYSTEM_ERROR: Timeout ({timeout}s)',
          tool_calls=tool_calls,
          latency_seconds=round(time.monotonic() - t0, 2),
          error=f'Timeout after {timeout}s',
      )
    except Exception as exc:  # pylint: disable=broad-except
      return TurnResult(
          text=f'SYSTEM_ERROR: {exc}',
          tool_calls=tool_calls,
          latency_seconds=round(time.monotonic() - t0, 2),
          error=str(exc),
      )

    self._messages = res['messages']
    new_msgs = self._messages[prev_len:]
    thinking_parts = [
        m['reasoning_content']
        for m in new_msgs
        if m.get('role') == 'assistant' and m.get('reasoning_content')
    ]
    thinking = '\n'.join(thinking_parts)
    if thinking and on_event is not None:
      on_event(ThinkingDeltaEvent(text=thinking))

    telemetry = res.get('turn_telemetry') or []
    if telemetry:
      last_pt = telemetry[-1].get('prompt_tokens')
      if last_pt:
        self._last_prompt_tokens = int(last_pt)

    finish = res.get('finish') or {}
    action = finish.get('action', '')
    args = finish.get('args') or {}
    if action in ('error', 'context_length_exceeded'):
      err = args.get('error') or action
      if on_event is not None:
        on_event(ErrorEvent(message=err))
      return TurnResult(
          text=f'SYSTEM_ERROR: {err}',
          tool_calls=tool_calls,
          thinking=thinking,
          usage=res.get('usage') or {},
          latency_seconds=round(time.monotonic() - t0, 2),
          internal_turns=res.get('turns', 1),
          error=err,
          cap_hit=bool(res.get('cap_hit')),
          stopped_mid_reasoning=bool(res.get('stopped_mid_reasoning')),
      )

    text = str(args.get('text') or '')
    if not text:
      for m in reversed(new_msgs):
        if m.get('role') == 'assistant' and m.get('content'):
          text = str(m['content'])
          break

    return TurnResult(
        text=text,
        tool_calls=tool_calls,
        thinking=thinking,
        usage=res.get('usage') or {},
        latency_seconds=round(time.monotonic() - t0, 2),
        internal_turns=res.get('turns', 1),
        cap_hit=bool(res.get('cap_hit')),
        stopped_mid_reasoning=bool(res.get('stopped_mid_reasoning')),
    )

  def run_verifier_cmd(
      self, command: str,
      timeout: int = DEFAULT_VERIFIER_TIMEOUT) -> tuple[int, str]:
    assert self._sandbox is not None
    return self._sandbox.run_host_verifier_cmd(command, timeout=timeout)
