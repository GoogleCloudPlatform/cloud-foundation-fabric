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
"""Backend-agnostic simulated-user persona and scripted step-gate driver.

Supports both OpenAI-compatible endpoints (`openai`) and the Gemini API
(`genai`). Strictly simulates the user turn-by-turn (plus optional scripted
step gates for hybrid playbooks); post-run grading lives in `grader.py`.
"""

from dataclasses import dataclass
import json
import os
import re


@dataclass
class PersonaDecision:
  done: bool
  stuck: bool
  next_user_input: str
  note: str = ''


@dataclass
class StepGateDecision:
  passed: bool
  reasoning: str


_FENCE_RE = re.compile(r'```(?:json)?\s*(\{.*?\})\s*```', re.DOTALL)


def _extract_json_object(raw: str) -> dict:
  """Extract a JSON object from raw model text (tolerating code fences)."""
  s = (raw or '').strip()
  if not s:
    raise ValueError('Empty JSON response from persona backend')
  try:
    parsed = json.loads(s)
    if isinstance(parsed, dict):
      return parsed
  except json.JSONDecodeError:
    pass
  m = _FENCE_RE.search(s)
  if m:
    parsed = json.loads(m.group(1))
    if isinstance(parsed, dict):
      return parsed
  start = s.find('{')
  end = s.rfind('}')
  if start != -1 and end > start:
    parsed = json.loads(s[start:end + 1])
    if isinstance(parsed, dict):
      return parsed
  raise ValueError(f'Could not parse JSON object from response: {s[:300]}')


def _build_persona_prompt(
    persona_context: str,
    completion_hints: list[str],
    conversation_history: list[dict],
) -> str:
  hints = '\n'.join(f'- {h}' for h in completion_hints) or '(workflow finished)'
  history_text = '\n'.join(
      f'USER: {h["user"]}\nAGENT: {h["agent"]}\n' for h in conversation_history)
  return (
      'You are simulating a human user interacting with an AI assistant.\n'
      'Play your persona strictly: answer only what the assistant asks using '
      'your persona knowledge base, and do NOT grade or lecture the assistant.\n'
      '\n'
      'YOUR PERSONA AND KNOWLEDGE BASE:\n'
      f'{persona_context.strip()}\n'
      '\n'
      'CONVERSATION COMPLETION SIGNALS (stop when reached):\n'
      f'{hints}\n'
      '\n'
      'CONVERSATION HISTORY:\n'
      f'{history_text}\n'
      'Return ONLY a JSON object with these exact keys:\n'
      '- "done" (boolean): true if the assistant has reached the completion '
      'signal / final wrap-up so no further user reply is needed.\n'
      '- "stuck" (boolean): true if the assistant is looping, crashed, or '
      'refusing to proceed and further replies cannot advance the workflow.\n'
      '- "next_user_input" (string): your exact next reply as the user '
      '(empty string when done or stuck is true).\n'
      '- "note" (string): brief 1-sentence note on why you replied or stopped.\n'
  )


def _build_step_gate_prompt(expected_outcome: str, skill_response: str) -> str:
  return ('Check whether the assistant response satisfies this scripted step '
          'expectation.\n\n'
          f'OBJECTIVE: {expected_outcome}\n'
          f'ACTUAL RESPONSE:\n{skill_response}\n\n'
          'Return ONLY a JSON object with keys:\n'
          '- "passed" (boolean)\n'
          '- "reasoning" (string)\n')


class PersonaDriver:
  """Backend-agnostic driver for persona turns and scripted step gates."""

  def __init__(
      self,
      backend: str = 'genai',
      model: str = 'gemini-2.5-flash',
      base_url: str | None = None,
      api_key: str | None = None,
      request_timeout: float = 120.0,
      client=None,
  ):
    self.backend = backend.strip().lower()
    if self.backend not in ('openai', 'genai'):
      raise ValueError(
          f'Unsupported persona backend "{backend}" (expected openai or genai)')
    self.model = model
    self.base_url = base_url
    self.api_key = api_key
    self.request_timeout = request_timeout
    self._client = client

  def _ensure_client(self):
    if self._client is not None:
      return self._client
    if self.backend == 'openai':
      try:
        from openai import OpenAI  # pylint: disable=import-outside-toplevel
      except ImportError as exc:
        raise RuntimeError(
            'openai package is required for --persona-backend openai') from exc
      if not self.base_url:
        raise ValueError('--persona-base-url (or --base-url) is required for '
                         '--persona-backend openai')
      self._client = OpenAI(
          base_url=self.base_url,
          api_key=self.api_key or 'EMPTY',
          timeout=self.request_timeout,
      )
    else:
      try:
        from google import genai  # pylint: disable=import-outside-toplevel
      except ImportError as exc:
        raise RuntimeError(
            'google-genai package is required for --persona-backend genai'
        ) from exc
      api_key = self.api_key or os.environ.get('GEMINI_API_KEY')
      self._client = genai.Client(
          api_key=api_key) if api_key else genai.Client()
    return self._client

  def _call_json(self, prompt: str, schema_cls=None) -> dict:
    client = self._ensure_client()
    if self.backend == 'openai':
      kwargs: dict = {
          'model': self.model,
          'messages': [{
              'role': 'user',
              'content': prompt
          }],
          'temperature': 0.0,
          'response_format': {
              'type': 'json_object'
          },
      }
      try:
        resp = client.chat.completions.create(**kwargs)
      except Exception:  # pylint: disable=broad-except
        # Fallback for OpenAI-compatible servers that reject response_format.
        kwargs.pop('response_format', None)
        resp = client.chat.completions.create(**kwargs)
      content = resp.choices[0].message.content or ''
      return _extract_json_object(content)

    from google.genai import types  # pylint: disable=import-outside-toplevel
    cfg_kwargs: dict = {
        'response_mime_type': 'application/json',
        'temperature': 0.0,
    }
    if schema_cls is not None:
      cfg_kwargs['response_schema'] = schema_cls
    resp = client.models.generate_content(
        model=self.model,
        contents=prompt,
        config=types.GenerateContentConfig(**cfg_kwargs),
    )
    return _extract_json_object(resp.text or '')

  def next_turn(
      self,
      persona_context: str,
      completion_hints: list[str],
      conversation_history: list[dict],
  ) -> PersonaDecision:
    prompt = _build_persona_prompt(persona_context, completion_hints,
                                   conversation_history)
    schema_cls = None
    if self.backend == 'genai':
      from pydantic import BaseModel  # pylint: disable=import-outside-toplevel

      class _PersonaSchema(BaseModel):
        done: bool
        stuck: bool
        next_user_input: str
        note: str

      schema_cls = _PersonaSchema

    data = self._call_json(prompt, schema_cls=schema_cls)
    return PersonaDecision(
        done=bool(data.get('done', False)),
        stuck=bool(data.get('stuck', False)),
        next_user_input=str(data.get('next_user_input') or ''),
        note=str(data.get('note') or ''),
    )

  def check_scripted_step(
      self,
      expected_outcome: str,
      skill_response: str,
  ) -> StepGateDecision:
    prompt = _build_step_gate_prompt(expected_outcome, skill_response)
    schema_cls = None
    if self.backend == 'genai':
      from pydantic import BaseModel  # pylint: disable=import-outside-toplevel

      class _StepSchema(BaseModel):
        passed: bool
        reasoning: str

      schema_cls = _StepSchema

    data = self._call_json(prompt, schema_cls=schema_cls)
    return StepGateDecision(
        passed=bool(data.get('passed', False)),
        reasoning=str(data.get('reasoning') or ''),
    )
