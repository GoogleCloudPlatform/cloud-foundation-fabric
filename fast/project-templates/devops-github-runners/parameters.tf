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

locals {
  _install_id = var.github_config.app_installation_id
  _secret_id  = module.secrets.secrets[local.secret_name].secret_id
  crema_config_yaml = templatefile(
    "${path.module}/crema/crema-config.yaml.tpl",
    {
      cooldown_period                    = var.crema_config.cooldown_period
      github_app_id                      = var.github_config.app_id
      github_app_installation_id         = local._install_id
      github_app_private_key_secret_name = local._secret_id
      github_org                         = var.github_config.organization
      max_replicas                       = var.crema_config.max_replicas
      min_replicas                       = var.crema_config.min_replicas
      polling_interval                   = var.crema_config.polling_interval
      project_id                         = local.project_id
      region                             = local.region
      runner_labels                      = local.runner_labels
      target_workflow_queue_length = (
        var.crema_config.target_workflow_queue_length
      )
      worker_pool_name = local.worker_pool_name
    }
  )
}

resource "google_parameter_manager_regional_parameter" "crema_config" {
  count        = local.deploy_workloads ? 1 : 0
  project      = local.project_id
  location     = local.region
  parameter_id = local.parameter_name
  format       = "YAML"
  labels       = var.labels
}

resource "google_parameter_manager_regional_parameter_version" "crema" {
  count = local.deploy_workloads ? 1 : 0
  parameter = (
    google_parameter_manager_regional_parameter.crema_config[0].id
  )
  parameter_version_id = "v-${substr(sha256(local.crema_config_yaml), 0, 8)}"
  parameter_data       = local.crema_config_yaml

  lifecycle {
    create_before_destroy = true
  }
}
