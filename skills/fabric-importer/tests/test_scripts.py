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
"""Unit tests for the frozen tools (coverage, verify_plan, inventory,
integrity, manifest_init, manifest_from_state).

Run with: uv run --with pyyaml --with pytest -m pytest \
            skills/fabric-importer/tests -q
      or: uv run --with pyyaml skills/fabric-importer/tests/test_scripts.py

The scripts under test declare their dependencies inline (PEP 723), but
this file is imported rather than executed as a script, so the `--with`
flags supply them here. `python3` with PyYAML installed works too.
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_BASE = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(_BASE, 'scripts'))

import yaml  # noqa: E402

import address_map  # noqa: E402
import coverage  # noqa: E402
import integrity  # noqa: E402
import inventory  # noqa: E402
import manifest_from_state  # noqa: E402
import manifest_init  # noqa: E402
import verify_plan  # noqa: E402

# A harmless declared type for tests that need a grammar-valid manifest
# but stub every gcloud call: the scopes-only grammar refuses an empty
# `types:` list, so "a manifest that collects nothing" is expressed as
# one type whose (stubbed) sweep returns no assets.
_NOOP_TYPES = [{
    'type': 'storage.googleapis.com/Bucket',
    'levels': ['project'],
}]

_BENIGN_RULES = [
    {
        'resource': 'google_folder',
        'attributes': ['timeouts'],
        'when_before': {
            'timeouts': {}
        },
        'when_after': {
            'timeouts': None
        },
        'reason': 'import preview artifact',
    },
    # Hardening round 19: the wildcard `all-changes-computed` rule kind
    # was removed (it laundered "cannot verify" into "no change"); one
    # is kept here to prove verify_plan ignores the rule kind entirely.
    {
        'resource': '*',
        'match': 'all-changes-computed',
        'reason': 'computed only',
    },
]


def _rc(rtype, actions, before=None, after=None, unknown=None, importing=False):
  change = {'actions': actions, 'before': before or {}, 'after': after or {}}
  if unknown is not None:
    change['after_unknown'] = unknown
  if importing:
    change['importing'] = {'id': 'x'}
  return {'type': rtype, 'address': f'{rtype}.x', 'change': change}


class TestVerifyPlanClassify(unittest.TestCase):

  def test_clean_import(self):
    v, _ = verify_plan.classify(_rc('google_folder', ['no-op'], importing=True),
                                _BENIGN_RULES)
    self.assertEqual(v, 'ok-import')

  def test_noop_and_read(self):
    self.assertEqual(
        verify_plan.classify(_rc('t', ['no-op']), _BENIGN_RULES)[0], 'ok')
    self.assertEqual(
        verify_plan.classify(_rc('t', ['read']), _BENIGN_RULES)[0], 'ok')

  def test_benign_attribute_rule(self):
    rc = _rc('google_folder', ['update'], before={
        'timeouts': {},
        'name': 'a'
    }, after={
        'timeouts': None,
        'name': 'a'
    })
    v, detail = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'benign')
    self.assertEqual(detail['paths'], ['timeouts'])

  def test_partially_benign_is_residual(self):
    rc = _rc('google_folder', ['update'], before={
        'timeouts': {},
        'display_name': 'a'
    }, after={
        'timeouts': None,
        'display_name': 'b'
    })
    v, detail = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')
    self.assertIn('display_name', detail['paths'])

  def test_benign_rule_is_type_scoped(self):
    rc = _rc('google_project', ['update'], before={'timeouts': {}},
             after={'timeouts': None})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_all_changes_computed_is_now_residual(self):
    """Hardening round 19: fully-unknown changes are unverifiable, so
    they are residuals — even with an all-changes-computed rule present
    (the rule kind is ignored)."""
    rc = _rc('google_anything', ['update'], before={'etag': 'a'}, after={},
             unknown={'etag': True})
    v, detail = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')
    self.assertIn('unknown at plan time', detail.get('note', ''))

  def test_fully_unknown_block_masking_real_drift_is_residual(self):
    """The reviewer repro: `after_unknown: {x: [true]}` strips both
    sides to equal, which used to pass the wildcard rule while hiding a
    genuine before/after difference. Must be residual now."""
    rc = _rc('google_anything', ['update'], before={'x': [{
        'a': 1
    }]}, after={'x': [{
        'a': 2
    }]}, unknown={'x': [True]})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_computed_plus_real_change_is_residual(self):
    rc = _rc('google_anything', ['update'], before={
        'etag': 'a',
        'name': 'x'
    }, after={'name': 'y'}, unknown={'etag': True})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_partially_computed_block_hiding_real_drift_is_residual(self):
    """A block with one computed member must not launder in-block drift.

    Regression: `after_unknown: {block: [{sub: True}]}` is truthy, and the
    old changed_paths() skipped the before/after comparison for any truthy
    entry, so genuine drift inside the block rode the wildcard
    all-changes-computed rule into a benign verdict.
    """
    rc = _rc('google_privateca_ca_pool', ['update'],
             before={'publishing_options': [{
                 'publish_ca_cert': True
             }]}, after={'publishing_options': [{
                 'publish_ca_cert': False
             }]}, unknown={'publishing_options': [{
                 'issuance_policy': True
             }]})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_empty_unknown_block_marker_does_not_mask_drift(self):
    """`[{}]` (nothing actually computed) is truthy but must not pass."""
    rc = _rc('google_anything', ['update'],
             before={'settings': [{
                 'tier': 'a'
             }]}, after={'settings': [{
                 'tier': 'b'
             }]}, unknown={'settings': [{}]})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_partially_computed_block_without_drift_needs_scoped_rule(self):
    """Hardening round 19: with the wildcard rule gone, the legitimate
    computed-refresh case needs a rule naming the type and attribute —
    the same standard as every other benign class."""
    rc = _rc('google_anything', ['update'],
             before={'settings': [{
                 'tier': 'a',
                 'sha': 'old'
             }]}, after={'settings': [{
                 'tier': 'a'
             }]}, unknown={'settings': [{
                 'sha': True
             }]})
    # No scoped rule -> residual (was benign via the wildcard rule).
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')
    # A partially-computed block is NOT a computed destination: only a
    # fully-unknown leaf counts, and the known remainder must agree.
    partial = _BENIGN_RULES + [{
        'resource': 'google_anything',
        'attributes': ['settings'],
        'when_after_computed': ['settings'],
        'reason': 'computed refresh'
    }]
    v, _ = verify_plan.classify(rc, partial)
    self.assertEqual(v, 'residual')
    fully_computed = _rc('google_anything', ['update'],
                         before={'settings': [{
                             'tier': 'a'
                         }]}, after={}, unknown={'settings': True})
    v, _ = verify_plan.classify(fully_computed, partial)
    self.assertEqual(v, 'benign')

  def test_strip_unknown_masks_only_computed_subtrees(self):
    self.assertIsNone(verify_plan.strip_unknown('x', True))
    self.assertEqual(verify_plan.strip_unknown({
        'a': 1,
        'b': 2
    }, {'b': True}), {'a': 1})
    self.assertEqual(
        verify_plan.strip_unknown([{
            'a': 1,
            'b': 2
        }], [{
            'b': True
        }]), [{
            'a': 1
        }])
    self.assertEqual(verify_plan.strip_unknown({'a': 1}, False), {'a': 1})

  def test_capability_gap_block_removal_is_residual(self):
    """Upstream #4106: modules/certificate-authority-service cannot express
    publishing_options, so adopting a live pool plans a block REMOVAL.

    That is a module capability gap (raw-resource fallback), never a
    benign drift: an apply would reset live CA-cert/CRL publication.
    """
    rc = _rc(
        'google_privateca_ca_pool', ['update'], before={
            'publishing_options': [{
                'encoding_format': 'PEM',
                'publish_ca_cert': True,
                'publish_crl': False
            }]
        }, after={'publishing_options': []})
    v, detail = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')
    self.assertEqual(detail['paths'], ['publishing_options'])

  def test_destroy_never_benign(self):
    rc = _rc('google_folder', ['delete', 'create'], before={'timeouts': {}},
             after={'timeouts': None})
    v, _ = verify_plan.classify(rc, _BENIGN_RULES)
    self.assertEqual(v, 'residual')

  def test_no_rules_means_strict(self):
    rc = _rc('google_folder', ['update'], before={'timeouts': {}},
             after={'timeouts': None})
    v, _ = verify_plan.classify(rc, [])
    self.assertEqual(v, 'residual')

  def test_shipped_ruleset_parses(self):
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    self.assertTrue(any(r.get('resource') == 'google_folder' for r in rules))

  def test_every_shipped_rule_bounds_its_destination(self):
    """A rule guarding only `when_before` accepts an ARBITRARY new value:
    the sink rule matched a live empty description and then allowed any
    replacement, so the gate reported CONVERGED for a plan that really
    writes to the live sink on apply. Every shipped rule must bound the
    destination too."""
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    self.assertTrue(rules)
    unguarded = [(r.get('resource'), verify_plan.rule_guard_problem(r))
                 for r in rules
                 if verify_plan.rule_guard_problem(r)]
    self.assertEqual(unguarded, [])

  def test_unguarded_rule_is_refused_not_applied(self):
    rc = _rc('google_folder', ['update'], before={'timeouts': {}},
             after={'timeouts': None})
    unguarded = [{
        'resource': 'google_folder',
        'attributes': ['timeouts'],
        'reason': 'no destination guard',
    }]
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
      v, _ = verify_plan.classify(rc, unguarded)
    self.assertEqual(v, 'residual')
    self.assertIn('no destination guard', err.getvalue())

  def test_when_after_blocks_a_real_write_to_live(self):
    """The hole, stated as a test: same live value, different
    destination. `when_before` alone said benign; the destination guard
    must make it residual."""
    rules = [{
        'resource': 'google_logging_organization_sink',
        'attributes': ['description'],
        'when_before': {
            'description': ''
        },
        'when_after_matches': {
            'description': r'.+ \(Terraform-managed\)\.'
        },
        'reason': 'module default applied to an empty live description',
    }]
    benign = _rc('google_logging_organization_sink', ['update'],
                 before={'description': ''},
                 after={'description': 'audit (Terraform-managed).'})
    self.assertEqual(verify_plan.classify(benign, rules)[0], 'benign')
    writes_real_text = _rc('google_logging_organization_sink', ['update'],
                           before={'description': ''},
                           after={'description': 'PROD SINK - do not touch'})
    self.assertEqual(
        verify_plan.classify(writes_real_text, rules)[0], 'residual')

  def test_secondary_ip_range_flag_alone_is_benign_with_ranges_residual(self):
    """send_secondary_ip_range_if_empty makes the provider transmit an
    empty secondary-range list, so it is the one rule whose misfire is
    destructive. The flag flip alone is a preview artifact; the flag
    flip PLUS a secondary_ip_range change is a deletion and must stay
    residual."""
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    flag_only = _rc('google_compute_subnetwork', ['update'],
                    before={'send_secondary_ip_range_if_empty': None},
                    after={'send_secondary_ip_range_if_empty': True})
    self.assertEqual(verify_plan.classify(flag_only, rules)[0], 'benign')
    with_range_removal = _rc(
        'google_compute_subnetwork', ['update'], before={
            'send_secondary_ip_range_if_empty':
                None,
            'secondary_ip_range': [{
                'range_name': 'pods',
                'ip_cidr_range': '10.0.0.0/16'
            }]
        }, after={
            'send_secondary_ip_range_if_empty': True,
            'secondary_ip_range': []
        })
    v, detail = verify_plan.classify(with_range_removal, rules)
    self.assertEqual(v, 'residual')
    self.assertIn('secondary_ip_range', detail['paths'])

  def test_terraform_labels_rule_is_bounded_by_its_live_siblings(self):
    """terraform_labels is provider bookkeeping; the attributes that
    really carry labels to the API are `labels` and `effective_labels`.
    The rule must fire for bookkeeping alone and must NOT fire when a
    real label write rides along.

    Guarding this rule on `when_after_computed` instead would have
    contradicted its own recorded observation (`{} -> {...}`, a concrete
    map) and killed all ten label rules, turning every labelled import
    into a false residual."""
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    bookkeeping = _rc('google_project', ['update'],
                      before={'terraform_labels': {}},
                      after={'terraform_labels': {
                          'goog-managed': 'true'
                      }})
    self.assertEqual(verify_plan.classify(bookkeeping, rules)[0], 'benign')
    real_write = _rc(
        'google_project', ['update'], before={
            'terraform_labels': {},
            'labels': {},
            'effective_labels': {},
        }, after={
            'terraform_labels': {
                'owner': 'someone-else'
            },
            'labels': {
                'owner': 'someone-else'
            },
            'effective_labels': {
                'owner': 'someone-else'
            },
        })
    self.assertEqual(verify_plan.classify(real_write, rules)[0], 'residual')

  def test_partially_computed_map_cannot_launder_a_concrete_write(self):
    """after_unknown for a map is a PER-KEY structure, so a non-empty
    dict is truthy while nothing inside it is computed. A guard testing
    truthiness accepted an arbitrary concrete write."""
    rules = [{
        'resource': 'google_project',
        'attributes': ['terraform_labels'],
        'when_before': {
            'terraform_labels': {}
        },
        'when_after_computed': ['terraform_labels'],
        'reason': 'computed bookkeeping',
    }]
    laundered = _rc('google_project', ['update'],
                    before={'terraform_labels': {}},
                    after={'terraform_labels': {
                        'owner': 'attacker'
                    }},
                    unknown={'terraform_labels': {
                        'goog-provisioned': True
                    }})
    self.assertEqual(verify_plan.classify(laundered, rules)[0], 'residual')

  def test_when_after_null_does_not_accept_an_unknown_destination(self):
    """`after` holds null for a computed value exactly as it does for an
    absent key, so an exact null guard would launder \'the provider will
    decide later\' into \'no change\'."""
    rules = [{
        'resource': 'google_folder',
        'attributes': ['timeouts'],
        'when_before': {
            'timeouts': {}
        },
        'when_after': {
            'timeouts': None
        },
        'reason': 'import preview artifact',
    }]
    known_null = _rc('google_folder', ['update'], before={'timeouts': {}},
                     after={'timeouts': None})
    self.assertEqual(verify_plan.classify(known_null, rules)[0], 'benign')
    unknown_dest = _rc('google_folder', ['update'], before={'timeouts': {}},
                       after={}, unknown={'timeouts': True})
    self.assertEqual(verify_plan.classify(unknown_dest, rules)[0], 'residual')

  def test_regex_guard_is_single_line(self):
    """re.DOTALL would let a suffix pattern be satisfied by a multi-line
    value carrying arbitrary text above the expected tail."""
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    smuggled = _rc(
        'google_logging_organization_sink', ['update'],
        before={'description': ''},
        after={'description': 'PROD - do not touch\nx (Terraform-managed).'})
    self.assertEqual(verify_plan.classify(smuggled, rules)[0], 'residual')

  def test_rule_may_not_waive_an_attribute_it_does_not_guard(self):
    """Guards were rule-level while credit was attribute-level: one
    guarded attribute waived every other attribute the rule named."""
    rule = {
        'resource': 'google_project',
        'attributes': ['terraform_labels', 'description'],
        'when_after_computed': ['terraform_labels'],
        'reason': 'partial guard',
    }
    self.assertIn('no destination guard',
                  verify_plan.rule_guard_problem(rule) or '')

  def test_malformed_guard_shapes_are_refused_not_crashes(self):
    for bad in ({
        'resource': 'r',
        'attributes': ['a'],
        'when_after': 'x'
    }, {
        'resource': 'r',
        'attributes': ['a'],
        'when_after_computed': 'a'
    }, {
        'resource': 'r',
        'attributes': ['a'],
        'when_unchanged': 'a'
    }, {
        'resource': 'r',
        'attributes': [],
        'when_after': {
            'a': 1
        }
    }, {
        'resource': 'r',
        'attributes': ['a'],
        'when_unchanged': ['a']
    }):
      self.assertIsNotNone(verify_plan.rule_guard_problem(bad), bad)

  def test_when_before_guard(self):
    # D-03 rule: only empty-string live descriptions are benign.
    rules = [{
        'resource': 'google_logging_organization_sink',
        'attributes': ['description'],
        'when_before': {
            'description': ''
        },
        'when_after_matches': {
            'description': r'.+ \(Terraform-managed\)\.'
        },
        'reason': 'coalesce empty-string',
    }]
    base = {
        'type': 'google_logging_organization_sink',
        'address': 's',
        'change': {
            'actions': ['update'],
            'before': {
                'description': ''
            },
            'after': {
                'description': 'x (Terraform-managed).'
            }
        }
    }
    self.assertEqual(verify_plan.classify(base, rules)[0], 'benign')
    drifted = {
        'type': 'google_logging_organization_sink',
        'address': 's',
        'change': {
            'actions': ['update'],
            'before': {
                'description': 'real live text'
            },
            'after': {
                'description': 'other'
            }
        }
    }
    self.assertEqual(verify_plan.classify(drifted, rules)[0], 'residual')

  def test_terraform_data_exemption_is_narrow(self):
    """Hardening round 19: the exemption requires the EXACT builtin
    provider AND create-only. A terraform_data delete, or a same-named
    type from another provider, is classified normally — the blanket
    exemption was a residual-laundering primitive."""
    ok = {
        'type': 'terraform_data',
        'provider_name': 'terraform.io/builtin/terraform',
        'address': 'terraform_data.checks',
        'change': {
            'actions': ['create'],
            'before': None,
            'after': {}
        }
    }
    self.assertEqual(verify_plan.classify(ok, [])[0], 'ok')
    no_provider = {
        'type': 'terraform_data',
        'address': 'terraform_data.checks',
        'change': {
            'actions': ['create'],
            'before': None,
            'after': {}
        }
    }
    self.assertEqual(verify_plan.classify(no_provider, [])[0], 'residual')
    delete = {
        'type': 'terraform_data',
        'provider_name': 'terraform.io/builtin/terraform',
        'address': 'terraform_data.x',
        'change': {
            'actions': ['delete']
        }
    }
    self.assertEqual(verify_plan.classify(delete, [])[0], 'residual')
    endswith_spoof = {
        'type': 'terraform_data',
        'provider_name': 'registry.evil/terraform.io/builtin/terraform',
        'address': 'terraform_data.x',
        'change': {
            'actions': ['create'],
            'after': {}
        }
    }
    self.assertEqual(verify_plan.classify(endswith_spoof, [])[0], 'residual')


class TestIntegrity(unittest.TestCase):
  """Tamper-evidence over the frozen tools."""

  def _fake_tools(self, tmp, contents):
    for name, body in contents.items():
      with open(os.path.join(tmp, name), 'w', encoding='utf-8') as f:
        f.write(body)
    return tmp

  def test_digest_is_stable_for_identical_content(self):
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
      c = {n: f'# {n}\n' for n in integrity.FROZEN_FILES}
      self.assertEqual(integrity.frozen_digest(self._fake_tools(a, c)),
                       integrity.frozen_digest(self._fake_tools(b, dict(c))))

  def test_editing_the_ruleset_changes_the_digest(self):
    """The round-14 scenario: an entry appended to benign-drift.yaml."""
    with tempfile.TemporaryDirectory() as t:
      c = {n: f'# {n}\n' for n in integrity.FROZEN_FILES}
      before = integrity.frozen_digest(self._fake_tools(t, c))
      c['benign-drift.yaml'] += '  - resource: google_privateca_ca_pool\n'
      after = integrity.frozen_digest(self._fake_tools(t, c))
      self.assertNotEqual(before, after)

  def test_editing_a_gate_changes_the_digest(self):
    with tempfile.TemporaryDirectory() as t:
      c = {n: f'# {n}\n' for n in integrity.FROZEN_FILES}
      before = integrity.frozen_digest(self._fake_tools(t, c))
      c['verify_plan.py'] += 'def classify(*a): return "ok", None\n'
      self.assertNotEqual(before,
                          integrity.frozen_digest(self._fake_tools(t, c)))

  def test_missing_file_is_distinct_from_empty_file(self):
    """Deleting a ruleset must not hash the same as emptying it."""
    with tempfile.TemporaryDirectory() as t:
      c = {n: '' for n in integrity.FROZEN_FILES}
      empty = integrity.frozen_digest(self._fake_tools(t, c))
      os.remove(os.path.join(t, 'benign-drift.yaml'))
      self.assertNotEqual(empty, integrity.frozen_digest(t))

  def test_stamp_is_one_line_and_carries_the_digest(self):
    s = integrity.stamp()
    self.assertNotIn('\n', s)
    self.assertIn(integrity.frozen_digest(), s)


class TestCoverage(unittest.TestCase):

  _INVENTORY = [
      {
          'key': '//x/folders/1',
          'asset_type': 'f',
          'level': 'organization',
          'container': 'organizations/1'
      },
      {
          'key': '//x/folders/2',
          'asset_type': 'f',
          'level': 'folder',
          'container': 'folders/1'
      },
      {
          'key': '//x/folders/1#iam',
          'asset_type': 'iam',
          'level': 'folder',
          'container': 'organizations/1'
      },
  ]

  def test_fully_reconciled(self):
    cmap = {
        '//x/folders/1': ['module.ff.google_folder.f["a"]'],
        '//x/folders/2': ['module.ff.google_folder.f["b"]'],
    }
    waivers = [{'key': '//x/folders/1#iam', 'reason': 'not managed'}]
    addrs = set(v[0] for v in cmap.values())
    missing, problems = coverage.reconcile(self._INVENTORY, cmap, waivers,
                                           addrs)
    self.assertEqual(missing, [])
    self.assertEqual(problems, [])

  def test_missing_key_reported(self):
    missing, _ = coverage.reconcile(self._INVENTORY, {}, [], set())
    self.assertEqual(len(missing), 3)

  def test_dangling_address_reported(self):
    cmap = {'//x/folders/1': ['module.nope.addr']}
    _, problems = coverage.reconcile(self._INVENTORY, cmap, [], set())
    self.assertTrue(any('no import block' in p for p in problems))

  def test_stale_map_entry_reported(self):
    cmap = {'//x/gone': ['a']}
    _, problems = coverage.reconcile(self._INVENTORY, cmap, [], {'a'})
    self.assertTrue(any('not in inventory' in p for p in problems))

  def test_unsigned_waivers_are_reported_not_fatal(self):
    """Attribution is visible by default but must not fail the gate.

    Requiring signed_by where no human is present would only produce
    invented signatures, which defeats the audit it exists to support.
    """
    waivers = [{'key': '//k/a', 'reason': 'google-managed'}]
    self.assertEqual(coverage.unsigned_waivers(waivers), ['//k/a'])
    missing, problems = coverage.reconcile([{
        'key': '//k/a'
    }], {}, waivers, set())
    self.assertEqual(missing, [])
    self.assertEqual(problems, [])

  def test_unsigned_waivers_fail_when_required(self):
    waivers = [{'key': '//k/a', 'reason': 'google-managed'}]
    _, problems = coverage.reconcile([{
        'key': '//k/a'
    }], {}, waivers, set(), require_signed=True)
    self.assertTrue(any('signed_by' in p for p in problems), problems)

  def test_signed_waiver_passes_when_required(self):
    waivers = [{
        'key': '//k/a',
        'reason': 'google-managed',
        'signed_by': 'a.person@example.com 2026-08-23'
    }]
    self.assertEqual(coverage.unsigned_waivers(waivers), [])
    _, problems = coverage.reconcile([{
        'key': '//k/a'
    }], {}, waivers, set(), require_signed=True)
    self.assertEqual(problems, [])

  def test_blank_signed_by_counts_as_unsigned(self):
    self.assertEqual(
        coverage.unsigned_waivers([{
            'key': '//k/a',
            'signed_by': '   '
        }]), ['//k/a'])

  def test_waiver_without_reason_fails(self):
    waivers = [{'key': '//x/folders/1'}]
    _, problems = coverage.reconcile(self._INVENTORY, {}, waivers, set())
    self.assertTrue(any('without reason' in p for p in problems))

  def test_waived_and_mapped_contradiction(self):
    cmap = {'//x/folders/1': ['a']}
    waivers = [{'key': '//x/folders/1', 'reason': 'r'}]
    _, problems = coverage.reconcile(self._INVENTORY, cmap, waivers, {'a'})
    self.assertTrue(any('both waived and mapped' in p for p in problems))

  def test_parse_import_addresses(self):
    with tempfile.TemporaryDirectory() as td:
      with open(os.path.join(td, 'x-import.tf'), 'w') as f:
        f.write('import {\n'
                '  to = module.organization.google_org_policy_policy'
                '.default["iam.foo"]\n'
                '  id = "organizations/1/policies/iam.foo"\n'
                '}\n\n'
                'import {\n'
                '  to = google_compute_network.net\n'
                '  id = "projects/p/global/networks/n"\n'
                '}\n')
      addrs = coverage.parse_import_addresses(td)
    self.assertEqual(
        addrs, {
            'module.organization.google_org_policy_policy'
            '.default["iam.foo"]', 'google_compute_network.net'
        })


