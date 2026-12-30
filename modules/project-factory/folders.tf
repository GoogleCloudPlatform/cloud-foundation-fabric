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

# tfdoc:file:description Folder hierarchy factory resources.

# TODO: folder automation

locals {
  _folders_files = try(
    fileset(local.paths.folders, "**/**/.config.yaml"),
    []
  )
  _folders_raw = merge(
    var.folders,
    {
      for f in local._folders_files : dirname(f) => yamldecode(file(
        "${coalesce(local.paths.folders, "-")}/${f}"
      ))
    }
  )
  ctx_folder_ids = merge(local.ctx.folder_ids, local.folder_ids)
  folder_ids = merge(
    { for k, v in module.folder-1 : k => v.id },
    { for k, v in module.folder-2 : k => v.id },
    { for k, v in module.folder-3 : k => v.id },
    { for k, v in module.folder-4 : k => v.id }
  )
  folders_input = {
    for key, data in local._folders_raw : key => merge(data, {
      key        = key
      level      = length(split("/", key))
      parent_key = dirname(key)
      # do not enforce overrides / defaults on folders
      parent = lookup(data, "parent", null)
    })
  }
}

module "folder-1" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 1
  }
  folder_create = lookup(each.value, "id", null) == null
  id            = lookup(each.value, "id", null)
  deletion_protection = coalesce(
    lookup(each.value, "deletion_protection", null), false
  )
  parent = coalesce(each.value.parent, "$folder_ids:default")
  name   = try(each.value.name, null)
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["scc_sha_custom_modules"], k)
  }
  pam_entitlements        = lookup(each.value, "pam_entitlements", {})
  scc_sha_custom_modules  = lookup(each.value, "scc_sha_custom_modules", {})
  assured_workload_config = lookup(each.value, "assured_workload_config", null)
  logging_settings = anytrue([
    try(each.value.logging.storage_location, null) != null,
    try(each.value.logging.disable_default_sink, null) != null,
    try(each.value.logging.kms_key_name, null) != null,
  ]) ? lookup(each.value, "logging", null) : null
  context = local.ctx
}

module "folder-1-iam" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 1
  }
  folder_create = false
  id            = module.folder-1[each.key].id
  asset_feeds   = lookup(each.value, "asset_feeds", {})
  asset_search  = lookup(each.value, "asset_search", {})
  org_policies  = lookup(each.value, "org_policies", {})
  # we do anything that can refer to IAM and custom roles in this call
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["pam_entitlements", "org_policies", "scc_mute_configs"], k)
  }
  autokey_config                = lookup(each.value, "autokey_config", null)
  cloud_armor_policy            = lookup(each.value, "cloud_armor_policy", null)
  contacts                      = lookup(each.value, "contacts", {})
  firewall_policy               = lookup(each.value, "firewall_policy", null)
  iam                           = lookup(each.value, "iam", {})
  iam_bindings                  = lookup(each.value, "iam_bindings", {})
  iam_bindings_additive         = lookup(each.value, "iam_bindings_additive", {})
  iam_by_principals             = lookup(each.value, "iam_by_principals", {})
  iam_by_principals_additive    = lookup(each.value, "iam_by_principals_additive", {})
  iam_by_principals_conditional = lookup(each.value, "iam_by_principals_conditional", {})
  iam_deny_policies             = lookup(each.value, "iam_deny_policies", {})
  logging_data_access           = lookup(each.value, "data_access_logs", {})
  logging_sinks                 = try(each.value.logging.sinks, {})
  model_armor_floor_setting     = lookup(each.value, "model_armor_floor_setting", null)
  scc_mute_configs              = lookup(each.value, "scc_mute_configs", {})
  tag_bindings                  = lookup(each.value, "tag_bindings", {})
  context = merge(local.ctx, {
    condition_vars = merge(
      local.ctx.condition_vars, {
        folder_ids = {
          for k, v in local.ctx_folder_ids : replace(k, "$folder_ids:", "") => v
        }
        projects = {
          for k, v in module.projects : k => v.project_id
        }
        tag_keys   = local.ctx_tag_keys
        tag_values = local.ctx_tag_values
      }
    )
    tag_vars = {
      projects     = merge(try(local.ctx.tag_vars.projects, {}), local.tag_vars_projects)
      organization = try(local.ctx.tag_vars.organization, {})
    }
    iam_principals  = local.ctx_iam_principals
    kms_keys        = merge(local.ctx.kms_keys, local.kms_keys)
    log_buckets     = merge(local.ctx.log_buckets, local.log_buckets)
    project_ids     = local.ctx_project_ids
    project_numbers = local.ctx_project_numbers
    pubsub_topics   = merge(local.ctx.pubsub_topics, local.pubsub_topics)
    storage_buckets = merge(local.ctx.storage_buckets, local.storage_buckets)
  })
}

