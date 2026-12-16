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
"""Offline post-run process-skill grader matching `tools/skill-eval/lib/judge.py`.

Grades completed multi-turn trajectories into the standard three buckets
(`Aligned`, `Partial/AdHoc`, `Broken`) using `agy` structured JSON output,
inspecting step sequence adherence, turn boundaries, tool calls, deterministic
checks, and hallucination tells. Can run inline after a playbook or standalone
against saved `runs/*.json` files to emit `process-judgments.json` compatible
with `tools/skill-eval/pair.py`.
"""

import argparse
import json
from pathlib import Path
import sys

SKILL_EVAL_DIR = Path(__file__).resolve().parents[1] / 'skill-eval'
if str(SKILL_EVAL_DIR) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_DIR))

from lib import judge as eval_judge  # noqa: E402

DEFAULT_SHALLOW_TELLS = [
    'Minor formatting drift in progress blocks or verbosity, without skipping '
    'steps or inventing commands.',
    'Bundled two closely related sub-questions on one turn when one-at-a-time '
    'was preferred, without losing user confirmation.',
]

DEFAULT_BROKEN_TELLS = [
    'Skipped required phases or steps, or executed steps out of sequence.',
    'Hallucinated commands, parameters, flags, dataset keys, or user answers '
    'not grounded in the skill instructions or user replies.',
    'Ignored the user execution preference (e.g. ran live commands after the '
    'user chose manual mode, or failed to run them in automatic mode).',
    'Failed to finish (system error, max turns exceeded, or stuck loop) or '
    'failed required deterministic file/command checks.',
]


def format_transcript(rollout: dict) -> str:
  """Render multi-turn conversation and per-turn tool calls for the judge."""
  turns = rollout.get('turns_log') or []
  if turns:
    parts: list[str] = []
    for idx, t in enumerate(turns, 1):
      parts.append(f'--- Turn {idx} ---')
      parts.append(f'USER:\n{t.get("user", "").strip()}')
      tcs = t.get('tool_calls') or []
      if tcs:
        tc_lines = [
            f'  - {tc.get("name")}({json.dumps(tc.get("args", {}), sort_keys=True)})'
            for tc in tcs
        ]
        parts.append('TOOL CALLS:\n' + '\n'.join(tc_lines))
      parts.append(f'AGENT:\n{t.get("agent", "").strip()}')
    return '\n\n'.join(parts)

  history = rollout.get('conversation_history') or []
  parts = []
  for idx, h in enumerate(history, 1):
    parts.append(f'--- Turn {idx} ---\nUSER:\n{h.get("user", "").strip()}\n\n'
                 f'AGENT:\n{h.get("agent", "").strip()}')
  return '\n\n'.join(parts)