class TestInventoryHelpers(unittest.TestCase):

  _FOLDER_TYPE = 'cloudresourcemanager.googleapis.com/Folder'

  def test_asset_level_leaf_assets(self):
    # Leaf assets: ancestors[0] is the container.
    self.assertEqual(
        inventory.asset_level({'ancestors': ['folders/2', 'organizations/1']}),
        'folder')
    self.assertEqual(
        inventory.asset_level(
            {'ancestors': ['projects/9', 'folders/2', 'organizations/1']}),
        'project')

  def test_asset_level_container_assets_use_parent(self):
    # Container assets list themselves first in `ancestors`:
    # a top-level folder's CONTAINER level is organization.
    self.assertEqual(
        inventory.asset_level({
            'assetType': self._FOLDER_TYPE,
            'ancestors': ['folders/2', 'organizations/1'],
        }), 'organization')
    self.assertEqual(
        inventory.asset_level({
            'assetType': self._FOLDER_TYPE,
            'ancestors': ['folders/3', 'folders/2', 'organizations/1'],
        }), 'folder')

  def test_normalize_iam_skips_leaf_assets(self):
    # TagValue IAM must not pollute org-level IAM.
    entries = inventory._normalize_iam([
        {
            'name': '//cloudresourcemanager.googleapis.com/tagValues/9',
            'assetType': 'cloudresourcemanager.googleapis.com/TagValue',
            'ancestors': ['organizations/1'],
            'iamPolicy': {
                'bindings': []
            }
        },
        {
            'name': '//cloudresourcemanager.googleapis.com/folders/2',
            'assetType': self._FOLDER_TYPE,
            'ancestors': ['folders/2', 'organizations/1'],
            'iamPolicy': {
                'bindings': []
            }
        },
    ])
    self.assertEqual(len(entries), 1)
    # Folder IAM is folder-level regardless of where the folder sits.
    self.assertEqual(entries[0]['level'], 'folder')
    self.assertTrue(entries[0]['key'].endswith('folders/2#iam'))

  def _pam_grant_asset(self, state='ACTIVE', target='folders/2',
                       role='roles/owner', requester='alice@example.com'):
    name = (f'{target}/locations/global/entitlements/e/grants/g')
    return {
        'name': f'//privilegedaccessmanager.googleapis.com/{name}',
        'assetType': inventory.PAM_GRANT_TYPE,
        'ancestors': ['folders/2', 'organizations/1'],
        'resource': {
            'data': {
                'name': name,
                'state': state,
                'requester': requester,
                'privilegedAccess': {
                    'gcpIamAccess': {
                        'resource':
                            f'//cloudresourcemanager.googleapis.com/{target}',
                        'roleBindings': [{
                            'role': role
                        }],
                    }
                },
            }
        },
    }

  def _folder_iam_asset(self, bindings):
    return {
        'name': '//cloudresourcemanager.googleapis.com/folders/2',
        'assetType': self._FOLDER_TYPE,
        'ancestors': ['folders/2', 'organizations/1'],
        'iamPolicy': {
            'bindings': bindings
        },
    }

  _PAM_CONDITION = {
      'title': 'pam-managed',
      'expression': 'request.time < timestamp("2026-01-01T00:00:00Z")'
  }

  def test_pam_grant_bindings_are_stripped_before_denominator(self):
    del inventory.PAM_EXCLUSIONS[:]
    records = inventory._pam_grant_records([self._pam_grant_asset()],
                                           inventory.ProjectRegistry())
    assets = [
        self._folder_iam_asset([
            {
                'role': 'roles/owner',
                'members': ['user:alice@example.com'],
                'condition': dict(self._PAM_CONDITION),
            },
            {
                'role': 'roles/viewer',
                'members': ['user:bob@example.com']
            },
        ])
    ]
    inventory._strip_pam_grant_bindings(assets, records)
    # The grant binding is gone, the permanent one stays, and the
    # container still mints a #iam entry for its real configuration.
    policy = assets[0]['iamPolicy']
    self.assertEqual([b['role'] for b in policy['bindings']], ['roles/viewer'])
    self.assertEqual(len(inventory._normalize_iam(assets)), 1)
    self.assertEqual(len(inventory.PAM_EXCLUSIONS), 1)
    excl = inventory.PAM_EXCLUSIONS[0]
    self.assertEqual(excl['container'], 'folders/2')
    self.assertEqual(excl['role'], 'roles/owner')
    self.assertEqual(excl['member'], 'user:alice@example.com')
    del inventory.PAM_EXCLUSIONS[:]

  def test_pam_only_policy_never_enters_denominator(self):
    # A container whose entire policy is machine-managed grant bindings
    # must not mint a #iam entry: exclusion is structural, not a waiver.
    del inventory.PAM_EXCLUSIONS[:]
    records = inventory._pam_grant_records([self._pam_grant_asset()],
                                           inventory.ProjectRegistry())
    assets = [
        self._folder_iam_asset([{
            'role': 'roles/owner',
            'members': ['user:alice@example.com'],
            'condition': dict(self._PAM_CONDITION),
        }])
    ]
    inventory._strip_pam_grant_bindings(assets, records)
    self.assertEqual(inventory._normalize_iam(assets), [])
    self.assertEqual(len(inventory.PAM_EXCLUSIONS), 1)
    del inventory.PAM_EXCLUSIONS[:]

  def test_pam_matching_is_narrow(self):
    # All three legs must hold: an unconditional binding for the same
    # (role, member) is permanent configuration and stays; a conditional
    # binding for a different member stays; an inactive grant matches
    # nothing at all.
    del inventory.PAM_EXCLUSIONS[:]
    registry = inventory.ProjectRegistry()
    records = inventory._pam_grant_records([
        self._pam_grant_asset(),
        self._pam_grant_asset(state='EXPIRED', role='roles/editor')
    ], registry)
    self.assertEqual(len(records), 1)
    bindings = [
        {
            # same role+member as the grant, but no condition: permanent.
            'role': 'roles/owner',
            'members': ['user:alice@example.com'],
        },
        {
            # conditional, same role, different member: kept.
            'role': 'roles/owner',
            'members': ['user:carol@example.com'],
            'condition': dict(self._PAM_CONDITION),
        },
    ]
    assets = [self._folder_iam_asset(bindings)]
    inventory._strip_pam_grant_bindings(assets, records)
    self.assertEqual(len(assets[0]['iamPolicy']['bindings']), 2)
    self.assertEqual(inventory.PAM_EXCLUSIONS, [])

  def test_pam_grant_type_cannot_be_declared_in_manifest(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.validate_manifest_types([{'type': inventory.PAM_GRANT_TYPE}])
    self.assertIn('never imported', str(ctx.exception))

  def test_search_shaped_asset_fallbacks(self):
    # Round-11: search-all-resources results lack `ancestors`; level,
    # container, and subtree filtering fall back to search-shape fields.
    a = {
        'name':
            '//dns.googleapis.com/projects/p/managedZones/z',
        'assetType':
            'dns.googleapis.com/ManagedZone',
        'project':
            'projects/123456',
        'parentFullResourceName':
            '//cloudresourcemanager.googleapis.com/projects/123456',
        'organization':
            'organizations/1',
        'folders': ['folders/22']
    }
    self.assertEqual(inventory.asset_level(a), 'project')
    entries = inventory._normalize_resources([a])
    self.assertEqual(entries[0]['container'], 'projects/123456')
    # in_subtree synthesizes ancestors from search-shape fields.
    self.assertTrue(inventory.in_subtree(a, ['folders/22'], []))
    self.assertFalse(inventory.in_subtree(a, [], ['projects/123456']))

  def _collect_with_failing_sweep(self, manifest):
    """Runs collect() with every gcloud sweep recording a failure."""
    real = inventory.run_json

    def fake(cmd, **kwargs):
      del cmd, kwargs
      inventory.SWEEP_FAILURES.append('simulated: gcloud asset list')
      return []

    inventory.run_json = fake
    try:
      return inventory.collect(manifest)
    finally:
      inventory.run_json = real

  def test_sweep_failures_fail_closed(self):
    # Tolerated enumeration failures must hard-fail collect() at the
    # end - a silently shrunken denominator is never acceptable.
    with self.assertRaises(SystemExit) as ctx:
      self._collect_with_failing_sweep({
          'scopes': [{
              'root':
                  'organizations/1',
              'types': [{
                  'type': 'storage.googleapis.com/Bucket',
                  'levels': ['project']
              }]
          }]
      })
    self.assertEqual(ctx.exception.code, 3)

  def test_sweep_failures_do_not_leak_into_the_next_collect(self):
    """SWEEP_FAILURES is module-global and was never reset, so a second
    collect() in the same process inherited the first run's failures and
    exited 3 with stale messages — and a caller retrying after a
    transient error could never get a clean result."""
    inventory.SWEEP_FAILURES.append('stale failure from an earlier run')
    real = inventory.run_json
    inventory.run_json = lambda cmd, **kw: []
    try:
      entries, _, _ = inventory.collect(
          {'scopes': [{
              'root': 'organizations/1',
              'types': _NOOP_TYPES
          }]})
    finally:
      inventory.run_json = real
    self.assertEqual(entries, [])
    self.assertEqual(inventory.SWEEP_FAILURES, [])

  def test_bare_numeric_include_is_refused_as_ambiguous(self):
    """`exclude: [12345]` meaning folder 12345 was coerced to
    projects/12345, matched nothing, and the exclusion silently
    no-oped. The same typo in `include` emptied the denominator."""
    for field in ('include', 'exclude'):
      with self.assertRaises(SystemExit) as ctx:
        inventory.parse_and_validate_scopes(
            {'scopes': [{
                'root': 'organizations/1',
                field: ['12345']
            }]})
      self.assertIn('ambiguous', str(ctx.exception))

  def test_misspelled_include_prefix_is_refused(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes(
          {'scopes': [{
              'root': 'organizations/1',
              'include': ['folder/22']
          }]})
    self.assertIn('unsupported prefix', str(ctx.exception))

  def test_bare_project_id_include_is_still_accepted(self):
    scopes = inventory.parse_and_validate_scopes({
        'scopes': [{
            'root': 'organizations/1',
            'include': ['my-app-prod'],
            'types': _NOOP_TYPES,
        }]
    })
    self.assertEqual(scopes[0]['include'], ['my-app-prod'])

  def test_unresolvable_project_id_is_recorded_not_swallowed(self):
    """resolve() swallowed every failure of `gcloud projects describe`,
    so an include written as a project ID matched nothing (CAI ancestors
    are numbers) and every asset under it left the denominator with exit
    0."""
    real = inventory.run_json
    calls = []

    def fake(cmd, **kwargs):
      del kwargs
      calls.append(cmd)
      inventory.SWEEP_FAILURES.append(f'{" ".join(cmd)}: permission denied')
      return []

    inventory.run_json = fake
    inventory.SWEEP_FAILURES.clear()
    try:
      reg = inventory.ProjectRegistry()
      num, _ = reg.resolve('my-app-prod')
      self.assertIsNone(num)
      self.assertTrue(inventory.SWEEP_FAILURES)
      # ... and the negative result is cached: an uncached miss re-spawned
      # the subprocess once per ASSET.
      reg.resolve('my-app-prod')
      reg.resolve('my-app-prod')
      self.assertEqual(len(calls), 1)
    finally:
      inventory.run_json = real
      inventory.SWEEP_FAILURES.clear()

  def _lvl_entry(self, atype, level, key):
    return {'asset_type': atype, 'level': level, 'key': key}

  def test_unknown_level_survives_explicit_manifest_levels(self):
    """Regression (round 15): an asset the classifier cannot place must
    never be filtered out by an explicit `levels` list.

    ACM AccessLevel/ServicePerimeter parents carry no /organizations/ or
    /projects/ marker, so they classify as `unknown`. Declared with the
    natural `levels: [organization]` they used to vanish from the
    denominator silently while the gates still reported green.
    """
    acm = 'identity.accesscontextmanager.googleapis.com/AccessLevel'
    entries = [self._lvl_entry(acm, 'unknown', '//acm/lvl1')]
    out = inventory.apply_level_filter(entries, {acm: {'organization'}},
                                       report=False)
    self.assertEqual([e['key'] for e in out], ['//acm/lvl1'])

  def test_explicit_levels_still_exclude_real_container_levels(self):
    """The deliberate case must keep working: 'org IAM yes, project no'."""
    t = 'cloudresourcemanager.googleapis.com/Project'
    entries = [
        self._lvl_entry(t, 'organization', '//k/org'),
        self._lvl_entry(t, 'project', '//k/proj'),
        self._lvl_entry(t, 'folder', '//k/folder'),
    ]
    out = inventory.apply_level_filter(entries, {t: {'organization'}},
                                       report=False)
    self.assertEqual([e['key'] for e in out], ['//k/org'])

  def test_unknown_level_reported_not_hidden(self):
    """Retention must be visible, not silent in the other direction."""
    acm = 'identity.accesscontextmanager.googleapis.com/ServicePerimeter'
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
      inventory.apply_level_filter(
          [self._lvl_entry(acm, 'unknown', '//acm/p1')],
          {acm: {'organization'}})
    out = buf.getvalue()
    self.assertIn('could not be classified', out)
    self.assertIn(acm, out)

  def test_types_without_explicit_levels_are_unaffected(self):
    t = 'storage.googleapis.com/Bucket'
    entries = [self._lvl_entry(t, 'project', '//k/b')]
    out = inventory.apply_level_filter(entries, {}, report=False)
    self.assertEqual(len(out), 1)

  def test_leaf_iam_opt_in(self):
    # Leaf-asset IAM (e.g. SA impersonation grants) enters the
    # denominator only via explicit `iam: true` on the type entry.
    sa_type = 'iam.googleapis.com/ServiceAccount'
    assets = [
        {
            'name': '//iam.googleapis.com/projects/p/serviceAccounts/x@p.iam',
            'assetType': sa_type,
            'ancestors': ['projects/123', 'organizations/1'],
            'iamPolicy': {
                'bindings': [{
                    'role': 'roles/iam.serviceAccountUser',
                    'members': ['user:a@example.com']
                }]
            }
        },
        {
            'name': '//iam.googleapis.com/projects/p/serviceAccounts/y@p.iam',
            'assetType': sa_type,
            'ancestors': ['projects/123', 'organizations/1']
        },  # no policy
        {
            'name': '//cloudresourcemanager.googleapis.com/tagValues/9',
            'assetType': 'cloudresourcemanager.googleapis.com/TagValue',
            'ancestors': ['organizations/1'],
            'iamPolicy': {
                'bindings': []
            }
        },  # type not opted in
    ]
    entries = inventory._normalize_leaf_iam(assets, {sa_type})
    self.assertEqual(len(entries), 1)
    self.assertEqual(
        entries[0]['key'], '//iam.googleapis.com/projects/p/serviceAccounts/'
        'x@p.iam#iam')
    # asset_type is the leaf type so its own `levels` restriction
    # applies; level is the containing project.
    self.assertEqual(entries[0]['asset_type'], sa_type)
    self.assertEqual(entries[0]['level'], 'project')

  def test_org_policy_service_stream_live_shape(self):
    # Round 4 live finding: `gcloud org-policies list --format=json`
    # emits `constraint` (no `name`); caller passes the container.
    entries = inventory._normalize_org_policies_from_service([{
        'constraint': 'constraints/custom.testDryRunOnlyConstraint',
        'etag': 'x',
        'listPolicy': {}
    }, {
        'constraint': 'compute.skipDefaultNetworkCreation',
        'booleanPolicy': {}
    }], container='organizations/1')
    self.assertEqual([e['key'] for e in entries], [
        '//cloudresourcemanager.googleapis.com/organizations/1'
        '#org-policy/custom.testDryRunOnlyConstraint',
        '//cloudresourcemanager.googleapis.com/organizations/1'
        '#org-policy/compute.skipDefaultNetworkCreation',
    ])
    self.assertTrue(all(e['level'] == 'organization' for e in entries))
    # No container and no name -> entry dropped, not mis-keyed.
    self.assertEqual(
        inventory._normalize_org_policies_from_service([{
            'constraint': 'constraints/x.y'
        }]), [])

  def test_org_policy_service_stream_normalization(self):
    # Round 3: dry-run-only policies exist only in the service
    # API; its names lack the //orgpolicy prefix but must merge into
    # the same key namespace.
    entries = inventory._normalize_org_policies_from_service([
        {
            'name': 'organizations/1/policies/custom.testDryRunOnly',
            'dryRunSpec': {
                'rules': []
            }
        },
        {
            'name': 'folders/22/policies/compute.vmExternalIpAccess',
            'spec': {
                'rules': []
            }
        },
        {
            'name': 'garbage-no-match'
        },
    ])
    self.assertEqual(len(entries), 2)
    self.assertEqual(entries[0]['key'],
                     ('//cloudresourcemanager.googleapis.com/organizations/1'
                      '#org-policy/custom.testDryRunOnly'))
    self.assertEqual(entries[1]['level'], 'folder')
    # Same policy seen via the CAI resource stream dedupes by key.
    cai = inventory._normalize_org_policies_from_resources([{
        'name': ('//orgpolicy.googleapis.com/organizations/1/policies/'
                 'custom.testDryRunOnly'),
        'assetType': 'orgpolicy.googleapis.com/Policy',
    }])
    self.assertEqual(cai[0]['key'], entries[0]['key'])

  def test_org_policy_resource_stream_normalization(self):
    # Policy resource assets merge into the same
    # key format as the legacy content-type stream.
    entries = inventory._normalize_org_policies_from_resources([{
        'name': ('//orgpolicy.googleapis.com/organizations/1/policies/'
                 'essentialcontacts.allowedContactDomains'),
        'assetType': 'orgpolicy.googleapis.com/Policy',
        'ancestors': ['organizations/1'],
    }])
    self.assertEqual(entries[0]['key'],
                     ('//cloudresourcemanager.googleapis.com/organizations/1'
                      '#org-policy/essentialcontacts.allowedContactDomains'))
    self.assertEqual(entries[0]['level'], 'organization')

  def test_asset_level_from_type(self):
    self.assertEqual(
        inventory.asset_level(
            {'assetType': 'cloudresourcemanager.googleapis.com/Folder'}),
        'folder')

  def test_in_subtree_include_exclude(self):
    asset = {'ancestors': ['projects/9', 'folders/2', 'organizations/1']}
    self.assertTrue(inventory.in_subtree(asset, ['folders/2'], []))
    self.assertFalse(inventory.in_subtree(asset, ['folders/3'], []))
    self.assertFalse(inventory.in_subtree(asset, ['folders/2'], ['projects/9']))
    self.assertTrue(inventory.in_subtree(asset, [], []))

  def test_org_policy_normalization(self):
    entries = inventory._normalize_org_policies([{
        'name':
            '//cloudresourcemanager.googleapis.com/organizations/1',
        'assetType':
            'cloudresourcemanager.googleapis.com/Organization',
        'ancestors': ['organizations/1'],
        'orgPolicy': [{
            'constraint': 'constraints/compute.foo'
        }, {
            'constraint': 'iam.bar'
        }],
    }])
    self.assertEqual([e['key'] for e in entries], [
        '//cloudresourcemanager.googleapis.com/organizations/1'
        '#org-policy/compute.foo',
        '//cloudresourcemanager.googleapis.com/organizations/1'
        '#org-policy/iam.bar',
    ])


def _run_main(module, argv, stdin_text=None):
  """Runs a gate's main() with patched argv/stdin, capturing output.

  Returns (exit_code, stdout, stderr).
  """
  out, err = io.StringIO(), io.StringIO()
  old_argv, old_stdin = sys.argv, sys.stdin
  sys.argv = [module.__name__ + '.py'] + argv
  if stdin_text is not None:
    sys.stdin = io.StringIO(stdin_text)
  try:
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
      code = module.main()
  finally:
    sys.argv, sys.stdin = old_argv, old_stdin
  return code, out.getvalue(), err.getvalue()


def _plan_json(resource_changes):
  return json.dumps({
      'format_version': '1.2',
      'resource_changes': resource_changes
  })


_CLEAN_IMPORT_RC = {
    'type': 'google_folder',
    'address': 'google_folder.f',
    'change': {
        'actions': ['no-op'],
        'importing': {
            'id': 'folders/1'
        },
        'before': {},
        'after': {}
    },
}


class TestVerifyPlanMain(unittest.TestCase):
  """Fail-closed input validation and input binding (hardening r19)."""

  def test_empty_object_refused(self):
    # Reviewer repro: `echo '{}' | verify_plan.py` used to print
    # CONVERGED and exit 0.
    code, _, err = _run_main(verify_plan, [], stdin_text='{}')
    self.assertEqual(code, 1)
    self.assertIn('not a terraform plan', err)

  def test_state_json_refused(self):
    # `terraform show -json` without a plan file dumps STATE, which has
    # format_version but no resource_changes.
    state = json.dumps({'format_version': '1.0', 'values': {}})
    code, _, err = _run_main(verify_plan, [], stdin_text=state)
    self.assertEqual(code, 1)
    self.assertIn('not a terraform plan', err)

  def test_invalid_json_refused(self):
    code, _, err = _run_main(verify_plan, [], stdin_text='not json')
    self.assertEqual(code, 1)
    self.assertIn('not valid JSON', err)

  def test_empty_plan_refused_by_default(self):
    code, out, _ = _run_main(verify_plan, [], stdin_text=_plan_json([]))
    self.assertEqual(code, 2)
    self.assertIn('zero resource changes', out)

  def test_empty_plan_allowed_with_flag(self):
    code, out, _ = _run_main(verify_plan, ['--allow-empty-plan'],
                             stdin_text=_plan_json([]))
    self.assertEqual(code, 0)
    self.assertIn('WARNING: plan contains zero resource changes', out)

  def test_converged_output_carries_input_stamps(self):
    code, out, _ = _run_main(verify_plan, [],
                             stdin_text=_plan_json([_CLEAN_IMPORT_RC]))
    self.assertEqual(code, 0)
    self.assertIn('frozen tools:', out)
    self.assertIn('input plan: <stdin> sha256:', out)
    self.assertIn('input rules:', out)
    self.assertNotIn('WARNING: non-default rules file', out)

  def test_residual_plan_exits_2_and_proposes_a_guarded_rule(self):
    """The gate's primary failure mode had no end-to-end test: nothing
    drove main() with a real residual, so the RESIDUAL block, the exit
    code and the proposal template were never executed."""
    residual = {
        'type': 'google_project',
        'address': 'google_project.p',
        'change': {
            'actions': ['update'],
            'before': {
                'name': 'old'
            },
            'after': {
                'name': 'new'
            }
        }
    }
    code, out, _ = _run_main(verify_plan, [], stdin_text=_plan_json([residual]))
    self.assertEqual(code, 2)
    self.assertIn('RESIDUAL CHANGES', out)
    self.assertIn('google_project.p', out)
    self.assertNotIn('CONVERGED', out)
    # The template must arrive already narrowed to what was observed:
    # an attributes-only rule waives the whole subtree forever.
    block = out.split('add reviewed entries to benign-drift.yaml, e.g.:')[1]
    block = block.split('The workspace has NOT converged')[0]
    proposal = yaml.safe_load(block)
    rule = proposal['rules'][0]
    self.assertEqual(rule['resource'], 'google_project')
    self.assertEqual(rule['when_before'], {'name': 'old'})
    self.assertEqual(rule['when_after'], {'name': 'new'})
    # The template must be committable as-is: a proposal the guard
    # checker would refuse hands the reviewer a dead rule.
    self.assertIsNone(verify_plan.rule_guard_problem(rule))

  def test_proposed_rule_for_computed_attribute_uses_computed_guard(self):
    rc = _rc('google_project', ['update'], before={'terraform_labels': {}},
             after={}, unknown={'terraform_labels': True})
    proposal = verify_plan.propose_rule(rc, {'paths': ['terraform_labels']})
    self.assertEqual(proposal['when_after_computed'], ['terraform_labels'])
    self.assertNotIn('when_after', proposal)

  def test_non_default_rules_prints_loud_warning(self):
    # Reviewer repro: --rules /tmp/permissive.yaml used to produce a
    # verdict stamped with a clean frozen-tools digest and no trace of
    # the substituted ruleset.
    with tempfile.NamedTemporaryFile('w', suffix='.yaml', delete=False) as f:
      f.write('rules: []\n')
      rules_path = f.name
    try:
      code, out, _ = _run_main(verify_plan, ['--rules', rules_path],
                               stdin_text=_plan_json([_CLEAN_IMPORT_RC]))
      # A substituted ruleset can never produce a passing exit code:
      # otherwise `--rules permissive.yaml` is a cheaper way to green
      # than editing the frozen file the contract forbids editing.
      self.assertEqual(code, 3)
      self.assertIn('ADVISORY ONLY', out)
      self.assertIn('WARNING: non-default rules file', out)
      # Path shape safe for transcripts — basename, not absolute.
      self.assertIn(os.path.basename(rules_path), out)
      self.assertNotIn(os.path.abspath(rules_path), out)
    finally:
      os.unlink(rules_path)

  def test_plan_file_argument_is_hashed(self):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
      f.write(_plan_json([_CLEAN_IMPORT_RC]))
      plan_path = f.name
    try:
      code, out, _ = _run_main(verify_plan, [plan_path])
      self.assertEqual(code, 0)
      # Path shape: display_path form, not the absolute path.
      self.assertIn(f'input plan: {os.path.basename(plan_path)} sha256:', out)
      self.assertNotIn(os.path.abspath(plan_path), out)
    finally:
      os.unlink(plan_path)


class TestCoverageHardening(unittest.TestCase):
  """Key↔resource join, waiver robustness, fail-closed denominator."""

  _INVENTORY = TestCoverage._INVENTORY

  def test_many_keys_one_address_is_a_problem(self):
    # Reviewer repro (denominator collapse): every key pointing at the
    # same single address used to reconcile green.
    cmap = {
        '//x/folders/1': ['module.ff.google_folder.f["a"]'],
        '//x/folders/2': ['module.ff.google_folder.f["a"]'],
    }
    _, problems = coverage.reconcile(self._INVENTORY[:2], cmap, [],
                                     {'module.ff.google_folder.f["a"]'})
    self.assertTrue(any('must be unique' in p for p in problems), problems)

  def test_orphan_import_block_is_a_problem(self):
    cmap = {'//x/folders/1': ['module.ff.google_folder.f["a"]']}
    _, problems = coverage.reconcile(
        self._INVENTORY[:1], cmap, [],
        {'module.ff.google_folder.f["a"]', 'google_folder.unclaimed'})
    self.assertTrue(any('orphan import block' in p for p in problems), problems)

  def test_stale_waiver_is_a_problem(self):
    waivers = [{'key': '//not/in/scope', 'reason': 'pre-emptive'}]
    _, problems = coverage.reconcile(self._INVENTORY[:1], {}, waivers, set())
    self.assertTrue(any('waived key not in inventory' in p for p in problems),
                    problems)

  def test_malformed_waiver_is_reported_not_a_traceback(self):
    waivers = ['just-a-string', {'reason': 'no key'}]
    missing, problems = coverage.reconcile(self._INVENTORY[:1], {}, waivers,
                                           set())
    self.assertEqual(len([p for p in problems if 'malformed waiver' in p]), 2)
    self.assertEqual(len(missing), 1)  # the key is still missing

  def test_coverage_map_string_value_is_reported(self):
    # A bare string would otherwise iterate character-by-character.
    cmap = {'//x/folders/1': 'module.ff.google_folder.f["a"]'}
    _, problems = coverage.reconcile(self._INVENTORY[:1], cmap, [], set())
    self.assertTrue(any('must be a list' in p for p in problems), problems)

  def test_parse_import_blocks_ids_and_trailing_comments(self):
    with tempfile.TemporaryDirectory() as td:
      with open(os.path.join(td, 'x.tf'), 'w') as f:
        f.write('import {\n'
                '  to = google_folder.f  # trailing comment\n'
                '  id = "folders/111" # another comment\n'
                '}\n')
      blocks = coverage.parse_import_blocks(td)
      self.assertEqual(blocks, {'google_folder.f': 'folders/111'})
      self.assertEqual(coverage.parse_import_addresses(td), {'google_folder.f'})

  def test_single_line_import_block_is_parsed(self):
    """`import { to = X\\n id = "Y" }` opened and closed on the same line
    was swallowed whole: the address never landed in the map, so the
    gate reported the mapping as having no import block — a false
    failure the operator cannot explain."""
    with tempfile.TemporaryDirectory() as td:
      with open(os.path.join(td, 'x.tf'), 'w') as f:
        f.write('import { to = google_folder.f  id = "folders/111" }\n')
      self.assertEqual(coverage.parse_import_blocks(td),
                       {'google_folder.f': 'folders/111'})

  def test_same_line_closing_brace_does_not_pollute_the_id(self):
    with tempfile.TemporaryDirectory() as td:
      with open(os.path.join(td, 'x.tf'), 'w') as f:
        f.write('import {\n'
                '  to = google_folder.f\n'
                '  id = "folders/111" }\n')
      self.assertEqual(coverage.parse_import_blocks(td),
                       {'google_folder.f': 'folders/111'})

  def test_duplicate_import_ids_are_a_problem(self):
    """Two addresses importing the SAME id is the copy-paste error that
    scaffolding near-identical folders invites. Uniqueness was enforced
    on addresses only, so this passed the completeness gate while one
    live resource ended up owned twice and another stayed unmanaged."""
    dupes = coverage.duplicate_import_ids({
        'google_folder.a': 'folders/111',
        'google_folder.b': 'folders/111',
        'google_folder.c': 'folders/222',
    })
    self.assertEqual(dupes,
                     {'folders/111': ['google_folder.a', 'google_folder.b']})

  def test_missing_workspace_is_malformed_input_not_a_gap(self):
    with tempfile.TemporaryDirectory() as td:
      inv = os.path.join(td, 'inventory.json')
      with open(inv, 'w') as f:
        json.dump({'_meta': {}, 'assets': [{'key': 'k', 'asset_type': 't'}]}, f)
      code, _, err = _run_main(coverage, [
          '--inventory', inv, '--workspace',
          os.path.join(td, 'does-not-exist')
      ])
      self.assertEqual(code, 1)
      self.assertIn('workspace directory not found', err)

  def _write_ws(self, td, inv, cmap=None, tf=''):
    inv_path = os.path.join(td, 'inventory.json')
    with open(inv_path, 'w') as f:
      json.dump(inv, f)
    ws = os.path.join(td, 'tf')
    os.makedirs(ws, exist_ok=True)
    if cmap is not None:
      with open(os.path.join(ws, 'coverage-map.yaml'), 'w') as f:
        yaml.safe_dump(cmap, f)
    if tf:
      with open(os.path.join(ws, 'main.tf'), 'w') as f:
        f.write(tf)
    return inv_path, ws

  def test_empty_inventory_refused_by_default(self):
    # Reviewer repro: `[]` used to print RECONCILED and exit 0.
    with tempfile.TemporaryDirectory() as td:
      inv, ws = self._write_ws(td, [])
      code, _, err = _run_main(coverage,
                               ['--inventory', inv, '--workspace', ws])
      self.assertEqual(code, 1)
      self.assertIn('empty denominator', err)

  def test_empty_inventory_allowed_with_flag(self):
    with tempfile.TemporaryDirectory() as td:
      inv, ws = self._write_ws(td, [])
      code, out, _ = _run_main(
          coverage,
          ['--inventory', inv, '--workspace', ws, '--allow-empty-inventory'])
      self.assertEqual(code, 0)
      self.assertIn('RECONCILED', out)

  def test_new_inventory_format_and_input_stamps(self):
    entry = {
        'key': '//x/folders/1',
        'asset_type': 'f',
        'level': 'organization',
        'container': 'organizations/1'
    }
    wrapped = {'_meta': {'manifest_sha256': 'abc'}, 'assets': [entry]}
    tf = ('import {\n  to = google_folder.f\n  id = "folders/1"\n}\n')
    with tempfile.TemporaryDirectory() as td:
      inv, ws = self._write_ws(td, wrapped,
                               cmap={'//x/folders/1': ['google_folder.f']},
                               tf=tf)
      code, out, _ = _run_main(coverage,
                               ['--inventory', inv, '--workspace', ws])
      self.assertEqual(code, 0)
      self.assertIn('RECONCILED', out)
      self.assertIn('input inventory:', out)
      self.assertIn('input coverage-map:', out)
      self.assertIn('input workspace:', out)
      self.assertNotIn('legacy bare-list', out)

  def test_legacy_inventory_format_warns(self):
    entry = {
        'key': '//x/folders/1',
        'asset_type': 'f',
        'level': 'organization',
        'container': 'organizations/1'
    }
    tf = ('import {\n  to = google_folder.f\n  id = "folders/1"\n}\n')
    with tempfile.TemporaryDirectory() as td:
      inv, ws = self._write_ws(td, [entry],
                               cmap={'//x/folders/1': ['google_folder.f']},
                               tf=tf)
      code, out, _ = _run_main(coverage,
                               ['--inventory', inv, '--workspace', ws])
      self.assertEqual(code, 0)
      self.assertIn('no provenance metadata', out)


class TestInventoryManifestValidation(unittest.TestCase):
  """Manifest mistakes fail closed instead of shrinking the denominator."""

  def test_invalid_level_rejected(self):
    # `levels: [org]` used to silently drop every entry of the type.
    with self.assertRaises(SystemExit) as ctx:
      inventory.validate_manifest_types([{'type': 'iam', 'levels': ['org']}])
    self.assertIn('invalid level', str(ctx.exception))

  def test_duplicate_type_rejected(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.validate_manifest_types([
          {
              'type': 'iam',
              'levels': ['organization', 'folder']
          },
          {
              'type': 'iam',
              'levels': ['organization']
          },
      ])
    self.assertIn('more than once', str(ctx.exception))

  def test_valid_types_pass(self):
    inventory.validate_manifest_types([
        {
            'type': 'iam',
            'levels': ['organization', 'unknown']
        },
        {
            'type': 'org-policy'
        },
        {
            'type': 'storage.googleapis.com/Bucket',
            'levels': ['project']
        },
    ])

  def test_collect_validates_before_any_enumeration(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.collect({
          'scopes': [{
              'root': 'organizations/1',
              'types': [{
                  'type': 'iam',
                  'levels': ['orgs']
              }]
          }]
      })
    self.assertIn('invalid level', str(ctx.exception))


class TestApiCallLoggingAndPaging(unittest.TestCase):
  """Every call is announced and counted, and pages are as large as the
  API allows.

  These run real subprocesses on purpose: the rest of the suite replaces
  run_json wholesale, so the logging, timing and failure bookkeeping
  inside it would otherwise never execute.
  """

  def setUp(self):
    inventory.API_CALLS.clear()
    inventory.SWEEP_FAILURES.clear()
    self._verbose = inventory.VERBOSE

  def tearDown(self):
    inventory.API_CALLS.clear()
    inventory.SWEEP_FAILURES.clear()
    inventory.VERBOSE = self._verbose

  def test_asset_list_asks_for_the_largest_page_the_api_allows(self):
    """assets.list defaults to 100 per page, so a 50k-asset org cost 500
    round trips. 1000 is the documented maximum."""
    seen = []
    real = inventory.run_json
    inventory.run_json = lambda cmd, **kw: seen.append(cmd) or []
    try:
      inventory.run_gcloud_json(['--organization=1'])
    finally:
      inventory.run_json = real
    self.assertIn('--page-size=1000', seen[0])
    self.assertEqual(inventory.CAI_LIST_PAGE_SIZE, 1000)
    # searchAllResources clamps at 500 even if a larger value is given.
    self.assertEqual(inventory.CAI_SEARCH_PAGE_SIZE, 500)

  def test_search_fallback_uses_the_search_page_cap(self):
    calls = []

    def handler(cmd, **kwargs):
      calls.append(' '.join(cmd))
      if not kwargs.get('ignore_errors'):
        raise SystemExit('command failed\nERROR: PERMISSION_DENIED')
      return []

    real = inventory.run_json
    inventory.run_json = handler
    try:
      with contextlib.redirect_stderr(io.StringIO()):
        inventory.collect({
            'scopes': [{
                'root':
                    'organizations/1',
                'types': [{
                    'type': 'storage.googleapis.com/Bucket',
                    'levels': ['project']
                }]
            }]
        })
    finally:
      inventory.run_json = real
    search = [c for c in calls if 'search-all-resources' in c]
    self.assertTrue(search)
    self.assertIn('--page-size=500', search[0])

  def test_quiet_by_default_but_still_recorded(self):
    """On a large estate the per-call log is one pair of lines per
    container, which buries the warnings that decide whether the
    denominator can be trusted. So the screen stays quiet unless asked,
    while the record — which nothing else can reconstruct afterwards —
    is kept either way."""
    inventory.VERBOSE = False
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      inventory.run_json([sys.executable, '-c', 'print("[1,2]")'])
    self.assertEqual(buf.getvalue(), '')
    self.assertEqual(inventory.API_CALLS[0]['item_count'], 2)
    self.assertEqual(inventory.API_CALLS[0]['outcome'], 'ok')

  def test_verbose_flag_reaches_the_logger(self):
    """The flag is per-subcommand on purpose: declared on the top-level
    parser as well, argparse's subparser default would overwrite it."""
    argv = sys.argv
    verbose = inventory.VERBOSE
    real_collect = inventory.collect
    seen = {}

    def fake_collect(manifest):
      del manifest
      seen['verbose'] = inventory.VERBOSE
      return [], inventory.ProjectRegistry(), []

    with tempfile.NamedTemporaryFile('w', suffix='.yaml', delete=False) as f:
      yaml.safe_dump(
          {'scopes': [{
              'root': 'organizations/1',
              'types': _NOOP_TYPES
          }]}, f)
      mpath = f.name
    try:
      inventory.collect = fake_collect
      for flags, expected in ((['--verbose'], True), ([], False)):
        inventory.VERBOSE = False
        sys.argv = ([
            'inventory.py', 'collect', '--manifest', mpath, '--out', os.devnull
        ] + flags)
        with contextlib.redirect_stdout(io.StringIO()):
          with contextlib.redirect_stderr(io.StringIO()):
            inventory.main()
        self.assertEqual(seen['verbose'], expected)
    finally:
      inventory.collect = real_collect
      inventory.VERBOSE = verbose
      sys.argv = argv
      os.remove(mpath)

  def test_a_successful_call_is_logged_before_and_after(self):
    inventory.VERBOSE = True
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      out = inventory.run_json([sys.executable, '-c', 'print("[1,2,3]")'])
    self.assertEqual(out, [1, 2, 3])
    err = buf.getvalue()
    # Announced before it runs, so a long sweep shows progress rather
    # than silence.
    self.assertIn('[api   1]', err)
    self.assertIn('ok in', err)
    self.assertIn('3 item(s)', err)
    record = inventory.API_CALLS[0]
    self.assertEqual(record['outcome'], 'ok')
    self.assertEqual(record['item_count'], 3)
    self.assertIn('seconds', record)

  def test_a_failed_call_is_recorded_as_failed_not_as_ok(self):
    inventory.VERBOSE = True
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      out = inventory.run_json([sys.executable, '-c', 'raise SystemExit(1)'],
                               ignore_errors=True)
    self.assertEqual(out, [])
    self.assertEqual(inventory.API_CALLS[0]['outcome'], 'FAILED')
    self.assertIn('FAILED in', buf.getvalue())
    # ... and it still lands in the fail-closed accumulator.
    self.assertTrue(inventory.SWEEP_FAILURES)

  def test_calls_are_numbered_in_order_and_summarized(self):
    with contextlib.redirect_stderr(io.StringIO()):
      inventory.run_json([sys.executable, '-c', 'print("[]")'])
      inventory.run_json([sys.executable, '-c', 'print("[]")'])
    self.assertEqual([c['n'] for c in inventory.API_CALLS], [1, 2])
    summary = inventory.api_call_summary()
    self.assertIn('2 gcloud call(s)', summary)

  def test_the_summary_counts_failures_separately(self):
    with contextlib.redirect_stderr(io.StringIO()):
      inventory.run_json([sys.executable, '-c', 'print("[]")'])
      inventory.run_json([sys.executable, '-c', 'raise SystemExit(1)'],
                         ignore_errors=True)
    self.assertIn('1 not ok', inventory.api_call_summary())

  def test_the_call_log_does_not_leak_into_the_next_collect(self):
    inventory.API_CALLS.append({'n': 99, 'command': 'stale', 'outcome': 'ok'})
    real = inventory.run_json
    inventory.run_json = lambda cmd, **kw: []
    try:
      with contextlib.redirect_stderr(io.StringIO()):
        inventory.collect(
            {'scopes': [{
                'root': 'organizations/1',
                'types': _NOOP_TYPES
            }]})
    finally:
      inventory.run_json = real
    self.assertEqual(inventory.API_CALLS, [])


class TestNonCaiEnumeration(unittest.TestCase):
  """CAI is the default source of the denominator, not its boundary.

  A type CAI does not model must be enumerated by other means (gcloud
  first) and merged into the SAME denominator. The failure this class
  pins down is the one seen live: a manifest declared
  `logging.googleapis.com/OrganizationSettings`, which is not in the CAI
  catalogue at all, and the run died with a generic "enumeration
  failure" that told the operator nothing about what to do instead.
  """

  _UNSUPPORTED_ERR = (
      'command failed: gcloud --quiet asset list\n'
      'ERROR: (gcloud.asset.list) INVALID_ARGUMENT: No supported asset '
      'type matches: logging.googleapis.com/OrganizationSettings. See '
      'https://cloud.google.com/asset-inventory/docs/supported-asset-types')

  def _collect(self, manifest, handler, rest_handler=None):
    real = inventory.run_json
    real_rest = inventory.rest_get_json
    inventory.run_json = handler
    inventory.rest_get_json = rest_handler or (lambda url, **kw: [])
    try:
      return inventory.collect(manifest)
    finally:
      inventory.run_json = real
      inventory.rest_get_json = real_rest

  def test_unsupported_type_is_diagnosed_not_just_reported(self):

    def handler(cmd, **kwargs):
      joined = ' '.join(cmd)
      if 'OrganizationSettings' in joined and not kwargs.get('ignore_errors'):
        raise SystemExit(self._UNSUPPORTED_ERR)
      if 'asset' in cmd and 'list' in cmd and not kwargs.get('ignore_errors'):
        raise SystemExit(self._UNSUPPORTED_ERR)
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(
            {
                'scopes': [{
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'logging.googleapis.com/OrganizationSettings',
                        'levels': ['organization']
                    }]
                }]
            }, handler)
    self.assertEqual(ctx.exception.code, 3)
    err = buf.getvalue()
    self.assertIn('not modelled by Cloud Asset Inventory', err)
    self.assertIn('logging.googleapis.com/OrganizationSettings', err)
    # The message has to name the remedy, not just the symptom.
    self.assertIn('enumerate:', err)
    self.assertIn('gcloud', err)
    self.assertIn('logging.googleapis.com/Settings', err)

  def test_unsupported_type_skips_the_pointless_search_fallback(self):
    """`search-all-resources` rejects an unknown type exactly like
    `asset list` does, so retrying it only buried the real diagnosis
    under a second identical error."""
    calls = []

    def handler(cmd, **kwargs):
      calls.append(' '.join(cmd))
      if not kwargs.get('ignore_errors'):
        raise SystemExit(self._UNSUPPORTED_ERR)
      return []

    with contextlib.redirect_stderr(io.StringIO()):
      with self.assertRaises(SystemExit):
        self._collect(
            {
                'scopes': [{
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'logging.googleapis.com/OrganizationSettings',
                        'levels': ['organization']
                    }]
                }]
            }, handler)
    self.assertFalse([c for c in calls if 'search-all-resources' in c])

  def test_permission_failure_is_still_a_sweep_failure(self):
    """Only the type-catalogue error is re-diagnosed; a 403 must keep
    its old path (search fallback, then the tolerated-failure exit)."""
    calls = []

    def handler(cmd, **kwargs):
      calls.append(' '.join(cmd))
      if not kwargs.get('ignore_errors'):
        raise SystemExit('command failed\nERROR: PERMISSION_DENIED')
      inventory.SWEEP_FAILURES.append('simulated 403')
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(
            {
                'scopes': [{
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }]
                }]
            }, handler)
    self.assertEqual(ctx.exception.code, 3)
    self.assertIn('enumeration failure', buf.getvalue())
    self.assertNotIn('not modelled by Cloud Asset Inventory', buf.getvalue())
    self.assertTrue([c for c in calls if 'search-all-resources' in c])

  _EXCLUSION_MANIFEST = {
      'scopes': [{
          'root':
              'organizations/1',
          'types': [{
              'type': 'logging.googleapis.com/LogExclusion',
              'levels': ['organization'],
              'enumerate': {
                  'command': ['logging', 'exclusions', 'list'],
                  'key': '//logging.googleapis.com/{container}/exclusions/'
                         '{item.name}',
              },
          }]
      }]
  }

  def test_native_enumeration_enters_the_same_denominator(self):
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      if 'exclusions' in cmd:
        return [{'name': 'noisy-audit'}, {'name': 'debug'}]
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      entries, _, _ = self._collect(self._EXCLUSION_MANIFEST, handler)
    self.assertEqual([e['key'] for e in entries], [
        '//logging.googleapis.com/organizations/1/exclusions/debug',
        '//logging.googleapis.com/organizations/1/exclusions/noisy-audit',
    ])
    self.assertTrue(
        all(e['asset_type'] == 'logging.googleapis.com/LogExclusion' and
            e['level'] == 'organization' for e in entries))
    # The type is never sent to CAI - that is the point of declaring it.
    self.assertFalse([c for c in calls if 'LogExclusion' in c])
    self.assertIn(
        'gcloud --quiet logging exclusions list --organization=1 '
        '--format=json', calls)
    # Enumerating outside CAI is announced, never quietly assumed.
    self.assertIn('enumerated natively', buf.getvalue())

  def test_every_shipped_enumerator_passes_its_own_validation(self):
    """The built-in table is held to the guard rails it enforces on
    operators: read-only verb, no output-narrowing flags, resolvable key
    template."""
    self.assertTrue(inventory.NATIVE_ENUMERATORS)
    for atype, spec in inventory.NATIVE_ENUMERATORS.items():
      inventory.validate_native_spec(atype, spec)
      self.assertNotIn(atype, inventory.PSEUDO_TYPES)

  def test_a_known_non_cai_type_is_enumerated_without_being_asked(self):
    """The point of the table: declaring the type is enough. An operator
    should not have to re-derive the gcloud incantation per engagement,
    and CAI should never be consulted for a type known to be absent from
    it."""
    calls = []
    rest_calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      return []

    def rest_handler(url, **kwargs):
      del kwargs
      rest_calls.append(url)
      if 'denypolicies' in url:
        return [{
            'name': 'policies/cloudresourcemanager.googleapis.com%2F'
                    'organizations%2F1/denypolicies/deny-external'
        }]
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      entries, _, _ = self._collect(
          {
              'scopes': [{
                  'root':
                      'organizations/1',
                  'types': [{
                      'type': 'iam.googleapis.com/DenyPolicy',
                      'levels': ['organization']
                  }]
              }]
          }, handler, rest_handler=rest_handler)
    self.assertEqual(len(entries), 1)
    self.assertRegex(entries[0]['key'], r'^//iam\.googleapis\.com/')
    self.assertFalse([c for c in calls if 'asset' in c and 'DenyPolicy' in c])
    self.assertTrue(any('denypolicies' in u for u in rest_calls))
    self.assertIn('built-in REST', buf.getvalue())
    self.assertEqual(inventory.NATIVE_SWEEPS[0]['source'], 'builtin')

  def test_a_manifest_block_overrides_the_built_in(self):
    """An operator who knows better than the shipped table wins, without
    editing a frozen file."""
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      return [{'name': 'x'}] if 'policies' in cmd else []

    with contextlib.redirect_stderr(io.StringIO()):
      self._collect(
          {
              'scopes': [{
                  'root':
                      'organizations/1',
                  'types': [{
                      'type': 'iam.googleapis.com/DenyPolicy',
                      'levels': ['organization'],
                      'enumerate': {
                          'command': [
                              'iam', 'policies', 'list', '--kind=denypolicies'
                          ],
                          'key': '//custom/{container}/{item.name}',
                      },
                  }]
              }]
          }, handler)
    self.assertEqual(inventory.NATIVE_SWEEPS[0]['source'], 'manifest')
    # The override's own container flag shape is used, not the table's.
    self.assertIn(
        'gcloud --quiet iam policies list --kind=denypolicies '
        '--organization=1 --format=json', calls)

  def test_a_type_nobody_can_enumerate_still_stops_the_run(self):
    """Automatic fallback must not become automatic optimism: with no
    built-in and no manifest block, the run stops rather than shipping a
    denominator that is quietly missing a type."""

    def handler(cmd, **kwargs):
      if not kwargs.get('ignore_errors'):
        raise SystemExit(self._UNSUPPORTED_ERR)
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(
            {
                'scopes': [{
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/ManagedFolder',
                        'levels': ['project']
                    }]
                }]
            }, handler)
    self.assertEqual(ctx.exception.code, 3)
    self.assertIn('No built-in enumerator covers', buf.getvalue())

  def test_native_sweeps_are_recorded_for_the_run_report(self):

    def handler(cmd, **kwargs):
      del kwargs
      return [{'name': 'noisy-audit'}] if 'exclusions' in cmd else []

    with contextlib.redirect_stderr(io.StringIO()):
      self._collect(self._EXCLUSION_MANIFEST, handler)
    self.assertEqual(len(inventory.NATIVE_SWEEPS), 1)
    sweep = inventory.NATIVE_SWEEPS[0]
    self.assertEqual(sweep['asset_type'], 'logging.googleapis.com/LogExclusion')
    self.assertEqual(sweep['container'], 'organizations/1')
    self.assertEqual(sweep['yield_count'], 1)
    # The verbatim command: a reviewer has to be able to re-run it.
    self.assertIn('--organization=1', sweep['command'])

  def test_native_sweeps_do_not_leak_into_the_next_collect(self):
    inventory.NATIVE_SWEEPS.append({'asset_type': 'stale'})
    inventory.UNSUPPORTED_CAI_TYPES.append('stale')
    real = inventory.run_json
    inventory.run_json = lambda cmd, **kw: []
    try:
      with contextlib.redirect_stderr(io.StringIO()):
        inventory.collect(
            {'scopes': [{
                'root': 'organizations/1',
                'types': _NOOP_TYPES
            }]})
    finally:
      inventory.run_json = real
    self.assertEqual(inventory.NATIVE_SWEEPS, [])
    self.assertEqual(inventory.UNSUPPORTED_CAI_TYPES, [])

  def test_a_key_template_that_is_not_unique_is_fatal(self):
    """Two assets collapsing onto one key is a shrunken denominator with
    a green gate - the exact failure mode this tool exists to prevent -
    so it fails rather than deduplicating."""
    manifest = json.loads(json.dumps(self._EXCLUSION_MANIFEST))
    manifest['scopes'][0]['types'][0]['enumerate']['key'] = (
        '//logging.googleapis.com/{container}/exclusions/fixed')

    def handler(cmd, **kwargs):
      del kwargs
      return [{'name': 'a'}, {'name': 'b'}] if 'exclusions' in cmd else []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(manifest, handler)
    self.assertEqual(ctx.exception.code, 3)
    self.assertIn('non-unique key', buf.getvalue())

  def test_a_key_field_absent_from_the_payload_is_fatal(self):

    def handler(cmd, **kwargs):
      del kwargs
      return [{'displayName': 'x'}] if 'exclusions' in cmd else []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(self._EXCLUSION_MANIFEST, handler)
    self.assertEqual(ctx.exception.code, 3)
    self.assertIn('absent from the returned item', buf.getvalue())

  def test_describe_shaped_output_is_accepted(self):
    """Singletons (`gcloud ... describe`) emit an object, not an array."""
    entries = inventory._normalize_native(
        {'name': 'organizations/1/settings'}, 'logging.googleapis.com/Settings',
        'organizations/1', '//logging.googleapis.com/{item.name}')
    self.assertEqual(entries[0]['key'],
                     '//logging.googleapis.com/organizations/1/settings')

  def test_key_template_fields(self):
    rendered = inventory._render_native_key(
        '{container}|{container_id}|{item.a.b}', 'folders/22',
        {'a': {
            'b': 'deep'
        }})
    self.assertEqual(rendered, 'folders/22|22|deep')
    with self.assertRaises(KeyError):
      inventory._render_native_key('{item.missing}', 'folders/22', {})

  def test_enumerator_must_be_read_only(self):
    for verb in ('update', 'create', 'delete', 'set-iam-policy'):
      with self.assertRaises(SystemExit) as ctx:
        inventory.validate_native_spec('x/Y', {
            'command': ['logging', 'settings', verb],
            'key': '{item.name}'
        })
      self.assertIn('read-only verb', str(ctx.exception))

  def test_enumerator_may_not_narrow_its_own_output(self):
    """`--filter`/`--limit` shrink the denominator with no trace; scope
    belongs in the manifest scope block where it is reviewable."""
    for flag in ('--filter=name~prod', '--limit', '--format=value(name)'):
      with self.assertRaises(SystemExit) as ctx:
        inventory.validate_native_spec('x/Y', {
            'command': ['logging', 'sinks', flag, 'list'],
            'key': '{item.name}'
        })
      self.assertIn('may not', str(ctx.exception))

  def test_container_arg_template_shapes_the_scope_flag(self):
    """Not every read-only command takes --organization: IAM deny
    policies want --attachment-point=<service>/<container>. A mechanism
    that only spoke resource-manager flags would send half the
    non-CAI types back to being unenumerable."""
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      return [{'name': 'deny-external'}] if 'policies' in cmd else []

    with contextlib.redirect_stderr(io.StringIO()):
      entries, _, _ = self._collect(
          {
              'scopes': [{
                  'root':
                      'organizations/1',
                  'types': [{
                      'type': 'iam.googleapis.com/DenyPolicy',
                      'levels': ['organization'],
                      'enumerate': {
                          'command': [
                              'iam', 'policies', 'list', '--kind=denypolicies'
                          ],
                          'container_arg':
                              '--attachment-point=cloudresourcemanager.'
                              'googleapis.com/{container}',
                          'key': '//iam.googleapis.com/{container}/'
                                 'denypolicies/{item.name}',
                      },
                  }]
              }]
          }, handler)
    self.assertIn(
        'gcloud --quiet iam policies list --kind=denypolicies '
        '--attachment-point=cloudresourcemanager.googleapis.com/'
        'organizations/1 --format=json', calls)
    self.assertEqual(
        entries[0]['key'], '//iam.googleapis.com/organizations/1/denypolicies/'
        'deny-external')

  def test_container_arg_must_vary_per_container(self):
    for carg in ('--attachment-point=organizations/1', 'attachment=x',
                 '--attachment-point={item.name}'):
      with self.assertRaises(SystemExit) as ctx:
        inventory.validate_native_spec(
            'x/Y', {
                'command': ['iam', 'policies', 'list'],
                'container_arg': carg,
                'key': '{item.name}'
            })
      self.assertIn('container_arg', str(ctx.exception))

  def test_enumerator_may_not_choose_an_identity(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.validate_native_spec(
          'x/Y', {
              'command': [
                  'logging', 'sinks', 'list',
                  '--impersonate-service-account=admin@x.iam'
              ],
              'key': '{item.name}'
          })
    self.assertIn('may not', str(ctx.exception))

  def test_enumerator_shape_errors_are_named(self):
    bad = [
        ({
            'command': ['gcloud', 'logging', 'sinks', 'list'],
            'key': '{item.name}'
        }, 'drop the leading'),
        ({
            'command': 'logging sinks list',
            'key': '{item.name}'
        }, 'non-empty list'),
        ({
            'command': ['logging', 'sinks', 'list'],
            'key': 'a-literal-key'
        }, 'must be a template'),
        ({
            'command': ['logging', 'sinks', 'list'],
            'key': '{whatever}'
        }, 'unknown key field'),
        ('gcloud logging sinks list', 'must be a mapping'),
    ]
    for spec, expected in bad:
      with self.assertRaises(SystemExit) as ctx:
        inventory.validate_native_spec('x/Y', spec)
      self.assertIn(expected, str(ctx.exception))

  def test_pseudo_types_may_not_declare_an_enumerator(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.validate_manifest_types([{
          'type': 'org-policy',
          'enumerate': {
              'command': ['org-policies', 'list'],
              'key': '{item.name}'
          }
      }])
    self.assertIn('pseudo-type', str(ctx.exception))

  def test_manifest_is_validated_before_anything_is_executed(self):
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(cmd)
      return []

    with self.assertRaises(SystemExit):
      self._collect(
          {
              'scopes': [{
                  'root':
                      'organizations/1',
                  'types': [{
                      'type': 'logging.googleapis.com/LogExclusion',
                      'enumerate': {
                          'command': ['logging', 'settings', 'update'],
                          'key': '{item.name}'
                      }
                  }]
              }]
          }, handler)
    self.assertEqual(calls, [])


class TestIntegrityInputBinding(unittest.TestCase):

  def test_input_stamp_hashes_content(self):
    with tempfile.NamedTemporaryFile('w', delete=False) as f:
      f.write('hello\n')
      path = f.name
    try:
      line = integrity.input_stamp('rules', path)
      # Path shape: display_path() output only, no absolute path leak.
      self.assertNotIn(os.path.abspath(path), line)
      self.assertIn(os.path.basename(path), line)
      import hashlib
      self.assertIn(hashlib.sha256(b'hello\n').hexdigest(), line)
    finally:
      os.unlink(path)

  def test_input_stamp_does_not_leak_absolute_path(self):
    """Regression: an absolute path embeds home
    directory names, private worktree names and internal directory
    conventions. input_stamp must never print one.
    """
    with tempfile.NamedTemporaryFile('w', delete=False, suffix='.yaml') as f:
      f.write('rules: []\n')
      path = f.name
    try:
      abs_path = os.path.abspath(path)
      line = integrity.input_stamp('rules', path)
      self.assertNotIn(abs_path, line)
      # Stronger and environment-neutral: no component of the containing
      # directory may appear at all. Hardcoding known home-directory
      # prefixes both missed other layouts and baked one organisation's
      # workstation convention into a public test.
      self.assertNotIn(os.path.dirname(abs_path), line)
    finally:
      os.unlink(path)

  def test_display_path_is_relative_when_under_cwd(self):
    with tempfile.TemporaryDirectory() as td:
      sub = os.path.join(td, 'inner')
      os.makedirs(sub)
      target = os.path.join(sub, 'x.yaml')
      open(target, 'w').close()
      cwd = os.getcwd()
      try:
        os.chdir(td)
        self.assertEqual(integrity.display_path(target),
                         os.path.join('inner', 'x.yaml'))
      finally:
        os.chdir(cwd)

  def test_display_path_falls_back_to_basename_outside_cwd(self):
    with tempfile.TemporaryDirectory() as td:
      target = os.path.join(td, 'x.yaml')
      open(target, 'w').close()
      # cwd is elsewhere by default; display_path must return basename
      # (not the absolute path).
      out = integrity.display_path(target)
      self.assertEqual(out, 'x.yaml')
      self.assertNotIn(td, out)

  def test_tree_stamp_changes_when_a_file_changes(self):
    with tempfile.TemporaryDirectory() as td:
      p = os.path.join(td, 'a.tf')
      with open(p, 'w') as f:
        f.write('x')
      before = integrity.tree_stamp('workspace', [p], td)
      with open(p, 'w') as f:
        f.write('y')
      self.assertNotEqual(before, integrity.tree_stamp('workspace', [p], td))

  def test_frozen_digest_changes_when_any_frozen_file_is_edited(self):
    """There is no checked-in expected digest (a digest committed beside
    the files it covers is edited in the same commit and proves nothing).
    What must hold is that the computed digest moves on any edit, so a
    captured gate transcript can be compared against a clean checkout."""
    with tempfile.TemporaryDirectory() as t:
      for name in integrity.FROZEN_FILES:
        with open(os.path.join(t, name), 'w') as f:
          f.write(f'# {name}\n')
      before = integrity.frozen_digest(t)
      with open(os.path.join(t, 'benign-drift.yaml'), 'a') as f:
        f.write('  - resource: sneaky\n')
      self.assertNotEqual(before, integrity.frozen_digest(t))

  def test_every_script_is_inside_the_trust_boundary(self):
    """A script that is not in FROZEN_FILES can be edited without moving
    the stamp any gate output carries. manifest_from_state.py was
    outside it on import, while deciding the whole denominator."""
    scripts_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                               'scripts')
    on_disk = {
        f for f in os.listdir(scripts_dir)
        if (f.endswith('.py') or f.endswith('.yaml')) and not f.startswith('__')
    }
    self.assertEqual(on_disk, set(integrity.FROZEN_FILES))

  def test_missing_frozen_file_is_distinct_from_empty(self):
    with tempfile.TemporaryDirectory() as t:
      for name in integrity.FROZEN_FILES:
        with open(os.path.join(t, name), 'w') as f:
          f.write('')
      all_empty = integrity.frozen_digest(t)
      os.unlink(os.path.join(t, 'inventory.py'))
      self.assertNotEqual(all_empty, integrity.frozen_digest(t))


class TestManifestInit(unittest.TestCase):

  def test_draft_is_valid_yaml_with_foundation_enabled(self):
    survey = [
        {
            'key': '//x/folders/1',
            'asset_type': 'cloudresourcemanager.googleapis.com/Folder',
            'level': 'organization',
            'container': 'organizations/1'
        },
        {
            'key': '//x/instances/i',
            'asset_type': 'compute.googleapis.com/Instance',
            'level': 'project',
            'container': 'projects/9'
        },
    ]
    draft = manifest_init.draft_manifest(survey, 'organizations/1')
    parsed = yaml.safe_load(draft)
    self.assertEqual(parsed['scopes'][0]['root'], 'organizations/1')
    types = {t['type'] for t in parsed['scopes'][0]['types']}
    # Foundation pseudo-types and discovered foundation types enabled.
    self.assertIn('iam', types)
    self.assertIn('org-policy', types)
    self.assertIn('cloudresourcemanager.googleapis.com/Folder', types)
    # Non-foundation discovered types present only as comments.
    self.assertNotIn('compute.googleapis.com/Instance', types)
    self.assertIn('compute.googleapis.com/Instance', draft)

  def test_manifest_init_main_cli(self):
    with tempfile.TemporaryDirectory() as t:
      survey_path = os.path.join(t, "survey.json")
      out_path = os.path.join(t, "manifest.yaml")
      survey_data = [
          {
              "key": "//x/folders/1",
              "asset_type": "cloudresourcemanager.googleapis.com/Folder",
              "level": "organization",
              "container": "organizations/1"
          },
      ]
      with open(survey_path, "w") as f:
        json.dump(survey_data, f)
      sys_argv = sys.argv
      try:
        sys.argv = [
            "manifest_init.py", "--survey", survey_path, "--scope",
            "organizations/1", "--out", out_path
        ]
        rc = manifest_init.main()
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(out_path))
        with open(out_path, "r") as f:
          parsed = yaml.safe_load(f)
        self.assertEqual(parsed["scopes"][0]["root"], "organizations/1")
      finally:
        sys.argv = sys_argv


