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

billing_account = {
  id = "000000-111111-222222"
}
factories_config = {
  dataset = "./data-scc-mute-configs"
  paths = {
    defaults         = "./data-scc-mute-configs/defaults.yaml"
    projects         = "./data-scc-mute-configs/projects"
    scc_mute_configs = "./data-scc-mute-configs/scc-mute-configs"
  }
}
folder_ids = {
  sandbox  = "folders/87654321"
  security = "folders/12345678"
}
organization = {
  id = 123456789012
}
prefix = "fast"
service_accounts = {
  "iac-0/iac-pf-rw" = "iac-pf-rw@test.iam.gserviceaccount.com"
}
storage_buckets = {
  "iac-0/iac-outputs" = "test"
}
