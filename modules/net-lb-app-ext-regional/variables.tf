/**
 * Copyright 2024 Google LLC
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

variable "address" {
  description = "Optional IP address used for the forwarding rule."
  type        = string
  default     = null
}

variable "context" {
  description = "Context-specific interpolations."
  type = object({
    addresses         = optional(map(string), {})
    locations         = optional(map(string), {})
    networks          = optional(map(string), {})
    project_ids       = optional(map(string), {})
    security_policies = optional(map(string), {})
    subnets           = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

variable "description" {
  description = "Optional description used for resources."
  type        = string
  default     = "Terraform managed."
}

variable "group_configs" {
  description = "Optional unmanaged groups to create. Can be referenced in backends via key or outputs."
  type = map(object({
    name        = optional(string)
    description = optional(string, "Terraform managed.")
    zone        = string
    instances   = optional(list(string))
    named_ports = optional(map(number), {})
    project_id  = optional(string)
  }))
  default  = {}
  nullable = false
}

variable "http_proxy_config" {
  description = "HTTP proxy configuration."
  type = object({
    name                   = optional(string)
    description            = optional(string, "Terraform managed.")
    http_keepalive_timeout = optional(string)
  })
  default  = {}
  nullable = false
}

variable "https_proxy_config" {
  description = "HTTPS proxy connfiguration."
  type = object({
    name                             = optional(string)
    description                      = optional(string, "Terraform managed.")
    certificate_manager_certificates = optional(list(string))
    certificate_map                  = optional(string)
    http_keepalive_timeout           = optional(string)
    quic_override                    = optional(string)
    server_tls_policy                = optional(string)
    ssl_policy                       = optional(string)
    ssl_policy_config = optional(object({
      name                      = optional(string)
      description               = optional(string, "Terraform managed.")
      custom_features           = optional(set(string))
      min_tls_version           = optional(string)
      post_quantum_key_exchange = optional(string)
      profile                   = optional(string)
    }))
  })
  default  = {}
  nullable = false
  validation {
    condition = (
      var.https_proxy_config.ssl_policy == null ||
      var.https_proxy_config.ssl_policy_config == null
    )
    error_message = "Only one of ssl_policy and ssl_policy_config can be set."
  }
  validation {
    condition = (
      try(var.https_proxy_config.ssl_policy_config.profile, null) == null ||
      contains(
        ["COMPATIBLE", "CUSTOM", "FIPS_202205", "MODERN", "RESTRICTED"],
        try(var.https_proxy_config.ssl_policy_config.profile, "")
      )
    )
    error_message = "Invalid SSL policy profile."
  }
  validation {
    condition = (
      try(var.https_proxy_config.ssl_policy_config.min_tls_version, null) == null ||
      contains(
        ["TLS_1_0", "TLS_1_1", "TLS_1_2", "TLS_1_3"],
        try(var.https_proxy_config.ssl_policy_config.min_tls_version, "")
      )
    )
    error_message = "Invalid SSL policy minimum TLS version."
  }
  validation {
    condition = (
      try(
        var.https_proxy_config.ssl_policy_config.post_quantum_key_exchange, null
      ) == null ||
      contains(
        ["DEFAULT", "DEFERRED", "ENABLED"],
        try(
          var.https_proxy_config.ssl_policy_config.post_quantum_key_exchange, ""
        )
      )
    )
    error_message = "Invalid SSL policy post-quantum key exchange value."
  }
  validation {
    condition = (
      try(var.https_proxy_config.ssl_policy_config.custom_features, null) == null
      ||
      try(var.https_proxy_config.ssl_policy_config.profile, null) == "CUSTOM"
    )
    error_message = "SSL policy custom features can only be set with the CUSTOM profile."
  }
}

variable "labels" {
  description = "Labels set on resources."
  type        = map(string)
  default     = {}
}

variable "name" {
  description = "Load balancer name."
  type        = string
}

variable "neg_configs" {
  description = "Optional network endpoint groups to create. Can be referenced in backends via key or outputs."
  type = map(object({
    project_id  = optional(string)
    description = optional(string)
    cloudfunction = optional(object({
      region          = string
      target_function = optional(string)
      target_urlmask  = optional(string)
    }))
    cloudrun = optional(object({
      region = string
      target_service = optional(object({
        name = string
        tag  = optional(string)
      }))
      target_urlmask = optional(string)
    }))
    gce = optional(object({
      network    = string
      subnetwork = string
      zone       = string
      # default_port = optional(number)
      endpoints = optional(map(object({
        instance   = string
        ip_address = string
        port       = number
      })), {})
    }))
    hybrid = optional(object({
      network = string
      zone    = string
      # re-enable once provider properly support this
      # default_port = optional(number)
      endpoints = optional(map(object({
        ip_address = string
        port       = number
      })), {})
    }))
    internet = optional(object({
      region  = string
      network = string
      endpoints = map(object({
        fqdn       = optional(string)
        ip_address = optional(string)
        port       = number
      }))
    }))
    psc = optional(object({
      region         = string
      target_service = string
      network        = optional(string)
      subnetwork     = optional(string)
    }))
  }))
  default  = {}
  nullable = false
  validation {
    condition = alltrue([
      for k, v in var.neg_configs : (
        (try(v.cloudfunction, null) == null ? 0 : 1) +
        (try(v.cloudrun, null) == null ? 0 : 1) +
        (try(v.gce, null) == null ? 0 : 1) +
        (try(v.hybrid, null) == null ? 0 : 1) +
        (try(v.internet, null) == null ? 0 : 1) +
        (try(v.psc, null) == null ? 0 : 1) == 1
      )
    ])
    error_message = "Only one type of NEG can be configured at a time."
  }
  validation {
    condition = alltrue([
      for k, v in var.neg_configs : (
        v.cloudrun == null
        ? true
        : v.cloudrun.target_urlmask != null || v.cloudrun.target_service != null
      )
    ])
    error_message = "Cloud Run NEGs need either target service or target urlmask defined."
  }
  validation {
    condition = alltrue([
      for k, v in var.neg_configs : (
        v.cloudfunction == null
        ? true
        : v.cloudfunction.target_urlmask != null || v.cloudfunction.target_function != null
      )
    ])
    error_message = "Cloud Function NEGs need either target function or target urlmask defined."
  }
  validation {
    condition = alltrue([
      for k, v in var.neg_configs : (
        v.internet == null
        ? true
        : alltrue([
          for ek, ev in v.internet.endpoints : (ev.fqdn != null || ev.ip_address != null)
        ])
      )
    ])
    error_message = "Internet NEG endpoints must specify either fqdn or ip_address."
  }
}

variable "network_tier_standard" {
  description = "Use standard network tier."
  type        = bool
  nullable    = false
  default     = true
}

variable "ports" {
  description = "Optional ports for HTTP load balancer."
  type        = list(string)
  default     = null
  validation {
    condition     = length(coalesce(var.ports, [])) <= 1
    error_message = "Application Load Balancer supports at most one port per forwarding rule."
  }
}

variable "project_id" {
  description = "Project id."
  type        = string
}

variable "protocol" {
  description = "Protocol supported by this load balancer."
  type        = string
  default     = "HTTP"
  nullable    = false
  validation {
    condition = (
      var.protocol == null || var.protocol == "HTTP" || var.protocol == "HTTPS"
    )
    error_message = "Protocol must be HTTP or HTTPS"
  }
}

variable "region" {
  description = "Region where the load balancer is created."
  type        = string
}

variable "ssl_certificates" {
  description = "SSL target proxy certificates (only if protocol is HTTPS) for existing, custom, and managed certificates."
  type = object({
    certificate_ids = optional(list(string), [])
    create_configs = optional(map(object({
      name        = optional(string)
      certificate = string
      private_key = string
    })), {})
  })
  default  = {}
  nullable = false
}


variable "vpc_config" {
  description = "VPC-level configuration."
  type = object({
    network = string
  })
  nullable = false
}