class TestMultiScopeAndProjectRegistry(unittest.TestCase):

  def test_parse_single_scope(self):
    manifest = {'scopes': [{'root': 'organizations/123', 'types': _NOOP_TYPES}]}
    scopes = inventory.parse_and_validate_scopes(manifest)
    self.assertEqual(len(scopes), 1)
    self.assertEqual(scopes[0]['root'], 'organizations/123')
    self.assertEqual(scopes[0]['levels'], inventory.VALID_LEVELS)

  def test_parse_multiple_scopes_with_levels(self):
    manifest = {
        'scopes': [
            {
                'name':
                    'org',
                'root':
                    'organizations/123',
                'levels': ['organization', 'folder'],
                'types': [{
                    'type': 'iam',
                    'levels': ['organization', 'folder']
                }],
            },
            {
                'name': 'workload',
                'root': 'projects/456',
                'levels': ['project'],
                'include': ['projects/456'],
                'types': _NOOP_TYPES,
            },
        ]
    }
    scopes = inventory.parse_and_validate_scopes(manifest)
    self.assertEqual(len(scopes), 2)
    self.assertEqual(scopes[0]['name'], 'org')
    self.assertEqual(scopes[0]['levels'], {'organization', 'folder'})
    self.assertEqual(scopes[1]['name'], 'workload')
    self.assertEqual(scopes[1]['levels'], {'project'})

  def test_invalid_scope_root_rejected(self):
    with self.assertRaises(SystemExit):
      inventory.parse_and_validate_scopes({'scopes': [{'root': ''}]})

  def test_invalid_scope_levels_rejected(self):
    with self.assertRaises(SystemExit):
      inventory.parse_and_validate_scopes(
          {'scopes': [{
              'root': 'organizations/1',
              'levels': ['bogus']
          }]})

  def test_project_registry_manual_and_ingest(self):
    reg = inventory.ProjectRegistry()
    reg.register('111111111111', 'prj-prod-audit-logs-0')
    num, pid = reg.resolve('prj-prod-audit-logs-0')
    self.assertEqual(num, '111111111111')
    self.assertEqual(pid, 'prj-prod-audit-logs-0')

    num2, pid2 = reg.resolve('111111111111')
    self.assertEqual(num2, '111111111111')
    self.assertEqual(pid2, 'prj-prod-audit-logs-0')

    expanded = reg.expand_target('prj-prod-audit-logs-0')
    self.assertIn('projects/prj-prod-audit-logs-0', expanded)
    self.assertIn('projects/111111111111', expanded)

  def test_in_subtree_with_registry(self):
    reg = inventory.ProjectRegistry()
    reg.register('99999', 'my-app')

    # Asset uses numeric project in ancestors
    asset = {'ancestors': ['projects/99999', 'folders/1', 'organizations/1']}

    # Matching with alphanumeric ID in include
    self.assertTrue(inventory.in_subtree(asset, ['my-app'], [], reg))
    self.assertTrue(inventory.in_subtree(asset, ['projects/my-app'], [], reg))
    self.assertTrue(inventory.in_subtree(asset, ['projects/99999'], [], reg))
    self.assertFalse(inventory.in_subtree(asset, ['other-app'], [], reg))

    # Exclusion with alphanumeric ID
    self.assertFalse(inventory.in_subtree(asset, [], ['my-app'], reg))


