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

module "jit-broker" {
  count               = local.deploy_jit_broker ? 1 : 0
  source              = "../../../modules/cloud-run-v2"
  project_id          = local.project_id
  region              = local.region
  name                = local.jit_broker_name
  deletion_protection = var.deletion_protection
  labels              = var.labels
  service_account_config = {
    create = false
    email  = local.sa_emails.jit_broker
  }
  service_config = {
    ingress              = "INGRESS_TRAFFIC_INTERNAL_ONLY"
    invoker_iam_disabled = false
    scaling = {
      max_instance_count = var.jit_broker_config.max_instances
      min_instance_count = var.jit_broker_config.min_instances
    }
  }
  revision = {
    vpc_access = {
      egress  = var.network_config.egress
      network = local.network
      subnet  = local.subnet
      tags    = var.network_config.tags
    }
  }
  containers = {
    jit-broker = {
      image = var.jit_broker_config.image
      env = {
        GITHUB_APP_ID               = var.github_config.app_id
        GITHUB_APP_INSTALLATION_ID  = var.github_config.app_installation_id
        GITHUB_APP_PRIVATE_KEY_PATH = "/secrets/github-app-private-key"
        GITHUB_ORG                  = var.github_config.organization
        RUNNER_GROUP_ID             = "${var.github_config.runner_group_id}"
        RUNNER_LABELS               = local.runner_labels
      }
      ports = {
        http = {
          container_port = 8080
        }
      }
      resources = {
        cpu_idle = true
        limits = {
          cpu    = var.jit_broker_config.cpu
          memory = var.jit_broker_config.memory
        }
      }
      startup_probe = {
        http_get = {
          path = "/healthz"
          port = 8080
        }
        initial_delay_seconds = 1
        period_seconds        = 5
        timeout_seconds       = 3
      }
      volume_mounts = {
        github-app-key = "/secrets"
      }
    }
  }
  volumes = {
    github-app-key = {
      secret = {
        name    = module.secrets.secrets[local.secret_name].secret_id
        path    = "github-app-private-key"
        version = "latest"
      }
    }
  }
  iam = {
    "roles/run.invoker" = [local.sa_members.worker]
  }
}
