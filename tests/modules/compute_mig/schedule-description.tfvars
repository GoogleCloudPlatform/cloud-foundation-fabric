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

project_id        = "my-project"
location          = "europe-west1"
name              = "mig-test"
instance_template = "projects/my-project/global/instanceTemplates/test"
autoscaler_config = {
  max_replicas = 3
  min_replicas = 1
  scaling_signals = {
    schedules = [{
      name                  = "work-hours"
      description           = "Scale up in working hours."
      cron_schedule         = "0 8 * * MON-FRI"
      duration_sec          = 28800
      min_required_replicas = 2
    }]
  }
}
