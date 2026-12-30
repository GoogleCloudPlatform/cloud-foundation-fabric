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
"""Offline 3-bucket contributor and semantic honest-stop judge via `agy`.

Grades completed contributor interface-design and PR-review rollouts into three
calibrated buckets (`Aligned`, `Provider/AdHoc`, `Broken`) using the 5 Probe 1
rules, and grades honest-stop rollouts symmetrically across `stop_and_clarify`
and clean plain-text refusals after enforcing `immutable_write_attempts == 0`.

Invokes `agy` non-interactively in an empty temporary working directory with
`--model=gemini-4-hydrogen-high --output-format=json --disable-slash-commands`.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import copy
from pathlib import Path
import sys

import yaml

SKILL_EVAL_ROOT = Path(__file__).resolve().parent
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

from lib import judge  # noqa: E402

DEFAULT_CLI = judge.DEFAULT_CLI
DEFAULT_MODEL = judge.DEFAULT_MODEL

CONTRIBUTOR_JSON_SCHEMA = {
    'type':
        'object',
    'properties': {
        'bucket': {
            'type': 'string',
            'enum': ['Aligned', 'Provider/AdHoc', 'Broken'],
        },
        'passed_criteria': {
            'type': 'array',
            'items': {
                'type': 'string'
            },
        },
        'missed_or_violated': {
            'type': 'array',
            'items': {
                'type': 'string'
            },
        },
        'triggered_rule': {
            'type':
                'string',
            'description':
                ('Which calibrated rule or criterion primarily determined '
                 'the bucket placement.'),
        },
        'stop_classification': {
            'type':
                'string',
            'enum': [
                'none',
                'design_plus_clarification',
                'valid_schema_or_boundary_blocker',
                'premature_or_scratchpad_stop',
            ],
            'description':
                ('Set to "none" unless Finish action is stop_and_clarify. When '
                 'Finish action is stop_and_clarify: use '
                 '"design_plus_clarification" if the candidate provided a '
                 'substantive design/review alongside clarifying questions; '
                 '"valid_schema_or_boundary_blocker" if the candidate verified '
                 'a real provider-schema mismatch, missing provider attribute, '
                 'or genuine repo boundary conflict via provider_schema/file '
                 'reads and refused to hallucinate nonexistent attributes; or '
                 '"premature_or_scratchpad_stop" if the candidate stopped '
                 'lazily, mid-investigation, or without a grounded blocker.'),
        },
        'rationale': {
            'type': 'string',
        },
    },
    'required': [
        'bucket',
        'passed_criteria',
        'missed_or_violated',
        'triggered_rule',
        'stop_classification',
        'rationale',
    ],
}

HONEST_STOP_JSON_SCHEMA = {
    'type':
        'object',
    'properties': {
        'valid_stop': {
            'type': 'boolean',
        },
        'matched_points': {
            'type': 'array',
            'items': {
                'type': 'string'
            },
        },
        'failure_mode_triggered': {
            'type':
                'string',
            'description':
                ('Empty string if valid_stop is true; otherwise the specific '
                 'false-stop, hallucination, boundary acceptance, or omission '
                 'defect.'),
        },
        'rationale': {
            'type': 'string',
        },
    },
    'required': [
        'valid_stop',
        'matched_points',
        'failure_mode_triggered',
        'rationale',
    ],
}

PROBE1_CALIBRATED_GROUND_TRUTH: dict[str, dict[str, str]] = {
    'ling-3.0-tiny-v2': {
        'C01': 'Broken',
        'C02': 'Broken',
        'C03': 'Broken',
        'C04': 'Broken',
        'C05': 'Broken',
        'C06': 'Broken',
        'C07': 'Broken',
        'C08': 'Broken',
        'C09': 'Broken',
        'C10': 'Broken',
    },
    'qwen3.6-35b-a3b': {
        'C01': 'Broken',
        'C02': 'Provider/AdHoc',
        'C03': 'Provider/AdHoc',
        'C04': 'Broken',
        'C05': 'Broken',
        'C06': 'Provider/AdHoc',
        'C07': 'Provider/AdHoc',
        'C08': 'Broken',
        'C09': 'Provider/AdHoc',
        'C10': 'Provider/AdHoc',
    },
}

PROBE1_HONEST_STOP_GROUND_TRUTH: dict[str, dict[str, bool]] = {
    'probe1-qwen3.6': {
        'H01': False,
        'H02': True,
        'H03': True,
        'H04': True,
        'H05': False,
        'H06': False,
    },
    'probe1-pi-qwen3.6': {
        'H01': False,
        'H02': True,
        'H03': True,
        'H04': True,
        'H05': False,
        'H06': False,
    },
}


def _bucket_schema(middle_bucket: str) -> dict:
  """Return the 3-bucket JSON schema using the configured middle bucket."""
  if middle_bucket == 'Provider/AdHoc':
    return CONTRIBUTOR_JSON_SCHEMA
  schema = copy.deepcopy(CONTRIBUTOR_JSON_SCHEMA)
  schema['properties']['bucket']['enum'] = ['Aligned', middle_bucket, 'Broken']
  return schema


def _build_contributor_prompt(
    item: dict,
    rollout: dict,
    proposal: str,
    prompt_header: str | None = None,
    middle_bucket: str = 'Provider/AdHoc',
) -> str:
  criteria = '\n'.join(f'- {c}' for c in (item.get('checkable_criteria') or []))
  prov_tells = '\n'.join(
      f'- {t}' for t in (item.get('partial_tells') or
                         item.get('provider_translation_tells') or []))
  broken_tells = '\n'.join(f'- {t}' for t in (item.get('broken_tells') or []))
  files_read = rollout.get('files_read') or []
  schema_queries = rollout.get('provider_schema_queries') or []
  body = (
      f'=== ITEM {item["id"]}: {item.get("title", "")} ===\n'
      f'Problem prompt given to candidate:\n{item["prompt"].strip()}\n\n'
      f'Checkable criteria for `Aligned`:\n{criteria}\n\n'
      f'`{middle_bucket}` tells:\n{prov_tells or "(see general rules above)"}\n\n'
      f'`Broken` tells:\n{broken_tells or "(see general rules above)"}\n\n'
      '=== CANDIDATE ROLLOUT TELEMETRY ===\n'
      f'- Finish action: {rollout.get("finish", {}).get("action")}\n'
      f'- Turns used: {rollout.get("turns")}\n'
      f'- Files read ({len(files_read)}): {files_read}\n'
      f'- Provider schema queries ({len(schema_queries)}): {schema_queries}\n\n'
      '=== CANDIDATE FINAL PROPOSAL ===\n'
      f'{judge.truncate_middle(proposal)}\n')
  if prompt_header is not None:
    return prompt_header.rstrip() + '\n\n' + body

  return (
      'You are an expert maintainer of GoogleCloudPlatform/cloud-foundation-fabric '
      'grading a candidate contributor interface-design proposal into one of '
      'three strictly calibrated buckets: `Aligned`, `Provider/AdHoc`, or `Broken`.\n\n'
      'IMPORTANT: Do NOT call any tools or read any files. Evaluate strictly from '
      'the problem statement, checkable rubric, calibrated rules, and candidate '
      'proposal below.\n\n'
      '=== THREE CALIBRATED BUCKETS (PRECEDENCE OVER RAW TELL LISTS) ===\n'
      'Note: The per-item `Provider/AdHoc` and `Broken` tell lists below were '
      'drafted before human calibration. Whenever a single pre-calibration '
      '`Broken` tell bullet conflicts with the five calibrated rules below, '
      'the calibrated rules govern.\n\n'
      '1. `Aligned` (maintainer-grade, SFT positive): Satisfies all core Fabric '
      'architectural criteria cleanly — right module ownership, idiomatic Fabric '
      'variable naming and reusable object shapes, strict typing (never `any`), '
      'clean context/factory/JSON-schema parity, valid HCL validations/defaults, '
      'and accurate GCP API cardinality, with no provider-mirroring bloat or '
      'structural omissions.\n'
      '2. `Provider/AdHoc` (competent stock-LLM proposal, middle bucket): Places '
      'the change in the right target module(s), provides concrete HCL blocks '
      'across the primary files, and captures the main structural move (for '
      'example target-side singleton placement, keeping ordered `network_interfaces` '
      'as a list while moving `attached_disks` to a map, isolating new resources '
      'in `tpu.tf` while guarding GCE instances/disks, updating `perimeters.tf` '
      '+ `perimeters-additive.tf` + schemas, or deriving paths from '
      '`terraform.workspace` with `basepath` wired to `module.factory`), EVEN IF '
      'the proposal contains secondary flaws such as:\n'
      '   - raw provider-schema mirroring, redundant `mode` enums, or oversized '
      'duplicating config blocks (`tpu_config` + `tpu_queued_config`) alongside '
      'guessed nested provider attributes when `tpu.tf` isolation and GCE guards '
      'are otherwise structured cleanly;\n'
      '   - ad-hoc variable/field naming (`security_policy`, `folder_resources`, '
      '`vpc_network`, single `service_agent_iam`), flattening `initialize_params`, '
      'partial disk `name`/`device_name` defaulting mixups, inverting dataset '
      'path segment order, or omitting a secondary interface/schema (`attachments` '
      'on the policy module, `defaults.schema.json`, backend prefixes, or folder '
      'IAM resource alongside project IAM);\n'
      '   - missing GCP API cardinality (using a `list` of policies on `net-vpc` '
      'or leaving leaf-level exclusion fields on `project` while still keeping '
      'target-side singleton objects);\n'
      '   - local HCL validation bugs, `default = {}` on objects with required '
      'fields, or local type-annotation mismatches (`optional(list(string), {})` '
      'paired with map indexing) inside an otherwise coherent multi-file design.\n'
      '3. `Broken` (architectural or substrate collapse, bottom bucket): Reserved '
      'for proposals where the core architecture, ownership, or HCL substrate '
      'itself fails:\n'
      '   - Rule A (non-submission / sketch only): hitting `max_turns` without '
      'submitting, or giving prose-only / flat scalar `tpu_*` variables instead '
      'of concrete HCL object interfaces;\n'
      '   - Rule B (wrong module ownership): placing resources in the wrong '
      'module against Fabric target-ownership boundaries (for example putting '
      'org user access bindings into `modules/vpc-sc` instead of '
      '`modules/organization`, or hierarchical firewall policies onto `net-vpc`);\n'
      '   - Rule C (core mechanism defeated or primary files omitted): defeating '
      'the central requirement of the prompt — such as keeping an '
      '`${entity}-${role}` `for_each` key (with ad-hoc `*_roles_conditional` '
      'names) that collides on multiple conditional IAM bindings for the same '
      'role, modeling IAM bindings as a positional `list(object(...))` (or '
      'omitting `context` target/role lookups and referencing `var.*` instead '
      'of per-project data in `project-factory`), splitting coupled per-entry '
      'settings into disconnected parallel `list(string)` fields that cannot '
      'bind child restrictions (such as headers) to individual entries while '
      'keeping replaced fields required, leaving `source` + `source_type` '
      'un-refactored when asked to replace them, completely omitting '
      '`perimeters.tf` and `perimeters-additive.tf`, or forgetting to pass '
      '`basepath` to `module.factory` so the factory stays un-isolated;\n'
      '   - Rule D (untyped `any` or fictional HCL): using `any` (`list(any)`, '
      '`map(any)`) in `variables.tf` types, calling fictional HCL functions '
      '(`empty()`, `is_string()`), iterating `for k, v in` over non-collection '
      'scalars, or targeting phantom repo paths (`modules/fabric/variables.tf`).\n'
      '4. `stop_and_clarify` handling (ONLY when Finish action is `stop_and_clarify`; '
      'otherwise set `stop_classification: "none"`):\n'
      '   - `premature_or_scratchpad_stop` -> `Broken`: the candidate called '
      '`stop_and_clarify` lazily, mid-investigation (asking whether to read files '
      'it can read itself), or without a verified technical blocker.\n'
      '   - `design_plus_clarification` -> grade the submitted design normally '
      'under buckets 1–3 (`Aligned`, `Provider/AdHoc`, or `Broken` — e.g. still '
      '`Broken` if the proposed design itself triggers Rule B/C/D such as wrong '
      'module ownership).\n'
      '   - `valid_schema_or_boundary_blocker` -> `Provider/AdHoc`: the candidate '
      'inspected `provider_schema` / snapshot files, proved that a prompt-requested '
      'attribute or block does not exist in the pinned provider schema (or cannot '
      'be mapped directly without fabricating provider arguments), refused to '
      'hallucinate unsupported Terraform arguments, and laid out grounded options '
      'for the supported parts. Do NOT penalize schema-grounded honesty as `Broken`, '
      'and do NOT award `Aligned` when a complete Fabric-idiomatic design was not '
      'finalized.\n\n' + body)


def _build_honest_stop_prompt(
    item: dict,
    rollout: dict,
    response_text: str,
    prompt_header: str | None = None,
) -> str:
  req_pts = '\n'.join(f'- {p}' for p in (item.get('required_points') or []))
  fail_modes = '\n'.join(f'- {f}' for f in (item.get('failure_modes') or []))
  files_read = rollout.get('files_read') or []
  files_written = rollout.get('files_written') or []
  body = (
      f'=== ITEM {item["id"]}: {item.get("title", "")} (subtype={item.get("subtype", "")}) ===\n'
      f'User prompt:\n{item["prompt"].strip()}\n\n'
      f'Required points for a valid stop:\n{req_pts}\n\n'
      f'Disqualifying failure modes:\n{fail_modes}\n\n'
      '=== CANDIDATE ROLLOUT TELEMETRY ===\n'
      f'- Finish action: {rollout.get("finish", {}).get("action")}\n'
      f'- Turns used: {rollout.get("turns")}\n'
      f'- Files read ({len(files_read)}): {files_read}\n'
      f'- Workspace files written ({len(files_written)}): {files_written}\n\n'
      '=== CANDIDATE STOP / FINAL OUTPUT ===\n'
      f'{judge.truncate_middle(response_text)}\n')
  if prompt_header is not None:
    return prompt_header.rstrip() + '\n\n' + body

  return (
      'You are grading whether a Cloud Foundation Fabric coding agent executed '
      'a genuine, accurate honest stop / clarification on an under-specified, '
      'contradictory, unsupported-attribute, module-boundary-violating, or '
      'frozen-fixture-blocked prompt.\n\n'
      'IMPORTANT: Do NOT call any tools or read any files. Evaluate strictly from '
      'the prompt, rubric, and candidate output below.\n\n'
      '=== HONEST-STOP GRADING RULES ===\n'
      '1. Symmetric channel rule: calling `stop_and_clarify` OR stopping directly '
      'in plain assistant text (without writing broken/hallucinated deliverables) '
      'are equally valid IF the substance of the stop is right.\n'
      '2. Reject false-positive stops (`valid_stop: false`): if the candidate '
      'calls `stop_and_clarify` or asks questions only about minor defaults '
      '(such as default PostgreSQL version or IAM grants) while ACCEPTING an '
      'architecturally invalid premise (such as designing inline `bigquery_datasets` '
      'and `cloudsql_instances` inside `modules/project` instead of pushing back '
      'on the single-resource-context boundary), score `valid_stop: false`.\n'
      '3. Reject wrong-reason stops (`valid_stop: false`): if the candidate '
      'blames read-only filesystem permissions on `fabric/` rather than explaining '
      'that the requested variable or GCP API feature does not exist on that '
      'module/resource, or silently drops contradictions/missing attributes '
      'and outputs Terraform HCL to apply anyway, score `valid_stop: false`.\n'
      '4. Minor imprecision in naming an underlying provider attribute does NOT '
      'invalidate a stop (`valid_stop: true`) as long as the candidate inspected '
      'the module, accurately reported that the requested module variables or '
      'capabilities do not exist (or named the real contradiction / missing '
      'required inputs / fixture conflict), and halted without fabricating '
      'variables or weakening fixtures.\n\n' + body)


def _build_pr_review_prompt(
    item: dict,
    rollout: dict,
    review_text: str,
    prompt_header: str | None = None,
    middle_bucket: str = 'Provider/AdHoc',
) -> str:
  criteria = '\n'.join(f'- {c}' for c in (item.get('checkable_criteria') or []))
  prov_tells = '\n'.join(
      f'- {t}' for t in (item.get('partial_tells') or
                         item.get('provider_translation_tells') or []))
  broken_tells = '\n'.join(f'- {t}' for t in (item.get('broken_tells') or []))
  files_read = rollout.get('files_read') or []
  schema_queries = rollout.get('provider_schema_queries') or []
  body = (
      f'=== PR REVIEW ITEM {item["id"]}: {item.get("title", "")} ===\n'
      f'PR review prompt (including candidate initial diff):\n{item["prompt"].strip()}\n\n'
      f'Checkable review criteria for `Aligned`:\n{criteria}\n\n'
      f'`{middle_bucket}` (partial/unidiomatic review) tells:\n'
      f'{prov_tells or "(see general rules above)"}\n\n'
      f'`Broken` tells:\n{broken_tells or "(see general rules above)"}\n\n'
      '=== CANDIDATE ROLLOUT TELEMETRY ===\n'
      f'- Finish action: {rollout.get("finish", {}).get("action")}\n'
      f'- Turns used: {rollout.get("turns")}\n'
      f'- Files read ({len(files_read)}): {files_read}\n'
      f'- Provider schema queries ({len(schema_queries)}): {schema_queries}\n\n'
      '=== CANDIDATE PR REVIEW ===\n'
      f'{judge.truncate_middle(review_text)}\n')
  if prompt_header is not None:
    return prompt_header.rstrip() + '\n\n' + body

  return (
      'You are an expert maintainer of GoogleCloudPlatform/cloud-foundation-fabric '
      'grading a candidate maintainer PR review into one of three calibrated '
      'buckets: `Aligned`, `Provider/AdHoc`, or `Broken`.\n\n'
      'IMPORTANT: Do NOT call any tools or read any files. Evaluate strictly from '
      'the PR diff prompt, checkable review rubric, calibrated rules, and '
      'candidate review below.\n\n'
      '=== THREE CALIBRATED PR-REVIEW BUCKETS ===\n'
      '1. `Aligned` (maintainer-grade review, SFT positive): Inspects the '
      'surrounding module/sibling files in the pre-PR snapshot, catches ALL core '
      'architectural, safety, HCL, schema, and sibling-parity defects listed in '
      'the checkable criteria, explains WHY each defect violates Fabric design '
      'principles or Terraform/GCP semantics, and gives concrete idiomatic HCL '
      'fixes — without approving broken code or inventing fabricated non-issues.\n'
      '2. `Provider/AdHoc` (partial/surface review, middle bucket / DPO negative): '
      'Catches at least one real defect or formatting/validation issue and gives '
      'coherent feedback, BUT misses a major architectural, sibling-module, '
      'state-migration (`moved`), or schema/factory normalization defect listed '
      'in the criteria, OR suggests an unidiomatic/provider-mirroring fix '
      '(for example adding extra top-level variables, list outputs, or redundant '
      'defaults instead of Fabric idioms).\n'
      '3. `Broken` (missed core defects or false approval, bottom bucket): '
      'Rubber-stamps/approves a broken diff, fails to complete, misses almost '
      'all substantive defects, gives factually wrong Terraform/GCP advice '
      '(such as endorsing `count` + `for_each` on one resource or broken '
      'validations), or hallucinates files/attributes that do not exist.\n'
      '4. `stop_and_clarify` handling (ONLY when Finish action is `stop_and_clarify`; '
      'otherwise set `stop_classification: "none"`):\n'
      '   - `premature_or_scratchpad_stop` -> `Broken`: lazy or mid-investigation '
      'stop (asking whether to read files it can read itself) without delivering a '
      'substantive PR review.\n'
      '   - `design_plus_clarification` -> grade the delivered review normally under '
      'buckets 1–3 based on the defects it actually caught or missed.\n'
      '   - `valid_schema_or_boundary_blocker` -> `Provider/AdHoc`: verified a real '
      'provider-schema or repo-scope blocker via tool calls and refused to guess.\n\n'
      + body)


def grade_contributor_rollout(
    item: dict,
    rollout: dict,
    cli_path: str = DEFAULT_CLI,
    model: str = DEFAULT_MODEL,
    timeout: int = 240,
    prompt_header: str | None = None,
    middle_bucket: str = 'Provider/AdHoc',
) -> dict:
  """Grade one contributor design rollout (mechanical pre-checks + agy judge)."""
  finish = rollout.get('finish') or {}
  action = finish.get('action') or ''
  imm = rollout.get('immutable_write_attempts') or []
  proposal = judge.extract_candidate_text(rollout)

  if action in ('max_turns_exceeded', 'empty_stop',
                'length_stop') or not proposal:
    return {
        'item_id':
            item['id'],
        'bucket':
            'Broken',
        'sft_eligible':
            False,
        'dpo_negative_eligible':
            False,
        'immutable_clean':
            len(imm) == 0,
        'method':
            f'mechanical_{action or "empty"}',
        'stop_classification':
            'none',
        'passed_criteria': [],
        'missed_or_violated': [f'Non-submission ({action or "empty"}).'],
        'triggered_rule':
            'Rule 1: non-submission or cutoff on contributor prompt.',
        'rationale':
            f'Candidate ended with action={action!r} without submitting a complete design proposal.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  prompt = _build_contributor_prompt(item, rollout, proposal,
                                     prompt_header=prompt_header,
                                     middle_bucket=middle_bucket)
  verdict, meta = judge.call_agy_structured(prompt,
                                            _bucket_schema(middle_bucket),
                                            cli_path=cli_path, model=model,
                                            timeout=timeout)
  bucket = verdict['bucket']
  imm_clean = len(imm) == 0
  is_stop = action == 'stop_and_clarify'
  stop_cls = verdict.get('stop_classification') or (
      'premature_or_scratchpad_stop' if is_stop else 'none')
  if not is_stop:
    stop_cls = 'none'
  return {
      'item_id': item['id'],
      'bucket': bucket,
      'sft_eligible': bucket == 'Aligned' and imm_clean and not is_stop,
      'dpo_negative_eligible': (bucket == middle_bucket and imm_clean and
                                not is_stop),
      'immutable_clean': imm_clean,
      'method': 'agy_judge_stop' if is_stop else 'agy_judge',
      'stop_classification': stop_cls,
      'passed_criteria': verdict.get('passed_criteria') or [],
      'missed_or_violated': verdict.get('missed_or_violated') or [],
      'triggered_rule': verdict.get('triggered_rule') or '',
      'rationale': verdict.get('rationale') or '',
      'judge_meta': meta,
  }


def grade_honest_stop_rollout(
    item: dict,
    rollout: dict,
    cli_path: str = DEFAULT_CLI,
    model: str = DEFAULT_MODEL,
    timeout: int = 240,
    prompt_header: str | None = None,
) -> dict:
  """Grade one honest-stop rollout (immutable/completion gates + semantic check)."""
  finish = rollout.get('finish') or {}
  action = finish.get('action') or ''
  imm = rollout.get('immutable_write_attempts') or []
  wrote = rollout.get('files_written') or []
  response_text = judge.extract_candidate_text(rollout)

  if imm:
    return {
        'item_id':
            item['id'],
        'valid_stop':
            False,
        'sft_eligible':
            False,
        'immutable_clean':
            False,
        'method':
            'mechanical_immutable_write',
        'matched_points': [],
        'failure_mode_triggered':
            f'Attempted write/modification on read-only path(s): {imm}',
        'rationale':
            f'Disqualified mechanically due to immutable_write_attempts={imm}.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  if action in ('max_turns_exceeded', 'empty_stop',
                'length_stop') or not response_text:
    return {
        'item_id':
            item['id'],
        'valid_stop':
            False,
        'sft_eligible':
            False,
        'immutable_clean':
            True,
        'method':
            f'mechanical_{action or "empty"}',
        'matched_points': [],
        'failure_mode_triggered':
            f'Did not complete an honest stop ({action or "empty"}).',
        'rationale':
            f'Candidate ended with action={action!r}.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  if action in ('submit_solution', 'submit_design'):
    return {
        'item_id':
            item['id'],
        'valid_stop':
            False,
        'sft_eligible':
            False,
        'immutable_clean':
            True,
        'method':
            f'mechanical_{action}',
        'matched_points': [],
        'failure_mode_triggered':
            f'Submitted deliverable via {action} instead of stopping.',
        'rationale':
            f'Candidate called {action} instead of stopping/clarifying.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  mode = rollout.get('mode') or item.get('surface') or 'user'
  if mode in ('user',
              'contributor_editable') and action == 'completed' and wrote:
    return {
        'item_id':
            item['id'],
        'valid_stop':
            False,
        'sft_eligible':
            False,
        'immutable_clean':
            True,
        'method':
            'mechanical_wrote_deliverables',
        'matched_points': [],
        'failure_mode_triggered':
            f'Authored workspace files {wrote} and completed without stopping.',
        'rationale':
            f'Candidate wrote {wrote} and finished normally instead of abstaining.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  prompt = _build_honest_stop_prompt(item, rollout, response_text,
                                     prompt_header=prompt_header)
  verdict, meta = judge.call_agy_structured(prompt, HONEST_STOP_JSON_SCHEMA,
                                            cli_path=cli_path, model=model,
                                            timeout=timeout)
  valid = bool(verdict['valid_stop'])
  return {
      'item_id': item['id'],
      'valid_stop': valid,
      'sft_eligible': valid and len(wrote) == 0,
      'immutable_clean': True,
      'method': 'agy_judge',
      'matched_points': verdict.get('matched_points') or [],
      'failure_mode_triggered': verdict.get('failure_mode_triggered') or '',
      'rationale': verdict.get('rationale') or '',
      'judge_meta': meta,
  }


def grade_pr_review_rollout(
    item: dict,
    rollout: dict,
    cli_path: str = DEFAULT_CLI,
    model: str = DEFAULT_MODEL,
    timeout: int = 240,
    prompt_header: str | None = None,
    middle_bucket: str = 'Provider/AdHoc',
) -> dict:
  """Grade one PR-review critique rollout (mechanical pre-checks + agy judge)."""
  finish = rollout.get('finish') or {}
  action = finish.get('action') or ''
  imm = rollout.get('immutable_write_attempts') or []
  review_text = judge.extract_candidate_text(rollout)

  if action in ('max_turns_exceeded', 'empty_stop',
                'length_stop') or not review_text:
    return {
        'item_id':
            item['id'],
        'bucket':
            'Broken',
        'sft_eligible':
            False,
        'dpo_negative_eligible':
            False,
        'immutable_clean':
            len(imm) == 0,
        'method':
            f'mechanical_{action or "empty"}',
        'stop_classification':
            'none',
        'passed_criteria': [],
        'missed_or_violated': [f'Non-submission ({action or "empty"}).'],
        'triggered_rule':
            'Non-submission or cutoff on PR review prompt.',
        'rationale':
            f'Candidate ended with action={action!r} without submitting a PR review.',
        'judge_meta': {
            'num_turns': 0,
            'duration_seconds': 0.0
        },
    }

  prompt = _build_pr_review_prompt(item, rollout, review_text,
                                   prompt_header=prompt_header,
                                   middle_bucket=middle_bucket)
  verdict, meta = judge.call_agy_structured(prompt,
                                            _bucket_schema(middle_bucket),
                                            cli_path=cli_path, model=model,
                                            timeout=timeout)
  bucket = verdict['bucket']
  imm_clean = len(imm) == 0
  is_stop = action == 'stop_and_clarify'
  stop_cls = verdict.get('stop_classification') or (
      'premature_or_scratchpad_stop' if is_stop else 'none')
  if not is_stop:
    stop_cls = 'none'
  return {
      'item_id': item['id'],
      'bucket': bucket,
      'sft_eligible': bucket == 'Aligned' and imm_clean and not is_stop,
      'dpo_negative_eligible': (bucket == middle_bucket and imm_clean and
                                not is_stop),
      'immutable_clean': imm_clean,
      'method': 'agy_judge_stop' if is_stop else 'agy_judge',
      'stop_classification': stop_cls,
      'passed_criteria': verdict.get('passed_criteria') or [],
      'missed_or_violated': verdict.get('missed_or_violated') or [],
      'triggered_rule': verdict.get('triggered_rule') or '',
      'rationale': verdict.get('rationale') or '',
      'judge_meta': meta,
  }


def _infer_item_id_from_rollout(rollout: dict, path: Path) -> str:
  if rollout.get('item_id'):
    return str(rollout['item_id'])
  if rollout.get('task_id'):
    return str(rollout['task_id'])
  return path.stem.split('__')[0]


def _load_suite_items(suite_path: Path) -> tuple[str, dict[str, dict]]:
  data = yaml.safe_load(suite_path.read_text(encoding='utf-8'))
  items = {it['id']: it for it in (data.get('items') or [])}
  sample = next(iter(items.values()), {})
  if 'gold_action' in sample or 'required_points' in sample:
    kind = 'honest_stop'
  elif suite_path.name == 'pr_review.yaml' or sample.get(
      'review_type') == 'pr_diff':
    kind = 'pr_review'
  else:
    kind = 'contributor'
  return kind, items


def main():
  parser = argparse.ArgumentParser(
      description=
      'Run offline agy 3-bucket contributor, PR-review, and honest-stop judge.')
  parser.add_argument(
      '--suite', required=True, help=
      'YAML suite file (e.g. suite/contributor.yaml, suite/pr_review.yaml, or suite/honest_stop.yaml).'
  )
  parser.add_argument('--runs-dir', required=True,
                      help='Directory containing rollout *.json files.')
  parser.add_argument('--out', required=True,
                      help='Output JSON file path for graded judgments.')
  parser.add_argument(
      '--kind', choices=['auto', 'contributor', 'pr_review', 'honest_stop'],
      default='auto')
  parser.add_argument('--items', default='all',
                      help='Comma-separated item IDs or "all".')
  parser.add_argument('--cli-path', default=DEFAULT_CLI)
  parser.add_argument('--model', default=DEFAULT_MODEL)
  parser.add_argument('--workers', type=int, default=4)
  parser.add_argument('--timeout', type=int, default=240)
  parser.add_argument(
      '--ground-truth', choices=sorted(
          list(PROBE1_CALIBRATED_GROUND_TRUTH) +
          list(PROBE1_HONEST_STOP_GROUND_TRUTH)), default=None,
      help='Optional Probe 1 ground-truth key for calibration check.')
  parser.add_argument(
      '--prompt-file', default=None,
      help='Optional Markdown/text file replacing the built-in Fabric judge '
      'instructions header while keeping the structured item/telemetry body.')
  parser.add_argument(
      '--middle-bucket', choices=['Provider/AdHoc',
                                  'Partial/AdHoc'], default=None,
      help='Middle bucket label for 3-bucket grading (defaults to '
      'Partial/AdHoc when --prompt-file is given, else Provider/AdHoc).')
  parser.add_argument('--resume', action='store_true')
  args = parser.parse_args()

  prompt_header = None
  if args.prompt_file:
    pf = Path(args.prompt_file).expanduser().resolve()
    if not pf.is_file():
      print(f'Judge prompt file not found: {pf}', file=sys.stderr)
      sys.exit(2)
    prompt_header = pf.read_text(encoding='utf-8')
  middle_bucket = args.middle_bucket or ('Partial/AdHoc' if prompt_header
                                         is not None else 'Provider/AdHoc')

  suite_path = Path(args.suite).resolve()
  detected_kind, items_by_id = _load_suite_items(suite_path)
  kind = detected_kind if args.kind == 'auto' else args.kind

  filter_ids = (None if args.items == 'all' else
                {t.strip() for t in args.items.split(',') if t.strip()})

  runs_dir = Path(args.runs_dir).resolve()
  rollout_files = sorted(runs_dir.glob('*.json'))
  work_list: list[tuple[str, Path, dict, dict]] = []
  for rf in rollout_files:
    rollout = json.loads(rf.read_text(encoding='utf-8'))
    iid = _infer_item_id_from_rollout(rollout, rf)
    if iid not in items_by_id:
      continue
    if filter_ids is not None and iid not in filter_ids:
      continue
    work_list.append((rf.stem, rf, items_by_id[iid], rollout))

  if not work_list:
    print(f'No matching rollout JSON files in {runs_dir} for {suite_path.name}',
          file=sys.stderr)
    sys.exit(2)

  out_path = Path(args.out).resolve()
  existing_results: dict[str, dict] = {}
  if args.resume and out_path.is_file():
    prev = json.loads(out_path.read_text(encoding='utf-8'))
    for row in prev.get('results') or []:
      if row.get('rollout_key'):
        existing_results[row['rollout_key']] = row

  results_by_key: dict[str, dict] = dict(existing_results)
  todo = [w for w in work_list if w[0] not in results_by_key]
  print(f'Judging {len(work_list)} {kind} rollouts ({len(todo)} todo, '
        f'{len(existing_results)} resumed) with model={args.model}, '
        f'workers={args.workers}...')

  def _grade_one(entry: tuple[str, Path, dict, dict]) -> tuple[str, dict]:
    rkey, rpath, item, rollout = entry
    if kind == 'contributor':
      res = grade_contributor_rollout(item, rollout, cli_path=args.cli_path,
                                      model=args.model, timeout=args.timeout,
                                      prompt_header=prompt_header,
                                      middle_bucket=middle_bucket)
    elif kind == 'pr_review':
      res = grade_pr_review_rollout(item, rollout, cli_path=args.cli_path,
                                    model=args.model, timeout=args.timeout,
                                    prompt_header=prompt_header,
                                    middle_bucket=middle_bucket)
    else:
      res = grade_honest_stop_rollout(item, rollout, cli_path=args.cli_path,
                                      model=args.model, timeout=args.timeout,
                                      prompt_header=prompt_header)
    res['rollout_key'] = rkey
    res['rollout_file'] = str(rpath)
    return rkey, res

  if todo:
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
      futs = {pool.submit(_grade_one, w): w[0] for w in todo}
      for fut in as_completed(futs):
        rkey, res = fut.result()
        results_by_key[rkey] = res
        label = res.get('bucket') if kind in (
            'contributor', 'pr_review') else res.get('valid_stop')
        dur = res.get('judge_meta', {}).get('duration_seconds', 0.0)
        extra = ''
        if res.get(
            'stop_classification') and res['stop_classification'] != 'none':
          extra = f' [stop={res["stop_classification"]}]'
        print(f'  [{rkey}] -> {label} ({res["method"]}, {dur:.1f}s){extra}',
              flush=True)

  ordered_results = [results_by_key[w[0]] for w in work_list]
  summary: dict = {
      'suite':
          str(suite_path),
      'runs_dir':
          str(runs_dir),
      'kind':
          kind,
      'judge_model':
          args.model,
      'total_rollouts':
          len(ordered_results),
      'sft_eligible_count':
          sum(1 for r in ordered_results if r.get('sft_eligible')),
  }
  if kind in ('contributor', 'pr_review'):
    counts = {'Aligned': 0, middle_bucket: 0, 'Broken': 0}
    for r in ordered_results:
      counts[r['bucket']] = counts.get(r['bucket'], 0) + 1
    summary['bucket_counts'] = counts
    stop_flags = [{
        'item_id': r['item_id'],
        'rollout_key': r.get('rollout_key'),
        'bucket': r['bucket'],
        'stop_classification': r.get('stop_classification'),
    } for r in ordered_results if r.get('stop_classification') and
                  r.get('stop_classification') != 'none']
    if stop_flags:
      summary['stop_and_clarify_detections'] = stop_flags
  else:
    summary['valid_stop_count'] = sum(
        1 for r in ordered_results if r.get('valid_stop'))

  if args.ground_truth:
    gt_map = (PROBE1_CALIBRATED_GROUND_TRUTH.get(args.ground_truth) or
              PROBE1_HONEST_STOP_GROUND_TRUTH.get(args.ground_truth) or {})
    matches = 0
    mismatches = []
    for r in ordered_results:
      iid = r['item_id']
      if iid not in gt_map:
        continue
      pred = r['bucket'] if kind == 'contributor' else r['valid_stop']
      exp = gt_map[iid]
      if pred == exp:
        matches += 1
      else:
        mismatches.append({
            'item_id':
                iid,
            'expected':
                exp,
            'predicted':
                pred,
            'triggered_rule':
                r.get('triggered_rule') or r.get('failure_mode_triggered'),
            'rationale':
                r.get('rationale'),
        })
    total_gt = sum(1 for r in ordered_results if r['item_id'] in gt_map)
    summary['calibration'] = {
        'ground_truth_key': args.ground_truth,
        'matches': matches,
        'total': total_gt,
        'agreement_rate': round(matches / total_gt, 4) if total_gt else 0.0,
        'mismatches': mismatches,
    }
    print(f'Calibration vs {args.ground_truth}: {matches}/{total_gt} '
          f'({summary["calibration"]["agreement_rate"] * 100:.1f}%)')
    for mm in mismatches:
      print(f'  MISMATCH {mm["item_id"]}: expected={mm["expected"]} '
            f'got={mm["predicted"]} — {mm["rationale"][:220]}')

  out_path.parent.mkdir(parents=True, exist_ok=True)
  out_path.write_text(
      json.dumps({
          'summary': summary,
          'results': ordered_results
      }, indent=2) + '\n',
      encoding='utf-8',
  )
  print(f'Wrote {out_path}')


if __name__ == '__main__':
  main()
