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
  _ctx_p = "$"
  ctx = {
    for k, v in var.context : k => {
      for kk, vv in v : "${local._ctx_p}${k}:${kk}" => vv
    }
  }
  _prefix = var.prefix == null ? "" : "${var.prefix}-"
  _sa_raw = {
    for k, v in var.service_accounts :
    k => lookup(local.ctx.iam_principals, v, v)
  }

  crema_base_image_uri = coalesce(
    var.crema_config.base_image_uri,
    format(
      "%s-docker.pkg.dev/serverless-runtimes/google-24/runtimes/osonly24",
      local.region
    )
  )
  crema_image = coalesce(
    var.crema_config.image,
    "us-central1-docker.pkg.dev/cloud-run-oss-images/crema-v1/autoscaler:2.0"
  )
  crema_service_name = "${local._prefix}crema-autoscaler"
  deploy_jit_broker  = var.jit_broker_config.image != null
  deploy_workloads = (
    var.jit_broker_config.image != null && var.runner_config.image != null
  )
  jit_broker_name = "${local._prefix}jit-broker"
  network = lookup(
    local.ctx.networks, var.network_config.network, var.network_config.network
  )
  parameter_name = "${local._prefix}crema-config"
  project_id = lookup(
    local.ctx.project_ids, var.project_id, var.project_id
  )
  region = lookup(
    local.ctx.locations, var.region, var.region
  )
  repository_name = "${local._prefix}${var.repository_name}"
  runner_labels   = join(",", var.runner_config.labels)
  sa_emails = {
    for k, v in local._sa_raw :
    k => trimprefix(v, "serviceAccount:")
  }
  sa_members = {
    for k, v in local.sa_emails :
    k => "serviceAccount:${v}"
  }
  secret_name = "${local._prefix}github-app-private-key"
  secret_replica_locations = (
    var.secret_replica_locations == null
    ? null
    : { for loc in var.secret_replica_locations : loc => null }
  )
  subnet = lookup(
    local.ctx.subnets, var.network_config.subnet, var.network_config.subnet
  )
  worker_pool_name = "${local._prefix}github-runners"
}