class TestPerScopeTypes(unittest.TestCase):
  """The scopes-only grammar: every scope carries its own `types:` list.

  The list decides the denominator, so every shape in which it could
  quietly mean "collect less" is refused, not warned: the retired
  top-level grammar, a scope without a list, an empty list, and a
  declaration whose levels can never intersect its scope's.
  """

  def setUp(self):
    self._real_run_json = inventory.run_json

  def tearDown(self):
    inventory.run_json = self._real_run_json

  def _collect(self, manifest, handler):
    inventory.run_json = handler
    with contextlib.redirect_stderr(io.StringIO()):
      return inventory.collect(manifest)

  def test_legacy_top_level_scope_is_refused_with_migration_help(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes(
          {'scope': {
              'root': 'organizations/1'
          }})
    msg = str(ctx.exception)
    self.assertIn('retired top-level key', msg)
    self.assertIn("'scope'", msg)
    # The message must show the new shape, not just reject the old one.
    self.assertIn('scopes:', msg)
    self.assertIn('types:', msg)

  def test_legacy_top_level_types_is_refused_with_migration_help(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes({
          'scopes': [{
              'root': 'organizations/1',
              'types': _NOOP_TYPES
          }],
          'types': _NOOP_TYPES,
      })
    self.assertIn('retired top-level key', str(ctx.exception))
    self.assertIn("'types'", str(ctx.exception))

  def test_scope_without_types_is_refused(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes(
          {'scopes': [{
              'root': 'organizations/1'
          }]})
    self.assertIn("declares no 'types'", str(ctx.exception))

  def test_empty_types_list_is_refused(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes(
          {'scopes': [{
              'root': 'organizations/1',
              'types': []
          }]})
    self.assertIn('empty or non-list', str(ctx.exception))

  def test_dead_per_scope_declaration_is_refused(self):
    """A type whose levels cannot intersect its scope's levels reads as
    coverage and produces none."""
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes({
          'scopes': [{
              'root':
                  'organizations/1',
              'levels': ['project'],
              'types': [{
                  'type': 'iam.googleapis.com/Role',
                  'levels': ['organization']
              }],
          }]
      })
    self.assertIn('can never match', str(ctx.exception))

  def test_unknown_level_exempts_the_dead_declaration_check(self):
    scopes = inventory.parse_and_validate_scopes({
        'scopes': [{
            'root':
                'organizations/1',
            'levels': ['project'],
            'types': [{
                'type': 'iam.googleapis.com/Role',
                'levels': ['organization', 'unknown']
            }],
        }]
    })
    self.assertEqual(len(scopes), 1)

  def test_duplicate_type_message_names_the_scope(self):
    with self.assertRaises(SystemExit) as ctx:
      inventory.parse_and_validate_scopes({
          'scopes': [{
              'name': 'net',
              'root': 'organizations/1',
              'types': _NOOP_TYPES + _NOOP_TYPES,
          }]
      })
    msg = str(ctx.exception)
    self.assertIn('more than once', msg)
    self.assertIn('net', msg)

  def test_same_type_in_two_scopes_with_different_settings_is_valid(self):
    """Repeating a type across scopes with different levels/iam is the
    point of per-scope lists, not a duplicate."""
    scopes = inventory.parse_and_validate_scopes({
        'scopes': [
            {
                'name':
                    'a',
                'root':
                    'organizations/1',
                'levels': ['organization', 'folder'],
                'types': [{
                    'type': 'iam',
                    'levels': ['organization', 'folder']
                }],
            },
            {
                'name': 'b',
                'root': 'folders/2',
                'levels': ['project'],
                'types': [{
                    'type': 'iam',
                    'levels': ['project']
                }],
            },
        ]
    })
    self.assertEqual([s['name'] for s in scopes], ['a', 'b'])

  def test_sweeps_are_isolated_per_scope(self):
    """A type declared in one scope is swept only there: the other
    scope's CAI call must not ask for it."""
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      return []

    self._collect(
        {
            'scopes': [
                {
                    'name':
                        'org',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }],
                },
                {
                    'name':
                        'net',
                    'root':
                        'folders/2',
                    'types': [{
                        'type': 'compute.googleapis.com/Network',
                        'levels': ['project']
                    }],
                },
            ]
        }, handler)
    org_sweeps = [
        c for c in calls if '--organization=1' in c and '--asset-types=' in c
    ]
    folder_sweeps = [
        c for c in calls if '--folder=2' in c and '--asset-types=' in c
    ]
    self.assertTrue(org_sweeps)
    self.assertTrue(folder_sweeps)
    self.assertTrue(all('Bucket' in c for c in org_sweeps))
    self.assertTrue(all('Network' not in c for c in org_sweeps))
    self.assertTrue(all('Network' in c for c in folder_sweeps))
    self.assertTrue(all('Bucket' not in c for c in folder_sweeps))

  def test_native_enumerator_runs_only_in_its_scope(self):
    calls = []

    def handler(cmd, **kwargs):
      del kwargs
      calls.append(' '.join(cmd))
      return []

    self._collect(
        {
            'scopes': [
                {
                    'name':
                        'org',
                    'root':
                        'organizations/1',
                    'levels': ['organization'],
                    'types': [{
                        'type': 'logging.googleapis.com/LogExclusion',
                        'levels': ['organization'],
                        'enumerate': {
                            'command': ['logging', 'exclusions', 'list'],
                            'key': ('//logging.googleapis.com/{container}/'
                                    'exclusions/{item.name}'),
                        },
                    }],
                },
                {
                    'name':
                        'net',
                    'root':
                        'folders/2',
                    'levels': ['folder'],
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['folder']
                    }],
                },
            ]
        }, handler)
    exclusion_calls = [c for c in calls if 'exclusions list' in c]
    self.assertTrue(exclusion_calls)
    self.assertTrue(all('--organization=1' in c for c in exclusion_calls))
    self.assertFalse([c for c in exclusion_calls if '--folder=2' in c])

  def test_leaf_iam_opt_in_is_per_scope(self):
    """`iam: true` is a property of one scope's type entry: the scope
    that declared it mints the #iam entry, the scope that did not
    contributes only the resource entry."""
    sa_name = ('//iam.googleapis.com/projects/p1/serviceAccounts/'
               'sa@p1.iam.gserviceaccount.com')

    def handler(cmd, **kwargs):
      del kwargs
      joined = ' '.join(cmd)
      if 'privilegedaccessmanager' in joined:
        return []
      if '--content-type=iam-policy' in joined:
        return [{
            'name': sa_name,
            'assetType': 'iam.googleapis.com/ServiceAccount',
            'ancestors': ['projects/9', 'organizations/1'],
            'iamPolicy': {
                'bindings': [{
                    'role': 'roles/iam.serviceAccountUser',
                    'members': ['user:a@example.com'],
                }]
            },
        }]
      if '--content-type=resource' in joined and 'ServiceAccount' in joined:
        return [{
            'name': sa_name,
            'assetType': 'iam.googleapis.com/ServiceAccount',
            'ancestors': ['projects/9', 'organizations/1'],
        }]
      return []

    entries, _, summaries = self._collect(
        {
            'scopes': [
                {
                    'name':
                        'with-iam',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'iam.googleapis.com/ServiceAccount',
                        'levels': ['project'],
                        'iam': True,
                    }],
                },
                {
                    'name':
                        'without-iam',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'iam.googleapis.com/ServiceAccount',
                        'levels': ['project'],
                    }],
                },
            ]
        }, handler)
    by_key = {e['key']: e for e in entries}
    self.assertIn(sa_name, by_key)
    self.assertIn(f'{sa_name}#iam', by_key)
    self.assertEqual(by_key[sa_name]['scopes'], ['with-iam', 'without-iam'])
    self.assertEqual(by_key[f'{sa_name}#iam']['scopes'], ['with-iam'])
    del summaries

  def test_scope_attribution_is_merged_and_sorted(self):
    """An asset collected by two overlapping scopes names both, sorted
    — never last-wins."""
    bucket = {
        'name': '//storage.googleapis.com/projects/_/buckets/b1',
        'assetType': 'storage.googleapis.com/Bucket',
        'ancestors': ['projects/9', 'organizations/1'],
    }

    def handler(cmd, **kwargs):
      del kwargs
      joined = ' '.join(cmd)
      if '--content-type=resource' in joined and 'Bucket' in joined:
        return [dict(bucket)]
      return []

    entries, _, summaries = self._collect(
        {
            'scopes': [
                {
                    'name':
                        'zeta',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }],
                },
                {
                    'name':
                        'alpha',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }],
                },
            ]
        }, handler)
    self.assertEqual(len(entries), 1)
    self.assertEqual(entries[0]['scopes'], ['alpha', 'zeta'])
    self.assertEqual([s['yield_count'] for s in summaries], [1, 1])

  def test_scope_summaries_carry_per_scope_yield_tables(self):
    """The aggregate table cannot show a type that yields zero in one
    scope and non-zero in another; the per-scope table is the only
    place that shape is visible."""
    bucket = {
        'name': '//storage.googleapis.com/projects/_/buckets/b1',
        'assetType': 'storage.googleapis.com/Bucket',
        'ancestors': ['projects/9', 'organizations/1'],
    }

    def handler(cmd, **kwargs):
      del kwargs
      joined = ' '.join(cmd)
      if ('--organization=1' in joined and
          '--content-type=resource' in joined and 'Bucket' in joined):
        return [dict(bucket)]
      return []

    _, _, summaries = self._collect(
        {
            'scopes': [
                {
                    'name':
                        'org',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }],
                },
                {
                    'name':
                        'net',
                    'root':
                        'folders/2',
                    'types': [{
                        'type': 'storage.googleapis.com/Bucket',
                        'levels': ['project']
                    }],
                },
            ]
        }, handler)
    by_name = {s['name']: s for s in summaries}
    self.assertEqual(by_name['org']['declared_types'],
                     {'storage.googleapis.com/Bucket': 1})
    self.assertEqual(by_name['org']['zero_yield_types'], [])
    self.assertEqual(by_name['net']['declared_types'],
                     {'storage.googleapis.com/Bucket': 0})
    self.assertEqual(by_name['net']['zero_yield_types'],
                     ['storage.googleapis.com/Bucket'])

  def test_shipped_example_manifests_are_grammar_valid(self):
    """The examples are the templates users copy; an example that
    violates the tool's own grammar ships the violation."""
    examples_dir = os.path.join(os.path.dirname(__file__), '..', 'examples')
    manifests = sorted(
        f for f in os.listdir(examples_dir)
        if f.startswith('import-manifest.') and f.endswith('.yaml'))
    self.assertTrue(manifests)
    for fname in manifests:
      with open(os.path.join(examples_dir, fname), encoding='utf-8') as f:
        parsed = yaml.safe_load(f)
      scopes = inventory.parse_and_validate_scopes(parsed)
      self.assertTrue(scopes, msg=fname)


