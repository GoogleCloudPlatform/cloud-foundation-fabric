/**
 * Copyright 2026 Google LLC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

# Only CREMA and the internal-only JIT Broker can read the GitHub App private
# key. Worker Pool containers never hold Secret Manager permissions.
module "secrets" {
  source     = "../../../modules/secret-manager"
  project_id = local.project_id
  secrets = {
    (local.secret_name) = {
      global_replica_locations = local.secret_replica_locations
      labels                   = var.labels
      iam = {
        "roles/secretmanager.secretAccessor" = [
          local.sa_members.crema,
          local.sa_members.jit_broker
        ]
      }
    }
  }
}
