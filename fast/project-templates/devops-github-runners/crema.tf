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

# Native resource used until modules/cloud-run-v2 exposes base_image_uri
# (required by CREMA 2.0's FROM scratch binary; see companion PR).
resource "google_cloud_run_v2_service" "crema" {
  count                = local.deploy_workloads ? 1 : 0
  project              = local.project_id
  location             = local.region
  name                 = local.crema_service_name
  deletion_protection  = var.deletion_protection
  ingress              = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  invoker_iam_disabled = false
  labels               = var.labels

  template {
    service_account = local.sa_emails.crema

    scaling {
      min_instance_count = 1
      max_instance_count = 1
    }

    vpc_access {
      egress = var.network_config.egress
      network_interfaces {
        network    = local.network
        subnetwork = local.subnet
        tags       = var.network_config.tags
      }
    }

    containers {
      name           = "crema"
      image          = local.crema_image
      base_image_uri = local.crema_base_image_uri

      resources {
        cpu_idle = false
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      env {
        name  = "CREMA_CONFIG"
        value = google_parameter_manager_regional_parameter_version.crema[0].id
      }

      env {
        name  = "OUTPUT_SCALER_METRICS"
        value = "True"
      }

      env {
        name  = "ENABLE_CLOUD_LOGGING"
        value = "True"
      }

      env {
        name  = "LOG_FORMAT"
        value = "json"
      }
    }
  }

  depends_on = [
    google_cloud_run_v2_worker_pool_iam_member.crema_developer,
    module.secrets,
  ]
}
