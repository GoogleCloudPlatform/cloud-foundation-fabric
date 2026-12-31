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

# Native resource used until modules/cloud-run-v2 adds opt-in managed_scaling
# support (see companion PR). Worker Pool instances hold zero Secret Manager
# access and fetch single-use JIT tokens from the internal-only JIT Broker.
resource "google_cloud_run_v2_worker_pool" "runners" {
  count               = local.deploy_workloads ? 1 : 0
  project             = local.project_id
  location            = local.region
  name                = local.worker_pool_name
  deletion_protection = var.deletion_protection
  labels              = var.labels

  scaling {
    scaling_mode          = "MANUAL"
    manual_instance_count = var.crema_config.min_replicas
  }

  template {
    service_account = local.sa_emails.worker

    vpc_access {
      egress = var.network_config.egress
      network_interfaces {
        network    = local.network
        subnetwork = local.subnet
        tags       = var.network_config.tags
      }
    }

    containers {
      name  = "runner"
      image = var.runner_config.image

      resources {
        limits = {
          cpu    = var.runner_config.cpu
          memory = var.runner_config.memory
        }
      }

      env {
        name  = "JIT_BROKER_URL"
        value = module.jit-broker[0].service_uri
      }
    }
  }

  lifecycle {
    ignore_changes = [
      client,
      client_version,
      scaling[0].manual_instance_count,
      template[0].annotations["run.googleapis.com/operation-id"],
    ]
  }
}

resource "google_cloud_run_v2_worker_pool_iam_member" "crema_developer" {
  count    = local.deploy_workloads ? 1 : 0
  project  = local.project_id
  location = local.region
  name     = google_cloud_run_v2_worker_pool.runners[0].name
  role     = "roles/run.developer"
  member   = local.sa_members.crema
}
