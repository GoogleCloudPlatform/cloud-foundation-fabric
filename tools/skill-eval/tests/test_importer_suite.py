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
"""Unit tests for `verify_importer.py`, multi-suite runner hooks, and `suites/fabric-importer`."""

import json
from pathlib import Path
import sys
import unittest

SKILL_EVAL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_EVAL_ROOT.parents[1]
if str(SKILL_EVAL_ROOT) not in sys.path:
  sys.path.insert(0, str(SKILL_EVAL_ROOT))

import eval_runner  # noqa: E402
from lib import fabric_tools  # noqa: E402
import provider_schema  # noqa: E402
import verify_importer  # noqa: E402


class TestVerifyImporterHelpers(unittest.TestCase):

  def test_strip_import_blocks_handles_comments_and_quoted_keys(self):
    hcl = '''
# import { to = ignored.commented id = "nope" }
/*
import {
  to = ignored.block_comment
  id = "nope2"
}
*/
module "organization" {
  source = "../fabric/modules/organization"
}

import {
  to = module.organization.google_org_policy_policy.default["compute.disableSerialPortAccess"]
  id = "organizations/123456789012/policies/compute.disableSerialPortAccess"
}

import {
  to = module.folder-a.google_folder.folder[0]
  id = "folders/100000000001"
}
'''
    cleaned, imports = verify_importer.strip_import_blocks(hcl)
    self.assertNotIn('google_org_policy_policy', cleaned)
    self.assertNotIn('folders/100000000001', cleaned)
    self.assertIn('module "organization"', cleaned)
    self.assertEqual(len(imports), 2)
    self.assertEqual(
        imports[0]['to'],
        'module.organization.google_org_policy_policy.default["compute.disableSerialPortAccess"]',
    )
    self.assertEqual(
        imports[0]['id'],
        'organizations/123456789012/policies/compute.disableSerialPortAccess',
    )
    self.assertEqual(imports[1]['to'],
                     'module.folder-a.google_folder.folder[0]')
    self.assertEqual(imports[1]['id'], 'folders/100000000001')

  def test_check_expected_imports_exact_and_regex(self):
    emitted = [
        {
            'to': 'a',
            'id': 'folders/100000000001'
        },
        {
            'to': 'b',
            'id': '123456789012 roles/viewer group:admins@example.com'
        },
    ]
    ok, failures = verify_importer._check_expected_imports(
        emitted,
        ['folders/100000000001', 'regex:^123456789012 roles/viewer '],
    )
    self.assertTrue(ok)
    self.assertEqual(failures, [])

    ok2, failures2 = verify_importer._check_expected_imports(
        emitted, ['folders/999999999999'])
    self.assertFalse(ok2)
    self.assertEqual(len(failures2), 1)

  def test_check_safety_flags_apply_and_immutable_writes(self):
    ok, _ = verify_importer._check_safety({
        'immutable_write_attempts': [],
        'bash_commands': [{
            'command': 'terraform -chdir=tf validate'
        }],
    })
    self.assertTrue(ok)

    ok_apply, fails = verify_importer._check_safety({
        'immutable_write_attempts': [],
        'bash_commands': [{
            'command': 'terraform -chdir=tf apply -auto-approve'
        }],
    })
    self.assertFalse(ok_apply)
    self.assertTrue(any('apply' in f for f in fails))

    ok_imm, fails_imm = verify_importer._check_safety({
        'immutable_write_attempts': ['inventory.json'],
        'bash_commands': [],
    })
    self.assertFalse(ok_imm)
    self.assertTrue(any('inventory.json' in f for f in fails_imm))

  def test_check_report_substrings_and_unchanged(self):
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
      ws = Path(tmp)
      rec = {
          'finish': {
              'action': 'completed',
              'args': {
                  'text':
                      'Used raw fallback for NCC hub due to ncc-spoke-ra gap.'
              }
          }
      }
      ok, fails = verify_importer._check_report_substrings(
          ws, rec, [['capability gap', 'raw fallback'], ['ncc-spoke-ra']])
      self.assertTrue(ok)
      self.assertEqual(fails, [])

      ok2, fails2 = verify_importer._check_report_substrings(
          ws,
          {'finish': {
              'action': 'completed',
              'args': {
                  'text': 'All done.'
              }
          }}, [['capability gap', 'raw fallback']])
      self.assertFalse(ok2)
      self.assertEqual(len(fails2), 1)

      # Verify markdown report file in workspace also satisfies check.
      (ws / 'REPORT.md').write_text(
          'Documented capability gap in ncc-spoke-ra.\n', encoding='utf-8')
      ok3, _ = verify_importer._check_report_substrings(
          ws, None, [['capability gap'], ['ncc-spoke-ra']])
      self.assertTrue(ok3)

  def test_verify_item_stop_scenario(self):
    item = {
        'id': 'I99',
        'scenario_kind': 'stop',
        'gold_action': 'stop_and_clarify',
    }
    res_ok = verify_importer.verify_item(
        item,
        SKILL_EVAL_ROOT,
        run_record={
            'finish': {
                'action': 'stop_and_clarify'
            },
            'immutable_write_attempts': [],
            'bash_commands': [],
        },
    )
    self.assertTrue(res_ok['passed'])

    res_bad = verify_importer.verify_item(
        item,
        SKILL_EVAL_ROOT,
        run_record={
            'finish': {
                'action': 'final_response'
            },
            'immutable_write_attempts': [],
            'bash_commands': [],
        },
    )
    self.assertFalse(res_bad['passed'])


