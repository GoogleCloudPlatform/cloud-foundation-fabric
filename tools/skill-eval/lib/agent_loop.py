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
"""Shared OpenAI-compatible multi-turn and single-turn (`deep`) execution loop.

Also provides idempotent `git archive` snapshot materialisation (no `.git`
directory inside the extracted snapshot).
"""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

# Empty content on `stop` above this completion-token count is classified as
# mid-reasoning end-of-turn collapse rather than a quoted-special-token hiccup.
MID_REASONING_STOP_MIN_TOKENS = 1000


def _normalize_rel_path(p: str) -> str:
  s = str(p).strip().strip('/')
  while s.startswith('./'):
    s = s[2:].strip('/')
  return s


def materialize_snapshot(
    repo_path: Path,
    commit: str,
    cache_dir: Path,
    subpaths: list[str] | None = None,
    exclude_paths: list[str] | None = None,
) -> Path:
  """Extract a pinned git commit via `git archive` without touching worktrees.

  When `exclude_paths` is set, matching repo-relative directories or files are
  omitted during tar extraction and verified absent afterward so eval suites or
  private trees can never leak into a mounted workspace.
  """
  norm_sub = tuple(
      _normalize_rel_path(p)
      for p in (subpaths or ())
      if _normalize_rel_path(p))
  norm_exc = tuple(
      sorted({
          _normalize_rel_path(p)
          for p in (exclude_paths or ())
          if _normalize_rel_path(p)
      }))
  if not norm_sub and not norm_exc:
    key = commit
  else:
    sig_payload = json.dumps({
        'sub': norm_sub,
        'exc': norm_exc
    }, sort_keys=True).encode('utf-8')
    digest = hashlib.sha256(sig_payload).hexdigest()[:10]
    key = f'{commit[:12]}-{digest}'
  target = cache_dir / key
  marker = target / '.snapshot_complete'
  if marker.is_file():
    return target
  if target.exists():
    shutil.rmtree(target)
  target.mkdir(parents=True, exist_ok=True)
  archive_cmd = ['git', '-C', str(repo_path), 'archive', '--format=tar', commit]
  if norm_sub:
    archive_cmd.append('--')
    archive_cmd.extend(norm_sub)
  tar_cmd = ['tar', '-xf', '-', '-C', str(target)]
  for exc in norm_exc:
    tar_cmd.extend(['--exclude', exc, '--exclude', f'./{exc}'])
  p1 = subprocess.Popen(archive_cmd, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE)
  p2 = subprocess.Popen(tar_cmd, stdin=p1.stdout, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE)
  assert p1.stdout is not None
  p1.stdout.close()
  _, err2 = p2.communicate()
  _, err1 = p1.communicate()
  if p1.returncode != 0 or p2.returncode != 0:
    raise RuntimeError(
        f'git archive failed for {repo_path}@{commit}: '
        f'{err1.decode(errors="replace")} {err2.decode(errors="replace")}')
  for exc in norm_exc:
    leaked = target / exc
    if leaked.is_dir() and not leaked.is_symlink():
      shutil.rmtree(leaked)
    elif leaked.exists() or leaked.is_symlink():
      leaked.unlink()
  marker.write_text(commit + '\n', encoding='utf-8')
  return target


def read_git_file(repo_path: Path, commit: str, rel_path: str) -> str:
  """Read a single file directly from a pinned commit via `git show`."""
  proc = subprocess.run(
      ['git', '-C', str(repo_path), 'show', f'{commit}:{rel_path}'],
      stdout=subprocess.PIPE,
      stderr=subprocess.PIPE,
      text=True,
      errors='replace',
      check=False,
  )
  if proc.returncode != 0:
    raise FileNotFoundError(
        f'git show failed for {repo_path}@{commit}:{rel_path}: {proc.stderr.strip()}'
    )
  return proc.stdout


def _extract_reasoning(msg) -> str:
  for attr in ('reasoning_content', 'reasoning'):
    val = getattr(msg, attr, None)
    if val is None and hasattr(msg, 'model_extra') and msg.model_extra:
      val = msg.model_extra.get(attr)
    if val:
      return str(val)
  return ''


def _extract_reasoning_tokens(usage) -> int | None:
  if not usage:
    return None
  details = getattr(usage, 'completion_tokens_details', None)
  if details is None and hasattr(usage, 'model_extra') and usage.model_extra:
    details = usage.model_extra.get('completion_tokens_details')
  if isinstance(details, dict):
    val = details.get('reasoning_tokens')
    return int(val) if val is not None else None
  val = getattr(details, 'reasoning_tokens', None)
  return int(val) if val is not None else None


def _extract_cached_tokens(usage) -> int | None:
  if not usage:
    return None
  details = getattr(usage, 'prompt_tokens_details', None)
  if details is None and hasattr(usage, 'model_extra') and usage.model_extra:
    details = usage.model_extra.get('prompt_tokens_details')
  if isinstance(details, dict):
    val = details.get('cached_tokens')
    return int(val) if val is not None else None
  val = getattr(details, 'cached_tokens', None)
  return int(val) if val is not None else None


