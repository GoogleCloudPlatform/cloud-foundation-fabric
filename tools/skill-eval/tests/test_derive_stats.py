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
"""CPU test for tools/skill-eval/derive_stats.py."""

import pathlib
import sys

RUNNER_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(RUNNER_DIR) not in sys.path:
  sys.path.insert(0, str(RUNNER_DIR))


def test_derive_stats_counts_reasoning_content_and_tools():
  import derive_stats  # noqa: PLC0415

  record = {
      'item_id':
          'C01',
      'slice':
          'contributor',
      'finish': {
          'action': 'completed'
      },
      'turns':
          2,
      'elapsed_seconds':
          3.5,
      'usage': {
          'prompt_tokens': 30,
          'completion_tokens': 9
      },
      'files_read': ['a.tf', 'b.tf'],
      'messages': [
          {
              'role': 'system',
              'content': 'sys'
          },
          {
              'role':
                  'assistant',
              'content':
                  None,
              'reasoning_content':
                  'aa bb',
              'tool_calls': [{
                  'function': {
                      'name': 'bash'
                  }
              }, {
                  'function': {
                      'name': 'read'
                  }
              }]
          },
          {
              'role': 'tool',
              'content': 'out'
          },
          # Newer vLLM names the field `reasoning`.
          {
              'role': 'assistant',
              'content': 'final answer',
              'reasoning': 'cc'
          },
      ],
  }
  out = derive_stats.derive(record, count_tokens=lambda t: len(t.split()))
  assert out['reasoning_chars'] == 7 and out['content_chars'] == 12
  assert out['reasoning_tokens'] == 3 and out['content_tokens'] == 2
  assert out['tool_calls'] == 2
  assert out['tool_calls_by_name'] == {'bash': 1, 'read': 1}
  assert out['files_read'] == 2 and out['completion_tokens'] == 9
  assert derive_stats.derive(record)['reasoning_tokens'] is None
