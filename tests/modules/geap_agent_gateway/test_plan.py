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

import re
from pathlib import Path

import pytest
import tftest

_REPO_ROOT = Path(__file__).parents[3]


def _write_module(tmp_path, rules_hcl):
  (tmp_path / 'fabric').symlink_to(_REPO_ROOT)
  (tmp_path / 'main.tf').write_text(f'''
module "agent-gateway" {{
  source      = "./fabric/modules/geap-agent-gateway"
  name        = "my-gateway"
  project_id  = "my-project-id"
  region      = "europe-west1"
  access_path = "AGENT_TO_ANYWHERE"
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
      tmp_path, '''
        single-host = {
          description        = "single-host"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
        }
        single-host-dedup = {
          description        = "single-host-dedup"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com", "ocr.example.com"]
        }
        multi-host-dedup = {
          description        = "multi-host-dedup"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["b.example.com", "a.example.com", "b.example.com", "c.example.com"]
        }
        unregistered-with-and = {
          description        = "unregistered-with-and"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.path.startsWith('/v2') && destination.unregistered.method == 'POST'"
        }
        unregistered-with-or = {
          description        = "unregistered-with-or"
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["ocr.example.com"]
          condition          = "destination.unregistered.method == 'GET' || destination.unregistered.method == 'POST'"
        }
        registry-with-or = {
          description = "registry-with-or"
          principals  = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          registry    = true
          condition   = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
        }
        mcp-with-or = {
          description   = "mcp-with-or"
          principals    = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          mcp_server_id = "weather"
          condition     = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
        }
        raw-or-without-shortcut = {
          description = "raw-or-without-shortcut"
          principals  = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          condition   = "destination.unregistered.host.endsWith('.example.com') || destination.unregistered.host == 'partner.example.org'"
        }
      ''')
  summary = plan_summary(module_path=tmp_path)
  policy = summary.values[
      'module.agent-gateway.google_iam_project_access_policy.default["egress"]']
  expressions = {
      r['description']: r['conditions'][0]['expression']
      for r in policy['details'][0]['rules']
  }
  assert expressions == {
      'single-host':
          "destination.unregistered.host == 'ocr.example.com'",
      'single-host-dedup':
          "destination.unregistered.host == 'ocr.example.com'",
      'multi-host-dedup':
          "destination.unregistered.host in ['b.example.com', 'a.example.com', 'c.example.com']",
      'unregistered-with-and':
          "destination.unregistered.host == 'ocr.example.com' && destination.unregistered.path.startsWith('/v2') && destination.unregistered.method == 'POST'",
      'unregistered-with-or':
          "destination.unregistered.host == 'ocr.example.com' && (destination.unregistered.method == 'GET' || destination.unregistered.method == 'POST')",
      'registry-with-or':
          "destination.is_registered == true && destination.agent_registry.location == 'europe-west1' && (destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b')",
      'mcp-with-or':
          "destination.agent_registry.mcp_server.name == 'projects/my-project-id/locations/europe-west1/mcpServers/weather' && (destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b')",
      'raw-or-without-shortcut':
          "destination.unregistered.host.endsWith('.example.com') || destination.unregistered.host == 'partner.example.org'",
  }


@pytest.mark.parametrize('extra_attr', [
    'registry = true',
    'agent_id = "partner-agent"',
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


@pytest.mark.parametrize('bad_host', [
    "ocr.example.com'",
    'https://ocr.example.com',
    'ocr.example.com/v2/process',
    '*.example.com',
    'ocr.example.com:443',
    'ocr example.com',
])
def test_unregistered_hosts_invalid_hostname(plan_summary, tmp_path, bad_host):
  _write_module(
      tmp_path, f'''
        invalid = {{
          principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
          unregistered_hosts = ["{bad_host}"]
        }}
      ''')
  with pytest.raises(tftest.TerraformTestError) as exc_info:
    plan_summary(module_path=tmp_path)
  assert re.search(
      r"Each\s+entry\s+in\s+'unregistered_hosts'\s+must\s+be\s+an\s+"
      r"exact\s+DNS\s+hostname",
      exc_info.value.args[0],
  )
