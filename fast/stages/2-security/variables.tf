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

variable "context" {
  description = "Context-specific interpolations."
  type = object({
    ca_ids           = optional(map(string), {})
    ca_pools         = optional(map(string), {})
    cidr_ranges      = optional(map(string), {})
    cidr_ranges_sets = optional(map(list(string)), {})
    condition_vars   = optional(map(map(string)), {})
    custom_roles     = optional(map(string), {})
    email_addresses  = optional(map(string), {})
    folder_ids       = optional(map(string), {})
    iam_principals   = optional(map(string), {})
    locations        = optional(map(string), {})
    project_ids      = optional(map(string), {})
    project_numbers  = optional(map(string), {})
    storage_buckets  = optional(map(string), {})
    tag_keys         = optional(map(string), {})
    tag_values       = optional(map(string), {})
    tag_vars = optional(object({
      projects     = optional(map(map(string)), {})
      organization = optional(map(string), {})
    }), {})
    vpc_sc_perimeters = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

variable "factories_config" {
  description = "Configuration for the resource factories or external data."
  type = object({
    dataset = optional(string, "datasets/classic")
    paths = optional(object({
      certificate_authorities = optional(string) # "certificate-authorities"
      defaults                = optional(string, "defaults.yaml")
      folders                 = optional(string, "folders")
      keyrings                = optional(string, "keyrings")
      projects                = optional(string, "projects")
      scc_mute_configs        = optional(string, "scc-mute-configs")
      security_policies       = optional(string, "security-policies")
    }), {})
  })
  nullable = false
  default  = {}
}
