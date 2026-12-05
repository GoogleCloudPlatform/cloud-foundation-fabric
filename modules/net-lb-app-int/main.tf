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
  ctx = {
    for k, v in var.context : k => {
      for kk, vv in v : "${local.ctx_p}${k}:${kk}" => vv
    }
  }
  ctx_p      = "$"
  network    = lookup(local.ctx.networks, var.vpc_config.network, var.vpc_config.network)
  project_id = lookup(local.ctx.project_ids, var.project_id, var.project_id)
  region     = lookup(local.ctx.locations, var.region, var.region)
  subnetwork = lookup(local.ctx.subnets, var.vpc_config.subnetwork, var.vpc_config.subnetwork)
}

locals {
  # we need keys in the endpoint type to address issue #1055
  _neg_endpoints = flatten([
    for k, v in local.neg_zonal : [
      for kk, vv in v.endpoints : merge(vv, {
        key        = "${k}-${kk}"
        neg        = k
        zone       = v.zone
        ip_address = try(local.ctx.addresses[vv.ip_address], vv.ip_address)
      })
    ]
  ])
  fwd_rule_ports = (
    var.protocol == "HTTPS" ? coalesce(var.ports, [443]) : coalesce(var.ports, [80])
  )
  fwd_rule_target = (
    var.protocol == "HTTPS"
    ? google_compute_region_target_https_proxy.default[0].id
    : google_compute_region_target_http_proxy.default[0].id
  )
  neg_endpoints = {
    for v in local._neg_endpoints : (v.key) => v
  }
  neg_regional = {
    for k, v in var.neg_configs :
    k => merge(v.cloudrun, {
      project_id = v.project_id == null ? null : lookup(local.ctx.project_ids, v.project_id, v.project_id)
      region     = lookup(local.ctx.locations, v.cloudrun.region, v.cloudrun.region)
    }) if v.cloudrun != null
  }
  neg_zonal = {
    # we need to rebuild new objects as we cannot merge different types
    for k, v in var.neg_configs : k => {
      endpoints  = v.gce != null ? v.gce.endpoints : v.hybrid.endpoints
      network    = v.gce != null ? try(local.ctx.networks[v.gce.network], v.gce.network) : try(local.ctx.networks[v.hybrid.network], v.hybrid.network)
      project_id = v.project_id == null ? null : try(local.ctx.project_ids[v.project_id], v.project_id)
      subnetwork = v.gce != null ? try(local.ctx.subnets[v.gce.subnetwork], v.gce.subnetwork) : null
      type       = v.gce != null ? "GCE_VM_IP_PORT" : "NON_GCP_PRIVATE_IP_PORT"
      zone       = v.gce != null ? try(local.ctx.locations[v.gce.zone], v.gce.zone) : try(local.ctx.locations[v.hybrid.zone], v.hybrid.zone)
    } if v.gce != null || v.hybrid != null
  }
  neg_regional_psc = {
    for k, v in var.neg_configs : k => merge(v, {
      project_id = v.project_id == null ? null : lookup(local.ctx.project_ids, v.project_id, v.project_id)
      psc = {
        region         = lookup(local.ctx.locations, v.psc.region, v.psc.region)
        target_service = v.psc.target_service
        network        = v.psc.network == null ? null : lookup(local.ctx.networks, v.psc.network, v.psc.network)
        subnetwork     = v.psc.subnetwork == null ? null : lookup(local.ctx.subnets, v.psc.subnetwork, v.psc.subnetwork)
      }
    }) if v.psc != null
  }
  proxy_ssl_certificates = concat(
    coalesce(var.ssl_certificates.certificate_ids, []),
    [for k, v in google_compute_region_ssl_certificate.default : v.id]
  )
  proxy_ssl_policy = (
    length(google_compute_region_ssl_policy.default) == 0
    ? var.https_proxy_config.ssl_policy
    : google_compute_region_ssl_policy.default[0].id
  )
}