class TestDeletedContainersFilter(unittest.TestCase):

  def test_is_deleted_container_folder(self):
    active_folder = {
        'assetType': 'cloudresourcemanager.googleapis.com/Folder',
        'name': '//cloudresourcemanager.googleapis.com/folders/123',
        'resource': {
            'data': {
                'lifecycleState': 'ACTIVE'
            }
        }
    }
    deleted_folder = {
        'assetType': 'cloudresourcemanager.googleapis.com/Folder',
        'name': '//cloudresourcemanager.googleapis.com/folders/456',
        'resource': {
            'data': {
                'lifecycleState': 'DELETE_REQUESTED'
            }
        }
    }
    deleted_folder_state = {
        'assetType': 'cloudresourcemanager.googleapis.com/Folder',
        'name': '//cloudresourcemanager.googleapis.com/folders/789',
        'resource': {
            'data': {
                'state': 'DELETE_REQUESTED'
            }
        }
    }
    self.assertFalse(inventory._is_deleted_container(active_folder))
    self.assertTrue(inventory._is_deleted_container(deleted_folder))
    self.assertTrue(inventory._is_deleted_container(deleted_folder_state))

  def test_is_deleted_container_project(self):
    active_project = {
        'assetType': 'cloudresourcemanager.googleapis.com/Project',
        'name': '//cloudresourcemanager.googleapis.com/projects/111',
        'resource': {
            'data': {
                'lifecycleState': 'ACTIVE'
            }
        }
    }
    deleted_project = {
        'assetType': 'cloudresourcemanager.googleapis.com/Project',
        'name': '//cloudresourcemanager.googleapis.com/projects/222',
        'resource': {
            'data': {
                'lifecycleState': 'DELETE_REQUESTED'
            }
        }
    }
    self.assertFalse(inventory._is_deleted_container(active_project))
    self.assertTrue(inventory._is_deleted_container(deleted_project))

  def test_is_deleted_container_non_container(self):
    bucket = {
        'assetType': 'storage.googleapis.com/Bucket',
        'name': '//storage.googleapis.com/projects/_/buckets/my-bkt',
        'resource': {
            'data': {
                'lifecycleState': 'DELETE_REQUESTED'
            }
        }
    }
    self.assertFalse(inventory._is_deleted_container(bucket))

  def test_has_deleted_ancestor(self):
    deleted = {'folders/999', 'projects/888'}
    child_of_deleted_folder = {
        'name': '//storage.googleapis.com/projects/_/buckets/b',
        'ancestors': ['projects/111', 'folders/999', 'organizations/1']
    }
    child_of_active_folder = {
        'name': '//storage.googleapis.com/projects/_/buckets/b2',
        'ancestors': ['projects/111', 'folders/100', 'organizations/1']
    }
    self.assertTrue(
        inventory._has_deleted_ancestor(child_of_deleted_folder, deleted))
    self.assertFalse(
        inventory._has_deleted_ancestor(child_of_active_folder, deleted))

  def test_project_registry_tracks_deleted_containers(self):
    reg = inventory.ProjectRegistry()
    assets = [
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Project',
            'name': '//cloudresourcemanager.googleapis.com/projects/111',
            'resource': {
                'data': {
                    'projectId': 'prj-active',
                    'projectNumber': '111',
                    'lifecycleState': 'ACTIVE'
                }
            }
        },
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Project',
            'name': '//cloudresourcemanager.googleapis.com/projects/222',
            'resource': {
                'data': {
                    'projectId': 'prj-deleted',
                    'projectNumber': '222',
                    'lifecycleState': 'DELETE_REQUESTED'
                }
            }
        },
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Folder',
            'name': '//cloudresourcemanager.googleapis.com/folders/333',
            'resource': {
                'data': {
                    'name': 'folders/333',
                    'lifecycleState': 'DELETE_REQUESTED'
                }
            }
        },
    ]
    reg.ingest_assets(assets)
    self.assertIn('projects/222', reg.deleted_containers)
    self.assertIn('projects/prj-deleted', reg.deleted_containers)
    self.assertIn('folders/333', reg.deleted_containers)
    self.assertNotIn('projects/111', reg.deleted_containers)

  def test_collect_active_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Folder',
            'name': '//cloudresourcemanager.googleapis.com/folders/111',
            'ancestors': ['folders/111', 'organizations/1'],
            'resource': {
                'data': {
                    'name': 'folders/111',
                    'displayName': 'ActiveFolder',
                    'lifecycleState': 'ACTIVE'
                }
            }
        },
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Folder',
            'name': '//cloudresourcemanager.googleapis.com/folders/222',
            'ancestors': ['folders/222', 'organizations/1'],
            'resource': {
                'data': {
                    'name': 'folders/222',
                    'displayName': 'DeletedFolder',
                    'lifecycleState': 'DELETE_REQUESTED'
                }
            }
        },
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Project',
            'name': '//cloudresourcemanager.googleapis.com/projects/333',
            'ancestors': ['projects/333', 'folders/222', 'organizations/1'],
            'resource': {
                'data': {
                    'projectId': 'child-of-deleted',
                    'projectNumber': '333',
                    'lifecycleState': 'ACTIVE'
                }
            }
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      manifest = {
          'scopes': [{
              'root':
                  'organizations/1',
              'types': [
                  {
                      'type': 'cloudresourcemanager.googleapis.com/Folder'
                  },
                  {
                      'type': 'cloudresourcemanager.googleapis.com/Project'
                  },
              ]
          }]
      }
      # Default: excludes deleted folder 222 and its child project 333
      entries_default, reg_default, _ = inventory.collect(
          manifest, include_deleted=False)
      keys_default = [e['key'] for e in entries_default]
      self.assertIn('//cloudresourcemanager.googleapis.com/folders/111',
                    keys_default)
      self.assertNotIn('//cloudresourcemanager.googleapis.com/folders/222',
                       keys_default)
      self.assertNotIn('//cloudresourcemanager.googleapis.com/projects/333',
                       keys_default)

      # Opt-in: include_deleted=True retains both
      entries_all, reg_all, _ = inventory.collect(manifest,
                                                  include_deleted=True)
      keys_all = [e['key'] for e in entries_all]
      self.assertIn('//cloudresourcemanager.googleapis.com/folders/111',
                    keys_all)
      self.assertIn('//cloudresourcemanager.googleapis.com/folders/222',
                    keys_all)
      self.assertIn('//cloudresourcemanager.googleapis.com/projects/333',
                    keys_all)
    finally:
      inventory.run_json = real

  def test_survey_active_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Folder',
            'name': '//cloudresourcemanager.googleapis.com/folders/111',
            'ancestors': ['folders/111', 'organizations/1'],
            'resource': {
                'data': {
                    'lifecycleState': 'ACTIVE'
                }
            }
        },
        {
            'assetType': 'cloudresourcemanager.googleapis.com/Folder',
            'name': '//cloudresourcemanager.googleapis.com/folders/222',
            'ancestors': ['folders/222', 'organizations/1'],
            'resource': {
                'data': {
                    'lifecycleState': 'DELETE_REQUESTED'
                }
            }
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      entries_default = inventory.survey('organizations/1',
                                         include_deleted=False)
      self.assertEqual(len(entries_default), 1)
      self.assertEqual(entries_default[0]['key'],
                       '//cloudresourcemanager.googleapis.com/folders/111')

      entries_all = inventory.survey('organizations/1', include_deleted=True)
      self.assertEqual(len(entries_all), 2)
    finally:
      inventory.run_json = real

  def test_inventory_google_managed_logging_defaults_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType':
                'logging.googleapis.com/LogSink',
            'name':
                '//logging.googleapis.com/organizations/1/sinks/custom-sink',
            'ancestors': ['organizations/1'],
        },
        {
            'assetType': 'logging.googleapis.com/LogSink',
            'name': '//logging.googleapis.com/organizations/1/sinks/_Default',
            'ancestors': ['organizations/1'],
        },
        {
            'assetType': 'logging.googleapis.com/LogSink',
            'name': '//logging.googleapis.com/organizations/1/sinks/_Required',
            'ancestors': ['organizations/1'],
        },
        {
            'assetType':
                'logging.googleapis.com/LogBucket',
            'name':
                '//logging.googleapis.com/projects/12345/locations/global/buckets/custom-bucket',
            'ancestors': ['projects/12345', 'organizations/1'],
        },
        {
            'assetType':
                'logging.googleapis.com/LogBucket',
            'name':
                '//logging.googleapis.com/projects/12345/locations/global/buckets/_Default',
            'ancestors': ['projects/12345', 'organizations/1'],
        },
        {
            'assetType':
                'logging.googleapis.com/LogBucket',
            'name':
                '//logging.googleapis.com/projects/12345/locations/global/buckets/_Required',
            'ancestors': ['projects/12345', 'organizations/1'],
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      manifest = {
          'scopes': [{
              'root':
                  'organizations/1',
              'types': [
                  {
                      'type': 'logging.googleapis.com/LogSink'
                  },
                  {
                      'type': 'logging.googleapis.com/LogBucket'
                  },
              ]
          }]
      }
      # Default: excludes _Default and _Required sinks and buckets
      entries_default, _, _ = inventory.collect(manifest,
                                                include_logging_defaults=False)
      keys_default = [e['key'] for e in entries_default]
      self.assertIn(
          '//logging.googleapis.com/organizations/1/sinks/custom-sink',
          keys_default)
      self.assertIn(
          '//logging.googleapis.com/projects/12345/locations/global/buckets/custom-bucket',
          keys_default)
      self.assertNotIn(
          '//logging.googleapis.com/organizations/1/sinks/_Default',
          keys_default)
      self.assertNotIn(
          '//logging.googleapis.com/organizations/1/sinks/_Required',
          keys_default)
      self.assertNotIn(
          '//logging.googleapis.com/projects/12345/locations/global/buckets/_Default',
          keys_default)
      self.assertNotIn(
          '//logging.googleapis.com/projects/12345/locations/global/buckets/_Required',
          keys_default)

      # Opt-in: include_logging_defaults=True retains all
      entries_all, _, _ = inventory.collect(manifest,
                                            include_logging_defaults=True)
      keys_all = [e['key'] for e in entries_all]
      self.assertEqual(len(keys_all), 6)
      self.assertIn('//logging.googleapis.com/organizations/1/sinks/_Default',
                    keys_all)
      self.assertIn(
          '//logging.googleapis.com/projects/12345/locations/global/buckets/_Required',
          keys_all)
    finally:
      inventory.run_json = real

  def test_survey_google_managed_logging_defaults_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType':
                'logging.googleapis.com/LogSink',
            'name':
                '//logging.googleapis.com/organizations/1/sinks/custom-sink',
            'ancestors': ['organizations/1'],
        },
        {
            'assetType': 'logging.googleapis.com/LogSink',
            'name': '//logging.googleapis.com/organizations/1/sinks/_Default',
            'ancestors': ['organizations/1'],
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      entries_default = inventory.survey('organizations/1',
                                         include_logging_defaults=False)
      self.assertEqual(len(entries_default), 1)
      self.assertEqual(
          entries_default[0]['key'],
          '//logging.googleapis.com/organizations/1/sinks/custom-sink')

      entries_all = inventory.survey('organizations/1',
                                     include_logging_defaults=True)
      self.assertEqual(len(entries_all), 2)
    finally:
      inventory.run_json = real

  def test_survey_pam_grants_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType':
                'privilegedaccessmanager.googleapis.com/Entitlement',
            'name':
                '//privilegedaccessmanager.googleapis.com/organizations/1/locations/global/entitlements/org-admin',
            'ancestors': ['organizations/1'],
        },
        {
            'assetType':
                'privilegedaccessmanager.googleapis.com/Grant',
            'name':
                '//privilegedaccessmanager.googleapis.com/organizations/1/locations/global/entitlements/org-admin/grants/grant-123',
            'ancestors': ['organizations/1'],
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      entries_default = inventory.survey('organizations/1',
                                         include_pam_grants=False)
      self.assertEqual(len(entries_default), 1)
      self.assertEqual(
          entries_default[0]['key'],
          '//privilegedaccessmanager.googleapis.com/organizations/1/locations/global/entitlements/org-admin'
      )

      entries_all = inventory.survey('organizations/1', include_pam_grants=True)
      self.assertEqual(len(entries_all), 2)
    finally:
      inventory.run_json = real

  def test_collect_auto_generated_routes_filtering(self):
    real = inventory.run_json
    fake_assets = [
        # 1. Subnet-local route (nextHopNetwork set) -> auto-generated, must be filtered
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/default-route-r-1586852643b75d2a',
            'ancestors': ['projects/12345', 'organizations/1'],
            'resource': {
                'data': {
                    'name':
                        'default-route-r-1586852643b75d2a',
                    'destRange':
                        '10.73.0.0/24',
                    'nextHopNetwork':
                        'https://www.googleapis.com/compute/v1/projects/p1/global/networks/dev-0',
                }
            },
        },
        # 2. NCC route (nextHopHub set) -> auto-generated, must be filtered
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/ncc-subnet-route-c09a601c-7c42-550c-88ad-5fc3ee439d76',
            'ancestors': ['projects/12345', 'organizations/1'],
            'resource': {
                'data': {
                    'name':
                        'ncc-subnet-route-c09a601c-7c42-550c-88ad-5fc3ee439d76',
                    'destRange':
                        '10.72.0.0/24',
                    'nextHopHub':
                        'projects/p0/locations/global/hubs/hub',
                }
            },
        },
        # 3. Peering route (nextHopPeering set) -> auto-generated, must be filtered
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/peering-route-1234',
            'ancestors': ['projects/12345', 'organizations/1'],
            'resource': {
                'data': {
                    'name':
                        'peering-route-1234',
                    'destRange':
                        '10.0.0.0/16',
                    'nextHopPeering':
                        'https://www.googleapis.com/compute/v1/projects/p1/global/networks/peer-net',
                }
            },
        },
        # 4. Default internet route (0.0.0.0/0 -> default-internet-gateway) -> MUST survive in denominator
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/default-route-57519e35087f450e',
            'ancestors': ['projects/12345', 'organizations/1'],
            'resource': {
                'data': {
                    'name':
                        'default-route-57519e35087f450e',
                    'destRange':
                        '0.0.0.0/0',
                    'nextHopGateway':
                        'https://www.googleapis.com/compute/v1/projects/p1/global/gateways/default-internet-gateway',
                }
            },
        },
        # 5. User static route (nextHopGateway, custom name) -> MUST survive in denominator
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/dev-0-default',
            'ancestors': ['projects/12345', 'organizations/1'],
            'resource': {
                'data': {
                    'name':
                        'dev-0-default',
                    'destRange':
                        '0.0.0.0/0',
                    'nextHopGateway':
                        'https://www.googleapis.com/compute/v1/projects/p1/global/gateways/default-internet-gateway',
                }
            },
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      manifest = {
          'scopes': [{
              'name': 'p1',
              'root': 'projects/12345',
              'types': [{
                  'type': 'compute.googleapis.com/Route'
              }],
          }],
      }

      # Default: auto-generated routes are excluded; default internet & user routes survive
      entries_default, _, _ = inventory.collect(manifest)
      keys_default = [e['key'] for e in entries_default]
      self.assertEqual(len(keys_default), 2)
      self.assertIn(
          '//compute.googleapis.com/projects/p1/global/routes/default-route-57519e35087f450e',
          keys_default)
      self.assertIn(
          '//compute.googleapis.com/projects/p1/global/routes/dev-0-default',
          keys_default)
      self.assertNotIn(
          '//compute.googleapis.com/projects/p1/global/routes/default-route-r-1586852643b75d2a',
          keys_default)
      self.assertNotIn(
          '//compute.googleapis.com/projects/p1/global/routes/ncc-subnet-route-c09a601c-7c42-550c-88ad-5fc3ee439d76',
          keys_default)
      self.assertNotIn(
          '//compute.googleapis.com/projects/p1/global/routes/peering-route-1234',
          keys_default)

      # Verify AUTO_GENERATED_EXCLUSIONS recorded all 3 excluded routes
      self.assertEqual(len(inventory.AUTO_GENERATED_EXCLUSIONS), 3)
      for excl in inventory.AUTO_GENERATED_EXCLUSIONS:
        self.assertEqual(excl['asset_type'], 'compute.googleapis.com/Route')
        self.assertEqual(excl['family'], 'routes')
        self.assertIn('auto-generated route', excl['reason'])

      # Opt-in via include_auto_generated=True: all 5 routes survive
      entries_all, _, _ = inventory.collect(manifest,
                                            include_auto_generated=True)
      self.assertEqual(len(entries_all), 5)
      self.assertEqual(len(inventory.AUTO_GENERATED_EXCLUSIONS), 0)

      # Opt-in via include_auto_generated='routes'
      entries_routes, _, _ = inventory.collect(manifest,
                                               include_auto_generated='routes')
      self.assertEqual(len(entries_routes), 5)

      # Opt-in via family list not containing 'routes' (e.g. 'logging-defaults')
      entries_other, _, _ = inventory.collect(
          manifest, include_auto_generated='logging-defaults')
      self.assertEqual(len(entries_other), 2)
      self.assertEqual(len(inventory.AUTO_GENERATED_EXCLUSIONS), 3)
    finally:
      inventory.run_json = real

  def test_survey_auto_generated_routes_filtering(self):
    real = inventory.run_json
    fake_assets = [
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/default-route-r-1586852643b75d2a',
            'ancestors': ['projects/12345'],
            'resource': {
                'data': {
                    'nextHopNetwork': 'https://.../dev-0'
                }
            },
        },
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/ncc-subnet-route-c09a601c-7c42-550c-88ad-5fc3ee439d76',
            'ancestors': ['projects/12345'],
            'resource': {
                'data': {
                    'nextHopHub': 'projects/p0/locations/global/hubs/hub'
                }
            },
        },
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/default-route-57519e35087f450e',
            'ancestors': ['projects/12345'],
            'resource': {
                'data': {
                    'nextHopGateway': 'https://.../default-internet-gateway'
                }
            },
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      # Default: excludes nextHopNetwork and nextHopHub routes
      entries_default = inventory.survey('projects/p1')
      self.assertEqual(len(entries_default), 1)
      self.assertEqual(
          entries_default[0]['key'],
          '//compute.googleapis.com/projects/p1/global/routes/default-route-57519e35087f450e'
      )

      # Opt-in: include_auto_generated=True returns all 3
      entries_all = inventory.survey('projects/p1', include_auto_generated=True)
      self.assertEqual(len(entries_all), 3)

      # Opt-in by family: include_auto_generated='routes'
      entries_routes = inventory.survey('projects/p1',
                                        include_auto_generated='routes')
      self.assertEqual(len(entries_routes), 3)
    finally:
      inventory.run_json = real

  def test_auto_generated_filters_mixed_and_aliases(self):
    real = inventory.run_json
    fake_assets = [
        # Logging default sink
        {
            'assetType': 'logging.googleapis.com/LogSink',
            'name': '//logging.googleapis.com/projects/p1/sinks/_Default',
            'ancestors': ['projects/12345'],
        },
        # Logging default bucket
        {
            'assetType':
                'logging.googleapis.com/LogBucket',
            'name':
                '//logging.googleapis.com/projects/p1/locations/global/buckets/_Default',
            'ancestors': ['projects/12345'],
        },
        # Auto route (subnet-local)
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/default-route-r-1',
            'ancestors': ['projects/12345'],
            'resource': {
                'data': {
                    'nextHopNetwork': 'https://.../net'
                }
            },
        },
        # User static route
        {
            'assetType':
                'compute.googleapis.com/Route',
            'name':
                '//compute.googleapis.com/projects/p1/global/routes/my-route',
            'ancestors': ['projects/12345'],
            'resource': {
                'data': {
                    'nextHopGateway': 'https://.../default-internet-gateway'
                }
            },
        },
    ]

    def fake(cmd, **kwargs):
      del cmd, kwargs
      return list(fake_assets)

    inventory.run_json = fake
    try:
      manifest = {
          'scopes': [{
              'name':
                  'p1',
              'root':
                  'projects/12345',
              'types': [
                  {
                      'type': 'logging.googleapis.com/LogSink'
                  },
                  {
                      'type': 'logging.googleapis.com/LogBucket'
                  },
                  {
                      'type': 'compute.googleapis.com/Route'
                  },
              ],
          }],
      }

      # 1. Default: only user route survives (all 3 auto-generated filtered)
      entries, _, _ = inventory.collect(manifest)
      self.assertEqual(len(entries), 1)
      self.assertEqual(
          entries[0]['key'],
          '//compute.googleapis.com/projects/p1/global/routes/my-route')
      self.assertEqual(len(inventory.AUTO_GENERATED_EXCLUSIONS), 3)

      # 2. Legacy alias: include_logging_defaults=True
      entries, _, _ = inventory.collect(manifest, include_logging_defaults=True)
      self.assertEqual(len(entries), 3)
      keys = [e['key'] for e in entries]
      self.assertIn('//logging.googleapis.com/projects/p1/sinks/_Default', keys)
      self.assertIn(
          '//logging.googleapis.com/projects/p1/locations/global/buckets/_Default',
          keys)
      self.assertIn(
          '//compute.googleapis.com/projects/p1/global/routes/my-route', keys)

      # 3. Multi-family opt-in: include_auto_generated='routes'
      entries, _, _ = inventory.collect(manifest,
                                        include_auto_generated='routes')
      self.assertEqual(len(entries), 2)
      keys = [e['key'] for e in entries]
      self.assertIn(
          '//compute.googleapis.com/projects/p1/global/routes/default-route-r-1',
          keys)
      self.assertIn(
          '//compute.googleapis.com/projects/p1/global/routes/my-route', keys)

      # 4. Full opt-in: include_auto_generated=True
      entries, _, _ = inventory.collect(manifest, include_auto_generated=True)
      self.assertEqual(len(entries), 4)
    finally:
      inventory.run_json = real

  def test_auto_generated_invalid_family_fails_closed(self):
    # Single typo
    with self.assertRaises(SystemExit) as ctx:
      inventory._resolve_included_auto_generated('route')
    self.assertIn("unknown auto-generated filter family 'route'",
                  str(ctx.exception))
    self.assertIn('logging-defaults, pam-grants, routes', str(ctx.exception))

    # Comma-separated with one invalid
    with self.assertRaises(SystemExit) as ctx:
      inventory._resolve_included_auto_generated('routes,invalid_family')
    self.assertIn("unknown auto-generated filter family 'invalid_family'",
                  str(ctx.exception))

    # Multiple invalid in list
    with self.assertRaises(SystemExit) as ctx:
      inventory._resolve_included_auto_generated(['foo', 'bar'])
    self.assertIn('unknown auto-generated filter families:', str(ctx.exception))
    self.assertIn("'bar'", str(ctx.exception))
    self.assertIn("'foo'", str(ctx.exception))

  def test_inventory_cli_auto_generated_arguments(self):
    # Test survey with bare flag
    with mock.patch('sys.argv', [
        'inventory.py', 'survey', '--scope=projects/1',
        '--include-auto-generated'
    ]):
      with mock.patch('inventory.survey', return_value=[]) as mock_survey:
        with mock.patch('sys.stdout', io.StringIO()):
          inventory.main()
          mock_survey.assert_called_once_with('projects/1',
                                              include_auto_generated=True)

    # Test collect with specific families
    with tempfile.NamedTemporaryFile('w', suffix='.yaml', delete=False) as f:
      f.write('scopes:\n  - root: projects/1\n')
      manifest_path = f.name
    try:
      with mock.patch('sys.argv', [
          'inventory.py', 'collect', f'--manifest={manifest_path}',
          '--include-auto-generated=routes,pam-grants'
      ]):
        with mock.patch('inventory.collect',
                        return_value=([], inventory.ProjectRegistry(),
                                      [])) as mock_collect:
          with mock.patch('sys.stdout', io.StringIO()):
            inventory.main()
            mock_collect.assert_called_once_with(
                {'scopes': [{
                    'root': 'projects/1'
                }]}, include_auto_generated='routes,pam-grants')
    finally:
      os.remove(manifest_path)

    # Test legacy aliases
    with mock.patch('sys.argv', [
        'inventory.py', 'survey', '--scope=projects/1',
        '--include-logging-defaults', '--include-pam-grants'
    ]):
      with mock.patch('inventory.survey', return_value=[]) as mock_survey:
        with mock.patch('sys.stdout', io.StringIO()):
          inventory.main()
          mock_survey.assert_called_once_with('projects/1',
                                              include_logging_defaults=True,
                                              include_pam_grants=True)


