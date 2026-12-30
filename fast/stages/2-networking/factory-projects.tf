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

# tfdoc:file:description Projects factory.

locals {
  ctx_folders = merge(local.ctx.folder_ids, module.projects.folder_ids, {
    organization = "organizations/${var.organization.id}"
  })
  ctx_projects = {
    custom_roles = merge(
      local.ctx.custom_roles, module.projects.custom_roles
    )
    iam_principals = merge(
      local.ctx.iam_principals, module.projects.iam_principals
    )
    kms_keys    = merge(local.ctx.kms_keys, module.projects.kms_keys)
    project_ids = merge(local.ctx.project_ids, module.projects.project_ids)
    project_numbers = merge(
      local.ctx.project_numbers, module.projects.project_numbers
    )
  }
}

moved {
  from = module.factory
  to   = module.projects
}

module "projects" {
  source        = "../../../modules/project-factory"
  data_defaults = local.project_defaults.defaults
  data_overrides = merge(
    { universe = var.universe },
    local.project_defaults.overrides
  )
  context = local.ctx
  factories_config = {
    basepath = var.factories_config.dataset
    budgets = {
      billing_account = var.billing_account.id
    }
    paths = var.factories_config.paths
  }
}