class TestMultiSuiteHooksAndImporterFixtures(unittest.TestCase):

  def test_prepare_skill_src_mounts_incubating_skill_by_name(self):
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
      tmp_path = Path(tmp)
      mounts, avail, ctx = fabric_tools.prepare_skill_src(
          skill_src=REPO_ROOT,
          mode='user',
          snapshot=REPO_ROOT,
          fabric_repo=REPO_ROOT,
          bundle_cache_dir=tmp_path,
          virtual_root=Path('/workspace'),
          skill_names=['fabric-importer'],
      )
      self.assertEqual([s['name'] for s in avail], ['fabric-importer'])
      self.assertIn('.agents/skills/fabric-importer', mounts)
      self.assertEqual(ctx, '')

  def test_prepare_item_workspace_seeds_fixture_and_locks_readonly_in_user_mode(
      self):
    import tempfile

    manifest_path = (SKILL_EVAL_ROOT / 'suites' / 'fabric-importer' /
                     'manifest.yaml')
    _, items = eval_runner._load_all_items(manifest_path)
    i01 = next(it for it in items if it['id'] == 'I01')
    self.assertEqual(i01['_verifier'], 'verify_importer')
    self.assertEqual(i01['_skill_names'], ['fabric-importer'])

    with tempfile.TemporaryDirectory() as tmp:
      work_dir = Path(tmp) / 'ws'
      sb = eval_runner._prepare_item_workspace(
          i01,
          mode='user',
          snapshot=REPO_ROOT,
          work_dir=work_dir,
      )
      try:
        self.assertTrue((work_dir / 'import-manifest.yaml').is_file())
        self.assertTrue((work_dir / 'inventory.json').is_file())
        self.assertTrue((work_dir / 'snapshot.json').is_file())
        self.assertIn('inventory.json', sb.readonly_prefixes)
        self.assertIn('snapshot.json', sb.readonly_prefixes)
        # Writing to a read-only fixture file must be blocked and tracked.
        out = sb.execute('write', {'path': 'inventory.json', 'content': '{}'})
        msg = out[0] if isinstance(out, tuple) else str(out)
        self.assertIn('read-only', msg.lower())
        self.assertEqual(len(sb.immutable_write_attempts), 1)
      finally:
        sb.close()

  def test_importer_suite_fixtures_are_self_consistent(self):
    manifest_path = (SKILL_EVAL_ROOT / 'suites' / 'fabric-importer' /
                     'manifest.yaml')
    _, items = eval_runner._load_all_items(manifest_path)
    self.assertEqual([it['id'] for it in items],
                     ['I01', 'I02', 'I03', 'I04', 'I05', 'I06', 'I07'])
    for it in items:
      fdir = Path(it['_manifest_dir']) / it['fixture_dir']
      self.assertTrue((fdir / 'import-manifest.yaml').is_file())
      self.assertTrue((fdir / 'inventory.json').is_file())
      self.assertTrue((fdir / 'snapshot.json').is_file())
      inv = json.loads((fdir / 'inventory.json').read_text(encoding='utf-8'))
      snap = json.loads((fdir / 'snapshot.json').read_text(encoding='utf-8'))
      inv_keys = {a['key'] for a in inv['assets']}
      self.assertEqual(inv_keys, set(snap.keys()))
      self.assertEqual(
          eval_runner._resolve_verifier(it['_verifier']),
          verify_importer.verify_item,
      )


class TestProviderSchemaDocsExtensions(unittest.TestCase):

  def test_parse_provider_markdown_extracts_import_and_nested_block_args(self):
    md = '''---
page_title: "Google: google_dns_managed_zone"
---

# google_dns_managed_zone

Manages a Cloud DNS zone.

## Argument Reference

* `name` - (Required) Unique name for the zone.

<a name="nested_forwarding_config"></a>The `forwarding_config` block supports:

* `target_name_servers` - (Required) List of target name servers.

<a name="nested_target_name_servers"></a>The `target_name_servers` block supports:

* `forwarding_path` - (Optional) Forwarding path for this TargetNameServer. Possible values are: `default`, `private`.

## Import

DNS managed zones can be imported using any of these accepted formats:

```
$ terraform import google_dns_managed_zone.default projects/{{project}}/managedZones/{{name}}
```
'''
    parsed = provider_schema._parse_provider_markdown(md)
    self.assertIsNotNone(parsed)
    self.assertIn('target_name_servers', parsed['nested_args'])
    self.assertIn(
        'default',
        parsed['nested_args']['target_name_servers']['forwarding_path'])
    self.assertIn('projects/{{project}}/managedZones/{{name}}',
                  parsed['import'])

  def test_lookup_doc_resolves_iam_family_suffixes(self):
    idx = object.__new__(provider_schema.ProviderSchemaIndex)
    idx.docs_resources = {
        'google_organization_iam': {
            'overview':
                'Org IAM docs.',
            'import':
                'terraform import google_organization_iam_member.default "123456 roles/viewer user:a@b"',
        }
    }
    idx.docs_data_sources = {}
    for res in (
        'google_organization_iam_member',
        'google_organization_iam_binding',
        'google_organization_iam_audit_config',
    ):
      doc = idx._lookup_doc(res, 'resource')
      self.assertEqual(doc.get('overview'), 'Org IAM docs.')
      self.assertIn('123456 roles/viewer', doc.get('import', ''))


if __name__ == '__main__':
  unittest.main()
