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
"""Paired comparison across two or more arm run directories.

Usage:
  python3 tools/skill-eval/pair.py ~/.cache/fabric-skill-eval/runs/arm-a ~/.cache/fabric-skill-eval/runs/arm-b ...
"""

import argparse
from itertools import combinations
import json
from math import comb
from pathlib import Path
import statistics


def sign_test(a: int, b: int) -> float:
  """Exact two-sided binomial sign test p-value for discordant counts."""
  n = a + b
  if n == 0:
    return 1.0
  k = min(a, b)
  p = sum(comb(n, i) for i in range(0, k + 1)) / (2**n)
  return min(1.0, 2.0 * p)


def _load_arm_dir(arm_dir: Path,
                  slice_filter: str | None = None) -> dict[str, dict]:
  runs_dir = arm_dir / 'runs'
  if not runs_dir.is_dir():
    raise FileNotFoundError(f'No runs/ directory under {arm_dir}')
  # Load optional offline judgments to populate `passed` for judged slices.
  judgments: dict[str, dict] = {}
  for jpath in sorted(arm_dir.glob('*-judgments.json')):
    data = json.loads(jpath.read_text(encoding='utf-8'))
    for row in (data.get('judgments') or data.get('results') or []):
      iid = row.get('item_id')
      if iid:
        judgments[iid] = row

  rows: dict[str, dict] = {}
  for rfile in sorted(runs_dir.glob('*.json')):
    rec = json.loads(rfile.read_text(encoding='utf-8'))
    iid = rec.get('item_id') or rfile.stem
    if slice_filter and rec.get('slice') != slice_filter:
      continue
    passed = rec.get('passed')
    if passed is None and isinstance(rec.get('verification'),
                                     dict) and 'passed' in rec['verification']:
      passed = bool(rec['verification']['passed'])
    if passed is None and iid in judgments:
      j = judgments[iid]
      if 'bucket' in j:
        passed = (j['bucket'] == 'Aligned')
      elif 'valid_stop' in j:
        passed = bool(j['valid_stop'])
    rec = dict(rec)
    rec['item_id'] = iid
    rec['passed'] = passed
    rows[iid] = rec
  return rows


def compare_arms(arm_dirs: list[Path], slice_filter: str | None = None) -> dict:
  arms_data = {
      d.name: _load_arm_dir(d, slice_filter=slice_filter) for d in arm_dirs
  }
  arm_stats = {}
  for name, rows in arms_data.items():
    scored = [r for r in rows.values() if r.get('passed') is not None]
    passed = sum(1 for r in scored if r['passed'])
    capped = sum(1 for r in rows.values() if r.get('cap_hit'))
    stopped = sum(1 for r in rows.values() if r.get('stopped_mid_reasoning'))
    hit_reas = [
        r.get('reasoning_chars', 0)
        for r in scored
        if r['passed'] and r.get('reasoning_chars')
    ]
    hit_comp = [
        (r.get('usage') or {}).get('completion_tokens', 0)
        for r in scored
        if r['passed'] and (r.get('usage') or {}).get('completion_tokens')
    ]
    secs = [
        r.get('elapsed_seconds', 0.0)
        for r in rows.values()
        if r.get('elapsed_seconds') is not None
    ]
    arm_stats[name] = {
        'items':
            len(rows),
        'scored':
            len(scored),
        'passed':
            passed,
        'pass_rate':
            round(passed / len(scored), 4) if scored else None,
        'cap_hits':
            capped,
        'stopped_mid_reasoning':
            stopped,
        'median_reasoning_chars_hit':
            round(statistics.median(hit_reas), 1) if hit_reas else 0.0,
        'median_completion_tokens_hit':
            round(statistics.median(hit_comp), 1) if hit_comp else 0.0,
        'median_seconds':
            round(statistics.median(secs), 1) if secs else 0.0,
    }

  pairs = []
  for a, b in combinations(arms_data.keys(), 2):
    ra, rb = arms_data[a], arms_data[b]
    common = sorted(i for i in ra
                    if i in rb and ra[i].get('passed') is not None and
                    rb[i].get('passed') is not None)
    a_only = [i for i in common if ra[i]['passed'] and not rb[i]['passed']]
    b_only = [i for i in common if rb[i]['passed'] and not ra[i]['passed']]
    both = [i for i in common if ra[i]['passed'] and rb[i]['passed']]
    ratios = []
    for i in both:
      x = ra[i].get('reasoning_chars', 0)
      y = rb[i].get('reasoning_chars', 0)
      if x and y:
        ratios.append(y / x)
    ident = sum(
        1 for i in common
        if (ra[i].get('finish') == rb[i].get('finish') and
            ra[i].get('reasoning_chars') == rb[i].get('reasoning_chars')))
    pairs.append({
        'arm_a':
            a,
        'arm_b':
            b,
        'common':
            len(common),
        'a_only':
            a_only,
        'b_only':
            b_only,
        'both_right':
            len(both),
        'sign_p':
            round(sign_test(len(a_only), len(b_only)), 4),
        'median_reasoning_ratio':
            round(statistics.median(ratios), 3) if ratios else None,
        'identical':
            ident,
    })

  return {'arms': arm_stats, 'pairs': pairs}


def main():
  ap = argparse.ArgumentParser(
      description='Paired comparison across eval arm directories.')
  ap.add_argument('arms', nargs='+', help='Paths to runs/<arm> directories.')
  ap.add_argument(
      '--slice', default=None, help=
      'Optional slice filter (e.g. contributor, pr_review, composition, honest_stop).'
  )
  ap.add_argument('--json', action='store_true',
                  help='Emit JSON instead of table.')
  args = ap.parse_args()

  report = compare_arms([Path(p) for p in args.arms], slice_filter=args.slice)
  if args.json:
    print(json.dumps(report, indent=2))
    return

  print('per arm')
  for name, st in report['arms'].items():
    rate = f'{st["pass_rate"]:.1%}' if st['pass_rate'] is not None else 'n/a'
    print(f'  {name:18s} items {st["items"]:2d}  scored {st["scored"]:2d}  '
          f'pass {st["passed"]:2d} ({rate:>5s})  cap {st["cap_hits"]:2d}  '
          f'stopped {st["stopped_mid_reasoning"]:2d}  '
          f'med_reas {st["median_reasoning_chars_hit"]:7.0f}c  '
          f'med_tok {st["median_completion_tokens_hit"]:5.0f}  '
          f'med_s {st["median_seconds"]:5.1f}s')
  if report['pairs']:
    print('\npairs')
    for p in report['pairs']:
      rr = f'{p["median_reasoning_ratio"]:.2f}' if p[
          'median_reasoning_ratio'] is not None else 'n/a'
      print(
          f'  {p["arm_a"]} vs {p["arm_b"]}: n={p["common"]}  '
          f'{p["arm_a"]}-only {len(p["a_only"])}  {p["arm_b"]}-only {len(p["b_only"])}  '
          f'p={p["sign_p"]:.3f}  both {p["both_right"]}  '
          f'reas_ratio {rr}  ident {p["identical"]}/{p["common"]}')
      if p['a_only']:
        print(f'    {p["arm_a"]} only: {", ".join(p["a_only"])}')
      if p['b_only']:
        print(f'    {p["arm_b"]} only: {", ".join(p["b_only"])}')


if __name__ == '__main__':
  main()
