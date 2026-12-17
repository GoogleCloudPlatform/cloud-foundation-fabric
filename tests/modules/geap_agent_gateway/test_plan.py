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

from pathlib import Path
import re

import pytest
import tftest

_REPO_ROOT = Path(__file__).parents[3]
_LABEL_63 = 'a' * 63
_LABEL_64 = 'a' * 64
_HOST_258 = f'{".".join(["a" * 50] * 5)}.com'


def _write_module(tmp_path, rules_hcl, extra_hcl=''):
  (tmp_path / 'fabric').symlink_to(_REPO_ROOT)
  (tmp_path / 'main.tf').write_text(f'''
module "agent-gateway" {{
  source      = "./fabric/modules/geap-agent-gateway"
  name        = "my-gateway"
  project_id  = "my-project-id"
  region      = "europe-west1"
  access_path = "AGENT_TO_ANYWHERE"
{extra_hcl}
  access_policies = {{
    egress = {{
      rules = {{
{rules_hcl}
      }}
    }}
  }}
}}
''')


def test_unregistered_hosts_and_cel_precedence(plan_summary, tmp_path):
  _write_module(
      tmp_path,
      f'''
        single-host = {{
          description        = "single-host"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
        }}
        single-host-dedup-case = {{
          description        = "single-host-dedup-case"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["Ocr.Example.COM", "ocr.example.com"]
        }}
        single-host-empty-condition = {{
          description        = "single-host-empty-condition"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = ""
        }}
        single-host-max-label = {{
          description        = "single-host-max-label"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["{_LABEL_63}.example.com"]
        }}
        multi-host-dedup = {{
          description        = "multi-host-dedup"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["b.example.com", "A.Example.com", "b.example.com", "c.example.com"]
        }}
        multi-host-mtls-rep = {{
          description        = "multi-host-mtls-rep"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = [
            "firestore.mtls.googleapis.com",
            "cloudresourcemanager.mtls.googleapis.com",
            "aiplatform.eu.rep.googleapis.com",
          ]
        }}
        unregistered-with-and = {{
          description        = "unregistered-with-and"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.path.startsWith('/v2') && destination.unregistered.method == 'POST'"
        }}
        unregistered-with-or = {{
          description        = "unregistered-with-or"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.method == 'GET' || destination.unregistered.method == 'POST'"
        }}
        unregistered-with-ternary = {{
          description        = "unregistered-with-ternary"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.method == 'GET' ? destination.unregistered.path.startsWith('/v1') : true"
        }}
        unregistered-with-query-qmark = {{
          description        = "unregistered-with-query-qmark"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.path.startsWith('/v1?a=1')"
        }}
        unregistered-with-templated-or = {{
          description        = "unregistered-with-templated-or"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "$${{rule.expr}}"
        }}
        registry-with-or = {{
          description = "registry-with-or"
          principals  = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          registry    = true
          condition   = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
        }}
        mcp-with-or = {{
          description   = "mcp-with-or"
          principals    = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          mcp_server_id = "weather"
          condition     = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
        }}
        null-hosts-with-raw-or = {{
          description        = "null-hosts-with-raw-or"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = null
          condition          = "destination.unregistered.host.endsWith('.example.com') || destination.unregistered.host == 'partner.example.org'"
        }}
        null-hosts-with-agent = {{
          description        = "null-hosts-with-agent"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = null
          agent_id           = "partner-agent"
        }}
      ''',
      extra_hcl='''
  context = {
    condition_vars = {
      rule = {
        expr = "destination.unregistered.method == 'GET' || destination.unregistered.method == 'HEAD'"
      }
    }
  }
''',
  )
  summary = plan_summary(module_path=tmp_path)
  policy = summary.values[
      'module.agent-gateway.google_iam_project_access_policy.default["egress"]']
  rules_by_desc = {r['description']: r for r in policy['details'][0]['rules']}
  assert rules_by_desc['single-host']['principals'] == [
      'principal://iam.googleapis.com/projects/-/serviceAccounts/sa@my-project-id.iam.gserviceaccount.com'
  ]
  expressions = {
      desc: rule['conditions'][0]['expression']
      for desc, rule in rules_by_desc.items()
  }
  assert expressions == {
      'single-host':
          "destination.unregistered.host == 'ocr.example.com'",
      'single-host-dedup-case':
          "destination.unregistered.host == 'ocr.example.com'",
      'single-host-empty-condition':
          "destination.unregistered.host == 'ocr.example.com'",
      'single-host-max-label':
          f"destination.unregistered.host == '{_LABEL_63}.example.com'",
      'multi-host-dedup':
          "destination.unregistered.host in ['b.example.com', 'a.example.com', 'c.example.com']",
      'multi-host-mtls-rep':
          "destination.unregistered.host in ['firestore.mtls.googleapis.com', 'cloudresourcemanager.mtls.googleapis.com', 'aiplatform.eu.rep.googleapis.com']",
      'unregistered-with-and':
          "destination.unregistered.host == 'ocr.example.com' && destination.unregistered.path.startsWith('/v2') && destination.unregistered.method == 'POST'",
      'unregistered-with-or':
          "destination.unregistered.host == 'ocr.example.com' && (destination.unregistered.method == 'GET' || destination.unregistered.method == 'POST')",
      'unregistered-with-ternary':
          "destination.unregistered.host == 'ocr.example.com' && (destination.unregistered.method == 'GET' ? destination.unregistered.path.startsWith('/v1') : true)",
      'unregistered-with-query-qmark':
          "destination.unregistered.host == 'ocr.example.com' && destination.unregistered.path.startsWith('/v1?a=1')",
      'unregistered-with-templated-or':
          "destination.unregistered.host == 'ocr.example.com' && (destination.unregistered.method == 'GET' || destination.unregistered.method == 'HEAD')",
      'registry-with-or':
          "destination.is_registered == true && destination.agent_registry.location == 'europe-west1' && (destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b')",
      'mcp-with-or':
          "destination.agent_registry.mcp_server.name == 'projects/my-project-id/locations/europe-west1/mcpServers/weather' && (destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b')",
      'null-hosts-with-raw-or':
          "destination.unregistered.host.endsWith('.example.com') || destination.unregistered.host == 'partner.example.org'",
      'null-hosts-with-agent':
          "destination.agent_registry.agent.name == 'projects/my-project-id/locations/europe-west1/agents/partner-agent'",
  }


