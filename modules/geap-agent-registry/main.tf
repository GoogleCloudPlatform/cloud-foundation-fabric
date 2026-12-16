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
  _ctx_p = "$"
  _factory_path = pathexpand(
    coalesce(var.factories_config.services, "-")
  )
  _factory_services = {
    for f in try(fileset(local._factory_path, "**/*.yaml"), []) :
    trimsuffix(basename(f), ".yaml") => yamldecode(
      file("${local._factory_path}/${f}")
    )
  }
  # services defined in the variable override those from the factory
  _services = merge(
    {
      for k, v in local._factory_services : k => {
        content      = try(v.content, null)
        description  = try(v.description, null)
        display_name = try(v.display_name, null)
        location     = try(v.location, null)
        protocol     = try(v.protocol, null)
        type         = try(v.type != null ? v.type : "endpoint", "endpoint")
        url          = try(v.url, null)
      }
    },
    var.services
  )
  # The spec type is derived from the presence of spec content: each
  # service type only supports NO_SPEC and the value below.
  _spec_types = {
    agent      = "A2A_AGENT_CARD"
    endpoint   = null
    mcp_server = "TOOL_SPEC"
  }
  ctx = {
    for k, v in var.context : k => {
      for kk, vv in v : "${local._ctx_p}${k}:${kk}" => vv
    } if !endswith(k, "_vars")
  }
  location = lookup(
    local.ctx.locations, var.location, var.location
  )
  project_id = lookup(
    local.ctx.project_ids, var.project_id, var.project_id
  )
  services = {
    for k, v in local._services : k => merge(v, {
      # try() treats strings that cannot be a path, such as long inline
      # JSON, as inline content instead of failing on stat.
      content = (
        v.content == null
        ? null
        : (
          try(fileexists(pathexpand(v.content)), false)
          ? file(pathexpand(v.content))
          : v.content
        )
      )
      location = (
        v.location == null
        ? local.location
        : lookup(local.ctx.locations, v.location, v.location)
      )
      protocol = (
        v.protocol == null
        ? (v.type == "mcp_server" ? "JSONRPC" : "HTTP_JSON")
        : v.protocol
      )
      spec_type = (
        v.content == null
        ? "NO_SPEC"
        : lookup(local._spec_types, v.type, null)
      )
    })
  }
  uri_prefix = "//agentregistry.googleapis.com/projects/${local.project_id}"
}

resource "google_agent_registry_service" "default" {
  for_each        = local.services
  project         = local.project_id
  location        = each.value.location
  service_id      = each.key
  display_name    = each.value.display_name
  description     = each.value.description
  deletion_policy = var.deletion_policy

  dynamic "interfaces" {
    for_each = each.value.spec_type == "A2A_AGENT_CARD" ? [] : [""]
    content {
      url              = each.value.url
      protocol_binding = each.value.protocol
    }
  }

  dynamic "agent_spec" {
    for_each = each.value.type == "agent" ? [""] : []
    content {
      type    = each.value.spec_type
      content = each.value.content
    }
  }

  dynamic "endpoint_spec" {
    for_each = each.value.type == "endpoint" ? [""] : []
    content {
      type = each.value.spec_type
    }
  }

  dynamic "mcp_server_spec" {
    for_each = each.value.type == "mcp_server" ? [""] : []
    content {
      type    = each.value.spec_type
      content = each.value.content
    }
  }

  # factory data bypasses variable validation, so the same rules are
  # checked here against both factory and variable services
  lifecycle {
    precondition {
      condition     = can(regex("^[a-z0-9-]{4,63}$", each.key))
      error_message = "Service '${each.key}': the service id must be 4-63 characters and contain only lowercase letters, digits, and hyphens."
    }
    precondition {
      condition = contains(
        ["agent", "endpoint", "mcp_server"], each.value.type
      )
      error_message = "Service '${each.key}': the type must be one of 'agent', 'endpoint', 'mcp_server'."
    }
    precondition {
      condition = contains(
        ["GRPC", "HTTP_JSON", "JSONRPC"], each.value.protocol
      )
      error_message = "Service '${each.key}': the protocol must be one of 'GRPC', 'HTTP_JSON', 'JSONRPC'."
    }
    precondition {
      condition = (
        each.value.type != "mcp_server" || each.value.protocol == "JSONRPC"
      )
      error_message = "Service '${each.key}': the protocol must be 'JSONRPC' when 'type' is 'mcp_server'."
    }
    precondition {
      condition = (
        each.value.type == "endpoint" || each.value.content != null
      )
      error_message = "Service '${each.key}': the 'content' must be set when 'type' is not 'endpoint'."
    }
    precondition {
      condition = (
        each.value.type != "endpoint" || each.value.content == null
      )
      error_message = "Service '${each.key}': the 'content' must not be set when 'type' is 'endpoint'."
    }
    precondition {
      condition = (
        each.value.content == null || can(jsondecode(each.value.content))
      )
      error_message = "Service '${each.key}': the 'content' must be valid JSON, inline or in an existing file."
    }
    precondition {
      condition     = each.value.type == "agent" || each.value.url != null
      error_message = "Service '${each.key}': the 'url' must be set when 'type' is not 'agent'."
    }
    precondition {
      condition     = try(length(each.value.display_name), 0) <= 63
      error_message = "Service '${each.key}': the display_name of a service must be at most 63 characters."
    }
  }
}
