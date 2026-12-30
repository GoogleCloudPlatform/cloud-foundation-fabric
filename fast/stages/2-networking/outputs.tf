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
  tfvars = {
    host_project_ids     = module.projects.project_ids
    host_project_numbers = module.projects.project_numbers
    network_attachment_ids = {
      for vpc_key, vpc in module.vpc-factory.vpcs :
      vpc_key => vpc.network_attachment_ids
    }
    networking_security_policies = {
      for k, v in module.security-policies : k => v.id
    }
    psc_endpoints = merge([
      for vpc_key, mod in module.vpc-psc-endpoints : {
        for k, v in mod.global_apis : "${vpc_key}/${k}" => format(
          "//compute.googleapis.com/projects/%s/global/forwardingRules/%s",
          v.forwarding_rule.project,
          v.forwarding_rule.forwarding_rule_id
        )
      }
    ]...)
    subnet_ips = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => vpc.subnet_ips
    }
    subnet_self_links = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => vpc.subnet_ids
    }
    subnet_private_nat_self_links = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => {
        for subnet_key, subnet in vpc.subnets_private_nat : subnet_key => subnet.id
      }
    }
    subnet_proxy_only_self_links = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => {
        for subnet_key, subnet in vpc.subnets_proxy_only : subnet_key => subnet.id
      }
    }
    subnet_psc_self_links = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => {
        for subnet_key, subnet in vpc.subnets_psc : subnet_key => subnet.id
      }
    }
    vpc_self_links = {
      for vpc_key, vpc in module.vpc-factory.vpcs : vpc_key => vpc.id
    }
  }
}

# generate tfvars file for subsequent stages

resource "google_storage_bucket_object" "version" {
  count = (
    local.output_files.storage_bucket != null &&
    fileexists("fast_version.txt") ? 1 : 0
  )
  bucket = local.output_files.storage_bucket
  name   = "versions/${local.defaults.stage_name}-version.txt"
  source = "fast_version.txt"
  source_md5hash = (
    fileexists("fast_version.txt") ? filemd5("fast_version.txt") : null
  )
}

resource "local_file" "tfvars" {
  for_each        = local.output_files.local_path == null ? {} : { 1 = 1 }
  file_permission = "0644"
  filename        = "${pathexpand(local.output_files.local_path)}/tfvars/${local.defaults.stage_name}.auto.tfvars.json"
  content         = jsonencode(local.tfvars)
}

resource "google_storage_bucket_object" "tfvars" {
  count          = local.output_files.storage_bucket != null ? 1 : 0
  bucket         = local.output_files.storage_bucket
  name           = "tfvars/${local.defaults.stage_name}.auto.tfvars.json"
  content        = jsonencode(local.tfvars)
  source_md5hash = md5(jsonencode(local.tfvars))
}

# outputs

output "host_project_ids" {
  description = "Project IDs."
  value       = local.tfvars.host_project_ids
}

output "host_project_numbers" {
  description = "Project numbers."
  value       = local.tfvars.host_project_numbers
}

output "network_attachment_ids" {
  description = "PSC network attachment ids."
  value       = local.tfvars.network_attachment_ids
}

output "psc_endpoints" {
  description = "Global PSC-for-Google-APIs forwarding rule IDs in ACM format."
  value       = local.tfvars.psc_endpoints
}

output "security_policies" {
  description = "Hierarchical security policy ids."
  value       = local.tfvars.networking_security_policies
}

output "subnet_ips" {
  description = "Subnet IP ranges."
  value       = local.tfvars.subnet_ips
}

output "subnet_private_nat_self_links" {
  description = "Subnet private NAT self-links."
  value       = local.tfvars.subnet_private_nat_self_links
}

output "subnet_proxy_only_self_links" {
  description = "Subnet proxy-only self-links."
  value       = local.tfvars.subnet_proxy_only_self_links
}

output "subnet_psc_self_links" {
  description = "Subnet PSC self-links."
  value       = local.tfvars.subnet_psc_self_links
}

output "subnet_self_links" {
  description = "Subnet self-links."
  value       = local.tfvars.subnet_self_links
}

output "vpc_self_links" {
  description = "VPC self-links."
  value       = local.tfvars.vpc_self_links
}
