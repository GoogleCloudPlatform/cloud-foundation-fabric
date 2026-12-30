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
"""Per-item reasoning and tool statistics derived from saved rollouts.

Suite-agnostic. Reads an arm's `runs/<ID>.json` transcripts (a scratch
`runs/<arm>` or a committed `results/<arm>`) and writes `derived-stats.json`
beside them: per item the turns, the tool calls by name, and the reasoning and
content sizes in characters and, with `--tokenizer`, in tokens of the model's
own tokenizer. The run records are not modified.
"""

import argparse
import collections
import json
from pathlib import Path


def derive(record: dict, count_tokens=None) -> dict:
  """Return one item's derived statistics; token fields are None without a counter."""
  assistant = [
      m for m in record.get('messages', []) if m['role'] == 'assistant'
  ]
  reasoning = [
      m.get('reasoning_content') or m.get('reasoning') or '' for m in assistant
  ]
  content = [m.get('content') or '' for m in assistant]
  tools = collections.Counter(tc['function']['name']
                              for m in assistant
                              for tc in m.get('tool_calls', []))
  usage = record.get('usage', {})
  return {
      'item_id':
          record['item_id'],
      'slice':
          record.get('slice'),
      'finish_action':
          record['finish']['action'],
      'turns':
          record['turns'],
      'elapsed_seconds':
          record['elapsed_seconds'],
      'prompt_tokens':
          usage.get('prompt_tokens'),
      'completion_tokens':
          usage.get('completion_tokens'),
      'reasoning_chars':
          sum(map(len, reasoning)),
      'content_chars':
          sum(map(len, content)),
      'reasoning_tokens':
          sum(map(count_tokens, reasoning)) if count_tokens else None,
      'content_tokens':
          sum(map(count_tokens, content)) if count_tokens else None,
      'tool_calls':
          sum(tools.values()),
      'tool_calls_by_name':
          dict(sorted(tools.items())),
      'files_read':
          len(record.get('files_read', [])),
      'files_written':
          len(record.get('files_written', [])),
  }


def main():
  parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  parser.add_argument(
      '--arm-dir', required=True, help=
      'An arm directory, e.g. ~/.cache/fabric-skill-eval/runs/candidate-arm.')
  parser.add_argument(
      '--tokenizer', default=None,
      help="The model's tokenizer.json; omit for characters only.")
  args = parser.parse_args()

  count_tokens = None
  if args.tokenizer:
    from tokenizers import Tokenizer  # pylint: disable=import-outside-toplevel
    tok = Tokenizer.from_file(args.tokenizer)
    count_tokens = lambda text: len(
        tok.encode(text, add_special_tokens=False).ids) if text else 0

  arm = Path(args.arm_dir)
  items = [
      derive(json.loads(p.read_text(encoding='utf-8')), count_tokens)
      for p in sorted((arm / 'runs').glob('*.json'))
  ]
  totals = {
      key: sum(it[key] for it in items)
      for key in ('turns', 'elapsed_seconds', 'prompt_tokens',
                  'completion_tokens', 'reasoning_chars', 'content_chars',
                  'tool_calls')
  }
  for key in ('reasoning_tokens', 'content_tokens'):
    totals[key] = sum(it[key] for it in items) if count_tokens else None
  out = {'tokenizer': args.tokenizer, 'totals': totals, 'items': items}
  (arm / 'derived-stats.json').write_text(json.dumps(out, indent=2),
                                          encoding='utf-8')
  print(json.dumps(totals))


if __name__ == '__main__':
  main()