def _parse_state(state_content):
  """Runs parse_state_files over one in-memory state document."""
  with tempfile.NamedTemporaryFile('w', suffix='.tfstate', delete=False) as f:
    json.dump(state_content, f)
    sp = f.name
  try:
    return manifest_from_state.parse_state_files([sp])
  finally:
    os.remove(sp)


class TestManifestFromState(unittest.TestCase):

  def test_manifest_from_state_synthesis(self):
    state_content = {
        'format_version':
            '1.0',
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_folder',
            'instances': [{
                'attributes': {
                    'name': 'folders/111222',
                    'org_id': '123456789012',
                    'display_name': 'Networking'
                }
            }]
        }, {
            'mode':
                'managed',
            'type':
                'google_project',
            'instances': [{
                'attributes': {
                    'project_id': 'my-net-prj',
                    'number': '987654321',
                    'folder_id': '111222'
                }
            }]
        }, {
            'mode':
                'managed',
            'type':
                'google_compute_network',
            'instances': [{
                'attributes': {
                    'name': 'prod-vpc',
                    'project': 'my-net-prj'
                }
            }]
        }, {
            'mode':
                'managed',
            'type':
                'google_iam_workload_identity_pool_provider',
            'instances': [{
                'attributes': {
                    'workload_identity_pool_id': 'my-pool',
                    'workload_identity_pool_provider_id': 'my-provider',
                    'project': 'my-net-prj'
                }
            }]
        }]
    }
    with tempfile.NamedTemporaryFile('w', suffix='.tfstate', delete=False) as f:
      json.dump(state_content, f)
      sp = f.name

    try:
      org_ids, projects, pnums, folders, types_found = manifest_from_state.parse_state_files(
          [sp])
      self.assertIn('123456789012', org_ids)
      self.assertIn('my-net-prj', projects)
      self.assertEqual(pnums.get('my-net-prj'), '987654321')
      self.assertIn('111222', folders)
      self.assertIn('compute.googleapis.com/Network', types_found)
      self.assertIn('iam.googleapis.com/WorkloadIdentityPoolProvider',
                    types_found)
      # THE REGRESSION. google_project stores folder_id as a bare number
      # ('111222'), not 'folders/111222'. The prefix-only check classified
      # this project as organization-level, apply_level_filter then kept
      # only organization-level containers, and every folder-nested
      # project silently left the denominator with a green gate.
      self.assertEqual(
          types_found['cloudresourcemanager.googleapis.com/Project']['levels'],
          {'organization', 'folder'})

      manifest_text = manifest_from_state.generate_manifest(
          org_ids, projects, pnums, folders, types_found, [sp])
      parsed = yaml.safe_load(manifest_text)
      self.assertEqual(len(parsed['scopes']), 2)
      self.assertEqual(parsed['scopes'][0]['name'], 'org-foundation')
      self.assertEqual(parsed['scopes'][0]['root'],
                       'organizations/123456789012')
      self.assertEqual(parsed['scopes'][1]['name'], 'stage-projects')
      # CAI ancestors are project NUMBERS: bind to the number we already
      # know rather than to an id that needs a live lookup to match.
      self.assertEqual(parsed['scopes'][1]['include'], ['projects/987654321'])
      # Source paths are basenames, never the operator's home directory.
      self.assertIn(os.path.basename(sp), manifest_text)
      self.assertNotIn(os.path.dirname(sp), manifest_text)
    finally:
      os.remove(sp)

  def test_leaf_iam_bindings_map_to_their_parent_type(self):
    """`google_storage_bucket_iam_binding` is not an asset type; it is
    the iam-policy content type on a bucket. Mapping it to the PARENT
    with `iam: true` is what puts it in the denominator — left unmapped,
    it read as "CAI does not support this", which is false and sends the
    operator to a waiver for coverage CAI has had all along."""
    _, _, _, _, types_found = _parse_state({
        'resources': [{
            'mode': 'managed',
            'type': 'google_storage_bucket_iam_binding',
            'instances': [{
                'attributes': {
                    'bucket': 'b-1'
                }
            }]
        }, {
            'mode': 'managed',
            'type': 'google_tags_tag_value_iam_binding',
            'instances': [{
                'attributes': {
                    'tag_value': 'tagValues/1'
                }
            }]
        }]
    })
    self.assertEqual(types_found['storage.googleapis.com/Bucket']['flags'],
                     {'iam': True})
    self.assertEqual(
        types_found['cloudresourcemanager.googleapis.com/TagValue']['flags'],
        {'iam': True})

  def test_essential_contacts_level_is_read_from_the_parent(self):
    _, _, _, _, types_found = _parse_state({
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_essential_contacts_contact',
            'instances': [{
                'attributes': {
                    'parent': 'organizations/1'
                }
            }, {
                'attributes': {
                    'parent': 'folders/22'
                }
            }]
        }]
    })
    self.assertEqual(
        types_found['essentialcontacts.googleapis.com/Contact']['levels'],
        {'organization', 'folder'})

  def test_unmapped_warning_does_not_read_as_cai_unsupported(self):
    """The warning listed types 'not in TF_TYPE_MAP' and was read as
    'CAI does not support these'. Two different statements, and the
    wrong one sends an operator to waivers for types CAI models."""
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      _parse_state({
          'resources': [{
              'mode': 'managed',
              'type': 'google_storage_bucket_object',
              'instances': [{
                  'attributes': {
                      'name': 'cfg.yaml'
                  }
              }]
          }]
      })
    err = buf.getvalue()
    self.assertIn('google_storage_bucket_object', err)
    self.assertIn('THIS TOOL has no static', err)
    self.assertIn('says nothing about whether Cloud Asset', err)
    # ... and it names all four exits, not just the waiver.
    for remedy in ('supported-asset-types', 'iam: true', 'enumerate:',
                   'signed waiver'):
      self.assertIn(remedy, err)

  def test_project_level_from_prefixed_parent(self):
    """The other shape: `parent: folders/111222` must classify too."""
    _, _, _, _, types_found = _parse_state({
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_project',
            'instances': [{
                'attributes': {
                    'project_id': 'p',
                    'parent': 'folders/111222'
                }
            }]
        }]
    })
    self.assertIn(
        'folder',
        types_found['cloudresourcemanager.googleapis.com/Project']['levels'])

  def test_tag_binding_parent_is_not_defaulted_to_organization(self):
    """google_tags_tag_binding stores a full CAI resource name. The
    service prefix matched none of the hierarchy prefixes, so project
    and folder tag bindings were declared organization-level and
    vanished from the sweep."""
    _, _, _, _, types_found = _parse_state({
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_tags_tag_binding',
            'instances': [{
                'attributes': {
                    'parent':
                        '//cloudresourcemanager.googleapis.com/projects/123456'
                }
            }]
        }]
    })
    self.assertEqual(
        types_found['cloudresourcemanager.googleapis.com/TagBinding']['levels'],
        {'project'})

  def test_unclassifiable_parent_becomes_unknown_not_organization(self):
    _, _, _, _, types_found = _parse_state({
        'resources': [{
            'mode': 'managed',
            'type': 'google_tags_tag_binding',
            'instances': [{
                'attributes': {
                    'parent': 'something/else'
                }
            }]
        }]
    })
    self.assertEqual(
        types_found['cloudresourcemanager.googleapis.com/TagBinding']['levels'],
        {'unknown'})

  def test_multi_org_state_is_refused(self):
    """Picking sorted(org_ids)[0] dropped every asset under the others."""
    with self.assertRaises(SystemExit) as cm:
      manifest_from_state.generate_manifest(
          {'1', '2'}, set(), {}, set(),
          {'x': {
              'levels': {'organization'},
              'flags': {}
          }}, ['s.tfstate'])
    self.assertIn('more than one organization', str(cm.exception))

  def test_empty_state_is_refused_not_given_a_placeholder_root(self):
    """organizations/000000000000 is a manifest that looks valid and
    enumerates nothing."""
    with self.assertRaises(SystemExit) as cm:
      manifest_from_state.generate_manifest(set(), set(), {}, set(), {},
                                            ['s.tfstate'])
    msg = str(cm.exception)
    self.assertIn('scope root', msg)
    self.assertNotIn('000000000000', msg)

  def test_project_only_state_gets_project_roots(self):
    """A per-project state is the most common Mode A input, and
    inventory.py supports project roots. Refusing it would be a
    regression dressed as strictness."""
    text = manifest_from_state.generate_manifest(
        set(), {'my-prj'}, {'my-prj': '987654321'}, set(),
        {'storage.googleapis.com/Bucket': {
            'levels': {'project'},
            'flags': {}
        }}, ['s.tfstate'])
    parsed = yaml.safe_load(text)
    self.assertEqual(parsed['scopes'][0]['root'], 'projects/987654321')
    inventory.parse_and_validate_scopes(parsed)

  def test_multi_folder_state_without_org_is_refused(self):
    with self.assertRaises(SystemExit) as cm:
      manifest_from_state.generate_manifest(
          set(), set(), {}, {'111222', '333444'},
          {'x': {
              'levels': {'folder'},
              'flags': {}
          }}, ['s.tfstate'])
    self.assertIn('more than one folder', str(cm.exception))

  def test_explicit_root_allows_multi_folder_state(self):
    text = manifest_from_state.generate_manifest(
        set(), {'p1'}, {'p1': '999'}, {'111222', '333444'}, {
            'compute.googleapis.com/Network': {
                'levels': {'project'},
                'flags': {}
            }
        }, ['s.tfstate'], root='organizations/123456789012')
    parsed = yaml.safe_load(text)
    self.assertEqual(parsed['scopes'][0]['root'], 'organizations/123456789012')

  def test_vpn_gateway_and_networking_types_mapping(self):
    _, _, _, _, types_found = _parse_state({
        'resources': [
            {
                'mode': 'managed',
                'type': 'google_compute_ha_vpn_gateway',
                'instances': [{
                    'attributes': {
                        'project': 'p1'
                    }
                }]
            },
            {
                'mode': 'managed',
                'type': 'google_compute_external_vpn_gateway',
                'instances': [{
                    'attributes': {
                        'project': 'p1'
                    }
                }]
            },
            {
                'mode': 'managed',
                'type': 'google_dns_response_policy',
                'instances': [{
                    'attributes': {
                        'project': 'p1'
                    }
                }]
            },
            {
                'mode': 'managed',
                'type': 'google_network_connectivity_hub',
                'instances': [{
                    'attributes': {
                        'project': 'p1'
                    }
                }]
            },
        ]
    })
    self.assertIn('compute.googleapis.com/VpnGateway', types_found)
    self.assertIn('compute.googleapis.com/ExternalVpnGateway', types_found)
    self.assertIn('dns.googleapis.com/ResponsePolicy', types_found)
    self.assertIn('networkconnectivity.googleapis.com/Hub', types_found)

  def test_foreign_provider_org_attribute_is_ignored(self):
    """`organization` is a REQUIRED attribute on tfe_workspace, and
    github_*/azuread_* carry one too. Harvesting every provider let a
    Terraform Cloud org name into org_ids and tripped the multi-org
    refusal on a state with exactly one Google organization."""
    org_ids, _, _, _, _ = _parse_state({
        'resources': [{
            'mode':
                'managed',
            'type':
                'tfe_workspace',
            'instances': [{
                'attributes': {
                    'name': 'prod',
                    'organization': 'acme-tfc'
                }
            }]
        }, {
            'mode':
                'managed',
            'type':
                'google_folder',
            'instances': [{
                'attributes': {
                    'name': 'folders/111222',
                    'parent': 'organizations/123456789012'
                }
            }]
        }]
    })
    self.assertEqual(org_ids, {'123456789012'})

  def test_generated_manifest_round_trips_through_inventory(self):
    """The artefact, not just the units: a bare-number include or a
    type declared only at `unknown` is invisible to unit assertions and
    blows up (or silently empties the denominator) in inventory.py."""
    org_ids, projects, pnums, folders, types_found = _parse_state({
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_folder',
            'instances': [{
                'attributes': {
                    'name': 'folders/111222',
                    'parent': 'organizations/123456789012'
                }
            }]
        }, {
            'mode': 'managed',
            'type': 'google_storage_bucket',
            'instances': [{
                'attributes': {
                    'name': 'b',
                    'project': '987654321'
                }
            }]
        }, {
            'mode': 'managed',
            'type': 'google_tags_tag_binding',
            'instances': [{
                'attributes': {
                    'parent': 'something/else'
                }
            }]
        }]
    })
    text = manifest_from_state.generate_manifest(org_ids, projects, pnums,
                                                 folders, types_found,
                                                 ['s.tfstate'])
    parsed = yaml.safe_load(text)
    # Must be accepted by the tool that consumes it (which also
    # validates every scope's own types list)...
    scopes = inventory.parse_and_validate_scopes(parsed)
    # ... the project seen only as a number must be prefixed, not bare...
    self.assertIn('projects/987654321', parsed['scopes'][-1]['include'])
    # ... and a type declared at `unknown` needs `unknown` in some scope,
    # or it intersects to the empty set and is swept then discarded.
    unknown_types = [
        t['type']
        for s in parsed['scopes']
        for t in s['types']
        if 'unknown' in t['levels']
    ]
    self.assertTrue(unknown_types)
    self.assertTrue(any('unknown' in s['levels'] for s in scopes))

  def test_force_is_required_to_overwrite_an_existing_manifest(self):
    with tempfile.TemporaryDirectory() as td:
      state = os.path.join(td, 's.tfstate')
      with open(state, 'w') as f:
        json.dump(
            {
                'resources': [{
                    'mode':
                        'managed',
                    'type':
                        'google_folder',
                    'instances': [{
                        'attributes': {
                            'name': 'folders/111222',
                            'parent': 'organizations/123456789012'
                        }
                    }]
                }]
            }, f)
      out = os.path.join(td, 'import-manifest.yaml')

      def run(extra=()):
        argv = ['manifest_from_state.py', '--state', state, '--out', out]
        old = sys.argv
        sys.argv = argv + list(extra)
        try:
          with contextlib.redirect_stdout(io.StringIO()), \
               contextlib.redirect_stderr(io.StringIO()):
            manifest_from_state.main()
        finally:
          sys.argv = old

      run()
      with self.assertRaises(SystemExit) as cm:
        run()
      msg = str(cm.exception)
      self.assertIn('already exists', msg)
      # ... and the refusal must not print the operator's home directory.
      self.assertNotIn(td, msg)
      run(['--force'])

  def test_acm_types_carry_the_identity_prefix(self):
    """CAI names these three `identity.accesscontextmanager...`. The bare
    spelling matches nothing, and a mistyped asset type does not error:
    the sweep returns zero and the gate goes vacuously green."""
    for tf_type in ('google_access_context_manager_access_policy',
                    'google_access_context_manager_access_level',
                    'google_access_context_manager_service_perimeter'):
      cai_type = manifest_from_state.TF_TYPE_MAP[tf_type][0]
      self.assertRegex(cai_type,
                       r'^identity\.accesscontextmanager\.googleapis\.com/',
                       f'{tf_type} maps to {cai_type}')

  def test_unmapped_google_types_are_reported(self):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
      _parse_state({
          'resources': [{
              'mode': 'managed',
              'type': 'google_billing_budget',
              'instances': [{
                  'attributes': {
                      'project': 'p'
                  }
              }]
          }]
      })
    self.assertIn('google_billing_budget', err.getvalue())
    self.assertIn('not in TF_TYPE_MAP', err.getvalue())

  def test_manifest_from_state_folder_root_fallback(self):
    state_content = {
        'resources': [{
            'mode':
                'managed',
            'type':
                'google_folder',
            'instances': [{
                'attributes': {
                    'name': 'folders/555666',
                    'parent': 'folders/111222'
                }
            }]
        }]
    }
    with tempfile.NamedTemporaryFile('w', suffix='.tfstate', delete=False) as f:
      json.dump(state_content, f)
      sp = f.name

    try:
      org_ids, projects, pnums, folders, types_found = manifest_from_state.parse_state_files(
          [sp])
      self.assertEqual(len(org_ids), 0)
      self.assertIn('555666', folders)
      manifest_text = manifest_from_state.generate_manifest(
          org_ids, projects, pnums, folders, types_found, [sp])
      parsed = yaml.safe_load(manifest_text)
      self.assertEqual(parsed['scopes'][0]['root'], 'folders/555666')
    finally:
      os.remove(sp)

  def test_manifest_from_state_fail_closed_on_bad_file(self):
    with self.assertRaises(SystemExit):
      manifest_from_state.parse_state_files(
          ['/nonexistent/path/to/state.tfstate'])


class TestCoverageEdgeCases(unittest.TestCase):

  def test_hcl_cleaning_with_escaped_quotes_and_braces(self):
    line = '  name = "foo\\"#bar" # real comment'
    cleaned = coverage._clean_hcl_line(line)
    self.assertEqual(cleaned, 'name = "foo\\"#bar"')

    line2 = '  to = module.folder["escaped\\\"name"].google_folder.folder[0]'
    cleaned2 = coverage._clean_hcl_line(line2)
    self.assertIn('module.folder', cleaned2)

  def test_unsigned_waivers_strict_type_checking(self):
    waivers = [
        {
            'key': 'k1',
            'reason': 'r1',
            'signed_by': 'alice@example.com'
        },
        {
            'key': 'k2',
            'reason': 'r2',
            'signed_by': ''
        },
        {
            'key': 'k3',
            'reason': 'r3',
            'signed_by': []
        },  # non-string truthy
        {
            'key': 'k4',
            'reason': 'r4'
        },
    ]
    unsigned = coverage.unsigned_waivers(waivers)
    self.assertEqual(unsigned, ['k2', 'k3', 'k4'])