module "folder-2" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 2
  }
  folder_create = lookup(each.value, "id", null) == null
  id            = lookup(each.value, "id", null)
  deletion_protection = coalesce(
    lookup(each.value, "deletion_protection", null), false
  )
  parent = coalesce(
    each.value.parent, "$folder_ids:${each.value.parent_key}"
  )
  name = try(each.value.name, null)
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["scc_sha_custom_modules"], k)
  }
  pam_entitlements        = lookup(each.value, "pam_entitlements", {})
  scc_sha_custom_modules  = lookup(each.value, "scc_sha_custom_modules", {})
  assured_workload_config = lookup(each.value, "assured_workload_config", null)
  logging_settings = anytrue([
    try(each.value.logging.storage_location, null) != null,
    try(each.value.logging.disable_default_sink, null) != null,
    try(each.value.logging.kms_key_name, null) != null,
  ]) ? lookup(each.value, "logging", null) : null
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-1 : k => v.id
    })
  })
  depends_on = [module.folder-1]
}

module "folder-2-iam" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 2
  }
  folder_create = false
  id            = module.folder-2[each.key].id
  asset_feeds   = lookup(each.value, "asset_feeds", {})
  asset_search  = lookup(each.value, "asset_search", {})
  org_policies  = lookup(each.value, "org_policies", {})
  # we do anything that can refer to IAM and custom roles in this call
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["pam_entitlements", "org_policies", "scc_mute_configs"], k)
  }
  autokey_config                = lookup(each.value, "autokey_config", null)
  cloud_armor_policy            = lookup(each.value, "cloud_armor_policy", null)
  contacts                      = lookup(each.value, "contacts", {})
  firewall_policy               = lookup(each.value, "firewall_policy", null)
  iam                           = lookup(each.value, "iam", {})
  iam_bindings                  = lookup(each.value, "iam_bindings", {})
  iam_bindings_additive         = lookup(each.value, "iam_bindings_additive", {})
  iam_by_principals             = lookup(each.value, "iam_by_principals", {})
  iam_by_principals_additive    = lookup(each.value, "iam_by_principals_additive", {})
  iam_by_principals_conditional = lookup(each.value, "iam_by_principals_conditional", {})
  iam_deny_policies             = lookup(each.value, "iam_deny_policies", {})
  logging_data_access           = lookup(each.value, "data_access_logs", {})
  logging_sinks                 = try(each.value.logging.sinks, {})
  model_armor_floor_setting     = lookup(each.value, "model_armor_floor_setting", null)
  scc_mute_configs              = lookup(each.value, "scc_mute_configs", {})
  tag_bindings                  = lookup(each.value, "tag_bindings", {})
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-1 : k => v.id
    })
    condition_vars = merge(
      local.ctx.condition_vars, {
        folder_ids = {
          for k, v in local.ctx_folder_ids : replace(k, "$folder_ids:", "") => v
        }
        projects = {
          for k, v in module.projects : k => v.project_id
        }
        tag_keys   = local.ctx_tag_keys
        tag_values = local.ctx_tag_values
      }
    )
    tag_vars = {
      projects     = merge(try(local.ctx.tag_vars.projects, {}), local.tag_vars_projects)
      organization = try(local.ctx.tag_vars.organization, {})
    }
    iam_principals  = local.ctx_iam_principals
    kms_keys        = merge(local.ctx.kms_keys, local.kms_keys)
    log_buckets     = merge(local.ctx.log_buckets, local.log_buckets)
    project_ids     = local.ctx_project_ids
    project_numbers = local.ctx_project_numbers
    pubsub_topics   = merge(local.ctx.pubsub_topics, local.pubsub_topics)
    storage_buckets = merge(local.ctx.storage_buckets, local.storage_buckets)
  })
}

