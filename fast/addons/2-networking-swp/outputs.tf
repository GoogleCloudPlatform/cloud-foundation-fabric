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
  _o_cas = flatten([
    for k, v in module.cas : [
      for name, chain in v.ca_chains : {
        chain = chain
        key   = "${k}-${name}"
      }
    ]
  ])
  ca_chains = {
    for k in local._o_cas : k.key => k.chain
  }
  tfvars = {
    swp_ca_chains = local.ca_chains
    swp_cas_pool_ids = {
      for k, v in module.cas : k => v.ca_pool_id
    }
    swp_gateway_addresses = {
      for k, v in module.swp : k => v.gateway.addresses
    }
    swp_gateway_ids = {
      for k, v in module.swp : k => v.id
    }
    swp_gateway_ports = {
      for k, v in module.swp : k => v.gateway.ports
    }
    swp_gateway_security_policy_ids = {
      for k, v in module.swp : k => v.gateway_security_policy
    }
    swp_service_attachment_ids = {
      for k, v in module.swp : k => v.service_attachment
    }
  }
}

output "cas_pool_ids" {
  description = "Certificate Authority Service pool ids."
  value       = local.tfvars.swp_cas_pool_ids
}

output "gateway_security_policies" {
  description = "The gateway security policy resources."
  value       = local.tfvars.swp_gateway_security_policy_ids
}

output "gateways" {
  description = "The gateway resources."
  value       = { for k, v in module.swp : k => v.gateway }
}

output "ids" {
  description = "Gateway IDs."
  value       = local.tfvars.swp_gateway_ids
}

output "service_attachments" {
  description = "Service attachment IDs."
  value       = local.tfvars.swp_service_attachment_ids
}

output "swp_gateway_addresses" {
  description = "SWP gateway IP addresses."
  value       = local.tfvars.swp_gateway_addresses
}

output "swp_gateway_ports" {
  description = "SWP gateway ports."
  value       = local.tfvars.swp_gateway_ports
}

resource "local_file" "ca_chains" {
  for_each        = var.outputs_location == null ? {} : local.ca_chains
  file_permission = "0644"
  filename        = "${try(pathexpand(var.outputs_location), "")}/ca-chains/2-networking-${var.name}/${each.key}.pem"
  content         = each.value
}

resource "google_storage_bucket_object" "ca_chains" {
  for_each = local.ca_chains
  bucket   = var.automation.outputs_bucket
  name     = "ca-chains/2-networking-${var.name}/${each.key}.pem"
  content  = each.value
}

resource "local_file" "tfvars" {
  for_each        = var.outputs_location == null ? {} : { 1 = 1 }
  file_permission = "0644"
  filename        = "${try(pathexpand(var.outputs_location), "")}/tfvars/2-networking-${var.name}.auto.tfvars.json"
  content         = jsonencode(local.tfvars)
}

resource "google_storage_bucket_object" "tfvars" {
  bucket  = var.automation.outputs_bucket
  name    = "tfvars/2-networking-${var.name}.auto.tfvars.json"
  content = jsonencode(local.tfvars)
}
