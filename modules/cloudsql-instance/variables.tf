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

variable "activation_policy" {
  description = "This variable specifies when the instance should be active. Can be either ALWAYS, NEVER or ON_DEMAND. Default is ALWAYS."
  type        = string
  default     = "ALWAYS"
  validation {
    condition     = var.activation_policy == "NEVER" || var.activation_policy == "ON_DEMAND" || var.activation_policy == "ALWAYS"
    error_message = "The variable activation_policy must be ALWAYS, NEVER or ON_DEMAND."
  }
  nullable = false
}

variable "availability_type" {
  description = "Availability type for the primary replica. Either `ZONAL` or `REGIONAL`."
  type        = string
  default     = "ZONAL"
}

variable "backup_configuration" {
  description = "Backup settings for primary instance. Set to null to leave existing GCP backup settings unmanaged. When set, all fields are managed by Terraform including disabling backups when enabled=false."
  nullable    = true
  type = object({
    enabled                        = optional(bool, false)
    binary_log_enabled             = optional(bool, false)
    start_time                     = optional(string, "23:00")
    location                       = optional(string)
    log_retention_days             = optional(number, 7)
    point_in_time_recovery_enabled = optional(bool)
    retention_count                = optional(number, 7)
    retain_backups_on_delete       = optional(bool)
    final_backup = optional(object({
      enabled        = optional(bool, false)
      retention_days = optional(number)
    }))
  })
  default = null
}

variable "collation" {
  description = "The name of server instance collation."
  type        = string
  default     = null
}

variable "connector_enforcement" {
  description = "Specifies if connections must use Cloud SQL connectors."
  type        = string
  default     = null
}