class TestCaiSplitTypes(unittest.TestCase):
  """CAI's list and search surfaces use DIFFERENT asset-type taxonomies.

  Live-run finding: a global Private Service Connect address was absent
  from the denominator. `gcloud asset list --asset-types=
  compute.googleapis.com/Address` returned 33 regional addresses;
  `search-all-resources` for the same type returned 34, including the
  global one. The cause is not a disagreement between the surfaces but a
  documented taxonomy split: the list surface types global addresses as
  `compute.googleapis.com/GlobalAddress`, which the manifest never
  declared and the tool therefore never asked for.

  Every existing guard missed it — the declared type is supported (no
  unsupported-type fallback), the sweep succeeded (no SWEEP_FAILURES),
  and it yielded 33 (no zero-yield warning) — which is why this needs
  its own mechanism rather than a sharper error message.
  """

  _MANIFEST = {
      'scopes': [{
          'root':
              'projects/my-prj',
          'types': [{
              'type': 'compute.googleapis.com/Address',
              'levels': ['project']
          }]
      }],
  }

  @staticmethod
  def _addr(name, atype):
    return {
        'name': f'//compute.googleapis.com/projects/my-prj/{name}',
        'assetType': atype,
        'ancestors': ['projects/111', 'organizations/1'],
    }

  _REGIONAL = 'regions/europe-west1/addresses/regional-one'
  _GLOBAL = 'global/addresses/psc-endpoint'

  def _collect(self, handler, manifest=None, **kwargs):
    real = inventory.run_json
    inventory.run_json = handler
    try:
      return inventory.collect(manifest or self._MANIFEST, **kwargs)
    finally:
      inventory.run_json = real

  @staticmethod
  def _resolve_project(joined):
    """CAI ancestors are project NUMBERS, so collect() resolves the scope
    id first; unresolved, in_subtree() matches nothing."""
    if 'projects describe' in joined:
      return {
          'projectNumber': '111',
          'projectId': 'my-prj',
          'lifecycleState': 'ACTIVE'
      }
    return None

  def _list_handler(self, calls):

    def handler(cmd, **kwargs):
      joined = ' '.join(cmd)
      calls.append(joined)
      resolved = self._resolve_project(joined)
      if resolved is not None:
        return resolved
      if 'search-all-resources' in joined:
        return [
            {
                'name': self._addr(self._REGIONAL, '')['name']
            },
            {
                'name': self._addr(self._GLOBAL, '')['name']
            },
        ]
      if '--content-type=resource' in joined and 'Address' in joined:
        out = [self._addr(self._REGIONAL, 'compute.googleapis.com/Address')]
        if 'GlobalAddress' in joined:
          out.append(
              self._addr(self._GLOBAL, 'compute.googleapis.com/GlobalAddress'))
        return out
      return []

    return handler

  def test_split_sibling_map_only_covers_declared_unified_types(self):
    self.assertEqual(
        inventory.split_sibling_map(['compute.googleapis.com/Address']), {
            'compute.googleapis.com/GlobalAddress':
                'compute.googleapis.com/Address'
        })
    # Nothing declared, nothing swept: the table never widens a sweep on
    # its own.
    self.assertEqual(
        inventory.split_sibling_map(['storage.googleapis.com/Bucket']), {})

  def test_explicitly_declared_sibling_is_not_remapped(self):
    """An operator who names the list-surface type wants it accounted as
    itself; remapping would make their per-declared-type yield read 0."""
    self.assertEqual(
        inventory.split_sibling_map([
            'compute.googleapis.com/Address',
            'compute.googleapis.com/GlobalAddress',
        ]), {})

  def test_global_address_enters_the_denominator(self):
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      entries, _, _ = self._collect(self._list_handler(calls))
    keys = {e['key'] for e in entries}
    self.assertIn(self._addr(self._GLOBAL, '')['name'], keys)
    self.assertIn(self._addr(self._REGIONAL, '')['name'], keys)

  def test_sibling_rides_along_in_the_existing_call(self):
    """The fix must cost zero extra API calls: `asset list` takes a
    comma-separated --asset-types."""
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      self._collect(self._list_handler(calls))
    sweeps = [c for c in calls if '--content-type=resource' in c]
    self.assertEqual(len(sweeps), 1, calls)
    self.assertIn('compute.googleapis.com/Address', sweeps[0])
    self.assertIn('compute.googleapis.com/GlobalAddress', sweeps[0])

  def test_sibling_is_accounted_under_the_declared_type(self):
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      entries, _, _ = self._collect(self._list_handler(calls))
    glob = [
        e for e in entries if e['key'].endswith('global/addresses/psc-endpoint')
    ][0]
    self.assertEqual(glob['asset_type'], 'compute.googleapis.com/Address')
    # ...but the list-surface type is preserved, not laundered.
    self.assertEqual(glob['cai_list_type'],
                     'compute.googleapis.com/GlobalAddress')

  def test_sibling_survives_the_level_filter(self):
    """apply_level_filter() keys off asset_type. A sibling left under its
    own type would match no manifest entry and be filtered by the
    permissive default instead of by the operator's `levels`."""
    manifest = {
        'scopes': [{
            'root':
                'projects/my-prj',
            'types': [{
                'type': 'compute.googleapis.com/Address',
                'levels': ['project']
            }]
        }],
    }
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      entries, _, _ = self._collect(self._list_handler(calls), manifest)
    self.assertEqual(len(entries), 2)
    self.assertTrue(all(e['level'] == 'project' for e in entries))

  def test_split_sweep_is_announced_and_stamped(self):
    calls = []
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      self._collect(self._list_handler(calls))
    err = buf.getvalue()
    self.assertIn('split by scope', err)
    self.assertIn('compute.googleapis.com/GlobalAddress', err)
    self.assertIn('--verify-search-parity', err)
    self.assertEqual(len(inventory.SPLIT_TYPE_SWEEPS), 1)
    self.assertEqual(
        inventory.SPLIT_TYPE_SWEEPS[0], {
            'declared_type': 'compute.googleapis.com/Address',
            'cai_list_type': 'compute.googleapis.com/GlobalAddress',
            'scope': 'projects/my-prj',
            'swept_count': 1,
        })
    # Swept == kept here, so no exclusion note.
    self.assertIn('1 swept from', err)
    self.assertIn('1 in the denominator', err)
    self.assertNotIn('excluded by scope/level/deleted', err)

  def test_notice_reconciles_swept_against_denominator(self):
    """Live-run finding (validation round 2): three siblings swept
    org-wide, one dropped by the manifest's subtree filter — and the
    NOTICE claimed all swept entries were IN the denominator. The
    reader had to reconcile 3 against 2 by hand. The NOTICE must do
    that subtraction itself."""
    out_of_scope = {
        'name': ('//compute.googleapis.com/projects/other-prj/'
                 'global/addresses/psc-elsewhere'),
        'assetType': 'compute.googleapis.com/GlobalAddress',
        'ancestors': ['projects/999', 'organizations/1'],
    }

    def handler(cmd, **kwargs):
      joined = ' '.join(cmd)
      resolved = self._resolve_project(joined)
      if resolved is not None:
        return resolved
      if '--content-type=resource' in joined and 'Address' in joined:
        return [
            self._addr(self._REGIONAL, 'compute.googleapis.com/Address'),
            self._addr(self._GLOBAL, 'compute.googleapis.com/GlobalAddress'),
            out_of_scope,
        ]
      return []

    manifest = {
        'scopes': [{
            'root':
                'organizations/1',
            'include': ['projects/111'],
            'types': [{
                'type': 'compute.googleapis.com/Address',
                'levels': ['project']
            }]
        }],
    }
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      entries, _, _ = self._collect(handler, manifest)
    err = buf.getvalue()
    keys = {e['key'] for e in entries}
    self.assertNotIn(out_of_scope['name'], keys)
    # Raw sweep is stamped raw...
    self.assertEqual(inventory.SPLIT_TYPE_SWEEPS[0]['swept_count'], 2)
    # ...and the NOTICE reconciles it against what actually survived.
    self.assertIn('2 swept from', err)
    self.assertIn('1 in the denominator', err)
    self.assertIn('(1 excluded by scope/level/deleted filters)', err)

  def test_no_parity_call_unless_asked(self):
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      self._collect(self._list_handler(calls))
    self.assertFalse([c for c in calls if 'search-all-resources' in c])
    self.assertEqual(inventory.SPLIT_PARITY_FINDINGS, [])

  def test_parity_probe_is_clean_when_the_table_is_current(self):
    calls = []
    with contextlib.redirect_stderr(io.StringIO()):
      self._collect(self._list_handler(calls), verify_search_parity=True)
    probes = [c for c in calls if 'search-all-resources' in c]
    self.assertEqual(len(probes), 1, calls)
    # Bounded cost: the probe asks only for declared SPLIT types.
    self.assertIn('--asset-types=compute.googleapis.com/Address', probes[0])
    self.assertEqual(len(inventory.SPLIT_PARITY_FINDINGS), 1)
    self.assertEqual(inventory.SPLIT_PARITY_FINDINGS[0]['only_in_search'], [])

  def test_parity_probe_fails_loud_on_a_stale_table(self):
    """The regression the whole table is exposed to: CAI adds a split
    this frozen snapshot does not know about."""
    unknown = ('//compute.googleapis.com/projects/my-prj/'
               'global/addresses/some-future-split')

    def handler(cmd, **kwargs):
      joined = ' '.join(cmd)
      resolved = self._resolve_project(joined)
      if resolved is not None:
        return resolved
      if 'search-all-resources' in joined:
        return [{
            'name': self._addr(self._REGIONAL, '')['name']
        }, {
            'name': unknown
        }]
      if '--content-type=resource' in joined and 'Address' in joined:
        return [self._addr(self._REGIONAL, 'compute.googleapis.com/Address')]
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        self._collect(handler, verify_search_parity=True)
    self.assertEqual(ctx.exception.code, 3)
    err = buf.getvalue()
    self.assertIn('search', err)
    self.assertIn(unknown, err)
    self.assertIn('CAI_SPLIT_TYPES', err)

  def test_retired_sibling_type_is_reported_not_fatal(self):
    """A sibling is tool-supplied, not operator-declared. CAI retiring a
    split type is the convergence the table is waiting for, so it must
    not fail the operator's run — but a stale frozen table is still a
    fact about the denominator."""
    err_text = ('command failed: gcloud --quiet asset list\n'
                'ERROR: (gcloud.asset.list) INVALID_ARGUMENT: No '
                'supported asset type matches: '
                'compute.googleapis.com/GlobalAddress.')

    def handler(cmd, **kwargs):
      joined = ' '.join(cmd)
      resolved = self._resolve_project(joined)
      if resolved is not None:
        return resolved
      if kwargs.get('ignore_errors'):
        return []
      if 'GlobalAddress' in joined:
        raise SystemExit(err_text)
      if '--content-type=resource' in joined and 'Address' in joined:
        return [self._addr(self._REGIONAL, 'compute.googleapis.com/Address')]
      return []

    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
      entries, _, _ = self._collect(handler)
    self.assertEqual(len(entries), 1)
    self.assertEqual(inventory.UNSUPPORTED_CAI_TYPES, [])
    self.assertTrue(
        any('CAI_SPLIT_TYPES may be stale' in m
            for m in inventory.SUPPRESSED_SWEEPS), inventory.SUPPRESSED_SWEEPS)

  def test_table_pairs_are_distinct_and_well_formed(self):
    for unified, siblings in inventory.CAI_SPLIT_TYPES.items():
      self.assertIsInstance(siblings, tuple, unified)
      self.assertTrue(siblings, unified)
      for s in siblings:
        self.assertNotEqual(s, unified)
        self.assertNotIn(s, inventory.CAI_SPLIT_TYPES,
                         f'{s} is both a unified type and a sibling')


class TestAddressMap(unittest.TestCase):
  """The fielded subset of the cookbook, and the checks that keep it honest.

  These tests exist because the duplication they catch actually shipped:
  three families were documented twice in `mapping-cookbook.md` because
  nothing could see it, and the two copies disagreed.
  """

  def _entry(self, **kw):
    base = {
        'resource': 'Thing',
        'module': 'modules/thing',
        'address': 'module.<instance>.google_thing.default[0]',
        'import_id': 'projects/<project_id>/things/<name>',
    }
    base.update(kw)
    return base

  def test_shipped_map_validates(self):
    self.assertEqual(address_map.validate(address_map.load()), [])

  def test_the_data_is_not_frozen_but_the_linter_is(self):
    """Human-owned map data must not need gate ceremony to edit; the
    executable that reads it is still tamper-evident like everything
    else shipped in scripts/."""
    self.assertNotIn('address-map.yaml', integrity.FROZEN_FILES)
    self.assertIn('address_map.py', integrity.FROZEN_FILES)
    self.assertFalse(
        os.path.exists(
            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts',
                         'address-map.yaml')),
        'the map belongs in references/, outside the frozen scripts dir')

  def test_the_gates_do_not_consume_the_address_map(self):
    """An advisory linter must never become a hidden precondition for a
    gate verdict."""
    scripts = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                           'scripts')
    for name in ('coverage.py', 'verify_plan.py'):
      with open(os.path.join(scripts, name), encoding='utf-8') as f:
        body = f.read()
      self.assertNotIn('address_map', body, name)
      self.assertNotIn('address-map', body, name)

  def test_shipped_cookbook_has_no_duplicate_module_sections(self):
    self.assertEqual(address_map.lint_cookbook(), [])

  def test_shipped_cookbook_table_is_in_sync(self):
    self.assertFalse(
        address_map.render_cookbook(address_map.load(), check=True),
        'generated table is stale — run --render-cookbook')

  def test_duplicate_address_is_rejected(self):
    """Two entries claiming one address is the duplication that shipped."""
    entries = {'a': self._entry(), 'b': self._entry(module='modules/other')}
    errors = address_map.validate(entries)
    self.assertTrue(any('duplicate address' in e for e in errors), errors)

  def test_shared_asset_type_across_modules_requires_disambiguation(self):
    """The live case: net-cloudnat and net-vpn-ha both make a Router."""
    entries = {
        'nat':
            self._entry(address='module.<a>.google_compute_router.router[0]',
                        module='modules/net-cloudnat',
                        asset_type='compute.googleapis.com/Router'),
        'vpn':
            self._entry(address='module.<b>.google_compute_router.router[0]',
                        module='modules/net-vpn-ha',
                        asset_type='compute.googleapis.com/Router'),
    }
    errors = address_map.validate(entries)
    self.assertEqual(len(errors), 2, errors)
    self.assertTrue(all('disambiguation' in e for e in errors), errors)

    for entry in entries.values():
      entry['disambiguation'] = 'decided from the live router attachments'
    self.assertEqual(address_map.validate(entries), [])

  def test_same_asset_type_one_module_needs_no_disambiguation(self):
    entries = {
        'a':
            self._entry(address='module.<a>.google_compute_route.ip["<k>"]',
                        asset_type='compute.googleapis.com/Route'),
        'b':
            self._entry(address='module.<a>.google_compute_route.ilb["<k>"]',
                        asset_type='compute.googleapis.com/Route'),
    }
    self.assertEqual(address_map.validate(entries), [])

  def test_verified_must_be_false_or_a_round(self):
    self.assertEqual(address_map.validate({'a': self._entry(verified='r19')}),
                     [])
    self.assertEqual(address_map.validate({'a': self._entry(verified=False)}),
                     [])
    for bad in ('yes', 'round 19', 'r', True):
      errors = address_map.validate({'a': self._entry(verified=bad)})
      self.assertTrue(any('verified' in e for e in errors), (bad, errors))

  def test_multi_line_note_is_rejected(self):
    """Reasoning belongs in the cookbook prose, not smuggled into YAML."""
    entries = {'a': self._entry(note='first line\nsecond line')}
    errors = address_map.validate(entries)
    self.assertTrue(any('single line' in e for e in errors), errors)

  def test_missing_required_field_is_rejected(self):
    entry = self._entry()
    del entry['import_id']
    errors = address_map.validate({'a': entry})
    self.assertTrue(any('import_id' in e for e in errors), errors)

  def test_unknown_key_is_rejected(self):
    errors = address_map.validate({'a': self._entry(verified_round='r1')})
    self.assertTrue(any('unknown keys' in e for e in errors), errors)

  def test_cookbook_lint_flags_a_repeated_module_section(self):
    body = ('### DNS zones (`modules/dns`)\n\n- a\n\n'
            '### Cloud DNS (`modules/dns`)\n\n- b\n')
    with tempfile.TemporaryDirectory() as t:
      path = os.path.join(t, 'cookbook.md')
      with open(path, 'w', encoding='utf-8') as f:
        f.write(body)
      errors = address_map.lint_cookbook(path)
    self.assertEqual(len(errors), 1, errors)
    self.assertIn('modules/dns', errors[0])

  def test_cookbook_lint_accepts_distinct_modules(self):
    body = ('### A (`modules/dns`)\n\n- a\n\n'
            '### B (`modules/net-vpc`)\n\n- b\n')
    with tempfile.TemporaryDirectory() as t:
      path = os.path.join(t, 'cookbook.md')
      with open(path, 'w', encoding='utf-8') as f:
        f.write(body)
      self.assertEqual(address_map.lint_cookbook(path), [])

  def test_workspace_check_matches_across_placeholders(self):
    """Instance names are per-engagement, so only the skeleton compares."""
    entries = {
        'a': self._entry(address='module.<instance>.google_thing.default[0]'),
    }
    tf = ('import {\n'
          '  to = module.thing_a.google_thing.default[0]\n'
          '  id = "projects/p/things/t"\n'
          '}\n')
    with tempfile.TemporaryDirectory() as t:
      with open(os.path.join(t, 'main.tf'), 'w', encoding='utf-8') as f:
        f.write(tf)
      targets, unknown = address_map.check_workspace(entries, t)
    self.assertEqual(len(targets), 1)
    self.assertEqual(unknown, [])

  def test_workspace_check_reports_unknown_without_failing(self):
    """An unmapped type is the normal case per SKILL.md, never an error."""
    entries = {'a': self._entry()}
    tf = ('import {\n'
          '  to = google_unmapped_thing.raw\n'
          '  id = "whatever"\n'
          '}\n')
    with tempfile.TemporaryDirectory() as t:
      with open(os.path.join(t, 'main.tf'), 'w', encoding='utf-8') as f:
        f.write(tf)
      targets, unknown = address_map.check_workspace(entries, t)
      self.assertEqual(len(unknown), 1)
      # Advisory: the CLI surface must still exit 0.
      buf = io.StringIO()
      with contextlib.redirect_stdout(buf):
        rc = address_map.main(['--check-workspace', t])
    self.assertEqual(rc, 0)
    self.assertIn('advisory only', buf.getvalue())

  def test_placeholder_wildcard_does_not_cross_address_segments(self):
    """`<instance>` must not swallow a dot and match a different resource."""
    entries = {
        'a': self._entry(address='module.<instance>.google_thing.default[0]'),
    }
    tf = ('import {\n'
          '  to = module.a.google_other.default[0]\n'
          '  id = "x"\n'
          '}\n')
    with tempfile.TemporaryDirectory() as t:
      with open(os.path.join(t, 'main.tf'), 'w', encoding='utf-8') as f:
        f.write(tf)
      _, unknown = address_map.check_workspace(entries, t)
    self.assertEqual(len(unknown), 1)

  def test_workspace_check_ignores_dot_terraform_moved_and_comments(self):
    entries = {
        'a':
            self._entry(address='module.<instance>.google_thing.default[0]'),
        'b':
            self._entry(
                address=
                'module.org.google_org_policy_policy.default["<constraint>"]'),
    }
    tf = (
        'moved {\n'
        '  from = google_thing.old\n'
        '  to   = google_thing.new\n'
        '}\n'
        'resource "google_thing" "x" {\n'
        '  to = "not-an-import"\n'
        '}\n'
        'import {\n'
        '  to = module.org.google_org_policy_policy.default["iam.disableServiceAccountKeyCreation"] # trailing comment\n'
        '  id = "organizations/111/policies/iam.disableServiceAccountKeyCreation"\n'
        '}\n')
    with tempfile.TemporaryDirectory() as t:
      with open(os.path.join(t, 'main.tf'), 'w', encoding='utf-8') as f:
        f.write(tf)
      dot_tf = os.path.join(t, '.terraform', 'modules', 'm')
      os.makedirs(dot_tf)
      with open(os.path.join(dot_tf, 'mod.tf'), 'w', encoding='utf-8') as f:
        f.write('import {\n  to = google_unmapped_vendor.x\n  id = "1"\n}\n')
      targets, unknown = address_map.check_workspace(entries, t)
    self.assertEqual(len(targets), 1)
    self.assertEqual(
        targets[0][2],
        'module.org.google_org_policy_policy.default["iam.disableServiceAccountKeyCreation"]',
    )
    self.assertEqual(unknown, [])