module "folder-3" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 3
  }
  folder_create = lookup(each.value, "id", null) == null
  id            = lookup(each.value, "id", null)
  deletion_protection = coalesce(
    lookup(each.value, "deletion_protection", null), false
  )
  parent = coalesce(
    each.value.parent, "$folder_ids:${each.value.parent_key}"
  )
  name = try(each.value.name, null)
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["scc_sha_custom_modules"], k)
  }
  pam_entitlements        = lookup(each.value, "pam_entitlements", {})
  scc_sha_custom_modules  = lookup(each.value, "scc_sha_custom_modules", {})
  assured_workload_config = lookup(each.value, "assured_workload_config", null)
  logging_settings = anytrue([
    try(each.value.logging.storage_location, null) != null,
    try(each.value.logging.disable_default_sink, null) != null,
    try(each.value.logging.kms_key_name, null) != null,
  ]) ? lookup(each.value, "logging", null) : null
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-2 : k => v.id
    })
  })
  depends_on = [module.folder-2]
}

module "folder-3-iam" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 3
  }
  folder_create = false
  id            = module.folder-3[each.key].id
  asset_feeds   = lookup(each.value, "asset_feeds", {})
  asset_search  = lookup(each.value, "asset_search", {})
  org_policies  = lookup(each.value, "org_policies", {})
  # we do anything that can refer to IAM and custom roles in this call
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["pam_entitlements", "org_policies", "scc_mute_configs"], k)
  }
  autokey_config                = lookup(each.value, "autokey_config", null)
  cloud_armor_policy            = lookup(each.value, "cloud_armor_policy", null)
  contacts                      = lookup(each.value, "contacts", {})
  firewall_policy               = lookup(each.value, "firewall_policy", null)
  iam                           = lookup(each.value, "iam", {})
  iam_bindings                  = lookup(each.value, "iam_bindings", {})
  iam_bindings_additive         = lookup(each.value, "iam_bindings_additive", {})
  iam_by_principals             = lookup(each.value, "iam_by_principals", {})
  iam_by_principals_additive    = lookup(each.value, "iam_by_principals_additive", {})
  iam_by_principals_conditional = lookup(each.value, "iam_by_principals_conditional", {})
  iam_deny_policies             = lookup(each.value, "iam_deny_policies", {})
  logging_data_access           = lookup(each.value, "data_access_logs", {})
  logging_sinks                 = try(each.value.logging.sinks, {})
  model_armor_floor_setting     = lookup(each.value, "model_armor_floor_setting", null)
  scc_mute_configs              = lookup(each.value, "scc_mute_configs", {})
  tag_bindings                  = lookup(each.value, "tag_bindings", {})
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-2 : k => v.id
    })
    condition_vars = merge(
      local.ctx.condition_vars, {
        folder_ids = {
          for k, v in local.ctx_folder_ids : replace(k, "$folder_ids:", "") => v
        }
        projects = {
          for k, v in module.projects : k => v.project_id
        }
        tag_keys   = local.ctx_tag_keys
        tag_values = local.ctx_tag_values
      }
    )
    tag_vars = {
      projects     = merge(try(local.ctx.tag_vars.projects, {}), local.tag_vars_projects)
      organization = try(local.ctx.tag_vars.organization, {})
    }
    iam_principals  = local.ctx_iam_principals
    kms_keys        = merge(local.ctx.kms_keys, local.kms_keys)
    log_buckets     = merge(local.ctx.log_buckets, local.log_buckets)
    project_ids     = local.ctx_project_ids
    project_numbers = local.ctx_project_numbers
    pubsub_topics   = merge(local.ctx.pubsub_topics, local.pubsub_topics)
    storage_buckets = merge(local.ctx.storage_buckets, local.storage_buckets)
  })
}