resource "google_compute_forwarding_rule" "default" {
  provider    = google-beta
  project     = local.project_id
  region      = local.region
  name        = var.name
  description = var.description
  ip_address = (
    var.address == null
    ? null
    : lookup(local.ctx.addresses, var.address, var.address)
  )
  ip_protocol           = "TCP"
  load_balancing_scheme = "INTERNAL_MANAGED"
  network               = local.network
  network_tier          = var.network_tier_premium ? "PREMIUM" : "STANDARD"
  port_range            = join(",", local.fwd_rule_ports)
  subnetwork            = local.subnetwork
  labels                = var.labels
  target                = local.fwd_rule_target
  # during the preview phase you cannot change this attribute on an existing rule
  allow_global_access = var.global_access
  dynamic "service_directory_registrations" {
    for_each = var.service_directory_registration == null ? [] : [""]
    content {
      namespace = var.service_directory_registration.namespace
      service   = var.service_directory_registration.service
    }
  }
}

resource "google_compute_region_ssl_certificate" "default" {
  for_each    = var.ssl_certificates.create_configs
  project     = local.project_id
  region      = local.region
  name        = coalesce(each.value.name, "${var.name}-${each.key}")
  certificate = each.value.certificate
  private_key = each.value.private_key

  lifecycle {
    create_before_destroy = true
  }
}

resource "google_compute_region_target_http_proxy" "default" {
  count       = var.protocol == "HTTPS" ? 0 : 1
  project     = local.project_id
  region      = local.region
  name        = coalesce(var.http_proxy_config.name, var.name)
  description = var.http_proxy_config.description
  url_map     = google_compute_region_url_map.default.id
}

resource "google_compute_region_ssl_policy" "default" {
  count = (
    var.protocol == "HTTPS" && var.https_proxy_config.ssl_policy_config != null
    ? 1
    : 0
  )
  project                   = local.project_id
  region                    = local.region
  name                      = coalesce(var.https_proxy_config.ssl_policy_config.name, var.name)
  description               = var.https_proxy_config.ssl_policy_config.description
  custom_features           = var.https_proxy_config.ssl_policy_config.custom_features
  min_tls_version           = var.https_proxy_config.ssl_policy_config.min_tls_version
  post_quantum_key_exchange = var.https_proxy_config.ssl_policy_config.post_quantum_key_exchange
  profile                   = var.https_proxy_config.ssl_policy_config.profile
}

resource "google_compute_region_target_https_proxy" "default" {
  count                            = var.protocol == "HTTPS" ? 1 : 0
  project                          = local.project_id
  region                           = local.region
  name                             = coalesce(var.https_proxy_config.name, var.name)
  description                      = var.https_proxy_config.description
  ssl_certificates                 = length(local.proxy_ssl_certificates) == 0 ? null : local.proxy_ssl_certificates
  ssl_policy                       = local.proxy_ssl_policy
  url_map                          = google_compute_region_url_map.default.id
  certificate_manager_certificates = var.https_proxy_config.certificate_manager_certificates
}

resource "google_compute_service_attachment" "default" {
  count          = var.service_attachment == null ? 0 : 1
  project        = local.project_id
  region         = local.region
  name           = var.name
  description    = var.description
  target_service = google_compute_forwarding_rule.default.id
  nat_subnets = [
    for s in var.service_attachment.nat_subnets : lookup(local.ctx.subnets, s, s)
  ]
  connection_preference = (
    var.service_attachment.automatic_connection
    ? "ACCEPT_AUTOMATIC"
    : "ACCEPT_MANUAL"
  )
  consumer_reject_lists = var.service_attachment.consumer_reject_lists
  domain_names = (
    var.service_attachment.domain_name == null
    ? null
    : [var.service_attachment.domain_name]
  )
  enable_proxy_protocol = var.service_attachment.enable_proxy_protocol
  reconcile_connections = var.service_attachment.reconcile_connections
  dynamic "consumer_accept_lists" {
    for_each = var.service_attachment.consumer_accept_lists
    iterator = accept
    content {
      project_id_or_num = accept.key
      connection_limit  = accept.value
    }
  }
}

