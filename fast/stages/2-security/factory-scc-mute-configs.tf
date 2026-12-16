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

# tfdoc:file:description Security Command Center mute configurations factory.

locals {
  _scc_ctx_project_ids = {
    for k, v in local.ctx_projects.project_ids : "$project_ids:${k}" => v
  }
  _scc_ctx = merge(local.ctx, {
    condition_vars = merge(
      local.ctx.condition_vars,
      {
        folder_ids = local.ctx_folders
        iam_principals = merge(
          local.ctx.iam_principals, module.factory.iam_principals
        )
        organization = { id = tostring(var.organization.id) }
        project_ids  = local.ctx_projects.project_ids
        projects     = local.ctx_projects.project_ids
      }
    )
    folder_ids = local.ctx_folders
    iam_principals = merge(
      local.ctx.iam_principals, module.factory.iam_principals
    )
    project_ids = local.ctx_projects.project_ids
  })
  _scc_mute_configs_files = (
    local.paths.scc_mute_configs == null
    ? []
    : try(fileset(local.paths.scc_mute_configs, "**/*.yaml"), [])
  )
  _scc_mute_configs_raw = merge([
    for f in local._scc_mute_configs_files :
    yamldecode(file("${local.paths.scc_mute_configs}/${f}"))
  ]...)
  _scc_mute_configs = {
    for k, v in local._scc_mute_configs_raw : k => {
      description    = try(v.description, null)
      filter         = v.filter
      location       = coalesce(try(v.location, null), "global")
      mute_config_id = coalesce(try(v.mute_config_id, null), k)
      parent         = v.parent
      type           = coalesce(try(v.type, null), "DYNAMIC")
    }
  }
  _scc_mute_parents_org = distinct([
    for v in values(local._scc_mute_configs) : v.parent
    if v.parent == "$folder_ids:organization" ||
    startswith(v.parent, "organizations/")
  ])
  _scc_mute_parents_folders = distinct([
    for v in values(local._scc_mute_configs) : v.parent
    if(
      startswith(v.parent, "$folder_ids:") &&
      v.parent != "$folder_ids:organization"
    ) || startswith(v.parent, "folders/")
  ])
  _scc_mute_parents_projects = distinct([
    for v in values(local._scc_mute_configs) : v.parent
    if startswith(v.parent, "$project_ids:") ||
    startswith(v.parent, "projects/")
  ])
  scc_mute_configs_org = {
    for p in local._scc_mute_parents_org : p => {
      for k, v in local._scc_mute_configs : v.mute_config_id => {
        description = v.description
        filter      = v.filter
        location    = v.location
        type        = v.type
      } if v.parent == p
    }
  }
  scc_mute_configs_folders = {
    for p in local._scc_mute_parents_folders : p => {
      for k, v in local._scc_mute_configs : v.mute_config_id => {
        description = v.description
        filter      = v.filter
        location    = v.location
        type        = v.type
      } if v.parent == p
    }
  }
  scc_mute_configs_projects = {
    for p in local._scc_mute_parents_projects : p => {
      for k, v in local._scc_mute_configs : v.mute_config_id => {
        description = v.description
        filter      = v.filter
        location    = v.location
        type        = v.type
      } if v.parent == p
    }
  }
}

module "scc-mute-configs-org" {
  source   = "../../../modules/organization"
  for_each = local.scc_mute_configs_org
  organization_id = (
    each.key == "$folder_ids:organization"
    ? "organizations/${var.organization.id}"
    : each.key
  )
  context          = local._scc_ctx
  scc_mute_configs = each.value
}

module "scc-mute-configs-folders" {
  source           = "../../../modules/folder"
  for_each         = local.scc_mute_configs_folders
  folder_create    = false
  id               = each.key
  context          = local._scc_ctx
  scc_mute_configs = each.value
  depends_on       = [module.factory]
}

module "scc-mute-configs-projects" {
  source   = "../../../modules/project"
  for_each = local.scc_mute_configs_projects
  name = trimprefix(
    lookup(local._scc_ctx_project_ids, each.key, each.key), "projects/"
  )
  project_reuse = {
    use_data_source = false
    attributes = {
      name = trimprefix(
        lookup(local._scc_ctx_project_ids, each.key, each.key), "projects/"
      )
      number = 0
    }
  }
  context          = local._scc_ctx
  scc_mute_configs = each.value
  depends_on       = [module.factory]
}