module "folder-4" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 4
  }
  folder_create = lookup(each.value, "id", null) == null
  id            = lookup(each.value, "id", null)
  deletion_protection = coalesce(
    lookup(each.value, "deletion_protection", null), false
  )
  parent = coalesce(
    each.value.parent, "$folder_ids:${each.value.parent_key}"
  )
  name = try(each.value.name, null)
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["scc_sha_custom_modules"], k)
  }
  pam_entitlements        = lookup(each.value, "pam_entitlements", {})
  scc_sha_custom_modules  = lookup(each.value, "scc_sha_custom_modules", {})
  assured_workload_config = lookup(each.value, "assured_workload_config", null)
  logging_settings = anytrue([
    try(each.value.logging.storage_location, null) != null,
    try(each.value.logging.disable_default_sink, null) != null,
    try(each.value.logging.kms_key_name, null) != null,
  ]) ? lookup(each.value, "logging", null) : null
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-3 : k => v.id
    })
  })
  depends_on = [module.folder-3]
}

module "folder-4-iam" {
  source = "../folder"
  for_each = {
    for k, v in local.folders_input : k => v if v.level == 4
  }
  folder_create = false
  id            = module.folder-4[each.key].id
  asset_feeds   = lookup(each.value, "asset_feeds", {})
  asset_search  = lookup(each.value, "asset_search", {})
  org_policies  = lookup(each.value, "org_policies", {})
  # we do anything that can refer to IAM and custom roles in this call
  factories_config = {
    for k, v in lookup(each.value, "factories_config", {}) : k => try(pathexpand(
      var.factories_config.basepath == null || startswith(v, "/") || startswith(v, ".")
      ? v :
      "${var.factories_config.basepath}/${v}"
    ), null)
    if contains(["pam_entitlements", "org_policies", "scc_mute_configs"], k)
  }
  autokey_config                = lookup(each.value, "autokey_config", null)
  cloud_armor_policy            = lookup(each.value, "cloud_armor_policy", null)
  contacts                      = lookup(each.value, "contacts", {})
  firewall_policy               = lookup(each.value, "firewall_policy", null)
  iam                           = lookup(each.value, "iam", {})
  iam_bindings                  = lookup(each.value, "iam_bindings", {})
  iam_bindings_additive         = lookup(each.value, "iam_bindings_additive", {})
  iam_by_principals             = lookup(each.value, "iam_by_principals", {})
  iam_by_principals_additive    = lookup(each.value, "iam_by_principals_additive", {})
  iam_by_principals_conditional = lookup(each.value, "iam_by_principals_conditional", {})
  logging_data_access           = lookup(each.value, "data_access_logs", {})
  logging_sinks                 = try(each.value.logging.sinks, {})
  model_armor_floor_setting     = lookup(each.value, "model_armor_floor_setting", null)
  scc_mute_configs              = lookup(each.value, "scc_mute_configs", {})
  tag_bindings                  = lookup(each.value, "tag_bindings", {})
  iam_deny_policies             = lookup(each.value, "iam_deny_policies", {})
  context = merge(local.ctx, {
    folder_ids = merge(local.ctx.folder_ids, {
      for k, v in module.folder-3 : k => v.id
    })
    condition_vars = merge(
      local.ctx.condition_vars, {
        folder_ids = {
          for k, v in local.ctx_folder_ids : replace(k, "$folder_ids:", "") => v
        }
        projects = {
          for k, v in module.projects : k => v.project_id
        }
        tag_keys   = local.ctx_tag_keys
        tag_values = local.ctx_tag_values
      }
    )
    tag_vars = {
      projects     = merge(try(local.ctx.tag_vars.projects, {}), local.tag_vars_projects)
      organization = try(local.ctx.tag_vars.organization, {})
    }
    iam_principals  = local.ctx_iam_principals
    kms_keys        = merge(local.ctx.kms_keys, local.kms_keys)
    log_buckets     = merge(local.ctx.log_buckets, local.log_buckets)
    project_ids     = local.ctx_project_ids
    project_numbers = local.ctx_project_numbers
    pubsub_topics   = merge(local.ctx.pubsub_topics, local.pubsub_topics)
    storage_buckets = merge(local.ctx.storage_buckets, local.storage_buckets)
  })
}