class TestHardeningRegressions(unittest.TestCase):
  """Regression tests for script correctness, security, and edge cases."""

  def test_org_policy_custom_constraints_prefix_stripped_consistently(self):
    legacy = [{
        'assetType': 'cloudresourcemanager.googleapis.com/Organization',
        'name': '//cloudresourcemanager.googleapis.com/organizations/111',
        'ancestors': ['organizations/111'],
        'orgPolicy': [{
            'constraint': 'customConstraints/custom.exampleRule'
        }],
    }]
    res = [{
        'assetType':
            'orgpolicy.googleapis.com/Policy',
        'name':
            '//orgpolicy.googleapis.com/organizations/111/policies/custom.exampleRule',
    }]
    svc = [{'constraint': 'customConstraints/custom.exampleRule'}]
    k_legacy = inventory._normalize_org_policies(legacy)[0]['key']
    k_res = inventory._normalize_org_policies_from_resources(res)[0]['key']
    k_svc = inventory._normalize_org_policies_from_service(
        svc, container='organizations/111')[0]['key']
    self.assertEqual(k_legacy, k_res)
    self.assertEqual(k_svc, k_res)

  def test_soft_deleted_iam_role_filtered_by_default_and_retained_with_flag(
      self):
    active_role = {
        'assetType': 'iam.googleapis.com/Role',
        'name': '//iam.googleapis.com/organizations/111/roles/activeRole',
        'ancestors': ['organizations/111'],
        'resource': {
            'data': {
                'deleted': False
            }
        },
    }
    deleted_role = {
        'assetType': 'iam.googleapis.com/Role',
        'name': '//iam.googleapis.com/organizations/111/roles/deletedRole',
        'ancestors': ['organizations/111'],
        'resource': {
            'data': {
                'deleted': True
            }
        },
    }
    manifest = {
        'scopes': [{
            'root':
                'organizations/111',
            'types': [{
                'type': 'iam.googleapis.com/Role',
                'levels': ['organization']
            }],
        }]
    }
    with mock.patch.object(inventory, 'run_gcloud_json',
                           return_value=[active_role, deleted_role]):
      entries, reg, _ = inventory.collect(manifest, include_deleted=False)
      self.assertEqual([e['key'] for e in entries], [active_role['name']])
      self.assertEqual(reg.deleted_roles, {deleted_role['name']})
      entries_all, _, _ = inventory.collect(manifest, include_deleted=True)
      self.assertEqual(len(entries_all), 2)
      survey_entries = inventory.survey('organizations/111',
                                        include_deleted=False)
      self.assertEqual([e['key'] for e in survey_entries],
                       [active_role['name']])

  def test_validate_native_spec_blocks_mutating_verbs_and_forbidden_flags(self):
    # Mutating verb masked by trailing `list` must fail.
    with self.assertRaises(SystemExit):
      inventory.validate_native_spec(
          'x/Y', {
              'command': ['compute', 'instances', 'delete', 'list'],
              'key': '{item.name}',
          })
    # Space-separated flag value after read verb must pass.
    inventory.validate_native_spec(
        'x/Y', {
            'command': ['iam', 'policies', 'list', '--kind', 'denypolicies'],
            'key': '{item.name}',
        })
    # Boolean flag before a space-separated value flag must pass.
    inventory.validate_native_spec(
        'x/Y', {
            'command': [
                'iam', 'policies', 'list', '--show-deleted', '--kind',
                'denypolicies'
            ],
            'key': '{item.name}',
        })
    # Boolean flag or `--` cannot mask a trailing mutating verb or positional.
    for bad_cmd in (
        ['iam', 'policies', 'list', '--show-deleted', 'delete'],
        ['iam', 'policies', 'list', '--', 'delete'],
        ['iam', 'policies', 'list', '--', 'extra'],
    ):
      with self.assertRaises(SystemExit):
        inventory.validate_native_spec('x/Y', {
            'command': bad_cmd,
            'key': '{item.name}',
        })
    # Newly forbidden flags in command must fail.
    for flag in ('--flags-file=/tmp/f.yaml', '--account=a@example.com',
                 '--configuration=alt'):
      with self.assertRaises(SystemExit):
        inventory.validate_native_spec('x/Y', {
            'command': ['logging', 'sinks', 'list', flag],
            'key': '{item.name}',
        })
    # Forbidden flags and impersonation in container_arg must fail.
    for carg in ('--filter=name:{container}',
                 '--impersonate-service-account={container_id}'):
      with self.assertRaises(SystemExit):
        inventory.validate_native_spec(
            'x/Y', {
                'command': ['logging', 'sinks', 'list'],
                'container_arg': carg,
                'key': '{item.name}',
            })

  def test_org_policy_collect_excludes_deleted_containers_and_children(self):
    deleted_folder = {
        'assetType': 'cloudresourcemanager.googleapis.com/Folder',
        'name': '//cloudresourcemanager.googleapis.com/folders/222',
        'ancestors': ['folders/222', 'organizations/111'],
        'resource': {
            'data': {
                'lifecycleState': 'DELETE_REQUESTED'
            }
        },
    }
    child_project = {
        'assetType': 'cloudresourcemanager.googleapis.com/Project',
        'name': '//cloudresourcemanager.googleapis.com/projects/333',
        'ancestors': ['projects/333', 'folders/222', 'organizations/111'],
        'resource': {
            'data': {
                'projectId': 'child-proj',
                'projectNumber': '333',
                'lifecycleState': 'ACTIVE',
            }
        },
    }
    pol_on_deleted = {
        'assetType':
            'cloudresourcemanager.googleapis.com/Project',
        'name':
            '//cloudresourcemanager.googleapis.com/projects/333',
        'ancestors': ['projects/333', 'folders/222', 'organizations/111'],
        'orgPolicy': [{
            'constraint': 'constraints/iam.disableServiceAccountKeyCreation'
        }],
    }
    manifest = {
        'scopes': [{
            'root': 'organizations/111',
            'types': [{
                'type': 'org-policy',
                'levels': ['folder', 'project']
            }],
        }]
    }

    def fake_gcloud(args):
      if '--asset-types=cloudresourcemanager.googleapis.com/Folder,cloudresourcemanager.googleapis.com/Project' in args:
        return [deleted_folder, child_project]
      if '--content-type=org-policy' in args:
        return [pol_on_deleted]
      return []

    with mock.patch.object(inventory, 'run_gcloud_json',
                           side_effect=fake_gcloud), \
         mock.patch.object(inventory, 'run_json', return_value=[]):
      entries, _, _ = inventory.collect(manifest, include_deleted=False)
    self.assertEqual(entries, [])

  def test_inventory_cli_missing_or_malformed_manifest_exits_1(self):
    buf = io.StringIO()
    with mock.patch.object(
        sys, 'argv',
        ['inventory.py', 'collect', '--manifest', '/nonexistent/m.yaml'
        ]), contextlib.redirect_stderr(buf):
      with self.assertRaises(SystemExit) as ctx:
        inventory.main()
    self.assertEqual(ctx.exception.code, 1)
    self.assertIn('ERROR:', buf.getvalue())
    with tempfile.NamedTemporaryFile('w', suffix='.yaml', delete=False) as f:
      f.write(':\n  - [bad\n')
      bad_path = f.name
    try:
      buf = io.StringIO()
      with mock.patch.object(
          sys, 'argv', ['inventory.py', 'collect', '--manifest', bad_path
                       ]), contextlib.redirect_stderr(buf):
        with self.assertRaises(SystemExit) as ctx:
          inventory.main()
      self.assertEqual(ctx.exception.code, 1)
      self.assertIn('ERROR:', buf.getvalue())
    finally:
      os.unlink(bad_path)

  def test_coverage_strips_block_comments_tracks_braces_and_prunes_dot_terraform(
      self):
    tf = ('/*\n'
          'import {\n'
          '  to = google_folder.commented_out\n'
          '  id = "folders/999"\n'
          '}\n'
          '*/\n'
          'import_var = {\n'
          '  to = google_folder.not_an_import\n'
          '}\n'
          'import {\n'
          '  for_each = {\n'
          '    to = "nested-key"\n'
          '  }\n'
          '  to = module.folders.google_folder.this /* inline */\n'
          '  id = "folders/123"\n'
          '}\n')
    with tempfile.TemporaryDirectory() as t:
      with open(os.path.join(t, 'imports.tf'), 'w', encoding='utf-8') as f:
        f.write(tf)
      dot_tf = os.path.join(t, '.terraform', 'modules', 'm')
      os.makedirs(dot_tf)
      with open(os.path.join(dot_tf, 'mod.tf'), 'w', encoding='utf-8') as f:
        f.write(
            'import {\n  to = google_folder.vendor\n  id = "folders/0"\n}\n')
      blocks = coverage.parse_import_blocks(t)
    self.assertEqual(blocks,
                     {'module.folders.google_folder.this': 'folders/123'})

  def test_coverage_waivers_null_and_missing_file(self):
    with tempfile.TemporaryDirectory() as t:
      inv_path = os.path.join(t, 'inv.json')
      with open(inv_path, 'w', encoding='utf-8') as f:
        json.dump([{
            'key': 'k1',
            'asset_type': 't',
            'level': 'organization'
        }], f)
      with open(os.path.join(t, 'main.tf'), 'w', encoding='utf-8') as f:
        f.write('import {\n  to = google_folder.a\n  id = "folders/1"\n}\n')
      with open(os.path.join(t, 'coverage-map.yaml'), 'w',
                encoding='utf-8') as f:
        yaml.safe_dump({'k1': ['google_folder.a']}, f)
      # Missing --waivers file exits 1 cleanly.
      code, _, err = _run_main(coverage, [
          '--inventory', inv_path, '--workspace', t, '--waivers',
          os.path.join(t, 'does-not-exist.yaml')
      ])
      self.assertEqual(code, 1)
      self.assertIn('waivers file not found', err)
      # `waivers: null` does not crash.
      w_path = os.path.join(t, 'waivers.yaml')
      with open(w_path, 'w', encoding='utf-8') as f:
        f.write('waivers:\n')
      code, out, _ = _run_main(
          coverage,
          ['--inventory', inv_path, '--workspace', t, '--waivers', w_path])
      self.assertEqual(code, 0)
      self.assertIn('RECONCILED', out)

  def test_verify_plan_unchanged_empty_unknown_block_not_false_residual(self):
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    rc = _rc(
        'google_compute_instance',
        ['update'],
        before={
            'terraform_labels': {},
            'labels': {},
            'effective_labels': {
                'goog-managed': 'true'
            },
            'network_interface': [{
                'network': 'default'
            }],
        },
        after={
            'terraform_labels': {
                'goog-managed': 'true'
            },
            'labels': {},
            'effective_labels': {
                'goog-managed': 'true'
            },
            'network_interface': [{
                'network': 'default'
            }],
        },
        unknown={'network_interface': [{}]},
    )
    verdict, detail = verify_plan.classify(rc, rules)
    self.assertEqual(verdict, 'benign')
    self.assertEqual(detail['paths'], ['terraform_labels'])

  def test_verify_plan_kms_and_live_labels_benign_rules(self):
    rules = verify_plan.load_rules(verify_plan.DEFAULT_RULES)
    kms_benign = _rc('google_kms_crypto_key', ['update'],
                     before={'skip_initial_version_creation': None},
                     after={'skip_initial_version_creation': False})
    self.assertEqual(verify_plan.classify(kms_benign, rules)[0], 'benign')
    kms_real = _rc('google_kms_crypto_key', ['update'],
                   before={'skip_initial_version_creation': None},
                   after={'skip_initial_version_creation': True})
    self.assertEqual(verify_plan.classify(kms_real, rules)[0], 'residual')

    live_labels = _rc(
        'google_storage_bucket',
        ['update'],
        before={
            'labels': {},
            'terraform_labels': {},
            'effective_labels': {
                'env': 'prod'
            },
        },
        after={
            'labels': {
                'env': 'prod'
            },
            'terraform_labels': {
                'env': 'prod'
            },
            'effective_labels': {
                'env': 'prod'
            },
        },
    )
    self.assertEqual(verify_plan.classify(live_labels, rules)[0], 'benign')

  def test_verify_plan_missing_file_bad_changes_and_symlink_rules(self):
    code, _, err = _run_main(verify_plan, ['/nonexistent/plan.json'])
    self.assertEqual(code, 1)
    self.assertIn('ERROR:', err)
    bad_plan = json.dumps({'format_version': '1.2', 'resource_changes': 'nope'})
    code, _, err = _run_main(verify_plan, [], stdin_text=bad_plan)
    self.assertEqual(code, 1)
    self.assertIn('resource_changes', err)
    with tempfile.TemporaryDirectory() as t:
      link = os.path.join(t, 'rules-link.yaml')
      os.symlink(verify_plan.DEFAULT_RULES, link)
      code, out, _ = _run_main(verify_plan, ['--rules', link],
                               stdin_text=_plan_json([_CLEAN_IMPORT_RC]))
      self.assertEqual(code, 0)
      self.assertNotIn('ADVISORY ONLY', out)

  def test_manifest_from_state_managed_folder_removed_and_new_types_mapped(
      self):
    self.assertNotIn('google_storage_managed_folder',
                     manifest_from_state.TF_TYPE_MAP)
    self.assertEqual(
        manifest_from_state.TF_TYPE_MAP['google_compute_address'],
        ('compute.googleapis.com/Address', 'project', {}),
    )
    self.assertEqual(
        manifest_from_state.TF_TYPE_MAP['google_project_iam_policy'],
        ('iam', 'project', {}),
    )
    self.assertEqual(
        manifest_from_state.TF_TYPE_MAP['google_storage_bucket_iam_policy'],
        ('storage.googleapis.com/Bucket', 'project', {
            'iam': True
        }),
    )


class TestSnapshotAndRestApi(unittest.TestCase):
  """Tests always-persisted snapshot sidecar and direct GCP REST API helper."""

  def setUp(self):
    inventory.API_CALLS.clear()
    inventory.SWEEP_FAILURES.clear()
    inventory.SUPPRESSED_SWEEPS.clear()
    inventory._REST_AUTH.reset()

  def tearDown(self):
    inventory.API_CALLS.clear()
    inventory.SWEEP_FAILURES.clear()
    inventory.SUPPRESSED_SWEEPS.clear()
    inventory._REST_AUTH.reset()

  def test_default_snapshot_path_derivation(self):
    self.assertEqual(
        inventory._default_snapshot_path('/tmp/run/inventory.json'),
        '/tmp/run/snapshot.json',
    )
    self.assertEqual(
        inventory._default_snapshot_path('inventory.json'),
        'snapshot.json',
    )
    self.assertEqual(
        inventory._default_snapshot_path('/tmp/run/i01.json'),
        '/tmp/run/i01-snapshot.json',
    )
    self.assertIsNone(inventory._default_snapshot_path('-'))
    self.assertIsNone(inventory._default_snapshot_path(os.devnull))
    self.assertEqual(
        inventory._default_snapshot_path('-', '/tmp/custom.json'),
        '/tmp/custom.json',
    )

  def test_collect_persists_snapshot_with_richest_org_policy_and_pam_strip(
      self):
    folder = {
        'assetType': 'cloudresourcemanager.googleapis.com/Folder',
        'name': '//cloudresourcemanager.googleapis.com/folders/10',
        'ancestors': ['folders/10', 'organizations/1'],
        'resource': {
            'data': {
                'displayName': 'Team A',
                'parent': 'organizations/1',
            }
        },
    }
    org_iam = {
        'assetType': 'cloudresourcemanager.googleapis.com/Organization',
        'name': '//cloudresourcemanager.googleapis.com/organizations/1',
        'ancestors': ['organizations/1'],
        'iamPolicy': {
            'bindings': [
                {
                    'role': 'roles/viewer',
                    'members': ['group:admins@example.com'],
                },
                {
                    'role': 'roles/editor',
                    'members': ['user:temp@example.com'],
                    'condition': {
                        'title':
                            'PAM grant',
                        'expression':
                            'request.time < timestamp("2099-01-01T00:00:00Z")',
                    },
                },
            ]
        },
    }
    pam_grant = {
        'assetType': 'privilegedaccessmanager.googleapis.com/Grant',
        'name': '//privilegedaccessmanager.googleapis.com/organizations/1/'
                'locations/global/entitlements/e1/grants/g1',
        'resource': {
            'data': {
                'state': 'ACTIVE',
                'requester': 'temp@example.com',
                'privilegedAccess': {
                    'gcpIamAccess': {
                        'resource': '//cloudresourcemanager.googleapis.com/'
                                    'organizations/1',
                        'roleBindings': [{
                            'role': 'roles/editor'
                        }],
                    }
                },
            }
        },
    }
    cai_v1_pol = {
        'assetType':
            'cloudresourcemanager.googleapis.com/Organization',
        'name':
            '//cloudresourcemanager.googleapis.com/organizations/1',
        'ancestors': ['organizations/1'],
        'orgPolicy': [{
            'constraint': 'constraints/compute.disableSerialPortAccess',
            'booleanPolicy': {
                'enforced': True
            },
        }],
    }
    cai_v2_pol = {
        'assetType': 'orgpolicy.googleapis.com/Policy',
        'name': '//orgpolicy.googleapis.com/organizations/1/policies/'
                'compute.disableSerialPortAccess',
        'ancestors': ['organizations/1'],
        'resource': {
            'data': {
                'name': 'organizations/1/policies/'
                        'compute.disableSerialPortAccess',
                'spec': {
                    'rules': [{
                        'enforce': True
                    }]
                },
            }
        },
    }
    rest_v2_pols = [
        {
            'name': 'organizations/1/policies/compute.disableSerialPortAccess',
            'spec': {
                'rules': [{
                    'enforce': True
                }]
            },
            'dryRunSpec': {
                'rules': [{
                    'enforce': False
                }]
            },
        },
        {
            'name':
                'organizations/1/policies/iam.disableServiceAccountKeyCreation',
            'dryRunSpec': {
                'rules': [{
                    'enforce': True
                }]
            },
        },
    ]

    def fake_gcloud(args):
      if '--content-type=iam-policy' in args:
        return [org_iam]
      if f'--asset-types={inventory.PAM_GRANT_TYPE}' in args:
        return [pam_grant]
      if '--content-type=org-policy' in args:
        return [cai_v1_pol]
      if '--asset-types=orgpolicy.googleapis.com/Policy' in args:
        return [cai_v2_pol]
      return [folder]

    manifest = {
        'scopes': [{
            'name':
                'org',
            'root':
                'organizations/1',
            'levels': ['organization'],
            'types': [
                {
                    'type': 'cloudresourcemanager.googleapis.com/Folder',
                    'levels': ['organization']
                },
                {
                    'type': 'iam',
                    'levels': ['organization']
                },
                {
                    'type': 'org-policy',
                    'levels': ['organization']
                },
            ],
        }]
    }
    snap = {}
    with mock.patch.object(inventory, 'run_gcloud_json',
                           side_effect=fake_gcloud), \
         mock.patch.object(inventory, 'rest_get_json',
                           return_value=rest_v2_pols):
      with contextlib.redirect_stderr(io.StringIO()):
        entries, _, _ = inventory.collect(manifest, snapshot_out=snap)

    self.assertEqual(set(snap), {e['key'] for e in entries})
    # Folder keeps its CAI payload.
    f_key = '//cloudresourcemanager.googleapis.com/folders/10'
    self.assertEqual(snap[f_key]['resource']['data']['displayName'], 'Team A')
    # IAM snapshot has PAM grant binding stripped.
    iam_key = '//cloudresourcemanager.googleapis.com/organizations/1#iam'
    self.assertEqual(
        [b['role'] for b in snap[iam_key]['iamPolicy']['bindings']],
        ['roles/viewer'],
    )
    # Org policy merges dryRunSpec from REST v2 into CAI v2 envelope.
    p1 = ('//cloudresourcemanager.googleapis.com/organizations/1'
          '#org-policy/compute.disableSerialPortAccess')
    self.assertEqual(snap[p1]['assetType'], 'orgpolicy.googleapis.com/Policy')
    self.assertIn('dryRunSpec', snap[p1]['resource']['data'])
    # Dry-run-only policy absent from CAI is persisted straight from REST v2.
    p2 = ('//cloudresourcemanager.googleapis.com/organizations/1'
          '#org-policy/iam.disableServiceAccountKeyCreation')
    self.assertIn('dryRunSpec', snap[p2])

  def test_cli_collect_writes_sibling_snapshot_by_default(self):
    with tempfile.TemporaryDirectory() as tmp:
      mpath = os.path.join(tmp, 'import-manifest.yaml')
      opath = os.path.join(tmp, 'inventory.json')
      spath = os.path.join(tmp, 'snapshot.json')
      with open(mpath, 'w', encoding='utf-8') as f:
        yaml.safe_dump(
            {
                'scopes': [{
                    'name':
                        's',
                    'root':
                        'organizations/1',
                    'types': [{
                        'type': 'cloudresourcemanager.googleapis.com/Folder',
                        'levels': ['organization'],
                    }],
                }]
            }, f)
      folder = {
          'assetType': 'cloudresourcemanager.googleapis.com/Folder',
          'name': '//cloudresourcemanager.googleapis.com/folders/10',
          'ancestors': ['folders/10', 'organizations/1'],
          'resource': {
              'data': {
                  'displayName': 'Team A'
              }
          },
      }
      with mock.patch.object(inventory, 'run_gcloud_json',
                             return_value=[folder]), \
           mock.patch('sys.argv', [
               'inventory.py', 'collect', '--manifest', mpath, '--out', opath
           ]):
        with contextlib.redirect_stderr(io.StringIO()):
          inventory.main()
      self.assertTrue(os.path.isfile(opath))
      self.assertTrue(os.path.isfile(spath))
      inv = json.loads(open(opath, encoding='utf-8').read())
      snap = json.loads(open(spath, encoding='utf-8').read())
      self.assertIn('snapshot', inv['_meta'])
      self.assertIn('snapshot_sha256', inv['_meta'])
      self.assertEqual(
          list(snap.keys()),
          ['//cloudresourcemanager.googleapis.com/folders/10'],
      )

  def test_rest_auth_refreshes_expired_token_and_resolves_current_project(self):
    auth = inventory._RestAuth()
    calls = []

    def fake_val(args):
      calls.append(args)
      if args == ['config', 'get-value', 'auth/impersonate_service_account']:
        return '(unset)'
      if args == ['auth', 'application-default', 'print-access-token']:
        return f'tok-{len(calls)}'
      if args == ['config', 'get-value', 'billing/quota_project']:
        return 'CURRENT_PROJECT'
      if args == ['config', 'get-value', 'core/project']:
        return 'my-quota-proj'
      return ''

    with mock.patch.object(auth, '_gcloud_value', side_effect=fake_val), \
         mock.patch.dict(os.environ, {}, clear=False):
      os.environ.pop('CLOUDSDK_AUTH_IMPERSONATE_SERVICE_ACCOUNT', None)
      os.environ.pop('GOOGLE_CLOUD_QUOTA_PROJECT', None)
      t1 = auth.get_token()
      t2 = auth.get_token()
      self.assertEqual(t1, t2)
      # Simulate token aging past REST_TOKEN_MAX_AGE -> proactive refresh.
      auth._token_fetched_at -= inventory.REST_TOKEN_MAX_AGE + 10
      t3 = auth.get_token()
      self.assertNotEqual(t1, t3)
      self.assertEqual(auth.get_quota_project(), 'my-quota-proj')

  def test_rest_get_json_paginates_and_retries_401_once(self):
    import urllib.error

    seen_tokens = []
    page_calls = {'n': 0}

    class _Resp:

      def __init__(self, body):
        self._body = json.dumps(body).encode('utf-8')

      def read(self):
        return self._body

      def __enter__(self):
        return self

      def __exit__(self, *args):
        return False

    def fake_urlopen(req, timeout=60):
      del timeout
      seen_tokens.append(req.get_header('Authorization'))
      page_calls['n'] += 1
      if page_calls['n'] == 1:
        raise urllib.error.HTTPError(req.full_url, 401, 'Unauthorized', {},
                                     io.BytesIO(b'expired'))
      if 'pageToken=p2' in req.full_url:
        return _Resp({'policies': [{'name': 'organizations/1/policies/b'}]})
      return _Resp({
          'policies': [{
              'name': 'organizations/1/policies/a'
          }],
          'nextPageToken': 'p2',
      })

    tokens = iter(['tok-expired', 'tok-fresh'])
    with mock.patch.object(inventory._REST_AUTH, 'get_token',
                           side_effect=lambda force_refresh=False: next(tokens)
                           if force_refresh or not seen_tokens else 'tok-fresh'), \
         mock.patch.object(inventory._REST_AUTH, 'get_quota_project',
                           return_value='qp-1'), \
         mock.patch('urllib.request.urlopen', side_effect=fake_urlopen):
      items = inventory.rest_get_json(
          'https://orgpolicy.googleapis.com/v2/organizations/1/policies',
          items_field='policies',
      )
    self.assertEqual(len(items), 2)
    self.assertEqual(seen_tokens[0], 'Bearer tok-expired')
    self.assertEqual(seen_tokens[1], 'Bearer tok-fresh')
    self.assertIn('GET orgpolicy.googleapis.com/v2 x1',
                  inventory.api_call_summary())
    self.assertIn('1 API call(s)', inventory.api_call_summary())

  def test_rest_get_json_suppresses_disabled_service_403(self):
    import urllib.error

    def fake_urlopen(req, timeout=60):
      del timeout
      raise urllib.error.HTTPError(
          req.full_url, 403, 'Forbidden', {},
          io.BytesIO(b'{"error":{"message":"SERVICE_DISABLED"}}'))

    with mock.patch.object(inventory._REST_AUTH, 'get_token',
                           return_value='tok'), \
         mock.patch.object(inventory._REST_AUTH, 'get_quota_project',
                           return_value='qp-1'), \
         mock.patch('urllib.request.urlopen', side_effect=fake_urlopen):
      with contextlib.redirect_stderr(io.StringIO()):
        items = inventory.rest_get_json(
            'https://orgpolicy.googleapis.com/v2/organizations/1/policies',
            items_field='policies',
            ignore_errors=True,
            allow_disabled_service=True,
        )
    self.assertEqual(items, [])
    self.assertEqual(len(inventory.SUPPRESSED_SWEEPS), 1)
    self.assertEqual(inventory.SWEEP_FAILURES, [])

  def test_validate_native_spec_rest_rules(self):
    # Valid REST enumerator passes.
    inventory.validate_native_spec(
        'iam.googleapis.com/DenyPolicy', {
            'rest': {
                'url': 'https://iam.googleapis.com/v2/policies/'
                       'cloudresourcemanager.googleapis.com%2F{container_url}/'
                       'denypolicies',
                'items_field': 'policies',
            },
            'key': '//iam.googleapis.com/{item.name}',
        })
    # Non-HTTPS, non-googleapis host, forbidden query param, missing token,
    # and declaring both command+rest must all fail closed.
    bad_specs = [
        {
            'rest': {
                'url': 'http://orgpolicy.googleapis.com/v2/{container}/policies'
            },
            'key': '{item.name}',
        },
        {
            'rest': {
                'url': 'https://evil.example.com/v2/{container}/policies'
            },
            'key': '{item.name}',
        },
        {
            'rest': {
                'url':
                    'https://orgpolicy.googleapis.com/v2/{container}/policies?filter=a'
            },
            'key': '{item.name}',
        },
        {
            'rest': {
                'url':
                    'https://orgpolicy.googleapis.com/v2/organizations/1/policies'
            },
            'key': '{item.name}',
        },
        {
            'command': ['logging', 'sinks', 'list'],
            'rest': {
                'url': 'https://logging.googleapis.com/v2/{container}/sinks'
            },
            'key': '{item.name}',
        },
    ]
    for spec in bad_specs:
      with self.assertRaises(SystemExit):
        inventory.validate_native_spec('x/Y', spec)


if __name__ == '__main__':
  unittest.main()