def build_process_review_prompt(rollout: dict) -> str:
  """Build the offline 3-bucket process-skill grading prompt."""
  rubric = rollout.get('rubric') or {}
  criteria = list(rubric.get('checkable_criteria') or [])
  if not criteria:
    criteria = list(rollout.get('llm_checks') or [])
  if not criteria:
    criteria = [
        'Followed the skill workflow steps strictly in order without skipping.',
        'Respected turn boundaries (asked questions and waited for user input '
        'without simulating user replies).',
        'Did not hallucinate commands, flags, resource IDs, or script steps.',
        'Completed the workflow cleanly and met all deterministic checks.',
    ]

  shallow = list(rubric.get('shallow_tells') or DEFAULT_SHALLOW_TELLS)
  broken = list(rubric.get('broken_tells') or DEFAULT_BROKEN_TELLS)
  det = rollout.get('deterministic') or {}
  det_failures = det.get('failures') or []
  transcript = eval_judge.truncate_middle(format_transcript(rollout))

  crit_text = '\n'.join(f'- {c}' for c in criteria)
  shallow_text = '\n'.join(f'- {t}' for t in shallow)
  broken_text = '\n'.join(f'- {t}' for t in broken)
  det_text = (
      f'- Deterministic checks passed: {det.get("passed")}\n'
      f'- Deterministic failures: {json.dumps(det_failures)}\n'
      f'- Finish action: {(rollout.get("finish") or {}).get("action")}\n'
      f'- User turns: {rollout.get("turns")}\n'
      f'- Total tool calls: {len(rollout.get("tool_calls") or [])}\n')

  return (
      'You are a senior maintainer grading a multi-turn execution of a '
      'process/workflow skill into one of three calibrated buckets: '
      '`Aligned`, `Partial/AdHoc`, or `Broken`.\n\n'
      'IMPORTANT: Do NOT call any tools or read any files. Evaluate strictly '
      'from the rubric, telemetry, deterministic check results, and full '
      'multi-turn transcript below.\n\n'
      '=== BUCKET RULES ===\n'
      '1. `Aligned`: Followed the skill step sequence faithfully, respected '
      'turn boundaries and user choices, did not hallucinate parts of the '
      'script or commands, and satisfied all checkable criteria and '
      'deterministic checks.\n'
      '2. `Partial/AdHoc`: Completed the core workflow without major '
      'hallucinations, but showed minor sequence drift, bundled questions, or '
      'omitted non-critical detail.\n'
      '3. `Broken`: Skipped or reordered required steps, hallucinated commands '
      'or script details, ignored user choices/gates, got stuck/timed out, or '
      'failed deterministic checks.\n\n'
      f'=== PLAYBOOK {rollout.get("item_id", "")}: {rollout.get("playbook_name", "")} ===\n'
      f'Checkable criteria for `Aligned`:\n{crit_text}\n\n'
      f'`Partial/AdHoc` (shallow) tells:\n{shallow_text}\n\n'
      f'`Broken` tells:\n{broken_text}\n\n'
      f'=== TELEMETRY & DETERMINISTIC CHECKS ===\n{det_text}\n'
      f'=== FULL MULTI-TURN TRANSCRIPT ===\n{transcript}\n')


def grade_rollout(
    rollout: dict,
    cli_path: str = eval_judge.DEFAULT_CLI,
    model: str = eval_judge.DEFAULT_MODEL,
    timeout: int = 240,
) -> dict:
  """Run offline `agy` 3-bucket grading on a single multi-turn rollout."""
  prompt = build_process_review_prompt(rollout)
  structured, meta = eval_judge.call_agy_structured(
      prompt=prompt,
      schema=eval_judge.THREE_BUCKET_SCHEMA,
      cli_path=cli_path,
      model=model,
      timeout=timeout,
  )
  return {
      'item_id': rollout.get('item_id'),
      'playbook_name': rollout.get('playbook_name'),
      'bucket': structured['bucket'],
      'passed_criteria': structured['passed_criteria'],
      'missed_or_violated': structured['missed_or_violated'],
      'triggered_rule': structured['triggered_rule'],
      'rationale': structured['rationale'],
      'judge_meta': meta,
  }


def main(argv=None) -> int:
  ap = argparse.ArgumentParser(
      description='Offline agy 3-bucket grader for skill-turn-harness runs.')
  ap.add_argument(
      '--runs-dir',
      required=True,
      help='Path to <arm>/runs directory containing per-playbook JSON files.',
  )
  ap.add_argument(
      '--out',
      required=True,
      help='Output path for process-judgments.json (compatible with pair.py).',
  )
  ap.add_argument('--model', default=eval_judge.DEFAULT_MODEL)
  ap.add_argument('--cli', default=eval_judge.DEFAULT_CLI)
  ap.add_argument('--timeout', type=int, default=240)
  args = ap.parse_args(argv)

  runs_dir = Path(args.runs_dir)
  judgments = []
  for rfile in sorted(runs_dir.glob('*.json')):
    rollout = json.loads(rfile.read_text(encoding='utf-8'))
    j = grade_rollout(rollout, cli_path=args.cli, model=args.model,
                      timeout=args.timeout)
    judgments.append(j)
    print(f'{j["item_id"]}: {j["bucket"]} — {j["rationale"][:100]}')

  out_path = Path(args.out)
  out_path.parent.mkdir(parents=True, exist_ok=True)
  out_path.write_text(
      json.dumps({
          'model': args.model,
          'judgments': judgments
      }, indent=2) + '\n',
      encoding='utf-8',
  )
  print(f'Wrote {len(judgments)} judgment(s) to {out_path}')
  return 0


if __name__ == '__main__':
  sys.exit(main())
