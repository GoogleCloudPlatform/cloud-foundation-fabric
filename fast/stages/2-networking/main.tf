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
  _ctx = {
    for k, v in var.context : k => merge(
      v, try(local._defaults.context[k], {})
    )
  }
  # dereferencing for outputs bucket
  _ctx_buckets = {
    for k, v in local.ctx.storage_buckets : "$storage_buckets:${k}" => v
  }
  # fail if we have no valid defaults
  _defaults = yamldecode(file(local.paths.defaults))
  # provide sane VPC defaults
  _vpc_defaults = {
    auto_create_subnetworks         = false
    delete_default_routes_on_create = true
    mtu                             = 1500
  }
  ctx = merge(local._ctx, {
    custom_roles = merge(var.custom_roles, local._ctx.custom_roles)
    folder_ids   = merge(var.folder_ids, local._ctx.folder_ids)
    iam_principals = merge(
      var.iam_principals,
      {
        for k, v in var.service_accounts :
        "service_accounts/${k}" => "serviceAccount:${v}"
      },
      local._ctx.iam_principals
    )
    kms_keys = merge(var.kms_keys, local._ctx.kms_keys)
    project_ids = merge(
      var.project_ids, local._ctx.project_ids
    )
    security_profile_groups = merge(
      var.security_profile_groups, local._ctx.security_profile_groups
    )
    storage_buckets = merge(var.storage_buckets, local._ctx.storage_buckets)
    tag_keys        = merge(var.tag_keys, local._ctx.tag_keys)
    tag_values      = merge(var.tag_values, local._ctx.tag_values)
    tag_vars = {
      organization = merge(
        var.tag_vars.organization, local._ctx.tag_vars.organization
      )
      projects = merge(
        var.tag_vars.projects, local._ctx.tag_vars.projects
      )
    }
    vpc_sc_perimeters = merge(var.perimeters, local._ctx.vpc_sc_perimeters)
  })
  # normalize defaults
  defaults = {
    folder_name = try(local._defaults.global.folder_name, "networking")
    stage_name  = try(local._defaults.global.stage_name, "2-networking")
  }
  output_files = {
    local_path = try(local._defaults.output_files.local_path, null)
    storage_bucket = try(
      local._ctx_buckets[local._defaults.output_files.storage_bucket],
      local._defaults.output_files.storage_bucket,
      null
    )
  }
  paths = {
    for k, v in var.factories_config.paths : k => try(pathexpand(
      startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.dataset}/${v}"
    ), null)
  }
  project_defaults = {
    defaults = merge(
      {
        billing_account = var.billing_account.id
        prefix          = var.prefix
      },
      lookup(var.folder_ids, local.defaults.folder_name, null) == null ? {} : {
        parent = lookup(var.folder_ids, local.defaults.folder_name, null)
      },
      try(local._defaults.projects.defaults, {})
    )
    overrides = try(local._defaults.projects.overrides, {})
  }
  vpc_defaults = {
    defaults = merge(
      local._vpc_defaults, try(local._defaults.vpcs.defaults, {})
    )
    overrides = try(local._defaults.vpcs.overrides, {})
  }
}