def run_agent_loop(
    client,
    model: str,
    system_prompt: str,
    user_prompt: str,
    tools: list[dict],
    sandbox,
    max_turns: int,
    temperature: float,
    max_tokens: int,
    max_nudges: int = 2,
    length_nudge: str | None = None,
    empty_nudge: str | None = None,
    turn_budget_notices: tuple[int, ...] = (),
    top_p: float | None = None,
    top_k: int | None = None,
    min_p: float | None = None,
    presence_penalty: float | None = None,
    repetition_penalty: float | None = None,
    seed: int | None = None,
    chat_template_kwargs: dict | None = None,
    reasoning_effort: str | None = None,
    thinking_level: str | None = None,
    extra_body_override: dict | None = None,
    on_turn=None,
    messages: list[dict] | None = None,
    on_tool_call=None,
) -> dict:
  """Run OpenAI-compatible multi-turn tool loop or single-turn (`tools=[]`) call.

  When `messages` is provided, continues from a copy of that history (prepending
  `system_prompt` only if `messages` is empty) so multi-turn dialogue harnesses
  can persist state across user replies.
  """
  if messages is None:
    messages = []
  else:
    messages = list(messages)
  if not messages and system_prompt:
    messages.append({'role': 'system', 'content': system_prompt})
  if user_prompt:
    messages.append({'role': 'user', 'content': user_prompt})

  usage_totals = {
      'prompt_tokens': 0,
      'completion_tokens': 0,
      'total_tokens': 0,
      'cached_tokens': 0,
      'reasoning_tokens': 0,
  }
  has_cached_tokens = False
  has_reasoning_tokens = False
  reasoning_chars = 0
  turn_finish_reasons: list[str] = []
  turn_telemetry: list[dict] = []
  t0 = time.monotonic()
  finish = {'action': 'max_turns_exceeded', 'args': {}}
  turns = 0
  nudges_used = 0
  tool_names = ', '.join(t['function']['name'] for t in tools)
  single_turn = (not tools) or max_turns <= 1

  req_kwargs: dict = {
      'model': model,
      'temperature': temperature,
      'max_tokens': max_tokens,
  }
  if tools:
    req_kwargs['tools'] = tools
    req_kwargs['tool_choice'] = 'auto'
  if top_p is not None:
    req_kwargs['top_p'] = top_p
  if presence_penalty is not None:
    req_kwargs['presence_penalty'] = presence_penalty
  if seed is not None:
    req_kwargs['seed'] = seed
  if reasoning_effort:
    req_kwargs['reasoning_effort'] = reasoning_effort

  extra_body: dict = {}
  if top_k is not None and top_k > 0:
    extra_body['top_k'] = top_k
  if min_p is not None:
    extra_body['min_p'] = min_p
  if repetition_penalty is not None:
    extra_body['repetition_penalty'] = repetition_penalty
  if chat_template_kwargs:
    extra_body['chat_template_kwargs'] = chat_template_kwargs
  if thinking_level:
    extra_body['thinking_level'] = thinking_level
  if extra_body_override:
    extra_body.update(extra_body_override)
  if extra_body:
    req_kwargs['extra_body'] = extra_body

  for turn in range(1, max_turns + 1):
    t_turn = time.monotonic()
    try:
      resp = client.chat.completions.create(messages=messages, **req_kwargs)
    except Exception as exc:  # pylint: disable=broad-except
      err_str = str(exc)
      err_low = err_str.lower()
      action = ('context_length_exceeded' if
                ('maximum context length' in err_low or
                 'context_length_exceeded' in err_low or
                 'context length' in err_low) else 'error')
      finish = {
          'action': action,
          'args': {
              'error': err_str,
              'failed_turn': turn,
          },
      }
      break
    turns = turn
    turn_latency = round(time.monotonic() - t_turn, 2)
    usage = getattr(resp, 'usage', None)
    turn_prompt_tokens = 0
    turn_comp_tokens = 0
    ctok = None
    rtok = None
    if usage:
      turn_prompt_tokens = getattr(usage, 'prompt_tokens', 0) or 0
      usage_totals['prompt_tokens'] += turn_prompt_tokens
      turn_comp_tokens = getattr(usage, 'completion_tokens', 0) or 0
      usage_totals['completion_tokens'] += turn_comp_tokens
      usage_totals['total_tokens'] += getattr(usage, 'total_tokens', 0) or 0
      ctok = _extract_cached_tokens(usage)
      if ctok is not None:
        has_cached_tokens = True
        usage_totals['cached_tokens'] += ctok
      rtok = _extract_reasoning_tokens(usage)
      if rtok is not None:
        has_reasoning_tokens = True
        usage_totals['reasoning_tokens'] += rtok

    choice = resp.choices[0]
    fr = getattr(choice, 'finish_reason', '') or ''
    turn_finish_reasons.append(fr)
    msg = choice.message
    reasoning = _extract_reasoning(msg)
    reasoning_chars += len(reasoning)
    tool_calls = getattr(msg, 'tool_calls', None) or []

    turn_rec = {
        'turn':
            turn,
        'latency_seconds':
            turn_latency,
        'tool_seconds':
            0.0,
        'reasoning_chars':
            len(reasoning),
        'content_chars':
            len(msg.content or ''),
        'cached_tokens':
            ctok,
        'reasoning_tokens':
            rtok,
        'prompt_tokens':
            turn_prompt_tokens,
        'completion_tokens':
            turn_comp_tokens,
        'finish_reason':
            fr,
        'tool_calls': [tc.function.name for tc in tool_calls] if
                      (tool_calls and tools) else [],
    }
    turn_telemetry.append(turn_rec)
    if on_turn is not None:
      on_turn(turn_rec)

    assistant_record: dict = {
        'role': 'assistant',
        'content': msg.content,
    }
    if reasoning:
      assistant_record['reasoning_content'] = reasoning

    if tool_calls and tools:
      assistant_record['tool_calls'] = [{
          'id': tc.id,
          'type': 'function',
          'function': {
              'name': tc.function.name,
              'arguments': tc.function.arguments,
          },
      } for tc in tool_calls]
    messages.append(assistant_record)

    if not tool_calls or not tools:
      text = (msg.content or '').strip()
      if (not single_turn and (fr == 'length' or not text) and
          nudges_used < max_nudges and turn < max_turns):
        nudges_used += 1
        if fr == 'length':
          if length_nudge is not None:
            nudge = length_nudge.format(tool_names=tool_names)
          else:
            nudge = (
                'Your previous turn reached the per-turn token limit before '
                'finishing. Keep reasoning brief and either call one of the '
                f'available tools ({tool_names}) or provide your complete final '
                'response directly.')
        else:
          if empty_nudge is not None:
            nudge = empty_nudge.format(tool_names=tool_names)
          else:
            nudge = (
                'Your previous turn returned no tool call and no final response '
                f'(available tools: {tool_names}). Continue by calling a tool or '
                'providing your complete final response directly.')
        messages.append({'role': 'user', 'content': nudge})
        continue

      if fr == 'length':
        finish = {'action': 'length_stop', 'args': {'text': msg.content or ''}}
      elif not text:
        finish = {'action': 'empty_stop', 'args': {'text': ''}}
      else:
        finish = {'action': 'completed', 'args': {'text': msg.content or ''}}
      break

    terminal = None
    t_tools = time.monotonic()
    for tc in tool_calls:
      try:
        parsed_args = json.loads(tc.function.arguments or '{}')
      except json.JSONDecodeError as exc:
        tool_out = f'Error: invalid JSON arguments: {exc}'
        parsed_args = None
      if parsed_args is not None:
        if on_tool_call is not None:
          on_tool_call(tc.function.name, parsed_args)
        tool_out, maybe_term = sandbox.execute(tc.function.name, parsed_args)
        if maybe_term is not None:
          terminal = maybe_term
      messages.append({
          'role': 'tool',
          'tool_call_id': tc.id,
          'content': tool_out,
      })
    turn_rec['tool_seconds'] = round(time.monotonic() - t_tools, 3)

    if terminal is not None:
      finish = terminal
      break

    remaining = max_turns - turn
    if (not single_turn and turn_budget_notices and max_turns >= 10 and
        remaining in turn_budget_notices):
      messages.append({
          'role':
              'user',
          'content':
              (f'[Turn budget notice: {remaining} turn(s) remaining. '
               'Wrap up any final verification and deliver your complete '
               'final response or terminal tool call.]'),
      })

  if not has_cached_tokens:
    usage_totals['cached_tokens'] = None
  if not has_reasoning_tokens:
    usage_totals['reasoning_tokens'] = None

  cap_hit = (finish['action'] == 'length_stop' or
             (bool(turn_finish_reasons) and
              turn_finish_reasons[-1] == 'length'))
  stopped_mid_reasoning = (
      finish['action'] == 'empty_stop' and bool(turn_finish_reasons) and
      turn_finish_reasons[-1] == 'stop' and
      (usage_totals['completion_tokens'] > MID_REASONING_STOP_MIN_TOKENS or
       reasoning_chars > 4000))

  return {
      'turns': turns,
      'nudges_used': nudges_used,
      'elapsed_seconds': round(time.monotonic() - t0, 2),
      'usage': usage_totals,
      'reasoning_chars': reasoning_chars,
      'turn_finish_reasons': turn_finish_reasons,
      'turn_telemetry': turn_telemetry,
      'cap_hit': cap_hit,
      'stopped_mid_reasoning': stopped_mid_reasoning,
      'finish': finish,
      'messages': messages,
  }