variable "context" {
  description = "Context-specific interpolations."
  type = object({
    ca_pools    = optional(map(string), {})
    kms_keys    = optional(map(string), {})
    locations   = optional(map(string), {})
    networks    = optional(map(string), {})
    project_ids = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

variable "data_api_access" {
  description = "Access to the Cloud SQL Data API. Either `ALLOW_DATA_API` or `DISALLOW_DATA_API`."
  type        = string
  default     = null
  nullable    = true
  validation {
    condition     = var.data_api_access == null || contains(["ALLOW_DATA_API", "DISALLOW_DATA_API"], var.data_api_access)
    error_message = "The data_api_access must be one of 'ALLOW_DATA_API' or 'DISALLOW_DATA_API'."
  }
}

variable "data_cache" {
  description = "Enable data cache. Only used for Enterprise MYSQL and PostgreSQL."
  type        = bool
  nullable    = false
  default     = false
}

variable "database_version" {
  description = "Database type and version to create."
  type        = string
}

variable "databases" {
  description = "Databases to create once the primary instance is created."
  type        = list(string)
  default     = null
}

variable "disk_autoresize" {
  description = "Enable automatic disk resize, capped by disk_autoresize_limit."
  type        = bool
  default     = true
  nullable    = false
}

variable "disk_autoresize_limit" {
  description = "The maximum size to which storage capacity can be automatically increased. The default value is 0, which specifies that there is no limit."
  type        = number
  default     = 0
}

variable "disk_size" {
  description = "Disk size in GB. Acts as the initial minimum size when disk_autoresize is true, or a fixed size when disk_autoresize is false."
  type        = number
  default     = null
}

variable "disk_type" {
  description = "The type of data disk: `PD_SSD` or `PD_HDD`."
  type        = string
  default     = "PD_SSD"
}

variable "edition" {
  description = "The edition of the instance, can be ENTERPRISE or ENTERPRISE_PLUS."
  type        = string
  default     = "ENTERPRISE"
}

variable "enable_dataplex_integration" {
  description = "Enable Dataplex integration to publish database metadata to Knowledge Catalog. Only applied to the primary instance; unset means disabled."
  type        = bool
  default     = null
}

variable "encryption_key_name" {
  description = "The full path to the encryption key used for the CMEK disk encryption of the primary instance."
  type        = string
  default     = null
}

variable "flags" {
  description = "Map FLAG_NAME=>VALUE for database-specific tuning."
  type        = map(string)
  default     = null
}

variable "gcp_deletion_protection" {
  description = "Set Google's deletion protection attribute which applies across all surfaces (UI, API, & Terraform)."
  type        = bool
  default     = true
  nullable    = false
}

variable "insights_config" {
  description = "Query Insights configuration. Defaults to null which disables Query Insights."
  type = object({
    query_string_length             = optional(number, 1024)
    record_application_tags         = optional(bool, false)
    record_client_address           = optional(bool, false)
    query_plans_per_minute          = optional(number, 5)
    enhanced_query_insights_enabled = optional(bool, false)
  })
  default = null
}

variable "labels" {
  description = "Labels to be attached to all instances."
  type        = map(string)
  default     = null
}

variable "maintenance_config" {
  description = "Set maintenance window configuration and maintenance deny period (up to 90 days). Date format: 'yyyy-mm-dd'."
  type = object({
    maintenance_window = optional(object({
      day          = optional(number)
      hour         = number
      update_track = optional(string, null)
    }), null)
    deny_maintenance_period = optional(object({
      start_date = string
      end_date   = string
      start_time = optional(string, "00:00:00")
    }), null)
  })
  default = {}
  validation {
    condition = (
      try(var.maintenance_config.maintenance_window, null) == null ? true : (
        # Maintenance window day validation below
        var.maintenance_config.maintenance_window.day == null || (
          var.maintenance_config.maintenance_window.day >= 1 &&
          var.maintenance_config.maintenance_window.day <= 7
        ) &&
        # Maintenance window hour validation below
        var.maintenance_config.maintenance_window.hour >= 0 &&
        var.maintenance_config.maintenance_window.hour <= 23 &&
        # Maintenance window update_track validation below
        try(var.maintenance_config.maintenance_window.update_track, null) == null ? true :
        contains(["canary", "stable", "week5"], var.maintenance_config.maintenance_window.update_track)
      )
    )
    error_message = "Maintenance window day must be between 1 and 7 or null, maintenance window hour must be between 0 and 23 and maintenance window update_track must be 'stable', 'canary', or 'week5'."
  }
}

variable "managed_connection_pooling_config" {
  description = "Configuration for Managed Connection Pooling. NOTE: This feature is only available for PostgreSQL on Enterprise Plus edition instances."
  type = object({
    enabled = optional(bool, false)
    flags   = optional(map(string), {})
  })
  default  = {}
  nullable = false
}

variable "name" {
  description = "Name of primary instance."
  type        = string
}

variable "network_config" {
  description = "Network configuration for the instance. Only one between private_network and psc_config can be used."
  type = object({
    authorized_networks = optional(map(string))
    connectivity = object({
      public_ipv4 = optional(bool, false)
      psa_config = optional(object({
        private_network = string
        allocated_ip_ranges = optional(object({
          primary = optional(string)
          replica = optional(string)
        }))
      }))
      psc_allowed_consumer_projects = optional(list(string)) # OBSOLETE. See validation below.
      psc_config = optional(object({
        allowed_consumer_projects          = optional(list(string))
        network_attachment_uri             = optional(string)
        psc_auto_connection_policy_enabled = optional(bool)
        psc_auto_connections = optional(list(object({
          consumer_network            = string
          consumer_service_project_id = optional(string)
        })))
        psc_auto_dns_enabled = optional(bool)
        # only supported for ENTERPRISE_PLUS primary instances
        psc_write_endpoint_dns_enabled = optional(bool)
      }))
      enable_private_path_for_services = optional(bool, false)
    })
  })
  validation {
    condition = (
      try(var.network_config.connectivity, null) == null ? true : (
        var.network_config.connectivity.psc_allowed_consumer_projects == null ||
        length(var.network_config.connectivity.psc_allowed_consumer_projects) == 0
      )
    )
    error_message = "network_config.connectivity.psc_allowed_consumer_projects is obsolete. Use network_config.connectivity.psc_config.allowed_consumer_projects instead."
  }
}

variable "password_validation_policy" {
  description = "Password validation policy configuration for instances."
  type = object({
    enabled = optional(bool, true)
    # change interval is only supported for postgresql
    change_interval             = optional(number)
    default_complexity          = optional(bool)
    disallow_username_substring = optional(bool)
    min_length                  = optional(number)
    reuse_interval              = optional(number)
  })
  default = null
}

variable "prefix" {
  description = "Optional prefix used to generate instance names."
  type        = string
  default     = null
  validation {
    condition     = var.prefix != ""
    error_message = "Prefix cannot be empty, please use null instead."
  }
}

variable "project_id" {
  description = "The ID of the project where this instances will be created."
  type        = string
}

variable "region" {
  description = "Region of the primary instance."
  type        = string
}

variable "replicas" {
  description = "Map of NAME=> {REGION, KMS_KEY, AVAILABILITY_TYPE, TIER} for additional read replicas. Set TIER to override the primary's machine type per replica. Set to null to disable replica creation."
  type = map(object({
    region                           = string
    encryption_key_name              = optional(string)
    availability_type                = optional(string)
    tier                             = optional(string)
    ca_pool                          = optional(string)
    custom_subject_alternative_names = optional(list(string))
  }))
  default  = {}
  nullable = false
  validation {
    condition = alltrue([
      for v in values(var.replicas) : (
        (v.ca_pool == null && v.custom_subject_alternative_names == null) ||
        try(var.ssl.server_ca.mode, null) == "CUSTOMER_MANAGED_CAS_CA"
      )
    ])
    error_message = "Replica ca_pool and custom_subject_alternative_names require ssl.server_ca.mode to be CUSTOMER_MANAGED_CAS_CA."
  }
}

variable "root_password" {
  description = "Root password of the Cloud SQL instance, or flag to create a random password. Required for MS SQL Server."
  type = object({
    password        = optional(string)
    random_password = optional(bool, false)
  })
  default  = {}
  nullable = false
  validation {
    condition     = !(var.root_password.password != null && var.root_password.random_password)
    error_message = "Cannot provide root_password.password and root_password.random_password at the same time"
  }
}

variable "ssl" {
  description = "Setting to enable SSL, set config and certificates."
  type = object({
    client_certificates = optional(list(string))
    # More details @ https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/sql_database_instance#ssl_mode
    mode = optional(string)
    server_ca = optional(object({
      ca_pool                          = optional(string)
      custom_subject_alternative_names = optional(list(string))
      mode                             = optional(string)
      rotation_mode                    = optional(string)
    }), {})
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.ssl.mode == null || var.ssl.mode == "ALLOW_UNENCRYPTED_AND_ENCRYPTED" || var.ssl.mode == "ENCRYPTED_ONLY" || var.ssl.mode == "TRUSTED_CLIENT_CERTIFICATE_REQUIRED"
    error_message = "The variable mode can be ALLOW_UNENCRYPTED_AND_ENCRYPTED, ENCRYPTED_ONLY for all, or TRUSTED_CLIENT_CERTIFICATE_REQUIRED for PostgreSQL or MySQL."
  }
  validation {
    condition = (
      try(var.ssl.server_ca.mode, null) == null || contains([
        "GOOGLE_MANAGED_INTERNAL_CA",
        "GOOGLE_MANAGED_CAS_CA",
        "CUSTOMER_MANAGED_CAS_CA"
      ], coalesce(try(var.ssl.server_ca.mode, null), "NONE"))
    )
    error_message = "The server_ca.mode must be GOOGLE_MANAGED_INTERNAL_CA, GOOGLE_MANAGED_CAS_CA, or CUSTOMER_MANAGED_CAS_CA."
  }
  validation {
    condition = (
      try(var.ssl.server_ca.rotation_mode, null) == null || contains([
        "NO_AUTOMATIC_ROTATION",
        "AUTOMATIC_ROTATION_DURING_MAINTENANCE"
      ], coalesce(try(var.ssl.server_ca.rotation_mode, null), "NONE"))
    )
    error_message = "The server_ca.rotation_mode must be NO_AUTOMATIC_ROTATION or AUTOMATIC_ROTATION_DURING_MAINTENANCE."
  }
  validation {
    condition = (
      try(var.ssl.server_ca.rotation_mode, null) != (
        "AUTOMATIC_ROTATION_DURING_MAINTENANCE"
        ) || contains([
          "GOOGLE_MANAGED_CAS_CA",
          "CUSTOMER_MANAGED_CAS_CA"
      ], coalesce(try(var.ssl.server_ca.mode, null), "NONE"))
    )
    error_message = "AUTOMATIC_ROTATION_DURING_MAINTENANCE requires server_ca.mode to be GOOGLE_MANAGED_CAS_CA or CUSTOMER_MANAGED_CAS_CA."
  }
  validation {
    condition = (
      try(var.ssl.server_ca.mode, null) == "CUSTOMER_MANAGED_CAS_CA"
      ? try(var.ssl.server_ca.ca_pool, null) != null
      : (
        try(var.ssl.server_ca.ca_pool, null) == null &&
        try(var.ssl.server_ca.custom_subject_alternative_names, null) == null
      )
    )
    error_message = "The server_ca.ca_pool is required for CUSTOMER_MANAGED_CAS_CA, and ca_pool and custom_subject_alternative_names are only valid in that mode."
  }
}

variable "terraform_deletion_protection" {
  description = "Prevent terraform from deleting instances."
  type        = bool
  default     = true
  nullable    = false
}

variable "tier" {
  description = "The machine type to use for the instances."
  type        = string
}

variable "time_zone" {
  description = "The time_zone to be used by the database engine (supported only for SQL Server), in SQL Server timezone format."
  type        = string
  default     = null
}

variable "users" {
  description = "Map of users to create in the primary instance (and replicated to other replicas). For MySQL, anything after the first `@` (if present) will be used as the user's host. Set PASSWORD to null if you want to get an autogenerated password. The user types available are: 'BUILT_IN', 'CLOUD_IAM_USER' or 'CLOUD_IAM_SERVICE_ACCOUNT'."
  type = map(object({
    password         = optional(string)
    password_version = optional(number)
    type             = optional(string, "BUILT_IN")
    database_roles   = optional(list(string))
  }))
  default  = {}
  nullable = false
}
