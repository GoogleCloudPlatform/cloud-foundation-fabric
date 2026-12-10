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

locals {
  ctx = {
    for k, v in var.context : k => {
      for kk, vv in v : "${local.ctx_p}${k}:${kk}" => vv
    }
  }
  ctx_p = "$"
  fwd_rule_ports = (
    var.protocol == "HTTPS" ? [443] : coalesce(var.ports, [80])
  )
  fwd_rule_target = (
    var.protocol == "HTTPS"
    ? google_compute_region_target_https_proxy.default[0].id
    : google_compute_region_target_http_proxy.default[0].id
  )
  project_id = lookup(local.ctx.project_ids, var.project_id, var.project_id)
  proxy_ssl_certificates = concat(
    coalesce(var.ssl_certificates.certificate_ids, []),
    [for k, v in google_compute_region_ssl_certificate.default : v.id],
  )
  proxy_ssl_policy = (
    length(google_compute_region_ssl_policy.default) == 0
    ? var.https_proxy_config.ssl_policy
    : google_compute_region_ssl_policy.default[0].id
  )
  region = lookup(local.ctx.locations, var.region, var.region)
}

resource "google_compute_forwarding_rule" "default" {
  provider    = google-beta
  project     = local.project_id
  name        = var.name
  region      = local.region
  description = var.description
  ip_address = (
    var.address == null
    ? null
    : lookup(local.ctx.addresses, var.address, var.address)
  )
  ip_protocol           = "TCP"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  port_range            = join(",", local.fwd_rule_ports)
  labels                = var.labels
  target                = local.fwd_rule_target
  network               = lookup(local.ctx.networks, var.vpc_config.network, var.vpc_config.network)
  network_tier          = var.network_tier_standard ? "STANDARD" : "PREMIUM"
}

resource "google_compute_region_ssl_certificate" "default" {
  for_each    = var.ssl_certificates.create_configs
  project     = local.project_id
  name        = coalesce(each.value.name, "${var.name}-${each.key}")
  region      = local.region
  certificate = trimspace(each.value.certificate)
  private_key = trimspace(each.value.private_key)
  lifecycle {
    create_before_destroy = true
  }
}

resource "google_compute_region_target_http_proxy" "default" {
  count                       = var.protocol == "HTTPS" ? 0 : 1
  project                     = local.project_id
  region                      = local.region
  name                        = coalesce(var.http_proxy_config.name, var.name)
  description                 = var.http_proxy_config.description
  http_keep_alive_timeout_sec = var.http_proxy_config.http_keepalive_timeout
  url_map                     = google_compute_region_url_map.default.id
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
  name                             = coalesce(var.https_proxy_config.name, var.name)
  region                           = local.region
  description                      = var.https_proxy_config.description
  certificate_manager_certificates = var.https_proxy_config.certificate_manager_certificates
  http_keep_alive_timeout_sec      = var.https_proxy_config.http_keepalive_timeout
  server_tls_policy                = var.https_proxy_config.server_tls_policy
  ssl_certificates                 = length(local.proxy_ssl_certificates) == 0 ? null : local.proxy_ssl_certificates
  ssl_policy                       = local.proxy_ssl_policy
  url_map                          = google_compute_region_url_map.default.id
}

