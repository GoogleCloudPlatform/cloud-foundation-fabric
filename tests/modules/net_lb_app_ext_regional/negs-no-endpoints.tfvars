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

project_id = "my-project"
name       = "lb-test"
region     = "europe-west1"
vpc_config = {
  network = "projects/my-project/global/networks/default"
}
backend_service_configs = {
  default = {
    backends = [{
      group          = "neg-0"
      balancing_mode = "RATE"
      max_rate       = { per_endpoint = 10 }
    }]
  }
}
neg_configs = {
  neg-0 = {
    gce = {
      zone       = "europe-west1-b"
      network    = "projects/my-project/global/networks/default"
      subnetwork = "projects/my-project/regions/europe-west1/subnetworks/default"
    }
  }
  neg-1 = {
    hybrid = {
      zone    = "europe-west1-b"
      network = "projects/my-project/global/networks/default"
    }
  }
}
