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

output "artifact_registry_repository" {
  description = "Artifact Registry repository URI for runner images."
  value       = module.artifact-registry.url
}

output "crema_service_name" {
  description = "CREMA 2.0 autoscaler Cloud Run service name."
  value       = try(google_cloud_run_v2_service.crema[0].name, null)
}

output "crema_service_uri" {
  description = "CREMA 2.0 autoscaler Cloud Run service URI."
  value       = try(google_cloud_run_v2_service.crema[0].uri, null)
}

output "github_app_private_key_secret_id" {
  description = "Secret Manager secret id storing the GitHub App private key."
  value       = module.secrets.secrets[local.secret_name].secret_id
}

output "jit_broker_service_name" {
  description = "Internal-only JIT Broker Cloud Run service name."
  value       = try(module.jit-broker[0].service_name, null)
}

output "jit_broker_service_uri" {
  description = "Internal-only JIT Broker Cloud Run service URI."
  value       = try(module.jit-broker[0].service_uri, null)
}

output "worker_pool_name" {
  description = "Cloud Run Worker Pool name for self-hosted GitHub runners."
  value       = try(google_cloud_run_v2_worker_pool.runners[0].name, null)
}