resource "google_compute_network_endpoint_group" "default" {
  for_each              = local.neg_zonal
  project               = coalesce(each.value.project_id, local.project_id)
  zone                  = each.value.zone
  name                  = "${var.name}-${each.key}"
  description           = var.description
  network_endpoint_type = each.value.type
  network               = coalesce(each.value.network, local.network)
  subnetwork = (
    each.value.type == "NON_GCP_PRIVATE_IP_PORT"
    ? null
    : coalesce(each.value.subnetwork, local.subnetwork)
  )
}

resource "google_compute_network_endpoint" "default" {
  for_each = local.neg_endpoints
  project = (
    google_compute_network_endpoint_group.default[each.value.neg].project
  )
  network_endpoint_group = (
    google_compute_network_endpoint_group.default[each.value.neg].name
  )
  instance   = try(each.value.instance, null)
  ip_address = each.value.ip_address
  port       = each.value.port
  zone       = each.value.zone
}

resource "google_compute_region_network_endpoint_group" "default" {
  for_each              = local.neg_regional
  project               = coalesce(each.value.project_id, local.project_id)
  region                = each.value.region
  name                  = "${var.name}-${each.key}"
  description           = var.description
  network_endpoint_type = "SERVERLESS"
  cloud_run {
    service = try(each.value.target_service.name, null)
    tag = try(
      coalesce(each.value.tag, try(each.value.target_service.tag, null)), null
    )
    url_mask = each.value.target_urlmask
  }
}

resource "google_compute_region_network_endpoint_group" "psc" {
  for_each = local.neg_regional_psc
  project  = coalesce(each.value.project_id, local.project_id)
  region   = each.value.psc.region
  name     = "${var.name}-${each.key}"
  //description           = coalesce(each.value.description, var.description)
  network_endpoint_type = "PRIVATE_SERVICE_CONNECT"
  psc_target_service    = each.value.psc.target_service
  network               = each.value.psc.network
  subnetwork            = each.value.psc.subnetwork
  lifecycle {
    # ignore until https://github.com/hashicorp/terraform-provider-google/issues/20576 is fixed
    ignore_changes = [psc_data]
  }
}

locals {
  _neg_endpoints_internet = flatten([
    for k, v in local.neg_internet : [
      for kk, vv in v.internet.endpoints : merge(vv, {
        key = "${k}-${kk}", neg = k, region = v.internet.region, use_fqdn = v.internet.use_fqdn
      })
    ]
  ])
  neg_endpoints_internet = {
    for v in local._neg_endpoints_internet : (v.key) => v
  }
  neg_internet = {
    for k, v in var.neg_configs : k => merge(v, {
      project_id = v.project_id == null ? null : lookup(local.ctx.project_ids, v.project_id, v.project_id)
      internet = {
        region    = lookup(local.ctx.locations, v.internet.region, v.internet.region)
        use_fqdn  = v.internet.use_fqdn
        endpoints = v.internet.endpoints
      }
    }) if v.internet != null
  }
}

resource "google_compute_region_network_endpoint_group" "internet" {
  for_each    = local.neg_internet
  project     = coalesce(each.value.project_id, local.project_id)
  name        = "${var.name}-${each.key}"
  region      = each.value.internet.region
  description = coalesce(each.value.description, var.description)
  network_endpoint_type = (
    each.value.internet.use_fqdn ? "INTERNET_FQDN_PORT" : "INTERNET_IP_PORT"
  )
  network = local.network
}

resource "google_compute_region_network_endpoint" "internet" {
  for_each = local.neg_endpoints_internet
  project = (
    google_compute_region_network_endpoint_group.internet[each.value.neg].project
  )
  region = each.value.region
  region_network_endpoint_group = (
    google_compute_region_network_endpoint_group.internet[each.value.neg].name
  )
  fqdn       = each.value.use_fqdn ? each.value.destination : null
  ip_address = each.value.use_fqdn ? null : each.value.destination
  port       = each.value.port
}
