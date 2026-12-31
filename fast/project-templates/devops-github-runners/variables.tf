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

variable "context" {
  description = "Context-specific interpolations."
  type = object({
    custom_roles   = optional(map(string), {})
    iam_principals = optional(map(string), {})
    locations      = optional(map(string), {})
    networks       = optional(map(string), {})
    project_ids    = optional(map(string), {})
    subnets        = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

variable "crema_config" {
  description = "CREMA 2.0 autoscaler configuration."
  type = object({
    base_image_uri               = optional(string)
    cooldown_period              = optional(number, 840)
    image                        = optional(string)
    max_replicas                 = optional(number, 10)
    min_replicas                 = optional(number, 0)
    polling_interval             = optional(number, 15)
    target_workflow_queue_length = optional(number, 1)
  })
  default  = {}
  nullable = false
}

variable "deletion_protection" {
  description = "Deletion protection for Cloud Run services and worker pool."
  type        = bool
  default     = true
  nullable    = false
}

variable "github_config" {
  description = "GitHub organization and GitHub App configuration."
  type = object({
    app_id              = string
    app_installation_id = string
    organization        = string
    runner_group_id     = optional(number, 1)
  })
  nullable = false
}

variable "jit_broker_config" {
  description = "Internal-only JIT Broker Cloud Run service configuration."
  type = object({
    cpu           = optional(string, "1")
    image         = optional(string)
    max_instances = optional(number, 5)
    memory        = optional(string, "512Mi")
    min_instances = optional(number, 0)
  })
  default  = {}
  nullable = false
  validation {
    condition = (
      var.jit_broker_config.image == null
      ? true
      : !endswith(var.jit_broker_config.image, ":latest")
    )
    error_message = "jit_broker_config.image must not use ':latest'."
  }
}

variable "labels" {
  description = "Labels applied to created resources."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "network_config" {
  description = "VPC and subnet for Direct VPC Egress (internal-only mode)."
  type = object({
    egress  = optional(string, "ALL_TRAFFIC")
    network = string
    subnet  = string
    tags    = optional(list(string))
  })
  nullable = false
  validation {
    condition = contains(
      ["ALL_TRAFFIC", "PRIVATE_RANGES_ONLY"], var.network_config.egress
    )
    error_message = "egress must be ALL_TRAFFIC or PRIVATE_RANGES_ONLY."
  }
}

variable "prefix" {
  description = "Optional prefix applied to all resource names."
  type        = string
  default     = null
  validation {
    condition = (
      var.prefix == null ? true : can(regex("^[a-z0-9-]+$", var.prefix))
    )
    error_message = "Prefix allows lowercase letters, numbers, and hyphens."
  }
}

variable "project_id" {
  description = "Project id where runner infrastructure will be deployed."
  type        = string
  nullable    = false
}

variable "region" {
  description = "GCP region for Cloud Run and Artifact Registry resources."
  type        = string
  default     = "us-central1"
  nullable    = false
}

variable "repository_name" {
  description = "Artifact Registry Docker repository base name."
  type        = string
  default     = "github-runners"
  nullable    = false
}

variable "runner_config" {
  description = "Self-hosted GitHub Actions runner worker pool configuration."
  type = object({
    cpu    = optional(string, "4")
    image  = optional(string)
    labels = optional(list(string), ["self-hosted", "cloud-run"])
    memory = optional(string, "8Gi")
  })
  default  = {}
  nullable = false
  validation {
    condition = (
      var.runner_config.image == null
      ? true
      : !endswith(var.runner_config.image, ":latest")
    )
    error_message = "runner_config.image must not use ':latest'."
  }
}

variable "secret_replica_locations" {
  description = "Optional Secret Manager replica regions (null = global)."
  type        = list(string)
  default     = null
}

variable "service_accounts" {
  description = "Service account emails or $iam_principals references."
  type = object({
    builder    = string
    crema      = string
    jit_broker = string
    worker     = string
  })
  nullable = false
}
