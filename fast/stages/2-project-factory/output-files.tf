/**
 * Copyright 2025 Google LLC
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
  # output files configurations
  _of_p = try(local.defaults.output_files.providers_pattern, {})
  _of_ws_prefix = (
    terraform.workspace == "default" ? "" : "${terraform.workspace}/"
  )
  _of = {
    bucket     = try(local.defaults.output_files.storage_bucket, null)
    local_path = try(local.defaults.output_files.local_path, null)
    p_bucket   = try(local._of_p.storage_bucket, null)
    p_folders_create = coalesce(
      try(local._of_p.storage_folders_create, null), true
    )
    p_ro         = try(local._of_p.service_accounts_match.ro, null)
    p_rw         = try(local._of_p.service_accounts_match.rw, null)
    p_set_prefix = coalesce(try(local._of_p.set_prefix, null), true)
    providers    = try(local.defaults.output_files.providers, {})
  }
  _of_p_self_bucket = (
    local._of.p_bucket == null
    ? false
    : startswith(local._of.p_bucket, "$storage_buckets:_self_/")
  )
  _of_p_self_suffix = (
    local._of_p_self_bucket
    ? trimprefix(local._of.p_bucket, "$storage_buckets:_self_/")
    : null
  )
  _of_p_use = local._of.p_bucket != null && (
    local._of.p_ro != null || local._of.p_rw != null
  )
  # pattern projects with service account and per-project bucket dereferencing
  _of_p_projects = !local._of_p_use ? {} : {
    for k, v in module.factory.projects : k => {
      bucket = (
        !local._of_p_self_bucket
        ? local._of.p_bucket
        : (
          contains(
            keys(local.of_storage_buckets),
            "$storage_buckets:${k}/${local._of_p_self_suffix}"
          )
          ? "$storage_buckets:${k}/${local._of_p_self_suffix}"
          : null
        )
      )
      ro = local._of.p_ro == null ? null : lookup(
        module.factory.service_account_emails, "${k}/${local._of.p_ro}", null
      )
      rw = local._of.p_rw == null ? null : lookup(
        module.factory.service_account_emails, "${k}/${local._of.p_rw}", null
      )
    }
  }
  # merge single and pattern providers dereferencing service accounts
  _of_providers = merge(
    # single providers
    local._of.providers == null ? {} : {
      for k, v in local._of.providers : k => {
        filename = "${local._of_ws_prefix}${k}"
        prefix = (
          lookup(v, "set_prefix", true) == true
          ? "${local._of_ws_prefix}${k}"
          : null
        )
        # single providers can reference external service accounts
        service_account = (
          lookup(v, "service_account", null) == null
          ? null
          : lookup(
            local.of_service_accounts, v.service_account, v.service_account
          )
        )
        storage_bucket = lookup(v, "storage_bucket", null)
      }
    },
    # pattern providers, read-only service account
    local._of.p_ro == null ? {} : {
      for k, v in local._of_p_projects : "${k}-ro" => {
        filename = "${local._of_ws_prefix}${k}-ro"
        prefix = (
          local._of.p_set_prefix ? "${local._of_ws_prefix}${k}" : null
        )
        service_account = v.ro
        storage_bucket  = v.bucket
      } if v.bucket != null && v.ro != null
    },
    # pattern providers, read-write service account
    local._of.p_rw == null ? {} : {
      for k, v in local._of_p_projects : "${k}-rw" => {
        filename = "${local._of_ws_prefix}${k}-rw"
        prefix = (
          local._of.p_set_prefix ? "${local._of_ws_prefix}${k}" : null
        )
        service_account = v.rw
        storage_bucket  = v.bucket
      } if v.bucket != null && v.rw != null
    }
  )
  # expose pattern config and data for managed folders
  of_p = merge(
    {
      for k, v in local._of : substr(k, 2, -1) => v if startswith(k, "p_")
    },
    {
      bucket_self = local._of_p_self_bucket
      projects = {
        for k, v in local._of_p_projects :
        "${local._of_ws_prefix}${k}" => v
        if v.bucket != null && (v.ro != null || v.rw != null)
      }
    }
  )
  # expand local files paths
  of_paths = {
    local = (
      local._of.local_path == null ? null : pathexpand(local._of.local_path)
    )
    template = pathexpand(coalesce(
      try(local.defaults.output_files.providers_template_path, null),
      "assets/providers.tf.tpl"
    ))
  }
  # filter provider definitions based on bucket and service account existence
  of_providers = {
    for k, v in local._of_providers : k => v
    if v.storage_bucket != null && v.service_account != null
  }
  of_providers_content = {
    for k, v in local.of_providers : k => templatestring(local.of_template, {
      bucket = lookup(
        local.of_storage_buckets,
        v.storage_bucket,
        v.storage_bucket
      )
      prefix          = v.prefix
      service_account = v.service_account
    })
  }
  # list of service accounts for dereferencing single providers
  of_service_accounts = {
    for k, v in module.factory.service_account_emails :
    "$iam_principals:service_accounts/${k}" => v
  }
  # dereference output files buckets
  of_storage_bucket = local._of.bucket == null ? null : lookup(
    local.of_storage_buckets, local._of.bucket, local._of.bucket
  )
  # list of storage buckets for dereferencing output files bucket
  of_storage_buckets = {
    for k, v in merge(
      var.storage_buckets, module.factory.storage_buckets
    ) : "$storage_buckets:${k}" => v
  }
  # providers template
  of_template = file(local.of_paths.template)
  # tfvars files are generated for each project that has a providers file
  of_tfvars_projects = distinct([
    for k, v in local._of_p_projects : k
    if v.bucket != null && (v.ro != null || v.rw != null)
  ])
}

resource "local_file" "providers" {
  for_each        = local.of_paths.local == null ? {} : local.of_providers
  file_permission = "0644"
  filename = (
    "${local.of_paths.local}/providers/${each.value.filename}-providers.tf"
  )
  content = local.of_providers_content[each.key]
}

resource "local_file" "tfvars" {
  for_each = toset(
    local.of_paths.local == null ? [] : local.of_tfvars_projects
  )
  file_permission = "0644"
  filename = (
    "${local.of_paths.local}/tfvars/${local._of_ws_prefix}${each.value}.auto.tfvars.json"
  )
  content = jsonencode(module.factory.projects[each.value])
}

resource "google_storage_bucket_object" "providers" {
  for_each       = local.of_storage_bucket == null ? {} : local.of_providers
  bucket         = local.of_storage_bucket
  name           = "providers/${each.value.filename}-providers.tf"
  content        = local.of_providers_content[each.key]
  source_md5hash = md5(local.of_providers_content[each.key])
}

resource "google_storage_bucket_object" "tfvars" {
  for_each = toset(
    local.of_storage_bucket == null ? [] : local.of_tfvars_projects
  )
  bucket         = local.of_storage_bucket
  name           = "tfvars/${local._of_ws_prefix}${each.value}.auto.tfvars.json"
  content        = jsonencode(module.factory.projects[each.value])
  source_md5hash = md5(jsonencode(module.factory.projects[each.value]))
}