@pytest.mark.parametrize('extra_attr', [
    'registry = true',
    'agent_id = "partner-agent"',
    'endpoint_id = "billing-api"',
    'mcp_server_id = "weather"',
])
def test_unregistered_hosts_mutual_exclusivity(plan_summary, tmp_path,
                                               extra_attr):
  _write_module(
      tmp_path, f'''
        conflict = {{
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["api.example.com"]
          {extra_attr}
        }}
      ''')
  with pytest.raises(tftest.TerraformTestError) as exc_info:
    plan_summary(module_path=tmp_path)
  assert re.search(
      r"Set\s+at\s+most\s+one\s+of\s+'agent_id',\s+'endpoint_id',\s+"
      r"'mcp_server_id',\s+'registry',\s+or\s+'unregistered_hosts'\s+"
      r"per\s+rule\.",
      exc_info.value.args[0],
  )


@pytest.mark.parametrize('extra_attr', [
    '',
    'agent_id = "partner-agent"',
])
def test_unregistered_hosts_empty_list(plan_summary, tmp_path, extra_attr):
  _write_module(
      tmp_path, f'''
        empty = {{
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = []
          {extra_attr}
        }}
      ''')
  with pytest.raises(tftest.TerraformTestError) as exc_info:
    plan_summary(module_path=tmp_path)
  assert re.search(
      r"Specify\s+at\s+least\s+one\s+hostname\s+in\s+'unregistered_hosts'",
      exc_info.value.args[0],
  )


@pytest.mark.parametrize('bad_item_hcl', [
    '"ocr.example.com\'"',
    '"ocr.example.com\\""',
    '"ocr.example.com\\n"',
    '"https://ocr.example.com"',
    '"ocr.example.com/v2/process"',
    '"*.example.com"',
    '"ocr.example.com:443"',
    '"ocr example.com"',
    '"ocr.example.com."',
    '"-ocr.example.com"',
    '"ocr..example.com"',
    '""',
    'null',
    f'"{_LABEL_64}.example.com"',
    f'"{_HOST_258}"',
])
def test_unregistered_hosts_invalid_hostname(plan_summary, tmp_path,
                                             bad_item_hcl):
  _write_module(
      tmp_path, f'''
        invalid = {{
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = [{bad_item_hcl}]
        }}
      ''')
  with pytest.raises(tftest.TerraformTestError) as exc_info:
    plan_summary(module_path=tmp_path)
  assert re.search(
      r"Each\s+entry\s+in\s+'unregistered_hosts'\s+must\s+be\s+an\s+"
      r"exact\s+DNS\s+hostname",
      exc_info.value.args[0],
  )
