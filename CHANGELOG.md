# Changelog

All notable changes to this project will be documented in this file.
<!-- markdownlint-disable MD024 -->

## [Unreleased](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/compare/v62.0.0...HEAD)

## [v62.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v62.0.0) - 2026-12-30 <!-- from: 2026-12-14 17:57:12+00:00 to: 2026-12-30 since: v61.0.0 -->

### BREAKING CHANGES

- `fast/stages/0-org-setup`: In the `hardened` dataset, `iac-0.yaml` migrates from `iam.workloadIdentityPoolProviders` to `iam.managed.workloadIdentityPoolProviders` (recreating the project policy resource), `custom.cloudkmsAllowedAlgorithms` removes `RSA_DECRYPT_OAEP_2048_SHA1` and `RSA_DECRYPT_OAEP_4096_SHA1`, and `custom.cloudkmsAllowedRotationPeriod` now denies newly created or updated non-import `ENCRYPT_DECRYPT` keys with no `rotationPeriod` set (or longer than `7776000s`). [[#4563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4563)]
- `fast/stages/2-networking`: In the `hub-and-spokes-nva` dataset, `nvas/main.yaml` changes zone `c` `auto_create_instances` from `2` to `1` for symmetric 1+1 active/active deployment, removing `nva-main-c-1` for deployments applying the unmodified dataset directly. [[#4563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4563)]
- `modules/vpc-sc`, `fast/stages/1-vpcsc`: The `ingress-policy`, `egress-policy`, and `defaults` JSON schemas now enforce numeric forwarding rule IDs (`//compute.<domain>/projects/<project>/global/forwardingRules/<digits>`, plus `$psc_endpoints:` references in policy schemas) on `psc_endpoints`. Update any YAML files that still specify forwarding rule names (which Access Context Manager already rejects). [[#4563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4563)]
- `modules/data-catalog-tag-template`: module removed. Pin an earlier release or migrate to Dataplex aspect types (`modules/dataplex-aspect-types`). [[#4547](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4547)]
- `modules/net-swp`: `google_network_security_gateway_security_policy.default` now uses the `google` provider instead of `google-beta`. Callers already on `v34.0.0` or later see a no-op provider switch in state (`0 added, 0 changed, 0 destroyed`). On Terraform `>= 1.8`, callers skipping directly from `< v34.0.0` with `google_network_security_gateway_security_policy.policy` still in `google-beta` state hit `Move Resource State Not Supported` on the kept `moved` block; run one `apply` on an intermediate release (`>= v34.0.0` before this release) first (this covers only `google_network_security_gateway_security_policy.policy`; `#2510` already switched `google_network_security_tls_inspection_policy.default`, `google_network_security_url_lists.default`, and `google_network_services_gateway.default` to `google` alongside their `moved` blocks in `v34.0.0`), or run `terraform state replace-provider hashicorp/google-beta hashicorp/google` after updating the module version and before running `plan` or `apply` (this rewrites every `hashicorp/google-beta` resource in the entire state, including unrelated modules and aliased providers, so use it only when no other resource in the state requires `google-beta`). OpenTofu `v1.11.0` completes the move and provider switch automatically. [[#4526](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4526)]
- `modules/net-lb-ext`: `google_compute_forwarding_rule.default` and `google_compute_region_health_check.default` now use the `google` provider instead of `google-beta`. Callers already on `v30.0.0` or later see a no-op provider switch in state (`0 added, 0 changed, 0 destroyed`). On Terraform `>= 1.8`, callers skipping directly from `< v30.0.0` with `google_compute_forwarding_rule.forwarding_rules` still in `google-beta` state hit `Move Resource State Not Supported` on the kept `#2122` `moved` block; run one `apply` on an intermediate release (`>= v30.0.0` before this release) first, or run `terraform state replace-provider hashicorp/google-beta hashicorp/google` after updating the module version and before `plan` or `apply` (this rewrites every `hashicorp/google-beta` resource in the entire state, including unrelated modules, aliased providers, and the unconditional `google_compute_region_backend_service.default` that remains on `google-beta` in this module, so prefer the intermediate `apply` whenever any resource in the state still requires `google-beta`). OpenTofu `v1.11.0` completes the move and provider switch automatically. [[#4527](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4527)]
- `modules/net-lb-int`: `google_compute_forwarding_rule.default` and `google_compute_health_check.default` now use the `google` provider instead of `google-beta`. Callers already on `v30.0.0` or later see a no-op provider switch in state (`0 added, 0 changed, 0 destroyed`). On Terraform `>= 1.8`, callers skipping directly from `< v30.0.0` with `google_compute_forwarding_rule.forwarding_rules` still in `google-beta` state hit `Move Resource State Not Supported` on the kept `#2122` `moved` block; run one `apply` on an intermediate release (`>= v30.0.0` before this release) first, or run `terraform state replace-provider hashicorp/google-beta hashicorp/google` after updating the module version and before `plan` or `apply` (this rewrites every `hashicorp/google-beta` resource in the entire state, including unrelated modules, aliased providers, and the unconditional `google_compute_region_backend_service.default` (including `subsetting`) that remains on `google-beta` in this module, so prefer the intermediate `apply` whenever any resource in the state still requires `google-beta`). OpenTofu `v1.11.0` completes the move and provider switch automatically. [[#4527](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4527)]
- `modules/artifact-registry`: `google_artifact_registry_repository.registry` and `google_artifact_registry_repository_iam_binding.authoritative` now use the `google` provider instead of `google-beta`. Callers already on `v35.0.0` or later see a no-op provider switch in state (`0 added, 0 changed, 0 destroyed`). On Terraform `>= 1.8`, callers skipping directly from `< v35.0.0` with `google_artifact_registry_repository_iam_binding.bindings` still in `google-beta` state hit `Move Resource State Not Supported` on the kept `moved` block; run one `apply` on an intermediate release (`>= v35.0.0` before this release) first, or run `terraform state replace-provider hashicorp/google-beta hashicorp/google` after updating the module version and before `plan` or `apply` (this rewrites every `hashicorp/google-beta` resource in the entire state, including unrelated modules and aliased providers, so use it only when no other resource in the state requires `google-beta`). OpenTofu `v1.11.0` completes the move and provider switch automatically. [[#4524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4524)]
- `modules/gcve-private-cloud`: `data.google_vmwareengine_network.default`, `google_vmwareengine_network_policy.default`, `google_vmwareengine_network_peering.default`, and `google_vmwareengine_cluster.default` now use the `google` provider instead of `google-beta`. Callers already on `v36.0.0` or later see a no-op provider switch in state (`0 added, 0 changed, 0 destroyed`). On Terraform `>= 1.8`, callers skipping directly from `< v36.0.0` with the pre-`#2648` `vmw_engine_*` addresses still in `google-beta` state hit `Move Resource State Not Supported` on the kept `moved` blocks; run one `apply` on an intermediate release (`>= v36.0.0` before this release) first (this covers the 3 newly switched `vmw_engine_*` addresses; `#2648` already moved `private_cloud_network` and `vmw_engine_private_clouds` to `google` in `v36.0.0`), or run `terraform state replace-provider hashicorp/google-beta hashicorp/google` after updating the module version and before `plan` or `apply` (this rewrites every `hashicorp/google-beta` resource in the entire state, including unrelated modules and aliased providers, so use it only when no other resource in the state requires `google-beta`). OpenTofu `v1.11.0` completes the move and provider switch automatically. [[#4524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4524)]


### DOCUMENTATION

- [[#4525](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4525)] Document committed provider lockfiles in contributing docs and skills ([juliocc](https://github.com/juliocc)) <!-- 2026-12-17 11:28:12+00:00 -->
- [[#4512](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4512)] Add ADR for committing provider lockfiles for testing ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 13:05:06+00:00 -->

### FAST

- [[#4566](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4566)] Add Cloud SQL server CA and GKE backup namespace labels, plus doc fixes ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 10:42:59+00:00 -->
- [[#4481](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4481)] Add Cloud Armor tier to `modules/project` ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-12-30 10:02:19+00:00 -->
- [[#4565](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4565)] Guard fast_version.txt filemd5 calls across FAST stages ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 09:08:47+00:00 -->
- [[#4482](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4482)] Add snapshot settings to `modules/project` and `modules/project-factory` ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-12-30 09:07:05+00:00 -->
- [[#4560](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4560)] Copy assets and fast_version.txt in FAST CI/CD extras ([Tuhin-SnapD](https://github.com/Tuhin-SnapD)) <!-- 2026-12-30 08:56:17+00:00 -->
- [[#4563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4563)] **incompatible change:** Apply FAST and module cleanups from hardened deployment ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 07:52:57+00:00 -->
- [[#4556](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4556)] Fix FAST stage NVA schema, folder_name default, and PAM comment mismatches ([ludoo](https://github.com/ludoo)) <!-- 2026-12-21 14:42:25+00:00 -->
- [[#4510](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4510)] Bind Chronicle viewer role to iam_default.viewers in fast/stages/3-secops-dev ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-19 10:41:35+00:00 -->
- [[#4546](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4546)] Pass merged stage and project context across 2-security factories ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 17:13:51+00:00 -->
- [[#4544](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4544)] Pass merged stage and project context across 2-networking factories ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 15:08:24+00:00 -->
- [[#4539](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4539)] Use primary location for hardened dataset keyrings and log buckets ([AloysJehwin](https://github.com/AloysJehwin)) <!-- 2026-12-18 14:17:07+00:00 -->
- [[#4542](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4542)] Align remaining IAM role and principal schema patterns ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 13:43:28+00:00 -->
- [[#4541](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4541)] Fix IAM role patterns in 2-security schemas ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 12:41:36+00:00 -->
- [[#4540](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4540)] Pass merged stage context to DNS modules in 2-networking ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 11:29:58+00:00 -->
- [[#4533](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4533)] Clarify FAST org policy comments and project-factory documentation ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-18 07:58:28+00:00 -->
- [[#4529](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4529)] Remove google-beta in 5 modules and 1 FAST addon ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 15:54:36+00:00 -->
- [[#4528](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4528)] Allow Agent Gateway host roles in 0-org-setup Networking folder ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 15:13:11+00:00 -->
- [[#4523](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4523)] Clarify 2-networking PSC teardown docs and enable global_access in minimal ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 11:22:48+00:00 -->
- [[#4522](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4522)] Skip null YAML documents in 2-networking factory-vpns ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 10:57:45+00:00 -->
- [[#4521](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4521)] Add .fast-stage.env to FAST 2-networking-swp add-on ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 10:56:43+00:00 -->
- [[#4517](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4517)] Allow the KEY_ENCAPSULATION purpose in the kms module ([scottonix](https://github.com/scottonix)) <!-- 2026-12-17 07:46:21+00:00 -->
- [[#4518](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4518)] Scope PSC endpoint addresses to DNS only in FAST 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 07:36:22+00:00 -->
- [[#4514](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4514)] Remove obsolete # tftest provider pinning comments and approve ADR ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 15:11:57+00:00 -->
- [[#4509](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4509)] Add SCC support parity across modules, project-factory, and FAST ([ludoo](https://github.com/ludoo)) <!-- 2026-12-16 12:42:05+00:00 -->
- [[#4484](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4484)] Keep PSA peered DNS domain names within the 63 character limit in net-vpc ([rahulpanchal0106](https://github.com/rahulpanchal0106)) <!-- 2026-12-16 11:45:46+00:00 -->
- [[#4511](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4511)] Add minimal single-Shared-VPC dataset to FAST 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-16 11:10:19+00:00 -->
- [[#4505](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4505)] Remove fast-dev from classic 0-org-setup CI/CD apply_branches ([lynn-goog](https://github.com/lynn-goog)) <!-- 2026-12-14 21:25:34+00:00 -->

### MODULES

- [[#4567](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4567)] Record Muse Glimmer 1.5 eval results and clarify firewall policy scope ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 12:48:28+00:00 -->
- [[#4566](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4566)] Add Cloud SQL server CA and GKE backup namespace labels, plus doc fixes ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 10:42:59+00:00 -->
- [[#4481](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4481)] Add Cloud Armor tier to `modules/project` ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-12-30 10:02:19+00:00 -->
- [[#4482](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4482)] Add snapshot settings to `modules/project` and `modules/project-factory` ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-12-30 09:07:05+00:00 -->
- [[#4557](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4557)] Use whole-word IP matching in modules/cloud-config-container/simple-nva ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-30 09:04:08+00:00 -->
- [[#4563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4563)] **incompatible change:** Apply FAST and module cleanups from hardened deployment ([ludoo](https://github.com/ludoo)) <!-- 2026-12-30 07:52:57+00:00 -->
- [[#4559](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4559)] Grant dns.reader to Agent Gateway service agent in E2E setup ([ludoo](https://github.com/ludoo)) <!-- 2026-12-27 09:26:38+00:00 -->
- [[#4550](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4550)] Fix Assured Workloads parent for context keys in modules/folder ([AloysJehwin](https://github.com/AloysJehwin)) <!-- 2026-12-21 21:27:50+00:00 -->
- [[#4551](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4551)] Add node metadata and taints to the gke-cluster-standard default node pool ([AloysJehwin](https://github.com/AloysJehwin)) <!-- 2026-12-21 15:19:26+00:00 -->
- [[#4547](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4547)] **incompatible change:** Remove data-catalog-tag-template module ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 17:16:08+00:00 -->
- [[#4545](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4545)] Use merged principal context in folder and project modules ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 17:11:16+00:00 -->
- [[#4532](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4532)] Add unregistered_hosts shortcut and CEL precedence guard to geap-agent-gateway ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-18 14:10:38+00:00 -->
- [[#4542](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4542)] Align remaining IAM role and principal schema patterns ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 13:43:28+00:00 -->
- [[#4531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4531)] Remove google-beta in modules/gke-hub ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-18 08:41:18+00:00 -->
- [[#4533](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4533)] Clarify FAST org policy comments and project-factory documentation ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-18 07:58:28+00:00 -->
- [[#4530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4530)] Remove google-beta in service-directory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 16:14:18+00:00 -->
- [[#4529](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4529)] Remove google-beta in 5 modules and 1 FAST addon ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 15:54:36+00:00 -->
- [[#4526](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4526)] **incompatible change:** Remove google-beta in 3 non-Compute modules ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 12:37:23+00:00 -->
- [[#4527](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4527)] **incompatible change:** Remove google-beta in 13 Compute and networking modules ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 12:22:58+00:00 -->
- [[#4524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4524)] **incompatible change:** Remove google-beta in artifact-registry and gcve-private-cloud ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 11:24:26+00:00 -->
- [[#4520](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4520)] Remove unnecessary google-beta provider assignments in 9 modules ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-17 10:20:17+00:00 -->
- [[#4517](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4517)] Allow the KEY_ENCAPSULATION purpose in the kms module ([scottonix](https://github.com/scottonix)) <!-- 2026-12-17 07:46:21+00:00 -->
- [[#4516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4516)] Harden provider lockfile tooling and CI cache setup ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 16:11:09+00:00 -->
- [[#4514](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4514)] Remove obsolete # tftest provider pinning comments and approve ADR ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 15:11:57+00:00 -->
- [[#4513](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4513)] Commit Terraform and OpenTofu provider lockfiles for testing ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 14:50:55+00:00 -->
- [[#4509](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4509)] Add SCC support parity across modules, project-factory, and FAST ([ludoo](https://github.com/ludoo)) <!-- 2026-12-16 12:42:05+00:00 -->
- [[#4484](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4484)] Keep PSA peered DNS domain names within the 63 character limit in net-vpc ([rahulpanchal0106](https://github.com/rahulpanchal0106)) <!-- 2026-12-16 11:45:46+00:00 -->
- [[#4508](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4508)] Remove duplicate headings from net-lb-int and net-firewall-policy READMEs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-15 13:45:37+00:00 -->
- [[#4475](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4475)] Add services factory to `modules/geap-agent-registry` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-12-15 11:27:30+00:00 -->

### TOOLS

- [[#4552](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4552)] Add --min-p to skill-eval runner and record Mistral 5 Nano results ([ludoo](https://github.com/ludoo)) <!-- 2026-12-21 09:52:43+00:00 -->
- [[#4548](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4548)] Use local filesystem mirror for CI test providers ([juliocc](https://github.com/juliocc)) <!-- 2026-12-19 10:25:24+00:00 -->
- [[#4549](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4549)] Validate JSON schema definitions in check_yaml_schema ([juliocc](https://github.com/juliocc)) <!-- 2026-12-18 17:48:47+00:00 -->
- [[#4538](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4538)] Add PR body guidance and update PR template checklist ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-18 13:06:56+00:00 -->
- [[#4519](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4519)] Support external repositories in tools/skill-eval ([ludoo](https://github.com/ludoo)) <!-- 2026-12-16 23:26:04+00:00 -->
- [[#4516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4516)] Harden provider lockfile tooling and CI cache setup ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 16:11:09+00:00 -->
- [[#4514](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4514)] Remove obsolete # tftest provider pinning comments and approve ADR ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 15:11:57+00:00 -->
- [[#4513](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4513)] Commit Terraform and OpenTofu provider lockfiles for testing ([juliocc](https://github.com/juliocc)) <!-- 2026-12-16 14:50:55+00:00 -->
- [[#4509](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4509)] Add SCC support parity across modules, project-factory, and FAST ([ludoo](https://github.com/ludoo)) <!-- 2026-12-16 12:42:05+00:00 -->
- [[#4507](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4507)] Modernize skill-turn-harness and add fast-networking scenario eval ([ludoo](https://github.com/ludoo)) <!-- 2026-12-16 08:49:23+00:00 -->

## [v61.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v61.0.0) - 2026-12-14 <!-- from: 2026-11-05 16:02:18+00:00 to: 2026-12-14 since: v60.0.0 -->

### BREAKING CHANGES

- `modules/geap-agent-runtime`: `roles/storage.objectViewer` is no longer included in the default `service_account_config.roles` (which now defaults to `["roles/aiplatform.user"]`). Callers whose agent identity needs GCS read access should grant `roles/storage.objectViewer` on the target bucket(s) (using the new `bucket` and existing `identity` outputs) or add it explicitly via `service_account_config.roles`. [[#4485](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4485)]
- `fast/stages/2-networking`: Removed the unused `auto_instance_config.options` field from `schemas/nva.schema.json` and `factory-nva.tf` (which was previously ignored and never passed to `modules/compute-vm`) and replaced it with `auto_instance_config.scheduling_config`. If any NVA YAML file contained a no-op `options:` block, remove it or migrate scheduling settings to `auto_instance_config.scheduling_config`. [[#4473](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4473)]
- `skills/` and `GEMINI.md`: `skills/contributing` moved to `skills/cff-contributing`, `skills/fast/{networking,prerequisites}` moved to `skills/{fast-networking,fast-prerequisites}`, `skills/maintenance/release-process` moved to `skills/cff-release`, and root `GEMINI.md` was replaced by `AGENTS.md`. Update any local harness paths or symlinks referencing the old repository paths. Existing `agents-cli` consumer skill names (`fabric-builder`, `fast-networking`, `fast-prerequisites`) are unchanged. [[#4463](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4463)]
- `modules/project` (and FAST `2-networking` / `2-project-factory`): projects enabling `networkmanagement.googleapis.com` will plan removal of `google_project_iam_member.service_agents["networkmanagement"]` (`roles/networkmanagement.serviceAgent`), matching upstream GCP documentation where that agent no longer receives a default role; projects enabling `datalineage.googleapis.com` (including FAST `2-project-factory` `data-platform` datasets) will plan creation of `google_project_service_identity.default["datalineage.googleapis.com"]`; and projects enabling `assuredworkloads.googleapis.com`, `config.googleapis.com`, `file.googleapis.com`, or `analyticshub.googleapis.com` will plan the newly documented default service agent IAM grants (`dbmonitoring`, `config-worker`, `filer-backup`, `analyticshub` — use `service_agents_config.skip_iam` to suppress specific grants). [[#4450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4450)]
- Minimum supported `google`/`google-beta` provider version is now 8.12.0. [[#4433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4433)]
- `modules/net-address`: Private Service Connect consumer endpoints have moved from `modules/net-address` (`psc_addresses` / `output "psc"`) to `modules/net-psc-endpoint` (`published_services`, `global_apis`, `regional_apis`), leaving `psc_addresses` in `modules/net-address` strictly for bare global `PRIVATE_SERVICE_CONNECT` IP reservations (use `internal_addresses` for bare regional internal IPs). Existing callers can migrate live endpoints without recreation using `moved` blocks from `module.<old>.google_compute_address.psc["<k>"]` and `module.<old>.google_compute_forwarding_rule.psc_consumer["<k>"]` (or global equivalents) to `module.<new>.google_compute_address.published_services["<k>"]` and `module.<new>.google_compute_forwarding_rule.published_services["<k>"]` (or `global_apis`). [[#4431](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4431)]
- `fast/stages/2-networking`: Private Service Connect consumer endpoints have moved from `vpcs/<vpc>/addresses.yaml` (`psc:`) to `vpcs/<vpc>/psc-endpoints.yaml` (`published_services`, `global_apis`, `regional_apis`), leaving `psc` in `addresses.yaml` strictly for bare global `PRIVATE_SERVICE_CONNECT` IP reservations (`$addresses:<vpc>/psc/<key>`). Existing deployments with live PSC consumer endpoints in `addresses.yaml` can migrate state without recreation by adding temporary `moved` blocks from `module.vpc-addresses["<vpc>"].google_compute_address.psc["<k>"]` and `module.vpc-addresses["<vpc>"].google_compute_forwarding_rule.psc_consumer["<k>"]` (or global equivalents) to `module.vpc-psc-endpoints["<vpc>"].google_compute_address.published_services["<k>"]` and `module.vpc-psc-endpoints["<vpc>"].google_compute_forwarding_rule.published_services["<k>"]` (or `global_apis`). [[#4431](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4431)]
- `fast/stages/0-org-setup`: the `hardened` dataset removes 30 custom constraints and their policy attachments (24 `custom.firewallRestrict*`, `custom.firewallRequireDescription`, `custom.networkDisableTargetHTTPProxy`, `custom.cloudrunDisableEnvironmentVariablePattern`, `custom.gkeRequireNodePoolSandbox`, `custom.iamDisableAdminServiceAccount`, and `custom.iamDisableRedisAdminRoles`) and updates `custom.iamDisableBasicRoles` to block privileged basic roles (`roles/owner`, `roles/editor`, `roles/admin`, `roles/writer`) across all principal types while allowing `roles/viewer` and `roles/reader`. Existing deployments upgrading in place will destroy those 30 custom constraints and policies; because GCP permanently reserves deleted custom constraint names, copy any constraint you want to retain into a local override before applying. [[#4428](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4428)]
- `fast/stages/0-org-setup`: the `hardened` dataset migrates 16 legacy organization policies to `.managed.` equivalents (including replacing `iam.allowedPolicyMemberDomains` with `iam.managed.allowedPolicyMembers`), enables `discoveryengine.managed.allowedDataSources` and `storage.managed.softDeletePolicySeconds`, removes `pubsub.managed.disableSubscriptionMessageTransforms` and `pubsub.managed.disableTopicMessageTransforms` (Assured Workloads internal policies), and deletes 19 superseded custom constraints and 10 duplicate SCC SHA custom modules. Existing deployments upgrading in place should review custom constraint state removal guidance in `datasets/hardened/README.md` before applying. [[#4426](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4426)]
- `modules/cloudsql-instance`: `disk_autoresize` now defaults to `true` regardless of whether `disk_size` is set, matching the Google provider default. Existing configurations with `disk_size` set that require fixed disk storage must explicitly set `disk_autoresize = false`. Configurations that previously relied on a fixed `disk_size` should also consider setting `disk_autoresize_limit` (default `0` = unlimited) to cap automatic growth. [[#4358](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4358)]
- `modules/net-vpn-ha`: `tunnels.*.shared_secret` is now an object with `value`, `path` and `wo_version`; the `shared_secrets` output returns `null` for tunnels using `wo_version`, and the FAST `2-networking` VPN schema follows. Omit `wo_version` when upgrading existing live tunnels to avoid `ForceNew` tunnel replacement. [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)]
- `modules/net-vpn-static`: `tunnels.*.shared_secret` is now an object with `value`, `path` and `wo_version`. Omit `wo_version` when upgrading existing live tunnels to avoid `ForceNew` tunnel replacement. [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)]
- `modules/net-vpn-dynamic`: `tunnels.*.shared_secret` is now an object with `value`, `path` and `wo_version`. Omit `wo_version` when upgrading existing live tunnels to avoid `ForceNew` tunnel replacement. [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)]
- `modules/net-ipsec-over-interconnect`: `tunnels.*.shared_secret` is now an object with `value`, `path` and `wo_version`. Omit `wo_version` when upgrading existing live tunnels to avoid `ForceNew` tunnel replacement. [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)]


### FAST

- [[#4503](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4503)] Remove leftover FAST login config and update diagram source URL ([juliocc](https://github.com/juliocc)) <!-- 2026-12-14 15:42:30+00:00 -->
- [[#4502](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4502)] Expose auto_create_network in project-factory variables and schemas ([juliocc](https://github.com/juliocc)) <!-- 2026-12-14 15:32:33+00:00 -->
- [[#4495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4495)] Add `billing_account` to `assured_workload_config` in `modules/folder` ([genevieve-me](https://github.com/genevieve-me)) <!-- 2026-12-14 10:17:40+00:00 -->
- [[#4491](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4491)] Allow externalexposure.googleapis.com in hardened 0-org-setup dataset ([genevieve-me](https://github.com/genevieve-me)) <!-- 2026-12-14 10:08:05+00:00 -->
- [[#4499](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4499)] Add configurable byte length for generated VPN shared secrets ([ludoo](https://github.com/ludoo)) <!-- 2026-12-14 09:51:20+00:00 -->
- [[#4494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4494)] Descend into oneOf and typed additionalProperties in schema_docs.py ([ludoo](https://github.com/ludoo)) <!-- 2026-12-10 20:00:18+00:00 -->
- [[#4493](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4493)] Add WFIF SCIM users/groups mode, SAML metadata path, and 0-org-setup outputs ([ludoo](https://github.com/ludoo)) <!-- 2026-12-10 16:41:21+00:00 -->
- [[#4488](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4488)] Support _self_ per-project state buckets in 2-project-factory providers_pattern ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-09 15:36:18+00:00 -->
- [[#4474](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4474)] Document output lifetime and network attachment teardown caveats in 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:34:26+00:00 -->
- [[#4468](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4468)] Fix certificate_authority optionality, gateway outputs, and 0-org-setup docs in fast/addons/2-networking-swp ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:21:37+00:00 -->
- [[#4473](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4473)] Expose scheduling_config on 2-networking NVA instances ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:14:25+00:00 -->
- [[#4465](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4465)] Allow condition_vars in 2-project-factory defaults schema ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:14:23+00:00 -->
- [[#4469](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4469)] Add contacts_imports and custom_roles_imports to fast/stages/0-org-setup ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:04:42+00:00 -->
- [[#4471](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4471)] Add storage_buckets and vpc_self_links FAST inputs to 2-project-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:04:09+00:00 -->
- [[#4472](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4472)] Fix project and PSC endpoint schemas and clean up FAST templates ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:02:58+00:00 -->
- [[#4464](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4464)] Unblock clean service agents and fix NGFW add-on service identity ([ludoo](https://github.com/ludoo)) <!-- 2026-12-02 14:50:51+00:00 -->
- [[#4454](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4454)] Add Model Armor template modalities and data residency to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-12-02 13:18:35+00:00 -->
- [[#4449](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4449)] Wire IAM binding conditions and context lookups in modules/workstation-cluster ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-01 18:24:23+00:00 -->
- [[#4441](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4441)] Align FAST 0-org-setup READMEs with dataset defaults and setup flow ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 11:49:45+00:00 -->
- [[#4440](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4440)] Fix outputs bucket name in FAST READMEs ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 11:13:10+00:00 -->
- [[#4439](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4439)] Add Firebase AI Logic and Contact Center AI Platform to FAST VPC-SC restricted services ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-21 09:54:12+00:00 -->
- [[#4433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4433)] Bump google provider to 8.12.0 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-20 11:22:32+00:00 -->
- [[#4431](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4431)] Add modules/net-psc-endpoint and migrate PSC consumer endpoints out of modules/net-address ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-20 10:15:14+00:00 -->
- [[#4423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4423)] Add Model Armor template support to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-20 08:46:33+00:00 -->
- [[#4428](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4428)] Remove bypassable and overly restrictive custom constraints from FAST hardened dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-11-18 14:23:18+00:00 -->
- [[#4426](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4426)] Migrate FAST hardened dataset policies to native managed constraints ([juliocc](https://github.com/juliocc)) <!-- 2026-11-18 10:58:49+00:00 -->
- [[#4422](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4422)] Document org policy and tag binding ordering in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-11-17 09:01:44+00:00 -->
- [[#4417](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4417)] Pin GitLab SSH host keys in FAST GitLab CI workflow ([juliocc](https://github.com/juliocc)) <!-- 2026-11-16 17:07:58+00:00 -->
- [[#4416](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4416)] Remove `custom.networkRequireSubnetPrivateGoogleAccess` from `0-org-setup` hardened dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-11-16 16:14:58+00:00 -->
- [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)] Migrate VPN tunnel shared secrets to the secret value object ([cerashdan](https://github.com/cerashdan)) <!-- 2026-11-13 13:21:40+00:00 -->
- [[#4405](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4405)] Add `run.managed.disableInlinedSource` to FAST hardened dataset ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-13 12:51:59+00:00 -->
- [[#4397](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4397)] Add Model Armor floor setting support to `modules/project-factory` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-13 08:40:47+00:00 -->
- [[#4399](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4399)] Update ncc_config schema and fix delete_default_routes_on_create typo ([juliocc](https://github.com/juliocc)) <!-- 2026-11-13 08:31:01+00:00 -->
- [[#4400](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4400)] Clean up inline subnet schema and add Private NAT self-links output in 2-networking ([juliocc](https://github.com/juliocc)) <!-- 2026-11-13 08:30:59+00:00 -->
- [[#4401](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4401)] Change access_policy variable type to string in 1-vpcsc ([juliocc](https://github.com/juliocc)) <!-- 2026-11-13 08:30:41+00:00 -->
- [[#4394](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4394)] Expand context in tag IAM bindings in modules/organization and modules/project ([juliocc](https://github.com/juliocc)) <!-- 2026-11-12 08:26:47+00:00 -->
- [[#4393](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4393)] Fix outdated paths, context examples, and fast-links.sh snippets in FAST stage READMEs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-11 14:06:12+00:00 -->
- [[#4383](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4383)] Add Model Armor floor setting support to FAST `0-org-setup` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-11 09:05:30+00:00 -->
- [[#4371](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4371)] Add Secure Source Manager CI/CD project template ([ludoo](https://github.com/ludoo)) <!-- 2026-11-06 15:07:45+00:00 -->

### MODULES

- [[#4502](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4502)] Expose auto_create_network in project-factory variables and schemas ([juliocc](https://github.com/juliocc)) <!-- 2026-12-14 15:32:33+00:00 -->
- [[#4487](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4487)] Fix fleet_default_member_config deployment_configs iteration in modules/gke-hub ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-14 10:40:45+00:00 -->
- [[#4495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4495)] Add `billing_account` to `assured_workload_config` in `modules/folder` ([genevieve-me](https://github.com/genevieve-me)) <!-- 2026-12-14 10:17:40+00:00 -->
- [[#4499](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4499)] Add configurable byte length for generated VPN shared secrets ([ludoo](https://github.com/ludoo)) <!-- 2026-12-14 09:51:20+00:00 -->
- [[#4494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4494)] Descend into oneOf and typed additionalProperties in schema_docs.py ([ludoo](https://github.com/ludoo)) <!-- 2026-12-10 20:00:18+00:00 -->
- [[#4493](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4493)] Add WFIF SCIM users/groups mode, SAML metadata path, and 0-org-setup outputs ([ludoo](https://github.com/ludoo)) <!-- 2026-12-10 16:41:21+00:00 -->
- [[#4478](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4478)] Add SSL policy creation to `net-lb-app-*` modules ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-12-10 09:27:38+00:00 -->
- [[#4483](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4483)] Ignore runtime deployment drift in unmanaged geap-agent-runtime ([rawanbadawi](https://github.com/rawanbadawi)) <!-- 2026-12-08 14:05:01+00:00 -->
- [[#4357](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4357)] Apply insights_config to cloudsql-instance read replicas ([gordon-marx-included](https://github.com/gordon-marx-included)) <!-- 2026-12-08 12:45:49+00:00 -->
- [[#4485](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4485)] Fix DLP templates, audio export, and staging bucket CMEK in AI and GEAP modules ([ludoo](https://github.com/ludoo)) <!-- 2026-12-08 09:20:11+00:00 -->
- [[#4455](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4455)] Add deletion_policy support to modules/kms crypto keys ([gordon-marx-included](https://github.com/gordon-marx-included)) <!-- 2026-12-08 08:07:43+00:00 -->
- [[#4476](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4476)] Fix cluster_autoscaling upgrade_settings validation in modules/gke-cluster-standard ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-04 21:22:23+00:00 -->
- [[#4466](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4466)] Add _self_ to condition_vars.projects in modules/project-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 10:06:43+00:00 -->
- [[#4467](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4467)] Fix policy rules factory reading enable instead of enabled in modules/net-swp ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:21:55+00:00 -->
- [[#4472](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4472)] Fix project and PSC endpoint schemas and clean up FAST templates ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-03 09:02:58+00:00 -->
- [[#4464](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4464)] Unblock clean service agents and fix NGFW add-on service identity ([ludoo](https://github.com/ludoo)) <!-- 2026-12-02 14:50:51+00:00 -->
- [[#4454](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4454)] Add Model Armor template modalities and data residency to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-12-02 13:18:35+00:00 -->
- [[#4460](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4460)] Fix iam_self_roles overwriting self-project roles in modules/project-factory ([LF3551](https://github.com/LF3551)) <!-- 2026-12-02 11:05:43+00:00 -->
- [[#4463](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4463)] Reorganize Fabric skills, add contributor/maintainer skills, and publish offline eval suite ([ludoo](https://github.com/ludoo)) <!-- 2026-12-02 10:36:54+00:00 -->
- [[#4462](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4462)] Grant compute.networkViewer to Agent Gateway service agent in E2E setup ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-12-02 09:13:37+00:00 -->
- [[#4461](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4461)] Fix rebalance_mode reference in modules/managed-kafka ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-01 18:52:52+00:00 -->
- [[#4449](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4449)] Wire IAM binding conditions and context lookups in modules/workstation-cluster ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-12-01 18:24:23+00:00 -->
- [[#4457](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4457)] Add Resource Manager management boundaries and capability configs to organization, folder, and project modules ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-26 17:13:30+00:00 -->
- [[#4450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4450)] Refresh service-agents.yaml for project, organization, and folder modules ([ludoo](https://github.com/ludoo)) <!-- 2026-11-25 09:14:30+00:00 -->
- [[#4446](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4446)] Prefix sink resources and drop unused BigQuery service in project README examples ([ludoo](https://github.com/ludoo)) <!-- 2026-11-25 07:29:15+00:00 -->
- [[#4448](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4448)] Remove e2e tag from compute-vm n4-standard-2 hyperdisk example ([ludoo](https://github.com/ludoo)) <!-- 2026-11-25 07:24:34+00:00 -->
- [[#4442](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4442)] Fix Dataproc CMEK example nesting, KMS IAM grants, and worker_config optionality ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 14:00:14+00:00 -->
- [[#4444](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4444)] Derive E2E setup service agents from service-agents.yaml and skip default VPC creation ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 13:59:54+00:00 -->
- [[#4445](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4445)] Fix AlloyDB IAM user roles in README example and drop e2e on advanced query insights ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 13:59:52+00:00 -->
- [[#4435](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4435)] Add geap-gemini-enterprise module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-21 17:54:26+00:00 -->
- [[#4438](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4438)] Ignore initial group config changes in `cloud-identity-group` module ([singhal0306](https://github.com/singhal0306)) <!-- 2026-11-21 09:34:39+00:00 -->
- [[#4434](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4434)] Add `modules/geap-agent-registry` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-21 07:41:49+00:00 -->
- [[#4432](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4432)] Fix org_policies condition_vars interpolation across resource manager modules ([ludoo](https://github.com/ludoo)) <!-- 2026-11-20 12:04:40+00:00 -->
- [[#4433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4433)] Bump google provider to 8.12.0 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-20 11:22:32+00:00 -->
- [[#4431](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4431)] Add modules/net-psc-endpoint and migrate PSC consumer endpoints out of modules/net-address ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-20 10:15:14+00:00 -->
- [[#4423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4423)] Add Model Armor template support to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-20 08:46:33+00:00 -->
- [[#4425](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4425)] Complete context and IAM condition support in modules/cloud-build-v2-connection ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-11-19 15:50:44+00:00 -->
- [[#4419](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4419)] Add ADR on geap-gemini-enterprise module and ai-applications split ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-18 14:57:17+00:00 -->
- [[#4358](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4358)] Add disk_autoresize variable to cloudsql-instance ([ahmedsyed-dbre](https://github.com/ahmedsyed-dbre)) <!-- 2026-11-18 08:49:45+00:00 -->
- [[#4422](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4422)] Document org policy and tag binding ordering in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-11-17 09:01:44+00:00 -->
- [[#4418](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4418)] Add full IAM and context interface to modules/spanner-instance ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-11-16 23:37:29+00:00 -->
- [[#4412](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4412)] Add instance_type support to modules/spanner-instance ([trainormg](https://github.com/trainormg)) <!-- 2026-11-16 09:24:38+00:00 -->
- [[#4388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4388)] Migrate VPN tunnel shared secrets to the secret value object ([cerashdan](https://github.com/cerashdan)) <!-- 2026-11-13 13:21:40+00:00 -->
- [[#4397](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4397)] Add Model Armor floor setting support to `modules/project-factory` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-13 08:40:47+00:00 -->
- [[#4398](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4398)] Add flow logs support to Private NAT subnets in modules/net-vpc ([juliocc](https://github.com/juliocc)) <!-- 2026-11-13 08:31:19+00:00 -->
- [[#4399](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4399)] Update ncc_config schema and fix delete_default_routes_on_create typo ([juliocc](https://github.com/juliocc)) <!-- 2026-11-13 08:31:01+00:00 -->
- [[#4385](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4385)] Apply data defaults and overrides to projects variable in `modules/project-factory` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-12 11:22:16+00:00 -->
- [[#4387](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4387)] Fix partial `project_reuse` and `universe` YAML objects in `modules/project-factory` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-12 08:45:47+00:00 -->
- [[#4394](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4394)] Expand context in tag IAM bindings in modules/organization and modules/project ([juliocc](https://github.com/juliocc)) <!-- 2026-11-12 08:26:47+00:00 -->
- [[#4362](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4362)] Fix tag factory IAM bindings in `modules/organization` and `modules/project` ([TheRealDanii](https://github.com/TheRealDanii)) <!-- 2026-11-11 13:28:19+00:00 -->
- [[#4370](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4370)] Add route-level Cloud CDN cache_policy to modules/net-lb-app-ext URL map ([maheshrijal](https://github.com/maheshrijal)) <!-- 2026-11-11 11:14:01+00:00 -->
- [[#4343](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4343)] Add storage_buckets context to PF module and extend documentation and tests ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-11-11 09:39:53+00:00 -->
- [[#4379](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4379)] Add Model Armor floor setting support to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-10 08:29:58+00:00 -->
- [[#4361](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4361)] Add Model Armor floor setting support to `modules/folder` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-09 14:21:12+00:00 -->
- [[#4372](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4372)] Add service-level scaling support to `modules/cloud-run-v2` ([LF3551](https://github.com/LF3551)) <!-- 2026-11-09 14:17:31+00:00 -->
- [[#4363](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4363)] Add support for `ignore_auto_generated_schema` to `modules/bigquery-dataset` tables ([TheRealDanii](https://github.com/TheRealDanii)) <!-- 2026-11-09 14:07:05+00:00 -->
- [[#4374](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4374)] Add destination TLS trust config support to modules/geap-agent-gateway ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-09 08:52:19+00:00 -->
- [[#4376](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4376)] Remove e2e from hyperdisk test in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-11-08 15:38:58+00:00 -->
- [[#4371](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4371)] Add Secure Source Manager CI/CD project template ([ludoo](https://github.com/ludoo)) <!-- 2026-11-06 15:07:45+00:00 -->

### TOOLS

- [[#4501](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4501)] Validate paths in tftest prepare_files ([juliocc](https://github.com/juliocc)) <!-- 2026-12-14 15:14:09+00:00 -->
- [[#4500](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4500)] Generalize skill evaluation framework and add fabric-importer offline eval suite ([ludoo](https://github.com/ludoo)) <!-- 2026-12-14 14:42:45+00:00 -->
- [[#4492](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4492)] Harden fabric-importer gates, fix inventory/drift bugs, and align docs with v60.0.0 ([sruffilli](https://github.com/sruffilli)) <!-- 2026-12-14 09:48:50+00:00 -->
- [[#4494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4494)] Descend into oneOf and typed additionalProperties in schema_docs.py ([ludoo](https://github.com/ludoo)) <!-- 2026-12-10 20:00:18+00:00 -->
- [[#4489](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4489)] Add CODEOWNERS for fabric-admins ([juliocc](https://github.com/juliocc)) <!-- 2026-12-09 17:46:05+00:00 -->
- [[#4486](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4486)] Prune non-example dirs in pytest collection and move skill-eval runs outside repo ([ludoo](https://github.com/ludoo)) <!-- 2026-12-08 09:04:24+00:00 -->
- [[#4480](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4480)] Add Qwen4-35B-A3B evaluation results to skills architecture ADR ([ludoo](https://github.com/ludoo)) <!-- 2026-12-07 19:55:45+00:00 -->
- [[#4464](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4464)] Unblock clean service agents and fix NGFW add-on service identity ([ludoo](https://github.com/ludoo)) <!-- 2026-12-02 14:50:51+00:00 -->
- [[#4463](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4463)] Reorganize Fabric skills, add contributor/maintainer skills, and publish offline eval suite ([ludoo](https://github.com/ludoo)) <!-- 2026-12-02 10:36:54+00:00 -->
- [[#4457](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4457)] Add Resource Manager management boundaries and capability configs to organization, folder, and project modules ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-26 17:13:30+00:00 -->
- [[#4450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4450)] Refresh service-agents.yaml for project, organization, and folder modules ([ludoo](https://github.com/ludoo)) <!-- 2026-11-25 09:14:30+00:00 -->
- [[#4447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4447)] Retry transient E2E terraform destroy failures before discarding state ([ludoo](https://github.com/ludoo)) <!-- 2026-11-25 07:24:36+00:00 -->
- [[#4444](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4444)] Derive E2E setup service agents from service-agents.yaml and skip default VPC creation ([ludoo](https://github.com/ludoo)) <!-- 2026-11-24 13:59:54+00:00 -->
- [[#4436](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4436)] Bump tftest to >=2.0.0 ([ludoo](https://github.com/ludoo)) <!-- 2026-11-20 12:15:57+00:00 -->
- [[#4433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4433)] Bump google provider to 8.12.0 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-20 11:22:32+00:00 -->
- [[#4379](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4379)] Add Model Armor floor setting support to `modules/project` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-10 08:29:58+00:00 -->
- [[#4381](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4381)] Remove automated PR review workflow ([ludoo](https://github.com/ludoo)) <!-- 2026-11-10 07:32:46+00:00 -->
- [[#4361](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4361)] Add Model Armor floor setting support to `modules/folder` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-09 14:21:12+00:00 -->

## [v60.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v60.0.0) - 2026-11-05 <!-- from: 2026-10-14 15:53:11+00:00 to: 2026-11-05 since: v59.2.0 -->

### BREAKING CHANGES

- `modules/cloud-function-v1`: `function_config.runtime` now defaults to `python312` instead of EOL `python310`. [[#4368](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4368)]
- Minimum supported `google`/`google-beta` provider version is now 8.10.0. [[#4364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4364)]
- `modules/cloud-function-v2`: `function_config.runtime` now defaults to `python313` instead of EOL `python310`. [[#4360](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4360)]
- `modules/net-cloud-armor`: `project_id` is replaced by `parent_id = { project_id = ... }`. [[#4286](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4286)]
- `modules/geap-agent-gateway`: `domain:` and `allAuthenticatedUsers` principals in `access_policies` rules are no longer converted to IAM v3 URIs, as the former produced an invalid `principalSet://goog/cloudIdentityCustomerId/` identifier and the latter has no IAM v3 equivalent (it was mapped to `principalSet://goog/public:all`, which also covers unauthenticated callers). Replace `domain:` with `principalSet://goog/cloudIdentityCustomerId/CUSTOMER_ID` and remove `allAuthenticatedUsers`. [[#4333](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4333)]
- `modules/secret-manager`: `versions.*.data` is now an object with `value`, `path` and `wo_version`; `data_config` has been removed and `is_base64` moved to `versions.*.is_base64`. [[#4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329)]
- `modules/organization`: `client_secret` in `workforce_identity_pools` providers (`identity_provider.oidc`, `oauth2_client_config.extra_attributes`, `oauth2_client_config.extended_attributes`) is now an object with `value`, `path` and `wo_version`; the FAST `0-org-setup` organization schema follows. [[#4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329)]
- `fast/project-templates/data-mongodb`: `database_users.*.password` is now an object with `value`, `path` and `wo_version`; `password_wo` and `password_wo_version` have been removed. [[#4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329)]
- `modules/net-cloudnat`: `config_port_allocation.enable_dynamic_port_allocation` now defaults to `true` when `type = "PRIVATE"` (matching the Compute Engine API default). Existing `PRIVATE` NAT configurations that only set `enable_endpoint_independent_mapping = false` and want to keep static port allocation must explicitly set `enable_dynamic_port_allocation = false`. [[#4325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4325)]
- `fast/stages/2-security`: `ca_pools` in `outputs.tf` and `2-security.auto.tfvars.json` is now a flat `map(string)` of pool IDs (`pool => pool_id`) instead of a map of objects (`{ id, ca_ids, location }`), accompanied by flat `ca_ids` and `ca_chains` maps (`"${pool}-${ca}" => value`). Subordinate CA pools now use the `module.cas-subordinate` address. [[#4306](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4306)]
- `fast/addons/2-networking-ngfw` and `fast/addons/2-networking-swp`: `certificate_authority_pools` has been replaced by flat `ca_pools` and `ca_ids` `map(string)` variables, and `certificate_authorities` / `certificate_authority` have been aligned with `modules/certificate-authority-service` (`is_self_signed` replacing `type`, `enterprise_tier` and `publishing_options` replacing `tier` in `ca_pool_config.create_pool`). Subordinate CA pools in `2-networking-ngfw` now use the `module.cas-subordinate` address. [[#4306](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4306)]
- `fast/stages/0-org-setup`: the `hardened` dataset now enforces additional organization policies and custom constraints by default (`ainotebooks.disableTerminal`, `ainotebooks.requireAutoUpgradeSchedule`, `compute.disableSshInBrowser`, `compute.requireOsConfig`, `firestore.managed.disableEnhancedTextSearch`, `pubsub.managed.disableSubscriptionMessageTransforms`, `pubsub.managed.disableTopicMessageTransforms`, `run.managed.disableEphemeralDisk`, `run.managed.disableJobsEphemeralDisk`, `run.managed.disableWorkerPoolsEphemeralDisk`, `custom.apikeysRequireApiTargetRestrictions`, `custom.cloudsqlDisablePostgreSQLLogHostnameFlag`, `custom.cloudsqlDisablePostgreSQLLogParserStatsFlag`, `custom.cloudsqlDisablePostgreSQLLogPlannerStatsFlag`, `custom.cloudsqlDisablePostgreSQLLogStatementStatsFlag`, `custom.cloudsqlRequirePostgreSQLLogDurationFlag`, `custom.cloudsqlRequirePostgreSQLLogTempFilesFlag`, `custom.discoveryengineDisableNonGcpDataStores`, `custom.gkeRequireSecurityPosture`, `custom.storageRequireRetentionOrSoftDelete`, `custom.vertexaiRuntimeTemplateDisableInternetAccess`, `custom.vertexaiRuntimeTemplateRequireIdleShutdown`, `custom.vertexaiRuntimeTemplateRequireSecureBoot`, `custom.vertexaiWorkbenchDisableDefaultServiceAccount`, `custom.vertexaiWorkbenchRequireAutoUpgrade`, `custom.vertexaiWorkbenchRequireDeleteToTrash`, `custom.vertexaiWorkbenchRequireIntegrityMonitoring`, `custom.vertexaiWorkbenchRequireSecureBoot`, and `custom.vertexaiWorkbenchRequireVtpm`), and defines 15 additional custom constraints and 20 organization policies as commented-out opt-in examples across `organization/org-policies/*.yaml`. [[#4302](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4302)]
- `fast/stages/0-org-setup`: the `hardened` dataset now enforces `ainotebooks.accessMode` (`service-account`), `custom.cloudkmsAllowedPurpose`, `custom.dataprocAllowedImageVersions`, and five `custom.alloydb*` constraints by default, and defines four additional opt-in `custom.storage*` constraints. [[#4292](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4292)]
- `modules/vpc-sc`: `vpc_accessible_services.allow_all_restricted_services` now defaults to `true`, automatically including `"RESTRICTED-SERVICES"` in `allowed_services` unless explicitly set to `false`. [[#4273](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4273)]


### FAST

- [[#4364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4364)] Bump google provider to 8.10.0 ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-04 14:17:03+00:00 -->
- [[#4359](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4359)] Fix context.folder_ids from defaults.yaml being ignored in FAST 2-networking ([maheshrijal](https://github.com/maheshrijal)) <!-- 2026-11-04 09:43:28+00:00 -->
- [[#4351](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4351)] Add hierarchical Cloud Armor policies to FAST networking and security stages ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-11-03 12:30:52+00:00 -->
- [[#4352](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4352)] Add cloud_armor_policy to project-factory projects ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-11-03 10:58:17+00:00 -->
- [[#4353](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4353)] Fix TLS inspection policy attachment and CAS service agent in fast/addons/2-networking-swp ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-03 09:55:39+00:00 -->
- [[#4286](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4286)] Add hierarchical policy support to modules/net-cloud-armor ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-10-31 06:32:05+00:00 -->
- [[#4342](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4342)] Add FAST 2-networking dataset designer skill and agents-cli extension ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-30 16:09:06+00:00 -->
- [[#4330](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4330)] Forward address, CIDR and IAM contexts in 2-networking and net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-29 09:53:45+00:00 -->
- [[#4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329)] Add ADR on secret values in module interfaces ([ludoo](https://github.com/ludoo)) <!-- 2026-10-29 09:37:30+00:00 -->
- [[#4313](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4313)] Add NCC router appliance mode to FAST 2-networking NVAs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-28 11:25:39+00:00 -->
- [[#4326](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4326)] Fix automation context, dependencies, and schemas in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-28 10:50:53+00:00 -->
- [[#4325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4325)] Improve Private NAT support in modules/net-cloudnat, modules/net-vpc, and 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-28 09:29:11+00:00 -->
- [[#4323](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4323)] Fix outdated dataset paths and output file docs in FAST 2-project-factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-28 06:27:20+00:00 -->
- [[#4324](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4324)] Fix folder automation and bucket prefix handling in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-27 11:49:04+00:00 -->
- [[#4322](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4322)] Fix outdated dataset paths and examples in FAST 0-org-setup README ([ludoo](https://github.com/ludoo)) <!-- 2026-10-27 09:36:48+00:00 -->
- [[#4309](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4309)] Add Gemini Code Assist and other AI services to FAST VPC-SC restricted services ([zhhuta](https://github.com/zhhuta)) <!-- 2026-10-26 06:58:10+00:00 -->
- [[#4288](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4288)] Add Vertex AI and Gemini Enterprise controls to FAST hardened dataset ([zhhuta](https://github.com/zhhuta)) <!-- 2026-10-22 14:39:34+00:00 -->
- [[#4308](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4308)] Fix empty URL filtering profile condition in FAST NGFW add-on ([ludoo](https://github.com/ludoo)) <!-- 2026-10-22 14:23:26+00:00 -->
- [[#4305](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4305)] Add service connection policies to `modules/net-vpc-factory` ([threddast](https://github.com/threddast)) <!-- 2026-10-22 13:19:23+00:00 -->
- [[#4306](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4306)] Support Subordinate CA hierarchy in FAST 2-security and NGFW/SWP add-ons ([ludoo](https://github.com/ludoo)) <!-- 2026-10-22 12:19:46+00:00 -->
- [[#4302](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4302)] Add compliance org policies and custom constraints to FAST hardened dataset ([estebanbouza](https://github.com/estebanbouza)) <!-- 2026-10-22 10:11:24+00:00 -->
- [[#4303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4303)] Add CAS context interpolations and align FAST NGFW/SWP add-ons ([ludoo](https://github.com/ludoo)) <!-- 2026-10-22 10:11:06+00:00 -->
- [[#4293](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4293)] Add Service Directory registration support for global PSC endpoints  ([dibaskar-google](https://github.com/dibaskar-google)) <!-- 2026-10-21 15:54:54+00:00 -->
- [[#4292](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4292)] Add AlloyDB, Cloud KMS, Dataproc, Cloud Storage, and Vertex AI controls to FAST hardened dataset ([estebanbouza](https://github.com/estebanbouza)) <!-- 2026-10-20 14:18:15+00:00 -->
- [[#4291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4291)] Add security_profile_groups context to net-firewall-policy and FAST 2-networking ([ludoo](https://github.com/ludoo)) <!-- 2026-10-20 11:16:36+00:00 -->
- [[#4284](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4284)] Update output_files and default perimeter examples in 1-vpcsc README ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-20 06:45:36+00:00 -->
- [[#4285](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4285)] Update factories_config and delegations documentation in 2-networking README ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-20 06:45:36+00:00 -->
- [[#4283](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4283)] Fix shebang in fast/stages/fast-links.sh for macOS compatibility ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-20 06:45:34+00:00 -->
- [[#4275](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4275)] Add AI and agent services to FAST VPC-SC restricted services ([zhhuta](https://github.com/zhhuta)) <!-- 2026-10-15 14:31:48+00:00 -->
- [[#4274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4274)] Add lien_reason, log_scopes, and logging_exclusions to project factory schema ([ludoo](https://github.com/ludoo)) <!-- 2026-10-15 13:49:37+00:00 -->
- [[#4273](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4273)] Add service pattern support to vpc-sc accessible services ([ludoo](https://github.com/ludoo)) <!-- 2026-10-15 08:48:28+00:00 -->

### MODULES

- [[#4368](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4368)] Fix default runtime in cloud-function-v1 to python312 ([ludoo](https://github.com/ludoo)) <!-- 2026-11-05 15:16:06+00:00 -->
- [[#4364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4364)] Bump google provider to 8.10.0 ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-04 14:17:03+00:00 -->
- [[#4310](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4310)] Add Model Armor floor setting support to `modules/organization` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-11-04 09:32:26+00:00 -->
- [[#4360](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4360)] Switch API Gateway recipe function to Python and default CF runtime to python313 ([ludoo](https://github.com/ludoo)) <!-- 2026-11-04 08:42:05+00:00 -->
- [[#4356](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4356)] Remove legacy alpha provider override and add E2E tests in modules/geap-agent-gateway ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-03 16:58:32+00:00 -->
- [[#4352](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4352)] Add cloud_armor_policy to project-factory projects ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-11-03 10:58:17+00:00 -->
- [[#4349](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4349)] Update CI versions, lockfile overrides, and GitHub Actions ([ludoo](https://github.com/ludoo)) <!-- 2026-11-03 10:50:39+00:00 -->
- [[#4347](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4347)] Rework region computation to support GCD universe ([karpok78](https://github.com/karpok78)) <!-- 2026-10-31 15:59:31+00:00 -->
- [[#4286](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4286)] Add hierarchical policy support to modules/net-cloud-armor ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-10-31 06:32:05+00:00 -->
- [[#4331](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4331)] Format principals from context for IAM deny policies ([V0idC0de](https://github.com/V0idC0de)) <!-- 2026-10-30 08:13:03+00:00 -->
- [[#4338](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4338)] Bump proxy-addr from 2.0.7 to 2.0.8 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-10-30 07:43:59+00:00 -->
- [[#4340](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4340)] Bump qs from 6.16.0 to 6.17.1 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-10-30 07:43:40+00:00 -->
- [[#4339](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4339)] Bump body-parser from 2.3.0 to 2.4.0 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-10-30 07:43:39+00:00 -->
- [[#4337](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4337)] Bump fast-uri from 3.1.7 to 3.1.9 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-10-30 07:27:01+00:00 -->
- [[#4333](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4333)] **incompatible change:** Fix IAM v3 principal normalization in geap-agent-gateway ([ludoo](https://github.com/ludoo)) <!-- 2026-10-29 18:18:06+00:00 -->
- [[#4334](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4334)] Add ADR on binding policies to resource manager objects ([ludoo](https://github.com/ludoo)) <!-- 2026-10-29 17:53:18+00:00 -->
- [[#4328](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4328)] Allow IAM group authentication in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-10-29 17:33:56+00:00 -->
- [[#4330](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4330)] Forward address, CIDR and IAM contexts in 2-networking and net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-29 09:53:45+00:00 -->
- [[#4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329)] Add ADR on secret values in module interfaces ([ludoo](https://github.com/ludoo)) <!-- 2026-10-29 09:37:30+00:00 -->
- [[#4311](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4311)] Use GA provider and filter deprecated protocols output in geap-agent-gateway ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-28 14:50:51+00:00 -->
- [[#4326](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4326)] Fix automation context, dependencies, and schemas in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-28 10:50:53+00:00 -->
- [[#4325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4325)] Improve Private NAT support in modules/net-cloudnat, modules/net-vpc, and 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-28 09:29:11+00:00 -->
- [[#4324](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4324)] Fix folder automation and bucket prefix handling in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-27 11:49:04+00:00 -->
- [[#4305](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4305)] Add service connection policies to `modules/net-vpc-factory` ([threddast](https://github.com/threddast)) <!-- 2026-10-22 13:19:23+00:00 -->
- [[#4301](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4301)] Add `disable_l4_lb_firewall_reconciliation` support to GKE cluster modules ([jmgreger](https://github.com/jmgreger)) <!-- 2026-10-22 12:27:55+00:00 -->
- [[#4306](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4306)] Support Subordinate CA hierarchy in FAST 2-security and NGFW/SWP add-ons ([ludoo](https://github.com/ludoo)) <!-- 2026-10-22 12:19:46+00:00 -->
- [[#4303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4303)] Add CAS context interpolations and align FAST NGFW/SWP add-ons ([ludoo](https://github.com/ludoo)) <!-- 2026-10-22 10:11:06+00:00 -->
- [[#4294](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4294)] Add CMEK support to `modules/ai-applications` ([zhhuta](https://github.com/zhhuta)) <!-- 2026-10-22 08:35:27+00:00 -->
- [[#4293](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4293)] Add Service Directory registration support for global PSC endpoints  ([dibaskar-google](https://github.com/dibaskar-google)) <!-- 2026-10-21 15:54:54+00:00 -->
- [[#4290](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4290)] Apply instance labels to the inline boot disk in compute-vm ([mkawalek](https://github.com/mkawalek)) <!-- 2026-10-21 14:35:09+00:00 -->
- [[#4287](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4287)] Wire URL map header actions, CORS list types, and target HTTP proxy attributes in ALB modules ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-21 13:32:01+00:00 -->
- [[#4296](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4296)] Fix cloudsql-instance PSC write endpoint DNS and compute-vm storage pool E2E tests ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-21 09:39:50+00:00 -->
- [[#4291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4291)] Add security_profile_groups context to net-firewall-policy and FAST 2-networking ([ludoo](https://github.com/ludoo)) <!-- 2026-10-20 11:16:36+00:00 -->
- [[#4289](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4289)] Add missing dependencies on Workload Identity Pool in project module ([ludoo](https://github.com/ludoo)) <!-- 2026-10-20 09:54:50+00:00 -->
- [[#4281](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4281)] Add distinct instance outputs in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-10-19 16:55:15+00:00 -->
- [[#4274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4274)] Add lien_reason, log_scopes, and logging_exclusions to project factory schema ([ludoo](https://github.com/ludoo)) <!-- 2026-10-15 13:49:37+00:00 -->
- [[#4271](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4271)] Quote cloud-init octal permissions and harden cloud-config-container modules ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-15 08:50:02+00:00 -->
- [[#4273](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4273)] Add service pattern support to vpc-sc accessible services ([ludoo](https://github.com/ludoo)) <!-- 2026-10-15 08:48:28+00:00 -->
- [[#4260](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4260)] Add backup restore plans, channels, context, agent sandbox and OpenTelemetry to GKE modules ([ludoo](https://github.com/ludoo)) <!-- 2026-10-15 08:07:08+00:00 -->

### TOOLS

- [[#4364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4364)] Bump google provider to 8.10.0 ([sruffilli](https://github.com/sruffilli)) <!-- 2026-11-04 14:17:03+00:00 -->
- [[#4356](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4356)] Remove legacy alpha provider override and add E2E tests in modules/geap-agent-gateway ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-11-03 16:58:32+00:00 -->
- [[#4351](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4351)] Add hierarchical Cloud Armor policies to FAST networking and security stages ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-11-03 12:30:52+00:00 -->
- [[#4349](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4349)] Update CI versions, lockfile overrides, and GitHub Actions ([ludoo](https://github.com/ludoo)) <!-- 2026-11-03 10:50:39+00:00 -->
- [[#4342](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4342)] Add FAST 2-networking dataset designer skill and agents-cli extension ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-30 16:09:06+00:00 -->
- [[#4324](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4324)] Fix folder automation and bucket prefix handling in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-10-27 11:49:04+00:00 -->
- [[#4279](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4279)] Fix documentation checker, tftest formatter, and tfdoc parser bugs ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-19 14:04:43+00:00 -->

## [v59.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v59.2.0) - 2026-10-14 <!-- from: 2026-10-12 12:21:01+00:00 to: 2026-10-14 since: v59.1.0 -->

### BREAKING CHANGES

- `modules/geap-agent-gateway`: `iap_config.policy_version` now defaults to `V2` and `registry_iam*` variables have been replaced by `access_policies` (IAM v3 Unified Access Policies). [[#4267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4267)]
- `terraform-google-provider`: version updated to 8.6.0, because `target.resource` on `google_iam_projects_policy_binding` requires provider >= 8.6.0. [[#4267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4267)]


### DOCUMENTATION

- [[#4256](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4256)] Update release-process skill for PR workflow and macOS compatibility ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-13 13:45:39+00:00 -->

### FAST

- [[#4268](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4268)] Fix `secondary_ip_ranges` schema and internal range validation in `modules/net-vpc` ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-14 14:08:48+00:00 -->
- [[#4267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4267)] Migrate geap-agent-gateway to IAM v3 Unified Access Policies ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-14 14:00:06+00:00 -->
- [[#4265](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4265)] Export organization network tags in 0-org-setup context ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-14 11:49:16+00:00 -->
- [[#4253](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4253)] Allow dry_run and parameters in project-factory org_policies schemas ([ludoo](https://github.com/ludoo)) <!-- 2026-10-13 13:51:00+00:00 -->

### MODULES

- [[#4268](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4268)] Fix `secondary_ip_ranges` schema and internal range validation in `modules/net-vpc` ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-14 14:08:48+00:00 -->
- [[#4267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4267)] Migrate geap-agent-gateway to IAM v3 Unified Access Policies ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-14 14:00:06+00:00 -->
- [[#4259](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4259)] Increase generated VPN shared secret length to 16 bytes ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-14 06:20:09+00:00 -->
- [[#4258](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4258)] Support scratch disk size and template scratch disks in compute-vm ([ludoo](https://github.com/ludoo)) <!-- 2026-10-14 06:05:31+00:00 -->
- [[#4253](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4253)] Allow dry_run and parameters in project-factory org_policies schemas ([ludoo](https://github.com/ludoo)) <!-- 2026-10-13 13:51:00+00:00 -->
- [[#4251](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4251)] Fix resource wiring, CMEK settings, and IAM bindings across 4 modules ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-13 09:46:28+00:00 -->

### TOOLS

- [[#4267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4267)] Migrate geap-agent-gateway to IAM v3 Unified Access Policies ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-14 14:00:06+00:00 -->

## [v59.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v59.1.0) - 2026-10-12 <!-- from: 2026-09-25 14:53:33+00:00 to: 2026-10-12 since: v59.0.0 -->

### BREAKING CHANGES

- `fast/stages/2-networking`: NVA ILBs now share one health check per NVA (`nva-<name>`). Applying replaces the existing per-ILB health checks and updates connection tracking on each backend service, which flushes connection tracking tables once and resets open long-lived connections through the NVAs. [[#4244](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4244)]
- `modules/geap-agent-gateway`: `networking_config.dns_peering_config.domain` (`string`) has been replaced with `networking_config.dns_peering_config.domains` (`list(string)`). [[#4241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4241)]


### FAST

- [[#4254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4254)] Support Terraform workspaces in FAST 2-project-factory stage ([ludoo](https://github.com/ludoo)) <!-- 2026-10-12 10:02:55+00:00 -->
- [[#4252](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4252)] Clarify shared health check vs per-NIC probe state in NVA READMEs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-12 09:52:42+00:00 -->
- [[#4084](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4084)] Fix project factory automation bucket force_destroy and kms_keys, add pam_entitlements to schemas and tag ids to condition_vars ([witodev](https://github.com/witodev)) <!-- 2026-10-12 08:35:54+00:00 -->
- [[#4244](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4244)] Share health check and harden connection tracking for NVA ILB sandwiches ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-07 15:40:59+00:00 -->
- [[#4194](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4194)] Add MongoDB Atlas database user resource to fast/data-mongodb ([suresharam](https://github.com/suresharam)) <!-- 2026-10-06 12:19:27+00:00 -->
- [[#4241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4241)] Use domains in geap-agent-gateway DNS peering config ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-06 12:14:38+00:00 -->
- [[#4237](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4237)] Add site_to_site_data_transfer to NCC spoke config in 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-05 09:43:11+00:00 -->
- [[#4196](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4196)] Folder, organization and PSC endpoint support in vpc-sc module and FAST stage ([ludoo](https://github.com/ludoo)) <!-- 2026-10-02 06:42:39+00:00 -->
- [[#3809](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3809)] feat: BGP Route policies implementation in modules and FAST networking stages ([SamuPert](https://github.com/SamuPert)) <!-- 2026-10-01 13:03:14+00:00 -->

### MODULES

- [[#4252](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4252)] Clarify shared health check vs per-NIC probe state in NVA READMEs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-12 09:52:42+00:00 -->
- [[#4084](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4084)] Fix project factory automation bucket force_destroy and kms_keys, add pam_entitlements to schemas and tag ids to condition_vars ([witodev](https://github.com/witodev)) <!-- 2026-10-12 08:35:54+00:00 -->
- [[#4248](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4248)] Add Dataplex integration support to `modules/cloudsql-instance` ([Ferdinanddb](https://github.com/Ferdinanddb)) <!-- 2026-10-12 07:42:15+00:00 -->
- [[#4181](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4181)] Add GKE Identity Service configuration to GKE cluster modules ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-10-09 08:30:13+00:00 -->
- [[#4246](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4246)] Fix variable validations and empty list handling across 8 modules ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-09 08:09:44+00:00 -->
- [[#4245](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4245)] Remove always false condition for project_id. ([comp-boop](https://github.com/comp-boop)) <!-- 2026-10-09 08:06:11+00:00 -->
- [[#4233](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4233)] Fix resource attribute and reference bugs across 9 modules ([aghassemlouei](https://github.com/aghassemlouei)) <!-- 2026-10-08 17:56:53+00:00 -->
- [[#4244](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4244)] Share health check and harden connection tracking for NVA ILB sandwiches ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-07 15:40:59+00:00 -->
- [[#4241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4241)] Use domains in geap-agent-gateway DNS peering config ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-06 12:14:38+00:00 -->
- [[#4171](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4171)] Add datapath_provider override to gke-cluster-standard ([iAbhishek91](https://github.com/iAbhishek91)) <!-- 2026-10-06 09:43:38+00:00 -->
- [[#4197](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4197)] Add read pools to outputs in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-10-05 14:32:20+00:00 -->
- [[#4238](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4238)] Export backend_service_generated_ids across application LB modules ([sruffilli](https://github.com/sruffilli)) <!-- 2026-10-05 14:32:19+00:00 -->
- [[#4190](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4190)] Add anonymous authentication configuration to GKE modules ([solomon585858](https://github.com/solomon585858)) <!-- 2026-10-02 07:53:46+00:00 -->
- [[#4169](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4169)] Add server_tls_policy support to net-lb-app-ext-regional https_proxy_config ([vvakadani](https://github.com/vvakadani)) <!-- 2026-10-02 06:49:34+00:00 -->
- [[#4196](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4196)] Folder, organization and PSC endpoint support in vpc-sc module and FAST stage ([ludoo](https://github.com/ludoo)) <!-- 2026-10-02 06:42:39+00:00 -->
- [[#3809](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3809)] feat: BGP Route policies implementation in modules and FAST networking stages ([SamuPert](https://github.com/SamuPert)) <!-- 2026-10-01 13:03:14+00:00 -->
- [[#4193](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4193)] Create and grant networkservices service agents in project module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-28 08:03:08+00:00 -->

### TOOLS

- [[#4254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4254)] Support Terraform workspaces in FAST 2-project-factory stage ([ludoo](https://github.com/ludoo)) <!-- 2026-10-12 10:02:55+00:00 -->
- [[#4241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4241)] Use domains in geap-agent-gateway DNS peering config ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-10-06 12:14:38+00:00 -->
- [[#3809](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3809)] feat: BGP Route policies implementation in modules and FAST networking stages ([SamuPert](https://github.com/SamuPert)) <!-- 2026-10-01 13:03:14+00:00 -->
- [[#4193](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4193)] Create and grant networkservices service agents in project module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-28 08:03:08+00:00 -->

## [v59.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v59.0.0) - 2026-09-25 <!-- from: 2026-09-01 20:05:57+00:00 to: 2026-09-25 since: v58.0.0 -->

### BREAKING CHANGES

- `modules/geap-agent-gateway`: replaces some `networking_config` settings. [[#4191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4191)]
- `terraform-google-provider`: version updated to 8.4.0, needed to support `cloud_run_v2` agent identities for services. [[#4183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4183)]
- `modules/agent-gateway`: renamed to geap-agent-gateway [[#4185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4185)]
- `provider`: Minimum version bumped to 7.41.0 [[#4160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4160)]
- `modules/agent-engine`: renamed to `modules/geap-agent-runtime`, and the `agent_engine_config` variable renamed to `agent_runtime_config`. Update module sources and variable names accordingly. [[#4160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4160)]
- `modules/geap-agent-runtime`: `networking_config` is no longer nullable and defaults to `{}`, with `network_attachment_id` now optional. Code passing `networking_config = null` explicitly must drop the argument or pass `{}`; the object form is unaffected. [[#4160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4160)]
- Minimum supported `google`/`google-beta` provider version is now 8.2.0. See the provider's 8.0.0 upgrade guide for the full list of changes. [[#4159](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4159)]
- `modules/net-lb-app-ext`: the `recipe-cloud-run-iap` recipe has been removed. Provider 8.0.0 removed `google_iap_brand` and `google_iap_client` following the shutdown of the IAP OAuth Admin APIs; OAuth  brands and clients must now be configured in the Cloud Console. [[#4159](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4159)]
- `modules/project-factory`: the `description` attribute is removed from bucket definitions (`buckets` and `automation.bucket`, in both the project and folder schemas). It never had any effect, because `google_storage_bucket` has no description field, so the schema was advertising an attribute the GCS API cannot store.

No plan or apply breaks and no resource changes: the factory does no runtime schema validation, so a leftover `description` key in project YAML is simply ignored (verified against a real plan). The key is only rejected by schema validation in editors and in CI, so drop it when convenient. Eighteen in-repo datasets set one and are cleaned up in this PR.

Separately, log bucket `description` is now actually applied. A `log_buckets` entry that already sets one will show a one-time in-place update adding it to `google_logging_project_bucket_config`. [[#4150](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4150)]
- `modules/gke-cluster-standard`: Removed the deprecated `desired_tier` attribute from the `enterprise_config` block.
`modules/gke-cluster-autopilot`: Removed the deprecated `desired_tier` attribute from the `enterprise_config` block. [[#4129](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4129)]


### DOCUMENTATION

- [[#4177](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4177)] Fix module links in net-lb interface standardization ADR ([dshah22](https://github.com/dshah22)) <!-- 2026-09-18 10:16:06+00:00 -->

### FAST

- [[#4183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4183)] Add agent identity to Cloud Run service v2 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-25 09:04:49+00:00 -->
- [[#4159](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4159)] Bump google provider to 8.2.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 08:09:46+00:00 -->
- [[#4158](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4158)] Add deletion_policy support to modules/pubsub subscriptions ([nathancolhoun-signifyd](https://github.com/nathancolhoun-signifyd)) <!-- 2026-09-10 17:19:07+00:00 -->
- [[#4153](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4153)] Add support for service agents IAM on foreign projects to project module ([ludoo](https://github.com/ludoo)) <!-- 2026-09-09 15:02:39+00:00 -->
- [[#4150](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4150)] Forward dropped bucket and log bucket attributes in project-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-08 15:18:13+00:00 -->
- [[#4143](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4143)] Extended context with service_agents in 2-security stage ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-09-08 12:24:04+00:00 -->

### MODULES

- [[#4191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4191)] geap-agent-gateway: add support for connectivity templates ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-25 13:56:30+00:00 -->
- [[#4188](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4188)] Split trusted ranges into rules of up to 10 in `net-cloud-armor/recipe-regional-waf` ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-25 12:39:21+00:00 -->
- [[#4183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4183)] Add agent identity to Cloud Run service v2 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-25 09:04:49+00:00 -->
- [[#4185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4185)] Rename agent-gateway to geap-agent-gateway ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-25 06:36:58+00:00 -->
- [[#4155](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4155)] Allow contact_email to be passed from context block ([hsharma250](https://github.com/hsharma250)) <!-- 2026-09-24 18:40:02+00:00 -->
- [[#4163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4163)] Add workflows module with scheduling, queueing, and event triggers ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-09-18 10:08:57+00:00 -->
- [[#4168](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4168)] Add geap-workbench module ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-09-17 07:43:49+00:00 -->
- [[#4173](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4173)] Fix inverted null check on _effective_identity (#4172) ([mlutx](https://github.com/mlutx)) <!-- 2026-09-17 07:03:33+00:00 -->
- [[#4145](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4145)] Add security policy context support to load balancer modules ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-16 06:39:30+00:00 -->
- [[#4144](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4144)] Add net-cloud-armor module ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-15 12:42:59+00:00 -->
- [[#4170](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4170)] Agent Gateway module: add service extensions and policies ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-14 12:14:19+00:00 -->
- [[#4160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4160)] Rename agent-engine to geap-agent-runtime and add Agent Gateway attachment ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-11 12:17:12+00:00 -->
- [[#4161](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4161)] Fix module source in gke-cluster-standard PSC example ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 08:56:24+00:00 -->
- [[#4128](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4128)] Add IAP tunnel IAM to compute-vm module ([singhal0306](https://github.com/singhal0306)) <!-- 2026-09-11 08:11:51+00:00 -->
- [[#4159](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4159)] Bump google provider to 8.2.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 08:09:46+00:00 -->
- [[#4158](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4158)] Add deletion_policy support to modules/pubsub subscriptions ([nathancolhoun-signifyd](https://github.com/nathancolhoun-signifyd)) <!-- 2026-09-10 17:19:07+00:00 -->
- [[#4157](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4157)] Fix custom role description handling for empty strings ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-10 10:07:42+00:00 -->
- [[#4153](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4153)] Add support for service agents IAM on foreign projects to project module ([ludoo](https://github.com/ludoo)) <!-- 2026-09-09 15:02:39+00:00 -->
- [[#4152](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4152)] `project-factory` - SA IAM declared (only) via iam_bindings was not applied ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-09 13:16:40+00:00 -->
- [[#4151](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4151)] Add BigQuery dataset outputs to project factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-09 08:18:31+00:00 -->
- [[#4150](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4150)] Forward dropped bucket and log bucket attributes in project-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-08 15:18:13+00:00 -->
- [[#4143](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4143)] Extended context with service_agents in 2-security stage ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-09-08 12:24:04+00:00 -->
- [[#4140](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4140)] Enable automated tests for README examples and fix CMEK documentation ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-09-07 14:36:06+00:00 -->
- [[#4113](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4113)] Add missing PSC auto DNS attributes to modules/cloudsql-instance ([YpNo](https://github.com/YpNo)) <!-- 2026-09-07 09:33:09+00:00 -->
- [[#4141](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4141)] Enable rotation config and topics in modules/secret-manager ([dshah22](https://github.com/dshah22)) <!-- 2026-09-04 08:30:28+00:00 -->
- [[#4139](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4139)] Explicitly configure disabled IAP ([singhal0306](https://github.com/singhal0306)) <!-- 2026-09-04 07:06:09+00:00 -->
- [[#4137](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4137)] Bump fast-uri from 3.1.5 to 3.1.7 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-09-03 06:59:37+00:00 -->
- [[#4138](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4138)] Bump qs from 6.15.2 to 6.16.0 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-09-03 06:58:27+00:00 -->
- [[#4136](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4136)] Conditionally configure GKE backup schedule ([singhal0306](https://github.com/singhal0306)) <!-- 2026-09-02 11:26:07+00:00 -->
- [[#4129](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4129)] modules/gke-cluster: export backup_plan_ids and remove deprecated variable ([singhal0306](https://github.com/singhal0306)) <!-- 2026-09-02 07:37:26+00:00 -->

### TOOLS

- [[#4183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4183)] Add agent identity to Cloud Run service v2 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-25 09:04:49+00:00 -->
- [[#4186](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4186)] Sort Recipe Directories in tfdoc ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-24 13:04:21+00:00 -->
- [[#4176](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4176)] Add fabric-importer skill ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-17 12:58:57+00:00 -->
- [[#4160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4160)] Rename agent-engine to geap-agent-runtime and add Agent Gateway attachment ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-09-11 12:17:12+00:00 -->
- [[#4165](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4165)] Remove daily tag workflow ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 11:36:46+00:00 -->
- [[#4164](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4164)] Shard examples-modules test job across 4 runners ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 10:20:05+00:00 -->
- [[#4159](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4159)] Bump google provider to 8.2.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-09-11 08:09:46+00:00 -->

## [v58.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v58.0.0) - 2026-09-01 <!-- from: 2026-07-17 08:35:08+00:00 to: 2026-09-01 since: v57.0.0 -->

### BREAKING CHANGES

- `modules/organization`: `custom_roles` variable type changed from `map(list(string))` to `map(object({ permissions = list(string), title = optional(string), description = optional(string), stage = optional(string) }))`. Existing code passing permission lists directly must be updated to pass `{ permissions = [...] }`. [[#4102](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4102)]
- `modules/project`: `custom_roles` variable type changed from `map(list(string))` to `map(object({ permissions = list(string), title = optional(string), description = optional(string), stage = optional(string) }))`. Existing code passing permission lists directly must be updated to pass `{ permissions = [...] }`. [[#4102](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4102)]


### FAST

- [[#4112](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4112)] Add ability to define custom roles in project-factory module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-08-26 08:35:42+00:00 -->
- [[#4109](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4109)] Fix unknown IAM principals when organization logging settings are created ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-25 14:47:05+00:00 -->
- [[#4107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4107)] Support CA pool publishing_options in modules/certificate-authority-service ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-24 06:22:32+00:00 -->
- [[#4102](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4102)] Add title, description and stage support to custom roles ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 15:37:50+00:00 -->
- [[#4104](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4104)] Support name overrides for routes and policy based routes in net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 15:32:42+00:00 -->
- [[#4091](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4091)] Supplementing project.schema.json with 'logging_sinks' element ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-08-17 10:21:57+00:00 -->
- [[#4093](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4093)] Fix project template tests for MongoDB Atlas provider v2 and secret write-only validation ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-17 08:33:49+00:00 -->
- [[#4057](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4057)] Update MongoDB connectivity using Private Service Connect ([theshanbhag](https://github.com/theshanbhag)) <!-- 2026-08-03 16:21:58+00:00 -->
- [[#4052](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4052)] net-vpc: Add VPC BGP configuration ([YpNo](https://github.com/YpNo)) <!-- 2026-08-03 16:17:50+00:00 -->
- [[#4080](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4080)] Add support for Workstation Boost Configurations to `workstation-cluster` module ([davidferguson-telana](https://github.com/davidferguson-telana)) <!-- 2026-08-03 09:48:08+00:00 -->
- [[#4072](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4072)] Add native tag bindings support to net-firewall-policy ([sruffilli](https://github.com/sruffilli)) <!-- 2026-07-27 13:44:27+00:00 -->
- [[#4071](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4071)] Add conditional IAM bindings support for external resources in service account module ([ludoo](https://github.com/ludoo)) <!-- 2026-07-27 12:18:16+00:00 -->

### MODULES

- [[#4134](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4134)] Fix log sink description handling for empty strings ([sruffilli](https://github.com/sruffilli)) <!-- 2026-09-01 13:13:32+00:00 -->
- [[#4135](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4135)] Adding folder-level log sinks destinations interpolation ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-09-01 11:48:29+00:00 -->
- [[#4131](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4131)] Add binary authorization and default URI disabling to modules/cloud-run-v2 ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-08-31 16:35:52+00:00 -->
- [[#4125](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4125)] Fix validation in folder module for assured_workload_config.partner variable ([jowko](https://github.com/jowko)) <!-- 2026-08-30 20:44:32+00:00 -->
- [[#4126](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4126)] Add remote repository support for Go to modules/artifact-registry ([emailabhigarg](https://github.com/emailabhigarg)) <!-- 2026-08-27 20:37:00+00:00 -->
- [[#4112](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4112)] Add ability to define custom roles in project-factory module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-08-26 08:35:42+00:00 -->
- [[#4108](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4108)] Fix PSC replica bug in modules/cloudsql-instance ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-08-26 07:38:24+00:00 -->
- [[#4107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4107)] Support CA pool publishing_options in modules/certificate-authority-service ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-24 06:22:32+00:00 -->
- [[#4102](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4102)] **incompatible change:** Add title, description and stage support to custom roles ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 15:37:50+00:00 -->
- [[#4104](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4104)] Support name overrides for routes and policy based routes in net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 15:32:42+00:00 -->
- [[#4098](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4098)] Fix bypass_cache_on_request_headers in modules/net-lb-app-ext ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 12:45:18+00:00 -->
- [[#4096](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4096)] Fix end-to-end tests ([wiktorn](https://github.com/wiktorn)) <!-- 2026-08-20 10:50:46+00:00 -->
- [[#4095](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4095)] Fix service agent context interpolation in project factory sub-resources ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-19 07:35:41+00:00 -->
- [[#4091](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4091)] Supplementing project.schema.json with 'logging_sinks' element ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-08-17 10:21:57+00:00 -->
- [[#4094](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4094)] Add traffic splitting and revision tagging to modules/cloud-run-v2 ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-17 10:17:56+00:00 -->
- [[#4088](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4088)] Bump fast-uri from 3.1.4 to 3.1.5 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-08-17 09:33:13+00:00 -->
- [[#4052](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4052)] net-vpc: Add VPC BGP configuration ([YpNo](https://github.com/YpNo)) <!-- 2026-08-03 16:17:50+00:00 -->
- [[#4068](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4068)] Add HTTP keep alive timeout attribute to net-lb-app-ext-regional module ([darvabus](https://github.com/darvabus)) <!-- 2026-08-03 15:07:13+00:00 -->
- [[#4080](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4080)] Add support for Workstation Boost Configurations to `workstation-cluster` module ([davidferguson-telana](https://github.com/davidferguson-telana)) <!-- 2026-08-03 09:48:08+00:00 -->
- [[#4083](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4083)] deletion_policy for service account module ([thomas-vl](https://github.com/thomas-vl)) <!-- 2026-07-29 19:05:03+00:00 -->
- [[#4081](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4081)] Fix project ID mismatch in logging bucket sink IAM conditions ([sruffilli](https://github.com/sruffilli)) <!-- 2026-07-29 12:59:02+00:00 -->
- [[#4077](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4077)] Fix: tag bindings for network firewall policies using numeric IDs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-07-29 08:30:38+00:00 -->
- [[#4072](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4072)] Add native tag bindings support to net-firewall-policy ([sruffilli](https://github.com/sruffilli)) <!-- 2026-07-27 13:44:27+00:00 -->
- [[#4071](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4071)] Add conditional IAM bindings support for external resources in service account module ([ludoo](https://github.com/ludoo)) <!-- 2026-07-27 12:18:16+00:00 -->
- [[#4070](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4070)] Bump fast-uri from 3.1.2 to 3.1.4 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-07-27 06:21:27+00:00 -->
- [[#4064](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4064)] Add external_ipv6 to compute-vm module network_interfaces ([ericyz](https://github.com/ericyz)) <!-- 2026-07-27 06:06:44+00:00 -->
- [[#4063](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4063)] Fix `name` output in iam-service-account module ([ludoo](https://github.com/ludoo)) <!-- 2026-07-21 10:55:13+00:00 -->

### TOOLS

- [[#4105](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4105)] Add breaking changes note instructions to contributing skill ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 15:44:50+00:00 -->
- [[#4099](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4099)] Add read-back and behavioral verification to contributing skill E2E flow ([sruffilli](https://github.com/sruffilli)) <!-- 2026-08-21 12:45:19+00:00 -->
- [[#4086](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4086)] Update fabric-builder skill ([juliocc](https://github.com/juliocc)) <!-- 2026-08-06 08:29:14+00:00 -->
- [[#4085](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4085)] Update prereqs skill and use `ask_question` ([juliocc](https://github.com/juliocc)) <!-- 2026-08-03 14:05:28+00:00 -->
- [[#4082](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4082)] Add contributing skill for end-to-end CFF contribution workflows ([sruffilli](https://github.com/sruffilli)) <!-- 2026-07-29 13:20:18+00:00 -->

## [v57.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v57.0.0) - 2026-07-17 <!-- from: 2026-07-16 12:07:13+00:00 to: 2026-07-17 since: v56.3.0 -->

### BREAKING CHANGES

- `provider`: Minimum version bumped to 7.40.0. [[#4060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4060)]
- `modules/agent-gateway`: Removed deprecated `protocols` variable (field deprecated upstream). [[#4060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4060)]


### FAST

- [[#4060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4060)] Add DNS peering support to agent-gateway module ([juliocc](https://github.com/juliocc)) <!-- 2026-07-16 14:13:09+00:00 -->

### MODULES

- [[#4060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4060)] Add DNS peering support to agent-gateway module ([juliocc](https://github.com/juliocc)) <!-- 2026-07-16 14:13:09+00:00 -->

### TOOLS

- [[#4060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4060)] Add DNS peering support to agent-gateway module ([juliocc](https://github.com/juliocc)) <!-- 2026-07-16 14:13:09+00:00 -->

## [v56.3.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v56.3.0) - 2026-07-16 <!-- from: 2026-06-17 16:13:56+00:00 to: 2026-07-16 since: v56.2.0 -->

### FAST

- [[#4061](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4061)] Fix folder schema ([ludoo](https://github.com/ludoo)) <!-- 2026-07-16 11:07:14+00:00 -->
- [[#4059](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4059)] Minor fixes to 0-org-setup stage ([ludoo](https://github.com/ludoo)) <!-- 2026-07-16 08:44:22+00:00 -->
- [[#4046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4046)] Add support for context aware access to the org module and FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2026-07-09 14:01:34+00:00 -->
- [[#4028](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4028)] Enable use of tags with dynamic values created in 0-org-setup stage to tag folders/projects managed inside the stage. ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-06-25 07:42:57+00:00 -->

### MODULES

- [[#4061](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4061)] Fix folder schema ([ludoo](https://github.com/ludoo)) <!-- 2026-07-16 11:07:14+00:00 -->
- [[#4054](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4054)] Add TPU VM and Queued Resource support to compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-07-14 15:16:35+00:00 -->
- [[#4046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4046)] Add support for context aware access to the org module and FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2026-07-09 14:01:34+00:00 -->
- [[#4045](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4045)] Avoid cascading permadiff with modules/billing-account threshold_rules ([juliocc](https://github.com/juliocc)) <!-- 2026-07-02 15:41:14+00:00 -->
- [[#4044](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4044)] Supplementing missing IAM sections mapping in project-factory module. ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-07-02 15:17:50+00:00 -->
- [[#4042](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4042)] Add network passthrough load balancer traffic policy to net-lb-int ([singhalss](https://github.com/singhalss)) <!-- 2026-07-02 12:03:14+00:00 -->
- [[#4040](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4040)] Fix malformed member in automation SA IAM roles ([ludoo](https://github.com/ludoo)) <!-- 2026-07-01 09:35:10+00:00 -->
- [[#4033](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4033)] Fix E2E Test for Cloud SQL PSC Auto Connections ([ludoo](https://github.com/ludoo)) <!-- 2026-06-29 11:31:36+00:00 -->
- [[#4032](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4032)] Bump body-parser and @google-cloud/functions-framework in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-06-25 09:38:27+00:00 -->
- [[#4023](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4023)] Consistent types for_each net-vpc-firewall in custom_rules dynamic blocks ([IrfanAnsari](https://github.com/IrfanAnsari)) <!-- 2026-06-18 10:11:12+00:00 -->

### TOOLS

- [[#4061](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4061)] Fix folder schema ([ludoo](https://github.com/ludoo)) <!-- 2026-07-16 11:07:14+00:00 -->
- [[#4054](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4054)] Add TPU VM and Queued Resource support to compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-07-14 15:16:35+00:00 -->
- [[#4046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4046)] Add support for context aware access to the org module and FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2026-07-09 14:01:34+00:00 -->
- [[#4051](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4051)] Update fabric-builder skill with SSL bypass and provider alignment ([yunus](https://github.com/yunus)) <!-- 2026-07-08 12:56:26+00:00 -->
- [[#4031](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4031)] Pin GitHub Actions to secure commit SHAs ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-25 09:00:06+00:00 -->

## [v56.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v56.2.0) - 2026-06-17 <!-- from: 2026-05-25 12:50:01+00:00 to: 2026-06-17 since: v56.1.0 -->

### BREAKING CHANGES

- `modules/net-lb-proxy-int`: Removed connection tracking and failover configurations as they are not supported by the underlying resources. [[#4027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4027)]
- `modules/net-lb-app-int`: Removed failover configurations. [[#4027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4027)]
- `modules/net-lb-app-ext`: Renamed the `backend` key to `group` inside `backend_service_configs` to standardize the backend interface. Removed failover configurations. [[#4027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4027)]
- `modules/net-lb-app-ext-regional`: Renamed the `backend` key to `group` inside `backend_service_configs`. Replaced the `vpc` variable with `vpc_config` to match other regional modules. Removed failover configurations. [[#4027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4027)]
- `modules/net-lb-proxy-int`: Removes `address` and `port` variables. Introduces the new `forwarding_rules_config` variable [[#4024](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4024)]
- `modules/cloudsql-instance`: network_config.connectivity.psc_allowed_consumer_projects obsoleted. [[#3982](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3982)]


### FAST

- [[#4021](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4021)] Standardize label validation in JSON schemas ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-11 11:15:08+00:00 -->
- [[#4016](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4016)] Add missing iam_deny_policies to organization schema ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-06-09 07:58:20+00:00 -->
- [[#4013](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4013)] Update FAST stages README and cleanup instructions ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-05 08:21:32+00:00 -->
- [[#4011](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4011)] Remove 2-secops dependency from 3-secops-dev ([LunnosMp4](https://github.com/LunnosMp4)) <!-- 2026-06-04 11:01:52+00:00 -->
- [[#4007](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4007)] Support `service_agents_config.skip_iam` in project-factory and fast stages ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 10:23:37+00:00 -->
- [[#4006](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4006)] Avoid tag binding permadiffs for project-factory service accounts ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 04:51:40+00:00 -->
- [[#4004](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4004)] Bump GCP provider version to 7.33.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-05-31 21:22:48+00:00 -->
- [[#3997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3997)] Add support for regional firewall policies in 2-networking stage ([sruffilli](https://github.com/sruffilli)) <!-- 2026-05-26 08:18:11+00:00 -->

### MODULES

- [[#4025](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4025)] Add server TLS policy support to net-lb-app-int-cross-region ([LF3551](https://github.com/LF3551)) <!-- 2026-06-17 09:53:54+00:00 -->
- [[#4027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4027)] Standardize net-lb family interfaces and features ([ludoo](https://github.com/ludoo)) <!-- 2026-06-16 15:07:14+00:00 -->
- [[#4024](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4024)] Update and fix module net-lb-proxy-int ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-06-15 08:27:00+00:00 -->
- [[#4022](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4022)] Add Multi-Region support to cloud-run-v2 module ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-11 15:28:33+00:00 -->
- [[#4021](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4021)] Standardize label validation in JSON schemas ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-11 11:15:08+00:00 -->
- [[#4017](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4017)] Add net-lb-proxy-int-cross-region module and tests ([sruffilli](https://github.com/sruffilli)) <!-- 2026-06-11 08:14:00+00:00 -->
- [[#4014](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4014)] Support per-replica tier override in modules/cloudsql-instance ([mrpawan-gupta](https://github.com/mrpawan-gupta)) <!-- 2026-06-09 08:21:03+00:00 -->
- [[#4015](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4015)] Fix boot disk validation for attaching existing disk ([ludoo](https://github.com/ludoo)) <!-- 2026-06-07 10:32:41+00:00 -->
- [[#4009](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4009)] Enable managed connection pooling in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-06-05 09:14:36+00:00 -->
- [[#4007](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4007)] Support `service_agents_config.skip_iam` in project-factory and fast stages ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 10:23:37+00:00 -->
- [[#4005](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4005)] Allow skipping default IAM roles for specific service agents in modules/project ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 04:54:14+00:00 -->
- [[#4006](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4006)] Avoid tag binding permadiffs for project-factory service accounts ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 04:51:40+00:00 -->
- [[#4004](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4004)] Bump GCP provider version to 7.33.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-05-31 21:22:48+00:00 -->
- [[#3982](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3982)] Enable remaining PSC config options in modules/cloudsql-instance ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-05-30 17:59:45+00:00 -->
- [[#4003](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4003)] Bump qs from 6.14.2 to 6.15.2 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-05-30 15:30:19+00:00 -->
- [[#4001](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4001)] Add new variables to spanner instance and database ([ajlopezn](https://github.com/ajlopezn)) <!-- 2026-05-30 15:22:03+00:00 -->
- [[#4000](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4000)] Enable remaining PSC config options in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-05-29 17:56:15+00:00 -->
- [[#3973](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3973)] Add containerd_config support to gke-nodepool ([iAbhishek91](https://github.com/iAbhishek91)) <!-- 2026-05-27 10:00:27+00:00 -->

### TOOLS

- [[#4005](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4005)] Allow skipping default IAM roles for specific service agents in modules/project ([juliocc](https://github.com/juliocc)) <!-- 2026-06-01 04:54:14+00:00 -->
- [[#4004](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4004)] Bump GCP provider version to 7.33.0 ([juliocc](https://github.com/juliocc)) <!-- 2026-05-31 21:22:48+00:00 -->
- [[#4002](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4002)] Enable Merge Queue and Remove Fast-Dev Branch ([juliocc](https://github.com/juliocc)) <!-- 2026-05-30 14:51:19+00:00 -->
- [[#3996](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3996)] Revert "Add CODEOWNERS with maintainers" ([ludoo](https://github.com/ludoo)) <!-- 2026-05-26 07:52:00+00:00 -->
- [[#3994](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3994)] Add CODEOWNERS with maintainers ([ludoo](https://github.com/ludoo)) <!-- 2026-05-26 07:41:09+00:00 -->

## [v56.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v56.1.0) - 2026-05-25 <!-- from: 2026-05-21 10:20:26+00:00 to: 2026-05-25 since: v56.0.0 -->

### MODULES

- [[#3988](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3988)] Add context to net-lb-proxy-int ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-24 17:03:57+00:00 -->
- [[#3981](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3981)] Cosmetic and linter fixes ([sruffilli](https://github.com/sruffilli)) <!-- 2026-05-22 08:28:01+00:00 -->

### TOOLS

- [[#3983](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3983)] Enhance testing harness stability and update repository documentation ([ludoo](https://github.com/ludoo)) <!-- 2026-05-24 10:25:51+00:00 -->
- [[#3979](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3979)] Add FAST Prerequisites Skill and Gemini Skill Test Harness ([ludoo](https://github.com/ludoo)) <!-- 2026-05-22 17:16:55+00:00 -->

## [v56.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v56.0.0) - 2026-05-21 <!-- from: 2026-05-10 15:54:54+00:00 to: 2026-05-21 since: v55.4.0 -->

### BREAKING CHANGES

- `modules/agent-gateway`: Added new `agent-gateway` module. [[#3931](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3931)]
- `modules/project-factory`: Context keys for project-level tags (both keys and values) now use the file key (`pk`) instead of the project name (`pv.name`), and the `projects/` prefix has been removed. Any references in YAML files must be updated to the new format (e.g., `$tag_values:core-0/exposure/public` instead of `$tag_values:projects/prod-dp-core-0/exposure/public`). [[#3957](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3957)]


### FAST

- [[#3978](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3978)] Add support for arbitrary addresses in FAST networking stage ([sruffilli](https://github.com/sruffilli)) <!-- 2026-05-21 09:04:19+00:00 -->
- [[#3970](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3970)] Add IAM deny policies support ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-05-21 02:38:07+00:00 -->
- [[#3975](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3975)] Permit leading "dry_run:" in org-policy names ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-19 05:10:28+00:00 -->
- [[#3967](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3967)] Fix unresolved variables in starter-gcd and customizations tests ([ludoo](https://github.com/ludoo)) <!-- 2026-05-14 14:36:23+00:00 -->
- [[#3962](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3962)] Add support for org-level service agents in stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2026-05-14 12:36:35+00:00 -->
- [[#3957](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3957)] Add project-factory based data platform dataset to FAST project factory stage ([ludoo](https://github.com/ludoo)) <!-- 2026-05-12 14:44:33+00:00 -->

### MODULES

- [[#3977](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3977)] Remove lifecycle ignore_changes from looker-core ([juliocc](https://github.com/juliocc)) <!-- 2026-05-21 08:24:01+00:00 -->
- [[#3970](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3970)] Add IAM deny policies support ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-05-21 02:38:07+00:00 -->
- [[#3972](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3972)] feat(gke-nodepool): add advanced_machine_features support to node_config ([iAbhishek91](https://github.com/iAbhishek91)) <!-- 2026-05-19 06:29:02+00:00 -->
- [[#3975](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3975)] Permit leading "dry_run:" in org-policy names ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-19 05:10:28+00:00 -->
- [[#3971](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3971)] [Cloud SQL] Allow week5 maintenance update track ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-05-18 07:17:10+00:00 -->
- [[#3969](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3969)] [fix] Agent Engine unmanaged deployments don't include inline-source ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-15 16:26:43+00:00 -->
- [[#3968](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3968)] [Cloud SQL] Add and pass-through vars.users.database_roles ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-05-14 21:25:00+00:00 -->
- [[#3964](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3964)] feat(gke-nodepool): add flex_start support to node_config ([iAbhishek91](https://github.com/iAbhishek91)) <!-- 2026-05-14 15:39:36+00:00 -->
- [[#3966](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3966)] Support factories_config in project factory module data defaults and overrides. ([joshmyers](https://github.com/joshmyers)) <!-- 2026-05-14 13:44:16+00:00 -->
- [[#3931](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3931)] Add new agent-gateway module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-14 08:03:36+00:00 -->
- [[#3957](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3957)] Add project-factory based data platform dataset to FAST project factory stage ([ludoo](https://github.com/ludoo)) <!-- 2026-05-12 14:44:33+00:00 -->
- [[#3956](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3956)] Add ephemeral_storage_local_ssd_config support to modules/gke-nodepool ([iAbhishek91](https://github.com/iAbhishek91)) <!-- 2026-05-12 10:41:16+00:00 -->

### TOOLS

- [[#3868](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3868)] Initial skill to compose Fabric modules ([juliocc](https://github.com/juliocc)) <!-- 2026-05-18 18:03:36+00:00 -->
- [[#3960](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3960)] Declare contents: read on linting and tests workflows ([arpitjain099](https://github.com/arpitjain099)) <!-- 2026-05-14 06:12:56+00:00 -->
- [[#3957](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3957)] Add project-factory based data platform dataset to FAST project factory stage ([ludoo](https://github.com/ludoo)) <!-- 2026-05-12 14:44:33+00:00 -->
- [[#3955](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3955)] Fix changelog categorization and enhance script ([ludoo](https://github.com/ludoo)) <!-- 2026-05-10 17:15:16+00:00 -->

## [v55.4.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v55.4.0) - 2026-05-10 <!-- from: 2026-04-27 08:32:04+00:00 to: 2026-05-10 since: v55.3.0 -->

### BREAKING CHANGES

- `modules/cloudsql-instance`: `final_backup_config.retention_days` default changed from 7 to null [[#3919](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3919)]
- `terraform-google-provider`: version updated to 7.29 which includes track_client_address field support for AlloyDB. [[#3916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3916)]
- `terraform-google-provider-beta`: version updated to 7.29 which includes track_client_address field support for AlloyDB [[#3916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3916)]
- `modules`: Bump minimum OpenTofu version to 1.11.00 [[#3918](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3918)]

- [[#3949](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3949)] Fix random test failures by ignoring .git in copytree ([ludoo](https://github.com/ludoo)) <!-- 2026-05-08 18:57:41+00:00 -->

### FAST

- [[#3951](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3951)] Add support for SCIM to workforce identity ([juliocc](https://github.com/juliocc)) <!-- 2026-05-10 11:21:09+00:00 -->
- [[#3938](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3938)] Fix custom_roles not permeating when used in dns zone IAM ([lopezvit](https://github.com/lopezvit)) <!-- 2026-05-06 14:23:43+00:00 -->
- [[#3934](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3934)] Updated hardened README for missing policies ([lnesteroff](https://github.com/lnesteroff)) <!-- 2026-05-06 14:22:58+00:00 -->
- [[#3889](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3889)] Add support for static IPs NAT to 2-networking ([lopezvit](https://github.com/lopezvit)) <!-- 2026-05-06 13:21:59+00:00 -->
- [[#3930](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3930)] Enable terraform_naming_convention in tflint ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-06 06:06:26+00:00 -->
- [[#3916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3916)] Add track_client_address field to `modules/alloydb` ([SamuPert](https://github.com/SamuPert)) <!-- 2026-04-28 07:40:26+00:00 -->

### MODULES

- [[#3951](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3951)] Add support for SCIM to workforce identity ([juliocc](https://github.com/juliocc)) <!-- 2026-05-10 11:21:09+00:00 -->
- [[#3953](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3953)] Fix E2E test failures for Cloud Run v2, KMS, Compute VM, and update GEMINI.md ([ludoo](https://github.com/ludoo)) <!-- 2026-05-10 09:53:31+00:00 -->
- [[#3952](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3952)] Fix cloud-function-v1 E2E test collision ([ludoo](https://github.com/ludoo)) <!-- 2026-05-09 18:55:10+00:00 -->
- [[#3950](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3950)] Bump fast-uri from 3.1.0 to 3.1.2 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-05-09 05:38:21+00:00 -->
- [[#3948](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3948)] Add support for enhanced query insights on Cloud SQL instances ([ludoo](https://github.com/ludoo)) <!-- 2026-05-08 07:08:17+00:00 -->
- [[#3947](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3947)] Include url_map_id in output from LB creation ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-08 05:57:01+00:00 -->
- [[#3945](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3945)] Add advanced_datapath_observability_config to gke-cluster-autopilot module ([ludoo](https://github.com/ludoo)) <!-- 2026-05-07 16:02:39+00:00 -->
- [[#3944](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3944)] Support common_repository in artifact-registry module. ([ludoo](https://github.com/ludoo)) <!-- 2026-05-07 10:00:41+00:00 -->
- [[#3940](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3940)] Allow disabling logging and configuring optional fields in LB backend services ([ludoo](https://github.com/ludoo)) <!-- 2026-05-07 07:07:59+00:00 -->
- [[#3943](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3943)] Add support for min_instance_count in cloud-function-v2 module ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-07 06:39:00+00:00 -->
- [[#3939](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3939)] Add support for regional health checks to net-lb-app-int module ([ludoo](https://github.com/ludoo)) <!-- 2026-05-06 15:33:21+00:00 -->
- [[#3932](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3932)] Fix weekly_schedule config section for secondary instance in modules/alloydb ([btuckVZ](https://github.com/btuckVZ)) <!-- 2026-05-06 13:57:31+00:00 -->
- [[#3937](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3937)] Move org policies lower in the project factory dependency chain to support extended context ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-06 12:48:09+00:00 -->
- [[#3930](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3930)] Enable terraform_naming_convention in tflint ([lyricnz](https://github.com/lyricnz)) <!-- 2026-05-06 06:06:26+00:00 -->
- [[#3875](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3875)] Add Agent Engine identity type ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-05 08:22:22+00:00 -->
- [[#3929](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3929)] Allow simple project exclusions in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2026-05-04 13:20:57+00:00 -->
- [[#3926](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3926)] Agent Engine: remove unnecesary permission after bug fix ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-04 07:05:48+00:00 -->
- [[#3923](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3923)] Mark VPN shared secret as sensitive ([davidspielmann](https://github.com/davidspielmann)) <!-- 2026-05-03 19:02:54+00:00 -->
- [[#3924](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3924)] Support org_policies in folders variable ([joshmyers](https://github.com/joshmyers)) <!-- 2026-05-01 17:44:47+00:00 -->
- [[#3920](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3920)] Remove obsolete `vpc_connector.create` from cloud function v2 module's README ([ludoo](https://github.com/ludoo)) <!-- 2026-04-28 17:44:56+00:00 -->
- [[#3919](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3919)] Update final_backup_config.retention_days to allow null in cloudsql-instance ([singhal0306](https://github.com/singhal0306)) <!-- 2026-04-28 12:22:08+00:00 -->
- [[#3916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3916)] Add track_client_address field to `modules/alloydb` ([SamuPert](https://github.com/SamuPert)) <!-- 2026-04-28 07:40:26+00:00 -->
- [[#3918](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3918)] Bump minimum OpenTofu version to 1.11.00 ([juliocc](https://github.com/juliocc)) <!-- 2026-04-27 17:12:01+00:00 -->
- [[#3887](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3887)] Add example "Remote Docker registry with credentials" for artifact-registry ([muffl0n](https://github.com/muffl0n)) <!-- 2026-04-27 16:05:30+00:00 -->

### TOOLS

- [[#3875](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3875)] Add Agent Engine identity type ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-05-05 08:22:22+00:00 -->
- [[#3925](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3925)] Let `tfdoc.py` understand sensitive variables ([juliocc](https://github.com/juliocc)) <!-- 2026-05-01 19:59:59+00:00 -->
- [[#3916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3916)] Add track_client_address field to `modules/alloydb` ([SamuPert](https://github.com/SamuPert)) <!-- 2026-04-28 07:40:26+00:00 -->
- [[#3917](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3917)] Add PR title to automated review ([juliocc](https://github.com/juliocc)) <!-- 2026-04-27 19:23:42+00:00 -->
- [[#3918](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3918)] Bump minimum OpenTofu version to 1.11.00 ([juliocc](https://github.com/juliocc)) <!-- 2026-04-27 17:12:01+00:00 -->
- [[#3912](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3912)] New generate_plan_summary.py tool ([juliocc](https://github.com/juliocc)) <!-- 2026-04-27 13:21:17+00:00 -->

## [v55.3.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v55.3.0) - 2026-04-27 <!-- from: 2026-04-20 14:40:53+00:00 to: 2026-04-27 since: v55.1.0 -->

### BREAKING CHANGES

- `terraform-google-provider`: version updated to 7.28 which includes BYOC support.
`terraform-google-provider-beta`: version updated to 7.28 which includes BYOC support
`modules/agent-engine`: updated variable name from `deployment_files` to `deployment_config` for introducing `container_config`.  Evaluate recreation of resources before using this version. [[#3885](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3885)]


### FAST

- [[#3911](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3911)] Remove data platform IAM grants from datasets ([wiktorn](https://github.com/wiktorn)) <!-- 2026-04-27 07:50:16+00:00 -->
- [[#3910](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3910)] Fix regressions in FAST v55.2.0 ([ludoo](https://github.com/ludoo)) <!-- 2026-04-27 07:01:04+00:00 -->
- [[#3906](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3906)] Bump GH template action versions to avoid GHA Node 20 deprecation ([brews](https://github.com/brews)) <!-- 2026-04-25 04:48:01+00:00 -->
- [[#3905](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3905)] Fix failing CICD setup from bad provider file name in fast datasets ([brews](https://github.com/brews)) <!-- 2026-04-25 04:28:07+00:00 -->
- [[#3904](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3904)] Support organization roles in all schemas ([AlbertoOS](https://github.com/AlbertoOS)) <!-- 2026-04-24 21:11:50+00:00 -->
- [[#3897](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3897)] Add support for dynamic tags ([juliocc](https://github.com/juliocc)) <!-- 2026-04-24 20:45:46+00:00 -->
- [[#3902](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3902)] Update `labels` field in schemas from `map(list(string)))` to `map(string)` ([AlbertoOS](https://github.com/AlbertoOS)) <!-- 2026-04-24 07:18:58+00:00 -->
- [[#3874](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3874)] Add DNS Armor support ([lnesteroff](https://github.com/lnesteroff)) <!-- 2026-04-24 06:58:48+00:00 -->
- [[#3871](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3871)] Add attachment groups factory to 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-04-22 10:22:51+00:00 -->
- [[#3885](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3885)] Add agent engine BYOC support ([heyanand](https://github.com/heyanand)) <!-- 2026-04-21 17:46:21+00:00 -->

### MODULES

- [[#3910](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3910)] Fix regressions in FAST v55.2.0 ([ludoo](https://github.com/ludoo)) <!-- 2026-04-27 07:01:04+00:00 -->
- [[#3881](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3881)] Add support for auto_update_policy to modules/cloud-function-v2 ([vsingh55](https://github.com/vsingh55)) <!-- 2026-04-25 04:48:41+00:00 -->
- [[#3904](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3904)] Support organization roles in all schemas ([AlbertoOS](https://github.com/AlbertoOS)) <!-- 2026-04-24 21:11:50+00:00 -->
- [[#3897](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3897)] Add support for dynamic tags ([juliocc](https://github.com/juliocc)) <!-- 2026-04-24 20:45:46+00:00 -->
- [[#3903](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3903)] Support context interpolation for PAM email recipients ([ludoo](https://github.com/ludoo)) <!-- 2026-04-24 16:29:32+00:00 -->
- [[#3874](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3874)] Add DNS Armor support ([lnesteroff](https://github.com/lnesteroff)) <!-- 2026-04-24 06:58:48+00:00 -->
- [[#3899](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3899)] Add more context to dns-response-policy module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-23 11:49:31+00:00 -->
- [[#3898](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3898)] Add enable_deletion_protection variable to agent engine module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-22 14:05:10+00:00 -->
- [[#3892](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3892)] Fix folder-level essential contacts provisioning in project-factory ([leszek-grudzien](https://github.com/leszek-grudzien)) <!-- 2026-04-22 09:59:30+00:00 -->
- [[#3885](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3885)] Add agent engine BYOC support ([heyanand](https://github.com/heyanand)) <!-- 2026-04-21 17:46:21+00:00 -->
- [[#3894](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3894)] Support context interpolation for psc_allowed_consumer_projects in module cloudsql-instance ([sruffilli](https://github.com/sruffilli)) <!-- 2026-04-21 15:22:49+00:00 -->
- [[#3893](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3893)] Skip IAM for the Agent Gateway Service Agent ([juliocc](https://github.com/juliocc)) <!-- 2026-04-21 10:33:14+00:00 -->

### TOOLS

- [[#3911](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3911)] Remove data platform IAM grants from datasets ([wiktorn](https://github.com/wiktorn)) <!-- 2026-04-27 07:50:16+00:00 -->
- [[#3885](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3885)] Add agent engine BYOC support ([heyanand](https://github.com/heyanand)) <!-- 2026-04-21 17:46:21+00:00 -->
- [[#3895](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3895)] Release process skill and update to changelog tool ([ludoo](https://github.com/ludoo)) <!-- 2026-04-21 14:39:58+00:00 -->
- [[#3893](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3893)] Skip IAM for the Agent Gateway Service Agent ([juliocc](https://github.com/juliocc)) <!-- 2026-04-21 10:33:14+00:00 -->
- [[#3891](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3891)] Add more context to automated reviews ([juliocc](https://github.com/juliocc)) <!-- 2026-04-20 16:55:09+00:00 -->

## [v55.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v55.1.0) - 2026-04-20

### FAST

- [[#3882](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3882)] Fix pre-commit hook ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-18 08:07:14+00:00 -->
- [[#3872](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3872)] Fix regression in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-04-15 17:17:42+00:00 -->

### MODULES

- [[#3886](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3886)] Add more context and tests to agent-engine module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-20 13:15:29+00:00 -->
- [[#3882](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3882)] Fix pre-commit hook ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-18 08:07:14+00:00 -->
- [[#3880](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3880)] Add context to net-lb-app-int module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-17 13:00:00+00:00 -->
- [[#3879](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3879)] Add context to net-lb-app-ext module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-17 12:00:57+00:00 -->
- [[#3878](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3878)] Add example for context on net-lb-int readme; updated copyright ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-17 09:43:53+00:00 -->
- [[#3876](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3876)] Add context to net-address module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-17 09:23:47+00:00 -->
- [[#3877](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3877)] Enable creation of organization- and folder-level service agents ([juliocc](https://github.com/juliocc)) <!-- 2026-04-16 17:35:17+00:00 -->
- [[#3866](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3866)] Add data_api_access attribute to cloudsql-instance module ([jta-ofr](https://github.com/jta-ofr)) <!-- 2026-04-16 09:24:02+00:00 -->
- [[#3872](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3872)] Fix regression in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-04-15 17:17:42+00:00 -->

### TOOLS

- [[#3888](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3888)] Update guidelines for PR review comments ([ludoo](https://github.com/ludoo)) <!-- 2026-04-20 10:06:09+00:00 -->
- [[#3882](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3882)] Fix pre-commit hook ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-18 08:07:14+00:00 -->
- [[#3877](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3877)] Enable creation of organization- and folder-level service agents ([juliocc](https://github.com/juliocc)) <!-- 2026-04-16 17:35:17+00:00 -->
- [[#3872](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3872)] Fix regression in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-04-15 17:17:42+00:00 -->
- [[#3869](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3869)] ci: remove automated-review label after PR review workflow ([ludoo](https://github.com/ludoo)) <!-- 2026-04-14 16:45:25+00:00 -->
- [[#3867](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3867)] Fix automated PR review workflow for forks ([ludoo](https://github.com/ludoo)) <!-- 2026-04-14 14:22:20+00:00 -->

## [v55.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v55.0.0) - 2026-04-14

### BREAKING CHANGES

- `fast/stages/3-data-platform-dev`: The Data Platform stage has been dreprecated and removed. [[#3851](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3851)]
- `fast/stages/3-gcve-dev`: The GKE stage has been dreprecated and removed. [[#3850](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3850)]
- `fast/stages/3-gke-dev`: The GCVE stage has been dreprecated and removed. [[#3850](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3850)]

### FAST

- [[#3860](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3860)] Add net-vpc-factory and starter-gcd dataset to 0-org-setup, fix context in net-vpc-factory ([ludoo](https://github.com/ludoo)) <!-- 2026-04-13 07:42:03+00:00 -->
- [[#3858](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3858)] Decouple logging sinks in FAST stages 0 and 1 ([juliocc](https://github.com/juliocc)) <!-- 2026-04-10 22:14:16+00:00 -->
- [[#3855](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3855)] Align vpc factory module `factories_config` variable to project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 17:21:21+00:00 -->
- [[#3854](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3854)] Remove leftover datasets for data platform ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 15:41:55+00:00 -->
- [[#3852](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3852)] Update boilerplate and project services in 2-networking ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 15:20:22+00:00 -->
- [[#3851](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3851)] Remove the FAST data platform stage ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 08:19:20+00:00 -->
- [[#3850](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3850)] Remove GKE and GCVE stages ([juliocc](https://github.com/juliocc)) <!-- 2026-04-10 07:51:21+00:00 -->
- [[#3802](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3802)] Add support of organizational based service agents in VPC-SC stage ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-03-18 09:08:08+00:00 -->

### MODULES

- [[#3860](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3860)] Add net-vpc-factory and starter-gcd dataset to 0-org-setup, fix context in net-vpc-factory ([ludoo](https://github.com/ludoo)) <!-- 2026-04-13 07:42:03+00:00 -->
- [[#3859](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3859)] Automated PR Review ([ludoo](https://github.com/ludoo)) <!-- 2026-04-11 12:26:05+00:00 -->
- [[#3858](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3858)] Decouple logging sinks in FAST stages 0 and 1 ([juliocc](https://github.com/juliocc)) <!-- 2026-04-10 22:14:16+00:00 -->
- [[#3857](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3857)] streamline GEMINI file, drop agents rules ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 20:28:40+00:00 -->
- [[#3855](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3855)] Align vpc factory module `factories_config` variable to project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 17:21:21+00:00 -->
- [[#3852](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3852)] Update boilerplate and project services in 2-networking ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 15:20:22+00:00 -->
- [[#3853](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3853)] Tools: add orphan doc detection to check_schema_docs.py ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 14:41:04+00:00 -->
- [[#3802](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3802)] Add support of organizational based service agents in VPC-SC stage ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-03-18 09:08:08+00:00 -->

### TOOLS

- [[#3860](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3860)] Add net-vpc-factory and starter-gcd dataset to 0-org-setup, fix context in net-vpc-factory ([ludoo](https://github.com/ludoo)) <!-- 2026-04-13 07:42:03+00:00 -->
- [[#3859](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3859)] Automated PR Review ([ludoo](https://github.com/ludoo)) <!-- 2026-04-11 12:26:05+00:00 -->
- [[#3853](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3853)] Tools: add orphan doc detection to check_schema_docs.py ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 14:41:04+00:00 -->
- [[#3851](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3851)] Remove the FAST data platform stage ([ludoo](https://github.com/ludoo)) <!-- 2026-04-10 08:19:20+00:00 -->

## [v54.4.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v54.4.0) - 2026-04-14

### BREAKING CHANGES

- `fast/stages/0-org-setup`: Workforce Identity Federation configuration syntax have changed. [[#3846](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3846)]
- `modules/organization`: Workforce Identity Federation configuration syntax have changed. [[#3846](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3846)]
- `modules/compute-vm`: Disk attachment ordering is now evaluated globally across *both* zonal and regional disks, existing deployments mixing zonal and regional disks might see a planned shift in attachment order, which can be easily mitigated by applying the new `position` attribute to maintain the previous sequence. [[#3848](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3848)]

### FAST

- [[#3846](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3846)] Add support for creating multiple workforce identity pools ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-04-14 06:55:19+00:00 -->
- [[#3832](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3832)] use ephemeral google_client_config in secops provider ([davidspielmann](https://github.com/davidspielmann)) <!-- 2026-04-10 06:34:52+00:00 -->

### MODULES

- [[#3846](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3846)] Add support for creating multiple workforce identity pools ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-04-14 06:55:19+00:00 -->
- [[#3864](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3864)] fix: mark VPN module secret outputs as sensitive ([davidspielmann](https://github.com/davidspielmann)) <!-- 2026-04-13 16:05:06+00:00 -->
- [[#3862](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3862)] [pubsub] updating .name to .id to fix IAM replacement ([wiktorn](https://github.com/wiktorn)) <!-- 2026-04-13 12:47:38+00:00 -->
- [[#3856](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3856)] feat(alloydb): add support for advanced query insights (observability_config) ([SamuPert](https://github.com/SamuPert)) <!-- 2026-04-11 11:57:38+00:00 -->
- [[#3849](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3849)] fix(bigquery-dataset): refresh_interval_ms should be a number ([joshmyers](https://github.com/joshmyers)) <!-- 2026-04-10 06:11:13+00:00 -->
- [[#3848](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3848)] Add position attribute to compute-vm module attached disks to control ordering ([ludoo](https://github.com/ludoo)) <!-- 2026-04-09 19:34:16+00:00 -->

## [v54.3.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v54.3.0) - 2026-04-09

### BREAKING CHANGES

- `terraform-google-provider` & `terraform-google-provider-beta`: version updated to 7.27 to incorporate updates from provider to enable the Memory Bank configuration [[#3844](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3844)]
- `modules/agent-engine`: This module utilizes the latest `google-beta` provider in place of the `google` provider to support Memory Bank configurations for agents deployment. This change may cause resource recreation for existing deployments. Exercise caution while using this version. [[#3844](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3844)]
- `modules/ai-applications`: Updates the outputs of the module, according to its latest implementation. [[#3841](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3841)]
- `modules/ai-applications`: supports the creation of regional Dialogflow CX deployments and full-capability agents. [[#3834](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3834)]

### FAST

- [[#3844](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3844)] Add memory bank to `modules/agent-engine` ([heyanand](https://github.com/heyanand)) <!-- 2026-04-08 17:09:27+00:00 -->
- [[#3842](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3842)] Add toggle to tfdoc to remove type hints ([juliocc](https://github.com/juliocc)) <!-- 2026-04-08 11:08:18+00:00 -->
- [[#3843](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3843)] Enforce schema docs in linting ([ludoo](https://github.com/ludoo)) <!-- 2026-04-08 10:20:50+00:00 -->
- [[#3839](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3839)] Add support for bucket custom_placement_config to project-factory ([lyricnz](https://github.com/lyricnz)) <!-- 2026-04-08 06:32:24+00:00 -->

### MODULES

- [[#3844](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3844)] Add memory bank to `modules/agent-engine` ([heyanand](https://github.com/heyanand)) <!-- 2026-04-08 17:09:27+00:00 -->
- [[#3842](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3842)] Add toggle to tfdoc to remove type hints ([juliocc](https://github.com/juliocc)) <!-- 2026-04-08 11:08:18+00:00 -->
- [[#3843](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3843)] Enforce schema docs in linting ([ludoo](https://github.com/ludoo)) <!-- 2026-04-08 10:20:50+00:00 -->
- [[#3841](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3841)] Update outputs of AI Applications module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-08 08:10:09+00:00 -->
- [[#3834](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3834)] Update ai-applications module to support dialogflow-cx (fully capability and regional) agents ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-04-08 07:09:38+00:00 -->
- [[#3839](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3839)] Add support for bucket custom_placement_config to project-factory ([lyricnz](https://github.com/lyricnz)) <!-- 2026-04-08 06:32:24+00:00 -->

### TOOLS

- [[#3844](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3844)] Add memory bank to `modules/agent-engine` ([heyanand](https://github.com/heyanand)) <!-- 2026-04-08 17:09:27+00:00 -->
- [[#3842](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3842)] Add toggle to tfdoc to remove type hints ([juliocc](https://github.com/juliocc)) <!-- 2026-04-08 11:08:18+00:00 -->
- [[#3843](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3843)] Enforce schema docs in linting ([ludoo](https://github.com/ludoo)) <!-- 2026-04-08 10:20:50+00:00 -->
- [[#3836](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3836)] Remove hcl2 python dependency ([juliocc](https://github.com/juliocc)) <!-- 2026-04-08 06:14:16+00:00 -->

## [v54.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v54.2.0) - 2026-03-26

### BREAKING CHANGES

- `fast/modules/net-vlan-attachment`: `var.router_config.bfd` has been moved to `var.bgp_peer.bfd` [[#3827](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3827)]
- `modules/workstation-cluster`: private config is no longer implicitly enabled, check a plan diff before applying using this version. [[#3821](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3821)]

### DOCUMENTATION

- [[#3820](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3820)] Refactor agent documentation and establish core guidelines ([ludoo](https://github.com/ludoo)) <!-- 2026-03-28 07:26:00+00:00 -->

### FAST

- [[#3827](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3827)] Add support for attachment-level BGP sessions and candidate_*_router_ip_address ([sruffilli](https://github.com/sruffilli)) <!-- 2026-04-01 12:21:18+00:00 -->
- [[#3818](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3818)] feat(2-networking): add NS And DS record dynamically from sub-zones records ([lopezvit](https://github.com/lopezvit)) <!-- 2026-03-31 08:54:54+00:00 -->

### MODULES

- [[#3830](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3830)] Add support for service agents to project factory service accounts IAM ([ludoo](https://github.com/ludoo)) <!-- 2026-04-02 08:31:40+00:00 -->
- [[#3827](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3827)] Add support for attachment-level BGP sessions and candidate_*_router_ip_address ([sruffilli](https://github.com/sruffilli)) <!-- 2026-04-01 12:21:18+00:00 -->
- [[#3828](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3828)] Support project_id context for metric_scopes ([ludoo](https://github.com/ludoo)) <!-- 2026-04-01 11:47:38+00:00 -->
- [[#3825](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3825)] reprovision IAM only on function replacement ([wiktorn](https://github.com/wiktorn)) <!-- 2026-03-30 14:18:15+00:00 -->
- [[#3822](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3822)] Add support for max_instance_request_concurrency in cloud-functions-v2 module ([ludoo](https://github.com/ludoo)) <!-- 2026-03-30 07:47:26+00:00 -->
- [[#3821](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3821)] Allow private_cluster_config to be null in workstation-cluster module ([ludoo](https://github.com/ludoo)) <!-- 2026-03-30 07:24:58+00:00 -->
- [[#3823](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3823)] Bump path-to-regexp from 8.3.0 to 8.4.0 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-03-28 18:12:12+00:00 -->
- [[#3817](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3817)] bugfix: Fix Apigee organization properties assignments ([SamuPert](https://github.com/SamuPert)) <!-- 2026-03-28 07:23:01+00:00 -->
- [[#3816](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3816)] Implement group membership in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-03-27 07:56:08+00:00 -->

### TOOLS

- [[#3826](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3826)] Bump tftest version ([ludoo](https://github.com/ludoo)) <!-- 2026-03-31 08:35:05+00:00 -->

## [v54.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v54.1.0) - 2026-03-26

### BREAKING CHANGES

- `modules/compute-vm`: the module interface has been refactored, underlying resources will keep their state id, but callers will need to update and align module attributes. [[#3805](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3805)]
- `modules/agent-engine`: Update `class_methods` variable from `optional(list(string), [])` to `optional(string)`. [[#3808](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3808)]
- `modules/compute-vm`: changed default instance type from `f1-micro` to `e2-micro` [[#3798](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3798)]
- `fast/stages/2-networking`: Renamed the Cloud Router that manages the OnPrem VPN to "hybrid-connectivity-router". This will trigger a destroy/create sequence for all the resources related to that CR, including VPN tunnels. The VPN Gateway is not affected, so the tunnels will eventually be created with the same IP Address. [[#3789](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3789)]

### DOCUMENTATION

- [[#3814](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3814)] Update the CONTRIBUTING guide ([ludoo](https://github.com/ludoo)) <!-- 2026-03-26 15:50:42+00:00 -->

### FAST

- [[#3813](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3813)] Bump requests from 2.32.4 to 2.33.0 in /fast/project-templates/secops-anonymization-pipeline/source ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-03-26 15:13:55+00:00 -->
- [[#3805](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3805)] Compute VM module refactor ([ludoo](https://github.com/ludoo)) <!-- 2026-03-26 11:31:40+00:00 -->
- [[#3800](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3800)] Fix network "hub-and-spokes-vpns" dataset ([SamuPert](https://github.com/SamuPert)) <!-- 2026-03-18 10:18:55+00:00 -->
- [[#3795](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3795)] Hardened datasets minor fixes ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-03-18 08:54:14+00:00 -->
- [[#3797](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3797)] Add information about CI/CD setup for other stages ([wiktorn](https://github.com/wiktorn)) <!-- 2026-03-17 10:51:24+00:00 -->
- [[#3794](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3794)] feat: Add new compliance regime options for Assured Workloads ([SamuPert](https://github.com/SamuPert)) <!-- 2026-03-16 17:59:25+00:00 -->
- [[#3789](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3789)] net-vlan-attachments in 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-03-16 14:03:14+00:00 -->

### MODULES

- [[#3812](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3812)] fix(secure-source-manager-instance): when importing a repo do not force default_branch ([lopezvit](https://github.com/lopezvit)) <!-- 2026-03-26 13:13:33+00:00 -->
- [[#3805](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3805)] Compute VM module refactor ([ludoo](https://github.com/ludoo)) <!-- 2026-03-26 11:31:40+00:00 -->
- [[#3811](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3811)] Fix Logging folder settings folder ([joshmyers](https://github.com/joshmyers)) <!-- 2026-03-26 05:56:09+00:00 -->
- [[#3808](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3808)] [#3806] Fix Agent Engine class methods: update variable to optional(string) ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-03-25 10:02:20+00:00 -->
- [[#3804](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3804)] Clarify documentation wrt. backend service vs backend ([rosmo](https://github.com/rosmo)) <!-- 2026-03-19 13:50:40+00:00 -->
- [[#3762](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3762)] Ignored condition attribute in IAM tag bindings within the organisation/project modules ([jnahelou](https://github.com/jnahelou)) <!-- 2026-03-18 17:12:46+00:00 -->
- [[#3799](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3799)] Alloydb module: enable 1-72 vcpu for C4A ([AndreaMontemaggiore1](https://github.com/AndreaMontemaggiore1)) <!-- 2026-03-18 13:35:36+00:00 -->
- [[#3798](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3798)] Use e2-micro instead of f1-micro as default for compute-vm ([wiktorn](https://github.com/wiktorn)) <!-- 2026-03-17 13:46:52+00:00 -->
- [[#3790](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3790)] Add support for cipher suite configuration on net-vpn-* modules ([davidferguson-telana](https://github.com/davidferguson-telana)) <!-- 2026-03-17 08:39:07+00:00 -->
- [[#3794](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3794)] feat: Add new compliance regime options for Assured Workloads ([SamuPert](https://github.com/SamuPert)) <!-- 2026-03-16 17:59:25+00:00 -->
- [[#3789](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3789)] net-vlan-attachments in 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-03-16 14:03:14+00:00 -->
- [[#3792](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3792)] Allow compute-vm disks to have custom names ([singhal0306](https://github.com/singhal0306)) <!-- 2026-03-16 11:22:35+00:00 -->
- [[#3787](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3787)] Add context support to vlan-attachments ([sruffilli](https://github.com/sruffilli)) <!-- 2026-03-13 07:12:05+00:00 -->
- [[#3786](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3786)] Fix Cloud SQL E2E test ([wiktorn](https://github.com/wiktorn)) <!-- 2026-03-12 10:10:25+00:00 -->
- [[#3784](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3784)] Add context support to artifact-registry, net-lb-app-int, cloudsql modules ([ludoo](https://github.com/ludoo)) <!-- 2026-03-11 11:35:09+00:00 -->
- [[#3783](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3783)] Fix typo in example ([nmcguirt](https://github.com/nmcguirt)) <!-- 2026-03-06 10:47:48+00:00 -->

### TOOLS

- [[#3805](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3805)] Compute VM module refactor ([ludoo](https://github.com/ludoo)) <!-- 2026-03-26 11:31:40+00:00 -->

## [v54.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v54.0.0) - 2026-03-05

### BREAKING CHANGES

- `modules/project-factory`: Use of the `factories_config` attribute for folders changed: if you are passing relative paths, prepend a `/` or `./` to keep the old behaviour. [[#3782](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3782)]

### FAST

- [[#3782](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3782)] Additional changes to folder module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-03-05 09:32:35+00:00 -->
- [[#3768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3768)] Add support for URL filtering profiles to FAST NGFW add-on ([ludoo](https://github.com/ludoo)) <!-- 2026-02-26 10:54:44+00:00 -->
- [[#3739](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3739)] Fix 404 on creating alerts ([wiktorn](https://github.com/wiktorn)) <!-- 2026-02-16 15:21:47+00:00 -->

### MODULES

- [[#3782](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3782)] Additional changes to folder module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-03-05 09:32:35+00:00 -->

### TOOLS

- [[#3782](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3782)] Additional changes to folder module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-03-05 09:32:35+00:00 -->
- [[#3768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3768)] Add support for URL filtering profiles to FAST NGFW add-on ([ludoo](https://github.com/ludoo)) <!-- 2026-02-26 10:54:44+00:00 -->

## [v53.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v53.1.0) - 2026-03-05

### BREAKING CHANGES

- `modules/gke-cluster-autopilot`: The type of the `access_config.dns_access` variable attribute has changed, check your code if you set it explicitly. [[#3781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3781)]
- `modules/gke-cluster-standard`: The type of the `access_config.dns_access` variable attribute has changed, check your code if you set it explicitly. [[#3781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3781)]
- `fast/stages/3-gke-dev`: The type of the `access_config.dns_access` variable attribute has changed, check your code if you set it explicitly. [[#3781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3781)]
- `modules/kms`: they key for IAM authoritative and additive bindings has changed, reapply twice to preserve bindings after updating the module. [[#3775](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3775)]
- `modules/net-lb-app-int`: `neg_configs.cloudrun.target_service.tag` has been moved to `neg_configs.cloudrun.tag`, the old location is still supported but will be deprecated in the future. [[#3771](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3771)]
- `modules/gke-nodepool`: Disk configuration has moved to a new `node_config.boot_disk` block to align with upcoming provider changes. Support for the legacy flat attributes has been kept to ensure backward compatibility. [[#3767](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3767)]
- `modules/bigquery-dataset`: the resource names for IAM bindings have changed and will trigger recreation [[#3755](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3755)]

### FAST

- [[#3781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3781)] Support additional dns_access attributes in GKE cluster modules ([ludoo](https://github.com/ludoo)) <!-- 2026-03-04 10:06:48+00:00 -->
- [[#3779](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3779)] Add missing folder features to project factory and align logging across folder/org modules ([ludoo](https://github.com/ludoo)) <!-- 2026-03-04 09:28:48+00:00 -->
- [[#3777](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3777)] Comment alerting policy in FAST stage 0 classic dataset to prevent e2e errors ([ludoo](https://github.com/ludoo)) <!-- 2026-03-02 08:32:13+00:00 -->
- [[#3765](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3765)] Fix support for credit types in billing module budgets ([ludoo](https://github.com/ludoo)) <!-- 2026-02-25 14:31:35+00:00 -->
- [[#3757](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3757)] Added custom prefix support for automation SA ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-02-21 08:54:01+00:00 -->
- [[#3755](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3755)] Support additional attributes for buckets/datasets in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-20 11:58:00+00:00 -->
- [[#3747](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3747)] Fix network references in FAST gcve stage ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2026-02-19 10:53:34+00:00 -->
- [[#3742](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3742)] Fix vpc-sc role name ([wiktorn](https://github.com/wiktorn)) <!-- 2026-02-17 09:18:06+00:00 -->
- [[#3730](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3730)] Dataset configuration template for custom BGP advertisements on Cloud Router and BGP Peers ([SamuPert](https://github.com/SamuPert)) <!-- 2026-02-13 10:53:58+00:00 -->

### MODULES

- [[#3780](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3780)] fix(cloudsql): always render backup_configuration block to allow disabling backups ([brokenthumbs](https://github.com/brokenthumbs)) <!-- 2026-03-05 10:12:11+00:00 -->
- [[#3778](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3778)] Add Cilium Clusterwide Network Policy and FQDN Network Policy for Autopilot Clusters ([robrankin](https://github.com/robrankin)) <!-- 2026-03-04 10:59:38+00:00 -->
- [[#3781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3781)] Support additional dns_access attributes in GKE cluster modules ([ludoo](https://github.com/ludoo)) <!-- 2026-03-04 10:06:48+00:00 -->
- [[#3779](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3779)] Add missing folder features to project factory and align logging across folder/org modules ([ludoo](https://github.com/ludoo)) <!-- 2026-03-04 09:28:48+00:00 -->
- [[#3775](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3775)] Allow reusing IAM binding key across objects in kms module ([ludoo](https://github.com/ludoo)) <!-- 2026-03-02 07:06:37+00:00 -->
- [[#3776](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3776)] fix(net-lb-app-ext-regional): use list(string) for route_rules cors_policy attributes ([cvanwijck-hub24](https://github.com/cvanwijck-hub24)) <!-- 2026-03-02 06:28:02+00:00 -->
- [[#3771](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3771)] Allow specifying cloudrun target without service name in net-lb-app-int module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-27 14:43:46+00:00 -->
- [[#3770](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3770)] Add support for regional health checks to net-lb-int module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-27 09:32:18+00:00 -->
- [[#3767](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3767)] Support hyperdisk-balanced options on gke-nodepool module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-25 15:10:29+00:00 -->
- [[#3766](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3766)] Support TLS settings in app load balancer modules ([ludoo](https://github.com/ludoo)) <!-- 2026-02-25 14:49:38+00:00 -->
- [[#3765](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3765)] Fix support for credit types in billing module budgets ([ludoo](https://github.com/ludoo)) <!-- 2026-02-25 14:31:35+00:00 -->
- [[#3761](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3761)] Add parameter to modules/pubsub to support message_storage_policy.enforce_in_transit ([lyricnz](https://github.com/lyricnz)) <!-- 2026-02-24 16:58:43+00:00 -->
- [[#3763](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3763)] Fixed psc connection id in net-address module output ([apichick](https://github.com/apichick)) <!-- 2026-02-24 16:31:57+00:00 -->
- [[#3759](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3759)] Bugfix/maintenance exclusion ([lyricnz](https://github.com/lyricnz)) <!-- 2026-02-23 11:26:39+00:00 -->
- [[#3757](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3757)] Added custom prefix support for automation SA ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-02-21 08:54:01+00:00 -->
- [[#3756](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3756)] Fix example for snapshot schedules ([wiktorn](https://github.com/wiktorn)) <!-- 2026-02-20 14:43:23+00:00 -->
- [[#3755](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3755)] Support additional attributes for buckets/datasets in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-20 11:58:00+00:00 -->
- [[#3753](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3753)] Fix regional resource policy attachment in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-19 10:27:04+00:00 -->
- [[#3752](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3752)] Fix project factory service agents outputs from iamEmail to iam_email ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-02-19 09:42:02+00:00 -->
- [[#3750](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3750)] [project-factory] Add service_agent outputs ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-02-19 09:08:16+00:00 -->
- [[#3749](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3749)] Bump ajv from 8.17.1 to 8.18.0 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-02-19 08:48:02+00:00 -->
- [[#3746](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3746)] docs(organization): document external IAM management for logging sinks at scale ([mInrOz](https://github.com/mInrOz)) <!-- 2026-02-18 15:08:23+00:00 -->
- [[#3741](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3741)] Allow specifying "network_tier" for Compute Engine VM Templates ([hexa2k9](https://github.com/hexa2k9)) <!-- 2026-02-16 15:50:00+00:00 -->
- [[#3740](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3740)] Fix permadiff on E2E test ([wiktorn](https://github.com/wiktorn)) <!-- 2026-02-16 12:45:38+00:00 -->
- [[#3737](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3737)] Bump qs from 6.14.1 to 6.14.2 in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-02-16 08:53:49+00:00 -->

### TOOLS

- [[#3748](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3748)] Refactor Github Action per b/485167538 ([google-admin](https://github.com/google-admin)) <!-- 2026-02-18 17:49:30+00:00 -->

## [v53.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v53.0.0) - 2026-02-12

### BREAKING CHANGES

- `modules/project-factory`: the `factories-config` variable has changed type, please review your tfvars configuration before applying.
`fast`: the `factories-config` variable has changed type across stages, please review your tfvars configuration before applying. [[#3728](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3728)]

### FAST

- [[#3728](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3728)] Change factories_config type in FAST and project/vpc factory modules, add YAML schema validation ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 15:29:49+00:00 -->
- [[#3715](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3715)] **incompatible change:** Refactor subnets mgmt in net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-02-09 10:51:43+00:00 -->
- [[#3705](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3705)] Updated schema regex and checks in 0-org-setup ([lnesteroff](https://github.com/lnesteroff)) <!-- 2026-02-05 11:20:25+00:00 -->

### MODULES

- [[#3728](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3728)] Change factories_config type in FAST and project/vpc factory modules, add YAML schema validation ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 15:29:49+00:00 -->
- [[#3715](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3715)] Refactor subnets mgmt in net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-02-09 10:51:43+00:00 -->
- [[#3705](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3705)] Updated schema regex and checks in 0-org-setup ([lnesteroff](https://github.com/lnesteroff)) <!-- 2026-02-05 11:20:25+00:00 -->

### TOOLS

- [[#3728](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3728)] Change factories_config type in FAST and project/vpc factory modules, add YAML schema validation ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 15:29:49+00:00 -->

## [v52.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v52.1.0) - 2026-02-12

### BREAKING CHANGES

- `modules/looker-core`: the `looker-core` module no longer manages OAuth credentials. [[#3727](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3727)]
- `modules/project-factory`: tags value and key IAM bindings have been moved to a different module call to fully support context expansion. No moved blocks are provided, as the change is resolved within a single apply. [[#3714](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3714)]

### DOCUMENTATION

- [[#3725](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3725)] ADR on dataset overall base path ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 09:27:08+00:00 -->

### FAST

- [[#3725](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3725)] ADR on dataset overall base path ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 09:27:08+00:00 -->
- [[#3697](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3697)] Add basic observability example to classic dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 14:35:13+00:00 -->
- [[#3723](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3723)] Retry #3719 and fix broken link ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 13:42:22+00:00 -->
- [[#3721](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3721)] Revert "Update billing-0.yaml in gcd dataset" ([ludoo](https://github.com/ludoo)) <!-- 2026-02-10 09:32:12+00:00 -->
- [[#3719](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3719)] Update billing-0.yaml in gcd dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 09:23:47+00:00 -->
- [[#3717](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3717)] Expose additional workforce identity attributes ([juliocc](https://github.com/juliocc)) <!-- 2026-02-09 14:30:58+00:00 -->
- [[#3711](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3711)] Ensure fast-links works regardless of bash path ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-02-09 08:37:05+00:00 -->
- [[#3709](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3709)] Remove resman mentions from FAST files ([ludoo](https://github.com/ludoo)) <!-- 2026-02-07 10:56:11+00:00 -->
- [[#3699](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3699)] Add support for bucket logging configuration in module gcs and project-factory ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-02-06 07:14:46+00:00 -->
- [[#3703](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3703)] Fix broken links in Markdown files ([SamuPert](https://github.com/SamuPert)) <!-- 2026-02-04 13:35:37+00:00 -->
- [[#3700](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3700)] Add missing IAM interface attributes to service account module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-04 11:07:06+00:00 -->
- [[#3696](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3696)] Net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-02-04 10:36:58+00:00 -->
- [[#3698](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3698)] Fix id in service account module when reusing in a universe ([ludoo](https://github.com/ludoo)) <!-- 2026-02-03 18:28:58+00:00 -->

### MODULES

- [[#3731](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3731)] feat: pass variable for additive by principal ([ashley-abbott](https://github.com/ashley-abbott)) <!-- 2026-02-12 08:53:30+00:00 -->
- [[#3727](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3727)] Additional PSC related improvements to `module/looker-core` ([juliocc](https://github.com/juliocc)) <!-- 2026-02-11 11:47:05+00:00 -->
- [[#3725](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3725)] ADR on dataset overall base path ([ludoo](https://github.com/ludoo)) <!-- 2026-02-11 09:27:08+00:00 -->
- [[#3724](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3724)] Looker PSC support ([ajlopezn](https://github.com/ajlopezn)) <!-- 2026-02-10 15:22:06+00:00 -->
- [[#3697](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3697)] Add basic observability example to classic dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 14:35:13+00:00 -->
- [[#3717](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3717)] Expose additional workforce identity attributes ([juliocc](https://github.com/juliocc)) <!-- 2026-02-09 14:30:58+00:00 -->
- [[#3682](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3682)] Add custom bucket name for project-factory module ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-02-09 12:44:03+00:00 -->
- [[#3714](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3714)] Support project-level tag key/value contexts in project factory ([ludoo](https://github.com/ludoo)) <!-- 2026-02-09 08:54:29+00:00 -->
- [[#3706](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3706)] docu: without specifying the asn to be 16550 this example gives an error ([lopezvit](https://github.com/lopezvit)) <!-- 2026-02-09 08:36:20+00:00 -->
- [[#3713](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3713)] Revert #3704 ([ludoo](https://github.com/ludoo)) <!-- 2026-02-07 10:08:25+00:00 -->
- [[#3699](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3699)] Add support for bucket logging configuration in module gcs and project-factory ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-02-06 07:14:46+00:00 -->
- [[#3708](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3708)] Fix regression in project factory module context ([ludoo](https://github.com/ludoo)) <!-- 2026-02-05 18:06:35+00:00 -->
- [[#3704](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3704)] fix(project-factory): Correctly interpolate IAM principals in tags ([lopezvit](https://github.com/lopezvit)) <!-- 2026-02-05 15:50:43+00:00 -->
- [[#3707](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3707)] Add `asset_search` to folder, project, and organization modules. ([juliocc](https://github.com/juliocc)) <!-- 2026-02-05 11:56:27+00:00 -->
- [[#3703](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3703)] Fix broken links in Markdown files ([SamuPert](https://github.com/SamuPert)) <!-- 2026-02-04 13:35:37+00:00 -->
- [[#3700](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3700)] Add missing IAM interface attributes to service account module ([ludoo](https://github.com/ludoo)) <!-- 2026-02-04 11:07:06+00:00 -->
- [[#3696](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3696)] Net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2026-02-04 10:36:58+00:00 -->
- [[#3694](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3694)] Add support for security command center mute rules in module organization, folder and project ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-02-04 01:31:06+00:00 -->
- [[#3698](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3698)] Fix id in service account module when reusing in a universe ([ludoo](https://github.com/ludoo)) <!-- 2026-02-03 18:28:58+00:00 -->
- [[#3695](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3695)] Fix project-factory observability factory ([juliocc](https://github.com/juliocc)) <!-- 2026-02-02 16:02:01+00:00 -->
- [[#3693](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3693)] cloudsql maintenance window day made optional ([singhal0306](https://github.com/singhal0306)) <!-- 2026-02-02 10:28:54+00:00 -->
- [[#3692](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3692)] Use `LEGACY_DATAPATH` when `enable_features.dataplane_v2` is false ([singhal0306](https://github.com/singhal0306)) <!-- 2026-02-02 09:00:15+00:00 -->

### TOOLS

- [[#3697](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3697)] Add basic observability example to classic dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 14:35:13+00:00 -->
- [[#3723](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3723)] Retry #3719 and fix broken link ([juliocc](https://github.com/juliocc)) <!-- 2026-02-10 13:42:22+00:00 -->

## [v52.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v52.0.0) - 2026-01-30

### BREAKING CHANGES

- `fast/stages/0-org-setup`: custom constraints are moved to module "organization-iam" for provisioning. Manual state migration is required to avoid destroying existing constraints. Refer to UPGRADING.md documentation for more information on the steps to be executed. [[#3661](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3661)]

### FAST

- [[#3661](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3661)] Add context support for constraints and additional controls for hardened datasets (IAM, GKE and others) ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-23 01:28:02+00:00 -->
- [[#3621](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3621)] Improve fallback behaviour documentation for hardened dataset in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-01-21 04:42:55+00:00 -->
- [[#3635](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3635)] Implement various compliance configuration and principle of least privilege for hardened dataset ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-19 08:46:15+00:00 -->
- [[#3646](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3646)] Fix observability in stage 0 defaults ([ludoo](https://github.com/ludoo)) <!-- 2026-01-13 09:34:59+00:00 -->

### MODULES

- [[#3661](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3661)] Add context support for constraints and additional controls for hardened datasets (IAM, GKE and others) ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-23 01:28:02+00:00 -->

### TOOLS

- [[#3661](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3661)] Add context support for constraints and additional controls for hardened datasets (IAM, GKE and others) ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-23 01:28:02+00:00 -->
- [[#3621](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3621)] Improve fallback behaviour documentation for hardened dataset in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2026-01-21 04:42:55+00:00 -->
- [[#3635](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3635)] Implement various compliance configuration and principle of least privilege for hardened dataset ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-19 08:46:15+00:00 -->

## [v51.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v51.1.0) - 2026-01-30

### BREAKING CHANGES

- `modules/vpc-sc`, `fast/stages/1-vpcsc`: Perimeter definitions refer to access levels and policies using context syntax, perimeter definitions need to be upgraded. [[#3678](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3678)]
- `modules/vpc-sc`: perimeters defined with `ignore_resource_changes` will recreate resource membership via additional resources. [[#3628](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3628)]

### FAST

- [[#3686](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3686)] Add PSC-I support to Agent Engine module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-30 04:24:07+00:00 -->
- [[#3683](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3683)] Clarify GCD install process ([juliocc](https://github.com/juliocc)) <!-- 2026-01-28 14:12:06+00:00 -->
- [[#3679](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3679)] feat: create new dataset `classic-gcd` (based on dataset `classic`) to enable deployment on GCD ([SvenPistre](https://github.com/SvenPistre)) <!-- 2026-01-27 16:59:19+00:00 -->
- [[#3681](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3681)] Remove observability from classic dataset ([juliocc](https://github.com/juliocc)) <!-- 2026-01-27 14:52:05+00:00 -->
- [[#3678](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3678)] Use context syntax for VPC-SC access levels and policies ([ludoo](https://github.com/ludoo)) <!-- 2026-01-26 15:12:27+00:00 -->
- [[#3676](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3676)] Add KMS, Confidential Compute and Shielded VM to 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2026-01-26 14:11:12+00:00 -->
- [[#3677](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3677)] Update README-GCD.md ([zabela](https://github.com/zabela)) <!-- 2026-01-26 13:49:22+00:00 -->
- [[#3672](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3672)] Update GCD Readme ([juliocc](https://github.com/juliocc)) <!-- 2026-01-23 18:25:24+00:00 -->
- [[#3666](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3666)] Add support for the Assured Workloads in the project factory ([lopezvit](https://github.com/lopezvit)) <!-- 2026-01-23 12:21:48+00:00 -->
- [[#3643](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3643)] Minor doc improvements for FAST bootstrap ([drebes](https://github.com/drebes)) <!-- 2026-01-20 19:43:13+00:00 -->
- [[#3659](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3659)] Add missing context interpolations ([juliocc](https://github.com/juliocc)) <!-- 2026-01-20 19:21:56+00:00 -->
- [[#3658](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3658)] Add `asset_feeds` to resman modules ([juliocc](https://github.com/juliocc)) <!-- 2026-01-20 14:37:36+00:00 -->
- [[#3657](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3657)] Support org-level logging cmek config in schema, use context for org-level logging config, update schema docs. ([ludoo](https://github.com/ludoo)) <!-- 2026-01-19 15:35:44+00:00 -->
- [[#3656](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3656)] Support CMEK configuration in org module logging settings, expose identities in FAST context ([ludoo](https://github.com/ludoo)) <!-- 2026-01-19 12:35:31+00:00 -->
- [[#3649](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3649)] Introduce iam_by_principals_conditional ([juliocc](https://github.com/juliocc)) <!-- 2026-01-14 11:16:07+00:00 -->
- [[#3648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3648)] fixed bug where label field is ignored for policy based routes ([LaoZhuBaba](https://github.com/LaoZhuBaba)) <!-- 2026-01-14 09:48:16+00:00 -->
- [[#3645](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3645)] Expose bigquery encryption in project schemas ([ludoo](https://github.com/ludoo)) <!-- 2026-01-13 09:30:20+00:00 -->
- [[#3633](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3633)] feat: Implement target secure tags for hierarchical firewall policies ([ericyz](https://github.com/ericyz)) <!-- 2026-01-09 08:11:04+00:00 -->
- [[#3618](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3618)] Support public DNS attributes in FAST network stage ([ericyz](https://github.com/ericyz)) <!-- 2026-01-07 12:14:29+00:00 -->

### MODULES

- [[#3691](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3691)] Allow null prefixes in project factory when override is not set ([ludoo](https://github.com/ludoo)) <!-- 2026-01-30 15:52:50+00:00 -->
- [[#3689](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3689)] Fix resource policies for regional disks in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-01-30 13:46:40+00:00 -->
- [[#3687](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3687)] Fix Agent Engine PSC-I configuration ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-30 06:38:41+00:00 -->
- [[#3686](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3686)] Add PSC-I support to Agent Engine module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-30 04:24:07+00:00 -->
- [[#3685](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3685)] Add template revision to ignore_changes list ([wehm2000](https://github.com/wehm2000)) <!-- 2026-01-29 10:03:07+00:00 -->
- [[#3680](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3680)] fix(gke-cluster-standard): Avoid perpetual diff on network tags in node_pool_auto_config block ([noony](https://github.com/noony)) <!-- 2026-01-27 14:12:21+00:00 -->
- [[#3678](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3678)] Use context syntax for VPC-SC access levels and policies ([ludoo](https://github.com/ludoo)) <!-- 2026-01-26 15:12:27+00:00 -->
- [[#3674](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3674)] Add support for budget filter custom period to billig-account module budgets factory ([ludoo](https://github.com/ludoo)) <!-- 2026-01-24 09:58:25+00:00 -->
- [[#3673](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3673)] Enable source tag support for hierarchical firewall rules ([ludoo](https://github.com/ludoo)) <!-- 2026-01-24 09:41:14+00:00 -->
- [[#3654](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3654)] improve configurability and resource references for internal ALB ([singhal0306](https://github.com/singhal0306)) <!-- 2026-01-23 15:35:52+00:00 -->
- [[#3671](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3671)] Support universe-specific package domain in artifact registry module ([ludoo](https://github.com/ludoo)) <!-- 2026-01-23 14:55:15+00:00 -->
- [[#3670](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3670)] Fix domains of default service accounts when universe is present ([juliocc](https://github.com/juliocc)) <!-- 2026-01-23 14:11:17+00:00 -->
- [[#3667](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3667)] Add service connection policies to `modules/net-vpc` ([juliocc](https://github.com/juliocc)) <!-- 2026-01-23 12:51:00+00:00 -->
- [[#3666](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3666)] Add support for the Assured Workloads in the project factory ([lopezvit](https://github.com/lopezvit)) <!-- 2026-01-23 12:21:48+00:00 -->
- [[#3659](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3659)] Add missing context interpolations ([juliocc](https://github.com/juliocc)) <!-- 2026-01-20 19:21:56+00:00 -->
- [[#3658](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3658)] Add `asset_feeds` to resman modules ([juliocc](https://github.com/juliocc)) <!-- 2026-01-20 14:37:36+00:00 -->
- [[#3656](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3656)] Support CMEK configuration in org module logging settings, expose identities in FAST context ([ludoo](https://github.com/ludoo)) <!-- 2026-01-19 12:35:31+00:00 -->
- [[#3653](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3653)] Add ability to use existing source files in GCS. ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-15 16:39:05+00:00 -->
- [[#3650](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3650)] feat(logging-bucket): support locked parameter for project parent types ([singhal0306](https://github.com/singhal0306)) <!-- 2026-01-15 10:46:33+00:00 -->
- [[#3652](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3652)] Resolve permadiff for docker_config immutable in artifact registry module ([singhal0306](https://github.com/singhal0306)) <!-- 2026-01-15 09:56:25+00:00 -->
- [[#3649](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3649)] Introduce iam_by_principals_conditional ([juliocc](https://github.com/juliocc)) <!-- 2026-01-14 11:16:07+00:00 -->
- [[#3648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3648)] fixed bug where label field is ignored for policy based routes ([LaoZhuBaba](https://github.com/LaoZhuBaba)) <!-- 2026-01-14 09:48:16+00:00 -->
- [[#3645](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3645)] Expose bigquery encryption in project schemas ([ludoo](https://github.com/ludoo)) <!-- 2026-01-13 09:30:20+00:00 -->
- [[#3642](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3642)] Add folder_ids to project condition vars in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2026-01-12 13:41:07+00:00 -->
- [[#3638](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3638)] Added locality_lb_policy and http_cookie regional ext alb module ([labbott-hub24](https://github.com/labbott-hub24)) <!-- 2026-01-12 11:50:53+00:00 -->
- [[#3636](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3636)] Add support for mirroring rules to `modules/net-firewall-policy` ([juliocc](https://github.com/juliocc)) <!-- 2026-01-12 11:10:43+00:00 -->
- [[#3634](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3634)] Allow any VPC for (secure) network_tags ([ericyz](https://github.com/ericyz)) <!-- 2026-01-12 09:34:18+00:00 -->
- [[#3639](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3639)] Add support to VPC flow logs for PSC subnet ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2026-01-12 08:56:14+00:00 -->
- [[#3633](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3633)] feat: Implement target secure tags for hierarchical firewall policies ([ericyz](https://github.com/ericyz)) <!-- 2026-01-09 08:11:04+00:00 -->
- [[#3631](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3631)] Revert "Use additive resource for perimeter resources in vpc-sc module when ignore changes is set" ([ludoo](https://github.com/ludoo)) <!-- 2026-01-08 13:29:40+00:00 -->
- [[#3630](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3630)] Revert "Reintroduce support for resource sets in VPC SC module additive perimeters" ([ludoo](https://github.com/ludoo)) <!-- 2026-01-08 13:28:57+00:00 -->
- [[#3629](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3629)] Reintroduce support for resource sets in VPC SC module additive perimeters ([ludoo](https://github.com/ludoo)) <!-- 2026-01-08 12:53:05+00:00 -->
- [[#3628](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3628)] Use additive resource for perimeter resources in vpc-sc module when ignore changes is set ([ludoo](https://github.com/ludoo)) <!-- 2026-01-08 12:09:10+00:00 -->
- [[#3622](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3622)] Add support for labels to global addresses in net-vpc module ([LaoZhuBaba](https://github.com/LaoZhuBaba)) <!-- 2026-01-07 13:19:49+00:00 -->
- [[#3626](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3626)] Fix workforce identity federation provider configuration ([ooshrioo](https://github.com/ooshrioo)) <!-- 2026-01-07 13:02:13+00:00 -->

### TOOLS

- [[#3689](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3689)] Fix resource policies for regional disks in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2026-01-30 13:46:40+00:00 -->
- [[#3688](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3688)] fix: extract and validate links within HTML blocks in Markdown files ([SamuPert](https://github.com/SamuPert)) <!-- 2026-01-30 09:42:09+00:00 -->
- [[#3686](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3686)] Add PSC-I support to Agent Engine module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-30 04:24:07+00:00 -->
- [[#3679](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3679)] feat: create new dataset `classic-gcd` (based on dataset `classic`) to enable deployment on GCD ([SvenPistre](https://github.com/SvenPistre)) <!-- 2026-01-27 16:59:19+00:00 -->
- [[#3658](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3658)] Add `asset_feeds` to resman modules ([juliocc](https://github.com/juliocc)) <!-- 2026-01-20 14:37:36+00:00 -->

## [v51.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v51.0.0) - 2026-01-07

### FAST

- [[#3623](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3623)] Preliminary doc for stage 0 setup in GCD ([ludoo](https://github.com/ludoo)) <!-- 2026-01-07 11:20:48+00:00 -->
- [[#3616](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3616)] FAST CI/CD Azure Devops support via project template ([ludoo](https://github.com/ludoo)) <!-- 2026-01-03 11:59:24+00:00 -->
- [[#3608](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3608)] Add support for pubsub to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-12-23 10:24:33+00:00 -->
- [[#3605](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3605)] Fix bucket name for versions.txt in 0-org-setup stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-23 06:32:56+00:00 -->
- [[#3601](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3601)] Fix inconsistent provider plan for FAST outputs ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-18 10:20:31+00:00 -->
- [[#3556](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3556)] Add controls related to CMEK encryption and support to FAST ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-12-14 05:14:08+00:00 -->

### MODULES

- [[#3608](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3608)] Add support for pubsub to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-12-23 10:24:33+00:00 -->
- [[#3556](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3556)] Add controls related to CMEK encryption and support to FAST ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-12-14 05:14:08+00:00 -->

### TOOLS

- [[#3601](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3601)] Fix inconsistent provider plan for FAST outputs ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-18 10:20:31+00:00 -->
- [[#3556](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3556)] Add controls related to CMEK encryption and support to FAST ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-12-14 05:14:08+00:00 -->

## [v50.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v50.1.0) - 2026-01-07

### BREAKING CHANGES

- `modules/agent-engine`: refactored module variables to support source based deployments and added support for new features (resource limits, min/max instances, concurrent instances). [[#3609](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3609)]
- [[#3405](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3405)] ADR on context passing ([wiktorn](https://github.com/wiktorn)) <!-- 2026-01-05 21:24:58+00:00 -->
- [[#3610](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3610)] Fix pytest -s in CONTRIBUTING.md ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-12-29 07:02:00+00:00 -->

### FAST

- [[#3617](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3617)] feat: Add `group` attribute to NCC spoke configurations. ([ericyz](https://github.com/ericyz)) <!-- 2026-01-05 14:19:54+00:00 -->
- [[#3606](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3606)] Fix project-factory stage version output file name ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-12-22 06:54:34+00:00 -->
- [[#3602](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3602)] Add audiences for cicd_workflows local in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-12-18 17:36:16+00:00 -->
- [[#3595](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3595)] feat: project-factory folders support deletion_protection ([joshmyers](https://github.com/joshmyers)) <!-- 2025-12-18 14:25:05+00:00 -->
- [[#3600](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3600)] Upgrade Terraform provider to 7.13 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-12-18 10:29:48+00:00 -->
- [[#3592](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3592)] Add import snippet for IAM to 0-org-setup ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-12 14:05:43+00:00 -->
- [[#3591](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3591)] Add support for descriptive name to projects ([ludoo](https://github.com/ludoo)) <!-- 2025-12-12 08:06:48+00:00 -->
- [[#3590](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3590)] Fix typo in sample CI/CD YAML file ([ludoo](https://github.com/ludoo)) <!-- 2025-12-12 07:03:52+00:00 -->
- [[#3587](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3587)] Fix CI/CD dataset files and provider workflow variable in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-12-11 14:05:39+00:00 -->

### MODULES

- [[#3620](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3620)] Prevent recreation for key_revocation_action in compute-vm module ([singhal0306](https://github.com/singhal0306)) <!-- 2026-01-05 10:53:48+00:00 -->
- [[#3609](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3609)] Refactor Agent Engine module to support new source based deployments ([LucaPrete](https://github.com/LucaPrete)) <!-- 2026-01-04 08:11:46+00:00 -->
- [[#3604](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3604)] AlloyDB - Enable multiple automated backup per day ([RamBSn](https://github.com/RamBSn)) <!-- 2026-01-02 17:05:25+00:00 -->
- [[#3615](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3615)] Fix disk architecture validation in compute-vm module ([singhal0306](https://github.com/singhal0306)) <!-- 2026-01-02 11:47:55+00:00 -->
- [[#3614](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3614)] Bump qs and @google-cloud/functions-framework in /modules/api-gateway/recipe-multi-region/function ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2026-01-02 08:31:28+00:00 -->
- [[#3612](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3612)] Add service attachments for cross regional load balancer ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2026-01-02 08:14:53+00:00 -->
- [[#3603](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3603)] Correct documentation for Direct VPC Egress for Cloud Functions 2 ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-19 10:05:25+00:00 -->
- [[#3595](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3595)] feat: project-factory folders support deletion_protection ([joshmyers](https://github.com/joshmyers)) <!-- 2025-12-18 14:25:05+00:00 -->
- [[#3596](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3596)] Password for initial_user for AlloyDB is no longer required ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-12-18 10:57:32+00:00 -->
- [[#3600](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3600)] Upgrade Terraform provider to 7.13 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-12-18 10:29:48+00:00 -->
- [[#3593](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3593)] Fixed issue with cross region load balancer IP address assigment ([apichick](https://github.com/apichick)) <!-- 2025-12-13 11:42:53+00:00 -->
- [[#3591](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3591)] Add support for descriptive name to projects ([ludoo](https://github.com/ludoo)) <!-- 2025-12-12 08:06:48+00:00 -->
- [[#3587](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3587)] Fix CI/CD dataset files and provider workflow variable in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-12-11 14:05:39+00:00 -->

### TOOLS

- [[#3600](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3600)] Upgrade Terraform provider to 7.13 ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-12-18 10:29:48+00:00 -->

## [v50.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v50.0.0) - 2025-12-11

### FAST

- [[#3583](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3583)] Implement additional GCS attributes in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-12-10 15:12:58+00:00 -->
- [[#3546](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3546)] Workforce identity: migrate to iam.managed.allowedPolicyMembers Organizational Policy ([ysolt](https://github.com/ysolt)) <!-- 2025-12-05 16:26:04+00:00 -->
- [[#3559](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3559)] Align locations in networking stage with other stages ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-12-04 07:28:06+00:00 -->
- [[#3541](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3541)] Add additional hardened controls for gke, firewall, cloudrun and more ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-21 08:38:53+00:00 -->
- [[#3545](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3545)] Configure ADMIN_READ for sts.googleapis.com to enable Workforce Identity logging ([ysolt](https://github.com/ysolt)) <!-- 2025-11-21 06:40:45+00:00 -->

### MODULES

- [[#3583](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3583)] Implement additional GCS attributes in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-12-10 15:12:58+00:00 -->
- [[#3544](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3544)] Add support for context to dataplex aspect types and data catalog policy tags modules ([ludoo](https://github.com/ludoo)) <!-- 2025-11-20 15:12:17+00:00 -->

### TOOLS

- [[#3584](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3584)] Add script to programmatically replace the path in schema declarations ([ludoo](https://github.com/ludoo)) <!-- 2025-12-10 16:31:03+00:00 -->

## [v49.3.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v49.3.0) - 2025-12-11

### FAST

- [[#3581](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3581)] Add more detailed version of yq ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-10 17:07:54+00:00 -->
- [[#3580](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3580)] Add yq snippets for IAM imports into factory files ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-09 16:31:14+00:00 -->
- [[#3578](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3578)] added role required for support ticket creation ([aumohr](https://github.com/aumohr)) <!-- 2025-12-09 10:09:06+00:00 -->

### MODULES

- [[#3555](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3555)] Use project numbers in billing budget filter ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-12-10 17:35:06+00:00 -->
- [[#3585](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3585)] fix(compute-mig): correctly map allow_changing_zone ([frits-v](https://github.com/frits-v)) <!-- 2025-12-10 17:06:48+00:00 -->
- [[#3575](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3575)] feat: Allow empty prefix for project_factory buckets ([joshmyers](https://github.com/joshmyers)) <!-- 2025-12-10 16:41:08+00:00 -->
- [[#3577](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3577)] feat(compute-mig): add instance_lifecycle_policy support ([frits-v](https://github.com/frits-v)) <!-- 2025-12-09 16:59:09+00:00 -->
- [[#3579](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3579)] fixed project-factory module to pass service account description ([fenyvesi-levi](https://github.com/fenyvesi-levi)) <!-- 2025-12-09 11:26:44+00:00 -->
- [[#3574](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3574)] Add `retain_backups_on_delete` and `final_backup_configuration` to `cloudsql-instance` ([justkmark](https://github.com/justkmark)) <!-- 2025-12-08 14:22:33+00:00 -->

## [v49.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v49.2.0) - 2025-12-08

### FAST

- [[#3568](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3568)] Cursed knowledge for `ignore_changes`  ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-07 09:43:26+00:00 -->
- [[#3562](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3562)] Updates to GKE modules to support Secret Sync ([woodham1](https://github.com/woodham1)) <!-- 2025-12-05 15:30:49+00:00 -->
- [[#3565](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3565)] Update stage 0 README ([ludoo](https://github.com/ludoo)) <!-- 2025-12-04 09:28:58+00:00 -->
- [[#3554](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3554)] Re-enable billing budget association in project factory for projects and extend to folders ([ludoo](https://github.com/ludoo)) <!-- 2025-11-27 20:51:21+00:00 -->

### MODULES

- [[#3572](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3572)] add labels support to dns module ([borijani](https://github.com/borijani)) <!-- 2025-12-08 06:23:50+00:00 -->
- [[#3569](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3569)] fix e2e tests - move c4* tests to c zone ([wiktorn](https://github.com/wiktorn)) <!-- 2025-12-07 14:15:44+00:00 -->
- [[#3567](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3567)] Add Direct VPC Egress support to `modules/cloud-function-v2` ([juliocc](https://github.com/juliocc)) <!-- 2025-12-05 17:36:53+00:00 -->
- [[#3562](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3562)] Updates to GKE modules to support Secret Sync ([woodham1](https://github.com/woodham1)) <!-- 2025-12-05 15:30:49+00:00 -->
- [[#3564](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3564)] feat(net-lb-app): support Google-Managed IAP and add tests ([drebes](https://github.com/drebes)) <!-- 2025-12-04 16:49:01+00:00 -->
- [[#3558](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3558)] Add support for CMEK in logging bucket, big query dataset and gke notifications ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-12-04 10:01:32+00:00 -->
- [[#3560](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3560)] Added PSC connection id to outputs, which is required, for instance f… ([apichick](https://github.com/apichick)) <!-- 2025-12-02 08:51:52+00:00 -->
- [[#3554](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3554)] Re-enable billing budget association in project factory for projects and extend to folders ([ludoo](https://github.com/ludoo)) <!-- 2025-11-27 20:51:21+00:00 -->
- [[#3552](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3552)] Auto-grant editor role for cloudservices in project module, expand project ids context in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-11-27 12:45:52+00:00 -->
- [[#3551](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3551)] fix http2 and ssl health-checks for load balancers ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-26 14:20:08+00:00 -->

### TOOLS

- [[#3562](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3562)] Updates to GKE modules to support Secret Sync ([woodham1](https://github.com/woodham1)) <!-- 2025-12-05 15:30:49+00:00 -->
- [[#3563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3563)] Add GEMINI.md file ([drebes](https://github.com/drebes)) <!-- 2025-12-04 14:15:36+00:00 -->

## [v49.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v49.1.0) - 2025-11-24

### FAST

- [[#3549](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3549)] Add custom default routes and delete default route in FAST networking -
- [[#3548](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3548)] Context improvements: "all service accounts" principal in folder, org, project modules; custom roles in factory condition vars for FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-11-24 08:28:41+00:00 -->

### MODULES

- [[#3548](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3548)] Context improvements: "all service accounts" principal in folder, org, project modules; custom roles in factory condition vars for FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-11-24 08:28:41+00:00 -->
- [[#3543](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3543)] Update service-agents.yaml ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-24 08:06:24+00:00 -->
- [[#3547](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3547)] Fix org policy service to be enabled before organization policies applied ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-21 07:22:18+00:00 -->
- [[#3536](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3536)] Add backup vault module ([yashwantmahawar](https://github.com/yashwantmahawar)) <!-- 2025-11-19 18:48:37+00:00 -->
- [[#3542](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3542)] Fix factory budget check with threshold_rules[*].percent ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-11-19 15:44:55+00:00 -->
- [[#3540](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3540)] Fix aprover -> approver ([juliocc](https://github.com/juliocc)) <!-- 2025-11-19 07:50:23+00:00 -->
- [[#3529](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3529)] Add optional secondary read pool support to the alloydb module ([sshcherbakov](https://github.com/sshcherbakov)) <!-- 2025-11-18 23:15:43+00:00 -->
- [[#3539](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3539)] Allow PSC and PSA connections on Cloud SQL ([vennemp](https://github.com/vennemp)) <!-- 2025-11-18 22:46:48+00:00 -->

## [v49.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v49.0.0) - 2025-11-18

### FAST

- [[#3537](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3537)] Drop the 2-secops stage and minimally refactor 3-secops-dev ([ludoo](https://github.com/ludoo)) <!-- 2025-11-18 13:32:06+00:00 -->
- [[#3535](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3535)] Leverage project-level workload identity in FAST CI/CD ([ludoo](https://github.com/ludoo)) <!-- 2025-11-18 10:49:44+00:00 -->
- [[#3525](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3525)] Prettify and standardize YAML controls from hardened datasets ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-13 07:21:36+00:00 -->

### MODULES

- [[#3535](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3535)] Leverage project-level workload identity in FAST CI/CD ([ludoo](https://github.com/ludoo)) <!-- 2025-11-18 10:49:44+00:00 -->

## [v48.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v48.1.0) - 2025-11-18

### FAST

- [[#3533](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3533)] Remove pattern from egress-policy schema identities to match with the one in ingress-policy schema ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-11-17 14:56:32+00:00 -->
- [[#3534](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3534)] Remove log buckets from security stage projects ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 14:24:59+00:00 -->
- [[#3532](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3532)] Assign service usage roles on iac project to automation service accounts ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 13:58:57+00:00 -->
- [[#3531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3531)] Add support for Workload Identity to project module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 07:31:22+00:00 -->
- [[#3530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3530)] Add support for Workforce Identity to organization module and org setup stage ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 07:00:30+00:00 -->
- [[#3524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3524)] Fix schema doc tool, fix schema errors, regenerate schema docs ([ludoo](https://github.com/ludoo)) <!-- 2025-11-12 07:50:52+00:00 -->
- [[#3522](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3522)] Replace leftover schema links with actual files ([ludoo](https://github.com/ludoo)) <!-- 2025-11-11 10:57:51+00:00 -->

### MODULES

- [[#3533](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3533)] Remove pattern from egress-policy schema identities to match with the one in ingress-policy schema ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-11-17 14:56:32+00:00 -->
- [[#3531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3531)] Add support for Workload Identity to project module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 07:31:22+00:00 -->
- [[#3530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3530)] Add support for Workforce Identity to organization module and org setup stage ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 07:00:30+00:00 -->
- [[#3524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3524)] Fix schema doc tool, fix schema errors, regenerate schema docs ([ludoo](https://github.com/ludoo)) <!-- 2025-11-12 07:50:52+00:00 -->
- [[#3523](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3523)] Adds support for custom learned routes to net-vpn-ha ([sruffilli](https://github.com/sruffilli)) <!-- 2025-11-11 13:55:24+00:00 -->
- [[#3522](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3522)] Replace leftover schema links with actual files ([ludoo](https://github.com/ludoo)) <!-- 2025-11-11 10:57:51+00:00 -->

### TOOLS

- [[#3538](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3538)] Do not cancel terraform tests on tofu failure ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-18 13:10:22+00:00 -->
- [[#3531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3531)] Add support for Workload Identity to project module and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-11-17 07:31:22+00:00 -->
- [[#3524](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3524)] Fix schema doc tool, fix schema errors, regenerate schema docs ([ludoo](https://github.com/ludoo)) <!-- 2025-11-12 07:50:52+00:00 -->

## [v48.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v48.0.0) - 2025-11-11

### BREAKING CHANGES

- `modules/project-factory`: the `logging_data_access` project default and override have been removed, if you need project-wide configuration of data access logs use a folder-level configuration or a project template. [[#3516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3516)]

### FAST

- [[#3520](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3520)] Update yaml controls to match max line-length ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-11 07:00:49+00:00 -->
- [[#3518](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3518)] Add support for KMS key creation to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-11-11 06:23:51+00:00 -->
- [[#3484](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3484)] Add hardened controls for GKE, Networking and monitoring alerts recommended in CIS Benchmarks for GCP ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-10 11:06:25+00:00 -->
- [[#3516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3516)] Allow configuring data access logs from org/folder/project schemas ([ludoo](https://github.com/ludoo)) <!-- 2025-11-10 10:19:21+00:00 -->
- [[#3515](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3515)] Add support for KMS autokey ([ludoo](https://github.com/ludoo)) <!-- 2025-11-09 09:46:29+00:00 -->
- [[#3513](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3513)] Rename project and VPC resources in net stage datasets ([ludoo](https://github.com/ludoo)) <!-- 2025-11-08 12:38:28+00:00 -->
- [[#3511](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3511)] Sets a default for delete_default_routes_on_create in 2-networking ([sruffilli](https://github.com/sruffilli)) <!-- 2025-11-07 08:31:45+00:00 -->
- [[#3506](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3506)] Allow defining org-level pam_entitlements in 0-org-setup ([juliocc](https://github.com/juliocc)) <!-- 2025-11-05 18:27:59+00:00 -->

### MODULES

- [[#3521](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3521)] Align modules autokey context to project factory / FAST ([ludoo](https://github.com/ludoo)) <!-- 2025-11-11 08:46:21+00:00 -->
- [[#3518](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3518)] Add support for KMS key creation to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-11-11 06:23:51+00:00 -->
- [[#3484](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3484)] Add hardened controls for GKE, Networking and monitoring alerts recommended in CIS Benchmarks for GCP ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-11-10 11:06:25+00:00 -->
- [[#3516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3516)] Allow configuring data access logs from org/folder/project schemas ([ludoo](https://github.com/ludoo)) <!-- 2025-11-10 10:19:21+00:00 -->
- [[#3515](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3515)] [WIP] Add support for KMS autokey ([ludoo](https://github.com/ludoo)) <!-- 2025-11-09 09:46:29+00:00 -->
- [[#3506](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3506)] Allow defining org-level pam_entitlements in 0-org-setup ([juliocc](https://github.com/juliocc)) <!-- 2025-11-05 18:27:59+00:00 -->

## [v47.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v47.1.0) - 2025-11-11

### DOCUMENTATION

- [[#3507](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3507)] Cursed knowledge - try & known after apply structures ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-06 14:10:31+00:00 -->

### FAST

- [[#3508](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3508)] [FAST] fix host project ids in sample yaml files in project factory ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-11-06 22:02:20+00:00 -->
- [[#3504](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3504)] Refactor FAST VPC-SC docs, ensure cooperative VPC-SC resource control works ([ludoo](https://github.com/ludoo)) <!-- 2025-11-05 13:19:03+00:00 -->

### MODULES

- [[#3519](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3519)] Added missing parameters in cloud build trigger ([apichick](https://github.com/apichick)) <!-- 2025-11-11 06:40:33+00:00 -->
- [[#3509](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3509)] compute-vm: hyperdisk and ARM support ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-07 07:46:12+00:00 -->
- [[#3503](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3503)] Password for initial_user for AlloyDB is now required ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-05 12:08:11+00:00 -->

## [v47.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v47.0.0) - 2025-11-05

### BREAKING CHANGES

- `fast/stages/2-networking-legacy-a-simple`: The stage is being removed, and superseded by the `2-networking` FAST stage, introduced in #3435
`fast/stages/2-networking-legacy-b-nva`: The stage is being removed, and superseded by the `2-networking` FAST stage, introduced in #3435
`fast/stages/2-networking-legacy-c-separate-envs`: The stage is being removed, and superseded by the `2-networking` FAST stage, introduced in #3435 [[#3479](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3479)]

### FAST

- [[#3497](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3497)] Add resource set for org setup projects to vpc sc stage ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 09:36:40+00:00 -->
- [[#3496](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3496)] Pass email addresses context to organization module in stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 08:43:15+00:00 -->
- [[#3495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3495)] Support essential contacts in FAST stages and project factory YAML definitions, add email context namespace ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 07:53:29+00:00 -->
- [[#3494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3494)] Okta as Workload identity provider  ([lhoet-google](https://github.com/lhoet-google)) <!-- 2025-11-01 08:00:06+00:00 -->
- [[#3490](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3490)] Allow referencing template-derived resources in project configuration files ([ludoo](https://github.com/ludoo)) <!-- 2025-10-30 16:42:14+00:00 -->
- [[#3481](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3481)] Align network stage defaults/outputs to other stages, add defaults schema ([ludoo](https://github.com/ludoo)) <!-- 2025-10-28 07:47:28+00:00 -->
- [[#3480](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3480)] Enable tflint on 2-security ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-28 06:33:15+00:00 -->
- [[#3479](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3479)] Removes legacy FAST networking stages ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-27 14:38:28+00:00 -->
- [[#3471](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3471)] Streamline stage variables and output files for vpc-sc and security stages ([ludoo](https://github.com/ludoo)) <!-- 2025-10-27 13:27:10+00:00 -->

### MODULES

- [[#3499](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3499)] Revert "Add support for project templates to projects variable in project factory module" ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 10:35:30+00:00 -->
- [[#3498](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3498)] Add support for project templates to projects variable in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 09:53:14+00:00 -->
- [[#3496](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3496)] Pass email addresses context to organization module in stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 08:43:15+00:00 -->
- [[#3495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3495)] Support essential contacts in FAST stages and project factory YAML definitions, add email context namespace ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 07:53:29+00:00 -->
- [[#3493](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3493)] Implement precondition check in project factory to ensure declared templates exist ([ludoo](https://github.com/ludoo)) <!-- 2025-10-31 15:32:34+00:00 -->
- [[#3490](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3490)] Allow referencing template-derived resources in project configuration files ([ludoo](https://github.com/ludoo)) <!-- 2025-10-30 16:42:14+00:00 -->

### TOOLS

- [[#3495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3495)] Support essential contacts in FAST stages and project factory YAML definitions, add email context namespace ([ludoo](https://github.com/ludoo)) <!-- 2025-11-03 07:53:29+00:00 -->
- [[#3490](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3490)] Allow referencing template-derived resources in project configuration files ([ludoo](https://github.com/ludoo)) <!-- 2025-10-30 16:42:14+00:00 -->
- [[#3480](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3480)] Enable tflint on 2-security ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-28 06:33:15+00:00 -->
- [[#3479](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3479)] Removes legacy FAST networking stages ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-27 14:38:28+00:00 -->

## [v46.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v46.1.0) - 2025-11-05

### BREAKING CHANGES

- `modules/cloud-function`: Removed field `vpc_connector.create`, populate `vpc_connector_create` instead
`modules/cloud-function-v2`: Removed field `vpc_connector.create`, populate `vpc_connector_create` instead
`modules/cloud-run-v2`: Removed `service_account` and `service_account_create`.  Use `service_account_config` instead [[#3473](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3473)]

### DOCUMENTATION

- [[#3489](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3489)] Explain cursed Create Before Destroy ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-30 18:36:40+00:00 -->

### FAST

- [[#3486](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3486)] Enable essential contacts in org setup stage ([fenyvesi-levi](https://github.com/fenyvesi-levi)) <!-- 2025-10-29 13:15:54+00:00 -->
- [[#3469](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3469)] Enable extra_dirs for tflint_fast ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 14:42:37+00:00 -->
- [[#3478](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3478)] Add CIS Benchmarks for GCP 3.0 to documentation of controls ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-27 09:23:16+00:00 -->

### MODULES

- [[#3500](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3500)] Fix E2E tests. ([wiktorn](https://github.com/wiktorn)) <!-- 2025-11-04 09:23:55+00:00 -->
- [[#3441](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3441)] BigQuery reservation ([lcaggio](https://github.com/lcaggio)) <!-- 2025-11-03 10:36:42+00:00 -->
- [[#3488](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3488)] Exclude folder config files from project factory paths ([ludoo](https://github.com/ludoo)) <!-- 2025-10-30 16:25:14+00:00 -->
- [[#3482](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3482)] chore: cleanup remove fleet output ([danistrebel](https://github.com/danistrebel)) <!-- 2025-10-28 11:40:33+00:00 -->
- [[#3476](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3476)] Align agent-engine with interface for Cloud Functions and Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 15:14:37+00:00 -->
- [[#3477](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3477)] feat: add GKE fleet property for Standard and Autopilot Cluster Modules ([danistrebel](https://github.com/danistrebel)) <!-- 2025-10-27 08:58:46+00:00 -->
- [[#3473](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3473)] service_account_config for Cloud Run v2 ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 07:03:53+00:00 -->

### TOOLS

- [[#3476](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3476)] Align agent-engine with interface for Cloud Functions and Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 15:14:37+00:00 -->
- [[#3469](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3469)] Enable extra_dirs for tflint_fast ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 14:42:37+00:00 -->
- [[#3473](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3473)] service_account_config for Cloud Run v2 ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 07:03:53+00:00 -->
- [[#3475](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3475)] Run yapf in single thread to prevent EOFError errors ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-27 06:43:01+00:00 -->

## [v46.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v46.0.0) - 2025-10-26

### BREAKING CHANGES

- `fast/stages/2-networking-a-simple`: The stage is being deprecated, and superseded the `2-networking` FAST stage, introduced in #3435
`fast/stages/2-networking-b-nva`: The stage is being deprecated, and superseded the `2-networking` FAST stage, introduced in #3435
`fast/stages/2-networking-c-separate-envs`: The stage is being deprecated, and superseded the `2-networking` FAST stage, introduced in #3435
`modules/net-vpc-factory`:  The module has been deprecated, and superseded the `2-networking` FAST stage, introduced in #3435 [[#3451](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3451)]
- `modules/iam-service-account`:  The `service_account_create` variable has been renamed to `service_account_reuse` and its type has changed.
`modules/project-factory` and `fast/stages/0-org-setup`:  Data sources for service accounts are no longer needed. [[#3450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3450)]
- `modules/project-factory`: `storage_location` and `bigquery_location` have been replaced with `locations.storage` and `locations.bigquery` in defaults and overrides; the same applies to FAST org setup, security, project factory stages. [[#3392](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3392)]

### FAST

- [[#3474](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3474)] Remove legacy security stage ([ludoo](https://github.com/ludoo)) <!-- 2025-10-26 16:49:53+00:00 -->
- [[#3470](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3470)] Implement proper validation for tag value names in schema ([ludoo](https://github.com/ludoo)) <!-- 2025-10-26 12:35:56+00:00 -->
- [[#3463](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3463)] NVA Dataset for FAST networking stage ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-26 09:51:00+00:00 -->
- [[#3466](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3466)] Fix YAML linting on fast-dev ([ludoo](https://github.com/ludoo)) <!-- 2025-10-25 09:15:25+00:00 -->
- [[#3464](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3464)] Make classic dataset link to hub-and-spokes-peerings ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-24 13:08:17+00:00 -->
- [[#3460](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3460)] Consistent subnetting across datasets + contexts ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-23 19:14:05+00:00 -->
- [[#3458](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3458)] 2-networking - VPN Dataset ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-23 15:21:40+00:00 -->
- [[#3454](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3454)] Fix issues with FAST CI/CD support ([ludoo](https://github.com/ludoo)) <!-- 2025-10-23 14:40:06+00:00 -->
- [[#3457](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3457)] 2-networking - NCC Dataset ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-23 12:59:47+00:00 -->
- [[#3435](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3435)] Factory based FAST Networking stage ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-23 12:17:44+00:00 -->
- [[#3453](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3453)] Fix typos ([juliocc](https://github.com/juliocc)) <!-- 2025-10-22 18:52:09+00:00 -->
- [[#3451](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3451)] Start the deprecation process of the old networking stages ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-22 14:31:15+00:00 -->
- [[#3447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3447)] Align schemas ([ludoo](https://github.com/ludoo)) <!-- 2025-10-21 12:03:40+00:00 -->
- [[#3410](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3410)] Adding hardened datasets for preventive and detective Compliance Controls ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-21 10:34:26+00:00 -->
- [[#3417](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3417)] Add retention support for project-factory buckets ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-10-17 10:30:20+00:00 -->
- [[#3431](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3431)] Revert "Allow overriding individual factory paths from organization config in FAST org setup" ([ludoo](https://github.com/ludoo)) <!-- 2025-10-17 09:41:31+00:00 -->
- [[#3430](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3430)] Allow overriding individual factory paths from organization config in FAST org setup ([ludoo](https://github.com/ludoo)) <!-- 2025-10-17 06:51:24+00:00 -->
- [[#3409](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3409)] Fix NGFW add-on instructions ([ludoo](https://github.com/ludoo)) <!-- 2025-10-13 16:52:54+00:00 -->
- [[#3408](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3408)] Ngfw custom roles ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-10-13 16:29:28+00:00 -->
- [[#3401](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3401)] Support context and add configurations factory to workstation cluster module, add FAST project template ([ludoo](https://github.com/ludoo)) <!-- 2025-10-10 16:59:37+00:00 -->
- [[#3399](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3399)] Align FAST project templates project definitions to new format ([ludoo](https://github.com/ludoo)) <!-- 2025-10-09 13:36:47+00:00 -->
- [[#3398](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3398)] Allow automation resources with bucket or service accounts only in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-10-09 11:37:47+00:00 -->
- [[#3397](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3397)] Reorder org-setup to support new datasets ([juliocc](https://github.com/juliocc)) <!-- 2025-10-09 09:28:34+00:00 -->
- [[#3392](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3392)] Rationalize location defaults across project factory module and FAST stages ([ludoo](https://github.com/ludoo)) <!-- 2025-10-08 07:12:15+00:00 -->
- [[#3390](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3390)] Use location.bigquery for billing dataset ([juliocc](https://github.com/juliocc)) <!-- 2025-10-07 12:13:01+00:00 -->
- [[#3387](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3387)] Support iam_by_principals_additive in 0-org-setup ([juliocc](https://github.com/juliocc)) <!-- 2025-10-07 06:56:35+00:00 -->
- [[#3386](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3386)] Document log_buckets namespace ([juliocc](https://github.com/juliocc)) <!-- 2025-10-07 05:38:17+00:00 -->
- [[#3373](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3373)] Add support for output files to FAST project factory stage ([ludoo](https://github.com/ludoo)) <!-- 2025-10-03 12:20:04+00:00 -->

### MODULES

- [[#3470](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3470)] Implement proper validation for tag value names in schema ([ludoo](https://github.com/ludoo)) <!-- 2025-10-26 12:35:56+00:00 -->
- [[#3467](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3467)] Add fourth folder level to project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-26 09:34:03+00:00 -->
- [[#3462](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3462)] Use context in ilb routes ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-24 09:06:54+00:00 -->
- [[#3452](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3452)] Allow null project id in service account module when reusing service account ([ludoo](https://github.com/ludoo)) <!-- 2025-10-22 16:51:07+00:00 -->
- [[#3451](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3451)] Start the deprecation process of the old networking stages ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-22 14:31:15+00:00 -->
- [[#3450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3450)] Allow skipping data source in service account module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-22 11:04:00+00:00 -->
- [[#3447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3447)] Align schemas ([ludoo](https://github.com/ludoo)) <!-- 2025-10-21 12:03:40+00:00 -->
- [[#3410](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3410)] Adding hardened datasets for preventive and detective Compliance Controls ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-21 10:34:26+00:00 -->
- [[#3417](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3417)] Add retention support for project-factory buckets ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-10-17 10:30:20+00:00 -->
- [[#3430](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3430)] Allow overriding individual factory paths from organization config in FAST org setup ([ludoo](https://github.com/ludoo)) <!-- 2025-10-17 06:51:24+00:00 -->
- [[#3426](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3426)] Fix context bug on net-dns ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-16 13:58:27+00:00 -->
- [[#3401](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3401)] Support context and add configurations factory to workstation cluster module, add FAST project template ([ludoo](https://github.com/ludoo)) <!-- 2025-10-10 16:59:37+00:00 -->
- [[#3398](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3398)] Allow automation resources with bucket or service accounts only in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-10-09 11:37:47+00:00 -->
- [[#3392](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3392)] Rationalize location defaults across project factory module and FAST stages ([ludoo](https://github.com/ludoo)) <!-- 2025-10-08 07:12:15+00:00 -->
- [[#3387](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3387)] Support iam_by_principals_additive in 0-org-setup ([juliocc](https://github.com/juliocc)) <!-- 2025-10-07 06:56:35+00:00 -->
- [[#3386](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3386)] Document log_buckets namespace ([juliocc](https://github.com/juliocc)) <!-- 2025-10-07 05:38:17+00:00 -->

### TOOLS

- [[#3435](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3435)] Factory based FAST Networking stage ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-23 12:17:44+00:00 -->
- [[#3451](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3451)] Start the deprecation process of the old networking stages ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-22 14:31:15+00:00 -->
- [[#3447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3447)] Align schemas ([ludoo](https://github.com/ludoo)) <!-- 2025-10-21 12:03:40+00:00 -->
- [[#3410](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3410)] Adding hardened datasets for preventive and detective Compliance Controls ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-21 10:34:26+00:00 -->

## [v45.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v45.1.0) - 2025-10-26

### BREAKING CHANGES

- `modules/cloud-run`: cloud-run module was deprecated in favor of cloud-run-v2, which supports more functionalities [[#3472](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3472)]
- `modules/cloud-function-v1`: service_account and service_account_create were moved to service_account_config. By default, module now creates a service accounts and grants `roles/logging.logWriter` and `roles/monitoring.metricWriter` on project level
`modules/cloud-function-v2`: service_account and service_account_create were moved to service_account_config. By default, module now creates a service accounts and grants `roles/logging.logWriter` and `roles/monitoring.metricWriter` on project level [[#3443](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3443)]
- `terraform-provider-google`:  Bump provider to 7.6.0, to allow use of `google_vertex_ai_reasoning_engine` in modules/agent-engine [[#3429](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3429)]
- `modules/project-factory`: the `factories_config` attribute has been removed from project defaults and overrides. [[#3440](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3440)]
- `modules/gke-hub`: Unified cluster configuration. The module now uses a single `clusters` variable to configure both cluster registration and feature enablement. [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)]
- `all modules`: Minimum supported Terraform version bumped 1.12.2 [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)]
- `all modules`: Minimum supported OpenTofu version bumped 1.10.0 [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)]
- `modules/project-factory`: the format for automation service account names has changed. [[#3345](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3345)]

### FAST

- [[#3468](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3468)] Improve linting and fix agent-engine module name ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-26 10:56:41+00:00 -->
- [[#3459](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3459)] Add yamlint step to linting workflow ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-24 11:11:17+00:00 -->
- [[#3443](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3443)] Cloud Function v1, v2 - contexts and service_account_config ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-23 13:50:17+00:00 -->
- [[#3429](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3429)] Add Agent Engine module. ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-10-20 15:02:39+00:00 -->
- [[#3440](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3440)] Support resource-level factories config in project factory module and FAST stages ([ludoo](https://github.com/ludoo)) <!-- 2025-10-18 10:41:19+00:00 -->
- [[#3439](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3439)] compatiblity fix: Github CICD templates Terraform version bump to 1.12.2 ([ysolt](https://github.com/ysolt)) <!-- 2025-10-18 08:00:15+00:00 -->
- [[#3432](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3432)] Revert "Added audience to workflow local in 0-org-setup" ([ludoo](https://github.com/ludoo)) <!-- 2025-10-17 12:38:08+00:00 -->
- [[#3418](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3418)] Added audience to workflow local in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-10-17 08:13:28+00:00 -->
- [[#3427](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3427)] Add missing project number variable to outputs in 0-org-setup stage ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-10-17 06:51:05+00:00 -->
- [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)] Update gke-hub module to use new Policy Controller API ([juliocc](https://github.com/juliocc)) <!-- 2025-10-13 07:47:40+00:00 -->
- [[#3400](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3400)] Remove unavailable service from VPC-SC stage services list ([ludoo](https://github.com/ludoo)) <!-- 2025-10-10 05:58:08+00:00 -->
- [[#3385](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3385)] fix: expose missing audiences variable for gitlab workflow file ([vvision](https://github.com/vvision)) <!-- 2025-10-07 11:37:21+00:00 -->
- [[#3384](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3384)] Add support for universe to fast project factory stage ([ludoo](https://github.com/ludoo)) <!-- 2025-10-06 07:00:01+00:00 -->
- [[#3383](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3383)] Support universe in fast security stage ([ludoo](https://github.com/ludoo)) <!-- 2025-10-06 05:24:50+00:00 -->
- [[#3381](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3381)] Fix typo in fast stage 0 provider template ([ludoo](https://github.com/ludoo)) <!-- 2025-10-05 11:35:49+00:00 -->
- [[#3379](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3379)] Allow FAST stage 0 provider template to work with universe ([ludoo](https://github.com/ludoo)) <!-- 2025-10-05 09:17:32+00:00 -->
- [[#3378](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3378)] Allow forcing jit service agents generation for universe in project and project factory modules ([ludoo](https://github.com/ludoo)) <!-- 2025-10-05 08:17:57+00:00 -->
- [[#3347](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3347)] Add support for billing export in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-10-01 10:12:45+00:00 -->
- [[#3364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3364)] Add missing billing viewer role for org-ro service account in org-set… ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-10-01 09:53:41+00:00 -->
- [[#3357](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3357)] Fixed small typo in project-factory module with log-buckets ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-09-27 07:21:48+00:00 -->
- [[#3362](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3362)] Fix linting / remove unnecessary screenshot ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-26 13:50:58+00:00 -->
- [[#3354](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3354)] Expose project factory stage defaults via a YAML file ([ludoo](https://github.com/ludoo)) <!-- 2025-09-24 09:59:12+00:00 -->
- [[#3351](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3351)] Fixing typos and adding missing roles for Terraform and CI/CD service… ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-09-23 19:20:21+00:00 -->
- [[#3345](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3345)] Rationalize prefix handling for project factory automation resources ([ludoo](https://github.com/ludoo)) <!-- 2025-09-21 19:07:29+00:00 -->

### MODULES

- [[#3472](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3472)] Deprecate cloud-run module ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-26 14:51:46+00:00 -->
- [[#3468](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3468)] Improve linting and fix agent-engine module name ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-26 10:56:41+00:00 -->
- [[#3459](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3459)] Add yamlint step to linting workflow ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-24 11:11:17+00:00 -->
- [[#3461](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3461)] fix(vpc-sc): correctly handle null `from.identities` in ingress/egress policies (regression since v39.0.0) ([viliampucik](https://github.com/viliampucik)) <!-- 2025-10-24 05:00:07+00:00 -->
- [[#3443](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3443)] Cloud Function v1, v2 - contexts and service_account_config ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-23 13:50:17+00:00 -->
- [[#3448](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3448)] Skip IAM grants for service agents that are not created on API activation ([juliocc](https://github.com/juliocc)) <!-- 2025-10-21 14:31:33+00:00 -->
- [[#3445](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3445)] Remove Netsec Authz Service Agent ([juliocc](https://github.com/juliocc)) <!-- 2025-10-20 19:36:03+00:00 -->
- [[#3429](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3429)] Add Agent Engine module. ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-10-20 15:02:39+00:00 -->
- [[#3438](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3438)] Add PAM support ([juliocc](https://github.com/juliocc)) <!-- 2025-10-20 12:50:37+00:00 -->
- [[#3442](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3442)] Apply alerts and log based metrics after log buckets creation ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-20 06:13:42+00:00 -->
- [[#3440](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3440)] Support resource-level factories config in project factory module and FAST stages ([ludoo](https://github.com/ludoo)) <!-- 2025-10-18 10:41:19+00:00 -->
- [[#3436](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3436)] Add service agent outputs to folder and organization ([juliocc](https://github.com/juliocc)) <!-- 2025-10-17 15:23:08+00:00 -->
- [[#3423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3423)] bigquery-connection module ([lcaggio](https://github.com/lcaggio)) <!-- 2025-10-16 15:15:36+00:00 -->
- [[#3425](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3425)] bigquery-dataset: fix issues ([rosmo](https://github.com/rosmo)) <!-- 2025-10-16 13:12:23+00:00 -->
- [[#3424](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3424)] Support CIDR range sets in firewall modules context ([ludoo](https://github.com/ludoo)) <!-- 2025-10-16 09:01:06+00:00 -->
- [[#3421](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3421)] Adds network_id to net-vpc outputs ([sruffilli](https://github.com/sruffilli)) <!-- 2025-10-16 07:44:33+00:00 -->
- [[#3420](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3420)] Add support for context to net-vpn-ha module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-16 07:08:17+00:00 -->
- [[#3419](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3419)] Add support for context to net-lb-int net-vpc-firewall and net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-16 05:54:14+00:00 -->
- [[#3414](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3414)] Add support for context to net-cloudnat, net-firewall-policy modules ([ludoo](https://github.com/ludoo)) <!-- 2025-10-15 11:59:51+00:00 -->
- [[#3413](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3413)] Make SSM gitignores a list ([juliocc](https://github.com/juliocc)) <!-- 2025-10-15 09:35:44+00:00 -->
- [[#3412](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3412)] Add support for context to DNS modules ([ludoo](https://github.com/ludoo)) <!-- 2025-10-14 16:07:30+00:00 -->
- [[#3403](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3403)] modules fixes for E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-13 16:58:52+00:00 -->
- [[#3406](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3406)] Add support for contexts to compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-13 14:54:13+00:00 -->
- [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)] Update gke-hub module to use new Policy Controller API ([juliocc](https://github.com/juliocc)) <!-- 2025-10-13 07:47:40+00:00 -->
- [[#3402](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3402)] Fix incorrect cloudservices agent email for global universe in project module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-12 11:13:50+00:00 -->
- [[#3388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3388)] Add support for context to bigquery module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-07 07:57:42+00:00 -->
- [[#3377](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3377)] feat(bigquery-dataset): add optional schema support for views ([weather2602](https://github.com/weather2602)) <!-- 2025-10-06 05:40:39+00:00 -->
- [[#3380](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3380)] Lightly refactor service agents locals in project module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-05 10:25:05+00:00 -->
- [[#3378](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3378)] Allow forcing jit service agents generation for universe in project and project factory modules ([ludoo](https://github.com/ludoo)) <!-- 2025-10-05 08:17:57+00:00 -->
- [[#3376](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3376)] Allow project id with universe prefix in project module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-04 09:57:27+00:00 -->
- [[#3375](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3375)] Fix service account module datasource when universe is set ([ludoo](https://github.com/ludoo)) <!-- 2025-10-04 08:37:29+00:00 -->
- [[#3374](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3374)] Fix admin_approval field access in VPC-SC module ([juliocc](https://github.com/juliocc)) <!-- 2025-10-03 17:10:38+00:00 -->
- [[#3372](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3372)] feat: add support for SCC Custom Security Health Analytics module in … ([vannicktrinquier](https://github.com/vannicktrinquier)) <!-- 2025-10-03 11:47:50+00:00 -->
- [[#3365](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3365)] Adding support for managed connection pooling in CloudSQL ([ramja-google](https://github.com/ramja-google)) <!-- 2025-10-03 09:32:08+00:00 -->
- [[#3369](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3369)] Make project id optional in GCS module ([ludoo](https://github.com/ludoo)) <!-- 2025-10-02 16:23:23+00:00 -->
- [[#3347](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3347)] Add support for billing export in 0-org-setup ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-10-01 10:12:45+00:00 -->
- [[#3353](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3353)] Add custom error response policy for route rules to external application load balancer module. ([patricklubach](https://github.com/patricklubach)) <!-- 2025-09-27 07:38:14+00:00 -->
- [[#3357](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3357)] Fixed small typo in project-factory module with log-buckets ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-09-27 07:21:48+00:00 -->
- [[#3354](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3354)] Expose project factory stage defaults via a YAML file ([ludoo](https://github.com/ludoo)) <!-- 2025-09-24 09:59:12+00:00 -->
- [[#3350](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3350)] Add resource_manager_tags to gke-standard-cluster, gke-autopilot-cluster and gke-nodepool ([rosmo](https://github.com/rosmo)) <!-- 2025-09-23 13:51:37+00:00 -->
- [[#3346](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3346)] Added Cloud Build v2 connection module ([apichick](https://github.com/apichick)) <!-- 2025-09-22 13:42:13+00:00 -->
- [[#3345](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3345)] Rationalize prefix handling for project factory automation resources ([ludoo](https://github.com/ludoo)) <!-- 2025-09-21 19:07:29+00:00 -->

### TOOLS

- [[#3468](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3468)] Improve linting and fix agent-engine module name ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-26 10:56:41+00:00 -->
- [[#3459](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3459)] Add yamlint step to linting workflow ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-24 11:11:17+00:00 -->
- [[#3443](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3443)] Cloud Function v1, v2 - contexts and service_account_config ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-23 13:50:17+00:00 -->
- [[#3448](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3448)] Skip IAM grants for service agents that are not created on API activation ([juliocc](https://github.com/juliocc)) <!-- 2025-10-21 14:31:33+00:00 -->
- [[#3445](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3445)] Remove Netsec Authz Service Agent ([juliocc](https://github.com/juliocc)) <!-- 2025-10-20 19:36:03+00:00 -->
- [[#3429](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3429)] Add Agent Engine module. ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-10-20 15:02:39+00:00 -->
- [[#3444](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3444)] fix Terraform version linter ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-20 11:52:11+00:00 -->
- [[#3436](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3436)] Add service agent outputs to folder and organization ([juliocc](https://github.com/juliocc)) <!-- 2025-10-17 15:23:08+00:00 -->
- [[#3407](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3407)] remove tf version from matrix, to keep workflow names stable across upgrades ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-13 15:40:52+00:00 -->
- [[#3332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3332)] Update gke-hub module to use new Policy Controller API ([juliocc](https://github.com/juliocc)) <!-- 2025-10-13 07:47:40+00:00 -->
- [[#3404](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3404)] Add tests for service agents iam_emails ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-12 13:02:13+00:00 -->

### DOCS

- [[#3456](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3456)] More knowledge -  ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-23 09:08:14+00:00 -->
- [[#3455](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3455)] Service agents cursed knowledge ([juliocc](https://github.com/juliocc)) <!-- 2025-10-23 08:02:02+00:00 -->
- [[#3446](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3446)] Cursed knowledge of CFF ([wiktorn](https://github.com/wiktorn)) <!-- 2025-10-21 15:19:23+00:00 -->
- [[#3428](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3428)] gitignore update ([juliocc](https://github.com/juliocc)) <!-- 2025-10-16 14:14:55+00:00 -->
- [[#3361](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3361)] Use pre-commit managed Python environment for pre-commit checks ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-27 07:06:30+00:00 -->

## [v45.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v45.0.0) - 2025-09-20

### FAST

- [[#3343](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3343)] Remove unused bootstrap_user variable ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-19 10:11:15+00:00 -->
- [[#3342](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3342)] Cleanup 0-org-setup cloud build org-policies ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-19 09:43:45+00:00 -->
- [[#3325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3325)] Incremental improvements to project factory and underlying modules ([ludoo](https://github.com/ludoo)) <!-- 2025-09-16 21:21:19+00:00 -->
- [[#3311](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3311)] New security stage leveraging project factory and contexts ([ludoo](https://github.com/ludoo)) <!-- 2025-09-08 16:59:16+00:00 -->

### MODULES

- [[#3325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3325)] Incremental improvements to project factory and underlying modules ([ludoo](https://github.com/ludoo)) <!-- 2025-09-16 21:21:19+00:00 -->
- [[#3311](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3311)] New security stage leveraging project factory and contexts ([ludoo](https://github.com/ludoo)) <!-- 2025-09-08 16:59:16+00:00 -->

## [v44.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v44.2.0) - 2025-09-20

### BREAKING CHANGES

- `modules/compute-vm`: the instance schedule variable has changed type. [[#3336](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3336)]
- `modules/net-lb-app-int`: resource names for new-style HTTP and HTTP proxies have changed. If you upgrade the module, please rename those resources in state via `terraform state mv`. [[#3320](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3320)]
- `modules/net-vpc`: the values of `secondary_ip_ranges` changed from a string to an object. [[#3318](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3318)]
- `modules/secret-manager`: the module interface has changed and been brought up to date with our current modules' shared interfaces; please test and refactor appropriately before using it in existing installations. This new version is **incompatible with OpenTofu** as it lacks support for write-only attributes. [[#3315](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3315)]
- `modules/secure-source-manager-instance`: Changed interface to declare private instances. [[#3310](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3310)]

### BLUEPRINTS

- [[#3335](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3335)] docs(blueprints): add deprecation notice ([kaue](https://github.com/kaue)) <!-- 2025-09-19 06:58:15+00:00 -->

### FAST

- [[#3344](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3344)] Add default values for environments in stage 2, moved to variables.tf ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-09-20 11:51:44+00:00 -->
- [[#3337](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3337)] Add default values for environments in stage 2, moved to variables.tf ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-09-19 06:38:59+00:00 -->
- [[#3338](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3338)] Add conditional grants on security to pf service account in FAST stage 0 ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-09-19 06:15:05+00:00 -->
- [[#3333](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3333)] Add conditional grants on networking to pf service account in FAST stage 0 ([fenyvesi-levi](https://github.com/fenyvesi-levi)) <!-- 2025-09-17 13:37:08+00:00 -->
- [[#3326](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3326)] Update secondary ranges syntax in network stage YAML definitions ([fenyvesi-levi](https://github.com/fenyvesi-levi)) <!-- 2025-09-16 13:57:41+00:00 -->
- [[#3322](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3322)] Added read-only providers to 0-org-setup stage, and fixed CI/CD param… ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-09-16 08:02:02+00:00 -->
- [[#3318](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3318)] Add support for VPC internal ranges to `modules/net-vpc` ([juliocc](https://github.com/juliocc)) <!-- 2025-09-11 17:42:55+00:00 -->
- [[#3317](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3317)] Add support for project templates to project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-11 07:56:01+00:00 -->
- [[#3315](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3315)] Refactor secret manager module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-10 11:47:35+00:00 -->
- [[#3305](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3305)] Improve context support in vpc-sc module and stage / new FAST stages small fixes ([ludoo](https://github.com/ludoo)) <!-- 2025-09-07 12:59:47+00:00 -->

### MODULES

- [[#3336](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3336)] Allow setting resource policies in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-18 07:13:47+00:00 -->
- [[#3331](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3331)] Add support for permissive mode to GKE cluster modules backup plans ([ludoo](https://github.com/ludoo)) <!-- 2025-09-17 07:15:20+00:00 -->
- [[#3330](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3330)] Fix alert variable notification prompts type in project module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-17 06:59:18+00:00 -->
- [[#3323](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3323)] feat: Support serverless_deployment NEG for api gateway ([joshmyers](https://github.com/joshmyers)) <!-- 2025-09-16 09:11:59+00:00 -->
- [[#3321](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3321)] Add instance access logging support to apigee module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-14 11:14:26+00:00 -->
- [[#3320](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3320)] Add http_keep_alive_timeout_sec to application load balancers ([ludoo](https://github.com/ludoo)) <!-- 2025-09-12 12:17:01+00:00 -->
- [[#3318](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3318)] Add support for VPC internal ranges to `modules/net-vpc` ([juliocc](https://github.com/juliocc)) <!-- 2025-09-11 17:42:55+00:00 -->
- [[#3317](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3317)] Add support for project templates to project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-11 07:56:01+00:00 -->
- [[#3316](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3316)] Add support for upgrade notification filters to GKE cluster modules ([ludoo](https://github.com/ludoo)) <!-- 2025-09-10 14:03:32+00:00 -->
- [[#3315](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3315)] Refactor secret manager module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-10 11:47:35+00:00 -->
- [[#3313](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3313)] Add support for startup script to compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-09 11:49:38+00:00 -->
- [[#3286](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3286)] Added support for cross-project NEGs in net-lb-app-int module ([avh01](https://github.com/avh01)) <!-- 2025-09-09 07:18:30+00:00 -->
- [[#3310](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3310)] [secure-source-manager-instance] Allow provisioning of instances with managed certificates ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-09-08 15:53:47+00:00 -->
- [[#3308](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3308)] Add validation to kms key variables ([ludoo](https://github.com/ludoo)) <!-- 2025-09-08 09:14:40+00:00 -->
- [[#3307](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3307)] Add support for context in kms module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-07 13:15:27+00:00 -->
- [[#3305](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3305)] Improve context support in vpc-sc module and stage / new FAST stages small fixes ([ludoo](https://github.com/ludoo)) <!-- 2025-09-07 12:59:47+00:00 -->

### TOOLS

- [[#3319](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3319)] Allow skipping selected tests with tofu ([ludoo](https://github.com/ludoo)) <!-- 2025-09-11 12:53:56+00:00 -->

## [v44.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v44.1.0) - 2025-09-06

### BREAKING CHANGES

- `modules/project-factory`: automation resource keys now have the `/automation` prefix added between project key and resource key, e.g. `$iam_principals:service_accounts/foo/automation/rw` [[#3303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3303)]

### FAST

- [[#3301](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3301)] Add missing outputs to new project factory module, improve context README section ([ludoo](https://github.com/ludoo)) <!-- 2025-09-05 20:21:28+00:00 -->

### MODULES

- [[#3303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3303)] New project factory improvements ([ludoo](https://github.com/ludoo)) <!-- 2025-09-06 08:01:37+00:00 -->
- [[#3301](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3301)] Add missing outputs to new project factory module, improve context README section ([ludoo](https://github.com/ludoo)) <!-- 2025-09-05 20:21:28+00:00 -->

## [v44.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v44.0.0) - 2025-09-05

### BREAKING CHANGES

This release introduces several breaking changes.

#### Blueprints

Blueprints have been deprecated. Going forward, some of the old blueprints will be refactored as either FAST project templates, or module-level recipes. Please open a feature request if there's a blueprint that you would need us to refactor.

#### Modules

- The context replacement interface has been refactored across major modules and will eventually be rolled out across all.
- The project factory module has been refactored so as to leverage the new context interface. The old project factory has been kept in this release as `project-factory-legacy` to support the corresponding FAST stage. It will be removed in the next release.

#### FAST

- The FAST bootstrap and resource manager stages have been deprecated, and replaced with a new organization setup stage. The old stages are still available in this release as `*-legacy` to support migration to the new context interface in modules. They will be removed in the next release.
- The FAST project factory stage has been refactored to leverage the new project factory module. The old version has been renamed and will be removed in the next release.

Please keep in mind that we are not supporting upgrades from legacy stages to new stages. They are possible, but require a substantial effort and custom steps that depend on each installation.

Project templates are still following the old project factory schemas, and will be updated to work with the new project factory for the next release.

### BLUEPRINTS

- [[#3255](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3255)] FAST bootstrap light, blueprints deprecation, modules context, new project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-09-02 06:38:58+00:00 -->

### FAST

- [[#3300](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3300)] Final changes to new org setup stage ([ludoo](https://github.com/ludoo)) <!-- 2025-09-05 07:39:23+00:00 -->
- [[#3299](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3299)] Rename new botstrap stage to org-setup ([ludoo](https://github.com/ludoo)) <!-- 2025-09-04 11:34:16+00:00 -->
- [[#3298](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3298)] Rename FAST stages preparing for eventual deprecation ([ludoo](https://github.com/ludoo)) <!-- 2025-09-04 06:24:11+00:00 -->
- [[#3297](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3297)] gke-hub local fix ([justkmark](https://github.com/justkmark)) <!-- 2025-09-03 11:29:27+00:00 -->
- [[#3255](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3255)] FAST bootstrap light, blueprints deprecation, modules context, new project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-09-02 06:38:58+00:00 -->

### MODULES

- [[#3298](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3298)] Rename FAST stages preparing for eventual deprecation ([ludoo](https://github.com/ludoo)) <!-- 2025-09-04 06:24:11+00:00 -->
- [[#3295](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3295)] Fix Cloud Run validation for refactored fields ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-03 11:13:15+00:00 -->
- [[#3296](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3296)] Fix E2E tests after provider upgrade to 7.0+ ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-03 10:57:26+00:00 -->
- [[#3255](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3255)] FAST bootstrap light, blueprints deprecation, modules context, new project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-09-02 06:38:58+00:00 -->

### TOOLS

- [[#3298](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3298)] Rename FAST stages preparing for eventual deprecation ([ludoo](https://github.com/ludoo)) <!-- 2025-09-04 06:24:11+00:00 -->
- [[#3255](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3255)] FAST bootstrap light, blueprints deprecation, modules context, new project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-09-02 06:38:58+00:00 -->

## [v43.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v43.0.0) - 2025-09-01

### BREAKING CHANGES

- `provider`: upgraded to version 7.0.1. See [upgrade notes](https://registry.terraform.io/providers/hashicorp/google/latest/docs/guides/version_7_upgrade) for more details. [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)]
- `modules/cloud-run-v2`: removed `depends_on` from worker pools. [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)]
- `modules/gke-hub`: binutz removed from Config Management configuration options. [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)]

### BLUEPRINTS

- [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)] Upgrade provider to version 7.0.1 ([juliocc](https://github.com/juliocc)) <!-- 2025-09-01 15:29:20+00:00 -->

### FAST

- [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)] Upgrade provider to version 7.0.1 ([juliocc](https://github.com/juliocc)) <!-- 2025-09-01 15:29:20+00:00 -->

### MODULES

- [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)] Upgrade provider to version 7.0.1 ([juliocc](https://github.com/juliocc)) <!-- 2025-09-01 15:29:20+00:00 -->

### TOOLS

- [[#3291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3291)] Upgrade provider to version 7.0.1 ([juliocc](https://github.com/juliocc)) <!-- 2025-09-01 15:29:20+00:00 -->

## [v42.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v42.1.0) - 2025-09-01

### BREAKING CHANGES

- `modules/cloud-run-v2`: dropped support for `service_account_create` for `eventarc_triggers` as it was impossible to properly manage permissions for those SA [[#3269](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3269)]
- `terraform-provider-google`:  Bump provider to 6.47.0, to allow use of `gpu_zonal_redundancy_disabled` in modules/cloud-run-v2 [[#3274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3274)]
- `modules/cloud-run-v2`: `create_job` bool was changed to `type` enum, `custom_audiences`, `eventarc_triggers`, `iap_config`, `ingress`  and `invoker_iam_disabled` were moved to `service_config`. `prefix` variable was removed. [[#3270](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3270)]

### BLUEPRINTS

- [[#3274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3274)] Add support for GPU functionality in Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-13 13:21:27+00:00 -->
- [[#3270](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3270)] Add Cloud Run Worker Pools ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-12 17:59:51+00:00 -->

### FAST

- [[#3290](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3290)] Enable ADMIN_READ audit log for sts.googleapis.com in automation (iac) project  ([ysolt](https://github.com/ysolt)) <!-- 2025-09-01 13:58:29+00:00 -->
- [[#3274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3274)] Add support for GPU functionality in Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-13 13:21:27+00:00 -->

### MODULES

- [[#3293](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3293)] fix Flexible MIG E2E test ([wiktorn](https://github.com/wiktorn)) <!-- 2025-09-01 14:14:44+00:00 -->
- [[#3292](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3292)] Fix boot disk source/params incompatibility in compute vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-09-01 12:45:43+00:00 -->
- [[#3289](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3289)] Added test for compute-vm module disks template example ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-09-01 12:28:05+00:00 -->
- [[#3281](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3281)] Instance flexibility policy added for regional MIGs ([apichick](https://github.com/apichick)) <!-- 2025-08-28 16:14:38+00:00 -->
- [[#3279](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3279)] Support different key names for service accounts in project factory IAM ([ludoo](https://github.com/ludoo)) <!-- 2025-08-20 18:45:43+00:00 -->
- [[#3277](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3277)] Provide Apache port to listen to, fixes E2E ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-18 09:52:28+00:00 -->
- [[#3276](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3276)] Add Cloud Run recipes for updating image and IAM authentication to Cloud SQL ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-14 13:42:26+00:00 -->
- [[#3275](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3275)] Provide node_pool_auto_config only when node auto provisioning is enabled for GKE standard cluster ([kumadee](https://github.com/kumadee)) <!-- 2025-08-14 12:47:07+00:00 -->
- [[#3273](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3273)] Add cross project support for backend bucket ([norbert-loderer](https://github.com/norbert-loderer)) <!-- 2025-08-14 07:08:55+00:00 -->
- [[#3269](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3269)] E2E: Align bucket location to the triggers ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-13 20:11:07+00:00 -->
- [[#3274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3274)] **incompatible change:** Add support for GPU functionality in Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-13 13:21:27+00:00 -->
- [[#3270](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3270)] **incompatible change:** Add Cloud Run Worker Pools ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-12 17:59:51+00:00 -->

### TOOLS

- [[#3274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3274)] Add support for GPU functionality in Cloud Run ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-13 13:21:27+00:00 -->

## [v42.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v42.0.0) - 2025-08-08

### BREAKING CHANGES

- modules/net-vpc: vpc_create(bool) replaced with vpc_reuse(object). Any existing code referencing net-vpc with vpc_create=false will need to change to the vpc_reuse object. [[#3205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3205)]
- modules/project: "project_attributes" parameter in var.project_reuse to "attributes" [[#3205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3205)]
- `fast/stages/0-bootstrap`: two new custom roles for KMS keys have been added: re-run stage 0 so that they are available to the resman stage, where they are required. [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)]

### BLUEPRINTS

- [[#3205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3205)] Standardise reuse variable from project module and implement for net-vpc ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-07-02 23:12:05+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->

### FAST

- [[#3265](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3265)] fix: Multi-tenant parameters from upstream bootstrap ([williamsmt](https://github.com/williamsmt)) <!-- 2025-08-08 06:35:33+00:00 -->
- [[#3227](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3227)] Improve and fix DAG variable retrieve method in FAST Data Platform ([lcaggio](https://github.com/lcaggio)) <!-- 2025-07-10 08:21:11+00:00 -->
- [[#3211](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3211)] Add Data Product Reference Example to FAST Data Platform Stage ([jayBana](https://github.com/jayBana)) <!-- 2025-07-09 08:53:50+00:00 -->
- [[#3226](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3226)] Support IAM tag factory context expansion in organization / project modules and FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2025-07-09 07:04:17+00:00 -->
- [[#3219](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3219)] Allowing multiple on-prem domains ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-07-09 06:56:40+00:00 -->
- [[#3205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3205)] Standardise reuse variable from project module and implement for net-vpc ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-07-02 23:12:05+00:00 -->
- [[#3207](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3207)] Update default FAST org policies ([juliocc](https://github.com/juliocc)) <!-- 2025-07-02 13:53:58+00:00 -->
- [[#3199](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3199)] Rename workflows config variable introduced in #3198 ([ludoo](https://github.com/ludoo)) <!-- 2025-06-28 08:57:56+00:00 -->
- [[#3198](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3198)] Support user-defined tfvar files in resman CI/CD definitions ([ludoo](https://github.com/ludoo)) <!-- 2025-06-27 14:58:54+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3190](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3190)] Added option for tag factory in resman ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 21:31:52+00:00 -->
- [[#3185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3185)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 08:00:01+00:00 -->
- [[#3183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3183)] Revert "Bypass accounts.google.com in FAST DNS policy rules" ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:19:43+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3160)] Add notebooks, appengine and appspot to dns policy routing in FAST networking stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-13 14:46:44+00:00 -->
- [[#3162](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3162)] Improve and document org policy tags use in FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2025-06-13 13:57:48+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)] Fix IAM delegation for project factory on security KMS keys ([ludoo](https://github.com/ludoo)) <!-- 2025-06-10 10:56:30+00:00 -->

### MODULES

- [[#3246](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3246)] feat: Add Service Agent substitution for Buckets and `iam_by_principal` in `project-factory` ([V0idC0de](https://github.com/V0idC0de)) <!-- 2025-07-29 08:26:49+00:00 -->
- [[#3237](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3237)] Fixes force_destroy for project factory buckets ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-07-16 15:57:57+00:00 -->
- [[#3233](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3233)] Allow setting default/override for project factory buckets force_destroy attribute ([ludoo](https://github.com/ludoo)) <!-- 2025-07-11 16:47:26+00:00 -->
- [[#3226](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3226)] Support IAM tag factory context expansion in organization / project modules and FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2025-07-09 07:04:17+00:00 -->
- [[#3205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3205)] Standardise reuse variable from project module and implement for net-vpc ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-07-02 23:12:05+00:00 -->
- [[#3199](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3199)] Rename workflows config variable introduced in #3198 ([ludoo](https://github.com/ludoo)) <!-- 2025-06-28 08:57:56+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3178](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3178)] Added tag factory option for organization module ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 06:24:43+00:00 -->
- [[#3181](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3181)] Support new style service account principalsets in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:10:21+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3106](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3106)] Revert "Make automation project in project factory module optional" ([ludoo](https://github.com/ludoo)) <!-- 2025-05-21 13:01:40+00:00 -->

### TOOLS

- [[#3207](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3207)] Update default FAST org policies ([juliocc](https://github.com/juliocc)) <!-- 2025-07-02 13:53:58+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3160)] Add notebooks, appengine and appspot to dns policy routing in FAST networking stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-13 14:46:44+00:00 -->

## [v41.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v41.1.0) - 2025-08-08

### BLUEPRINTS

- [[#3248](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3248)] Bump form-data from 2.5.1 to 2.5.5 in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-07-22 06:45:34+00:00 -->
- [[#3244](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3244)] Bump brace-expansion from 1.1.11 to 1.1.12 in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-07-19 06:47:53+00:00 -->
- [[#3243](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3243)] Bump golang.org/x/oauth2 from 0.7.0 to 0.27.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-07-19 06:31:40+00:00 -->
- [[#3216](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3216)] Add IP filtering support to `modules/gcs` ([juliocc](https://github.com/juliocc)) <!-- 2025-07-04 18:57:32+00:00 -->

### FAST

- [[#3262](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3262)] Fixing merge artifact in fast/stages/2-networking-b-nva/README.md ([Sacha-Guyot-01](https://github.com/Sacha-Guyot-01)) <!-- 2025-08-06 12:49:49+00:00 -->
- [[#3259](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3259)] Migrated VPN alerting rules from MQL to PromQL ([SamuPert](https://github.com/SamuPert)) <!-- 2025-08-05 15:07:25+00:00 -->
- [[#3258](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3258)] Fixed schema pattern for iam_bindings_additive roles in project factory ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-08-01 06:48:04+00:00 -->
- [[#3130](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3130)] Conditionally creates billing sink if the billing account is of type resource ([Ali-Aburub](https://github.com/Ali-Aburub)) <!-- 2025-07-21 15:09:37+00:00 -->
- [[#3216](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3216)] Add IP filtering support to `modules/gcs` ([juliocc](https://github.com/juliocc)) <!-- 2025-07-04 18:57:32+00:00 -->

### MODULES

- [[#3254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3254)] Fix E2E: Disable E2E for dataproc on GKE ([wiktorn](https://github.com/wiktorn)) <!-- 2025-08-03 13:15:32+00:00 -->
- [[#3257](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3257)] feat: add GCS bucket trigger support for Cloud Run services ([MuhammadElsaeed](https://github.com/MuhammadElsaeed)) <!-- 2025-08-01 16:41:49+00:00 -->
- [[#3258](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3258)] Fixed schema pattern for iam_bindings_additive roles in project factory ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-08-01 06:48:04+00:00 -->
- [[#3249](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3249)] Feat: Add branch protection object to the repositories variable ([Ali-Aburub](https://github.com/Ali-Aburub)) <!-- 2025-07-30 07:51:34+00:00 -->
- [[#3252](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3252)] E2E fixes: load balancer and dataproc ([wiktorn](https://github.com/wiktorn)) <!-- 2025-07-29 14:30:44+00:00 -->
- [[#3251](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3251)] Support `display_name` for workstation configurations ([kunzese](https://github.com/kunzese)) <!-- 2025-07-28 11:00:20+00:00 -->
- [[#3215](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3215)] Add support for cross project NEGs ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-07-28 08:27:55+00:00 -->
- [[#3245](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3245)] Added "client_version" and "client" to ignore_changes in cloud-run-v2… ([fenyvesi-levi](https://github.com/fenyvesi-levi)) <!-- 2025-07-25 16:39:43+00:00 -->
- [[#3250](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3250)] feat(gke-nodepool): add missing options in the `kubelet_config` ([NitriKx](https://github.com/NitriKx)) <!-- 2025-07-25 16:23:48+00:00 -->
- [[#3242](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3242)] Add support for quotas to project-factory module ([kovagoadam](https://github.com/kovagoadam)) <!-- 2025-07-18 11:58:29+00:00 -->
- [[#3223](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3223)] Allow custom names and descriptions for load balancer components ([AyushGupta1-2-3](https://github.com/AyushGupta1-2-3)) <!-- 2025-07-18 06:09:50+00:00 -->
- [[#3241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3241)] Fix collision in CMEK service agent bindings ([juliocc](https://github.com/juliocc)) <!-- 2025-07-17 12:54:17+00:00 -->
- [[#3239](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3239)] Add support for cloudsql regional replicas ([eeila](https://github.com/eeila)) <!-- 2025-07-17 12:27:07+00:00 -->
- [[#3232](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3232)] Net firewall policy module documentation improvements ([la-luce](https://github.com/la-luce)) <!-- 2025-07-17 08:32:25+00:00 -->
- [[#3238](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3238)] Add force destroy option to buckets in project factory module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-07-16 16:18:20+00:00 -->
- [[#3218](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3218)] Fixed gke-hub module to support regional deployment ([Art1k](https://github.com/Art1k)) <!-- 2025-07-15 12:20:36+00:00 -->
- [[#3224](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3224)] Support regional instance templates in compute-vm module outputs ([javiroger](https://github.com/javiroger)) <!-- 2025-07-08 15:10:54+00:00 -->
- [[#3220](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3220)] Add `tag_bindings` to Artifact Registry and Secret Manager modules. ([juliocc](https://github.com/juliocc)) <!-- 2025-07-07 16:21:55+00:00 -->
- [[#3206](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3206)] Adding Regional Internet NEGs support ([Art1k](https://github.com/Art1k)) <!-- 2025-07-05 15:50:55+00:00 -->
- [[#3216](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3216)] Add IP filtering support to `modules/gcs` ([juliocc](https://github.com/juliocc)) <!-- 2025-07-04 18:57:32+00:00 -->
- [[#3214](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3214)] Changed psc address to be optional ([apichick](https://github.com/apichick)) <!-- 2025-07-04 12:13:47+00:00 -->
- [[#3213](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3213)] Fix network tier in project module when reusing an existing project ([apichick](https://github.com/apichick)) <!-- 2025-07-03 12:57:04+00:00 -->
- [[#3210](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3210)] Fix service agent substitutions in project factory additive bindings ([V0idC0de](https://github.com/V0idC0de)) <!-- 2025-07-02 16:14:17+00:00 -->

### TOOLS

- [[#3216](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3216)] Add IP filtering support to `modules/gcs` ([juliocc](https://github.com/juliocc)) <!-- 2025-07-04 18:57:32+00:00 -->

## [v41.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v41.0.0) - 2025-06-29

### BREAKING CHANGES

- `fast/stages/0-bootstrap`: two new custom roles for KMS keys have been added: re-run stage 0 so that they are available to the resman stage, where they are required. [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)]

### BLUEPRINTS

- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->

### FAST

- [[#3199](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3199)] Rename workflows config variable introduced in #3198 ([ludoo](https://github.com/ludoo)) <!-- 2025-06-28 08:57:56+00:00 -->
- [[#3198](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3198)] Support user-defined tfvar files in resman CI/CD definitions ([ludoo](https://github.com/ludoo)) <!-- 2025-06-27 14:58:54+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3190](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3190)] Added option for tag factory in resman ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 21:31:52+00:00 -->
- [[#3185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3185)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 08:00:01+00:00 -->
- [[#3183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3183)] Revert "Bypass accounts.google.com in FAST DNS policy rules" ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:19:43+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3160)] Add notebooks, appengine and appspot to dns policy routing in FAST networking stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-13 14:46:44+00:00 -->
- [[#3162](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3162)] Improve and document org policy tags use in FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2025-06-13 13:57:48+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)] Fix IAM delegation for project factory on security KMS keys ([ludoo](https://github.com/ludoo)) <!-- 2025-06-10 10:56:30+00:00 -->

### MODULES

- [[#3199](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3199)] Rename workflows config variable introduced in #3198 ([ludoo](https://github.com/ludoo)) <!-- 2025-06-28 08:57:56+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3178](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3178)] Added tag factory option for organization module ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 06:24:43+00:00 -->
- [[#3181](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3181)] Support new style service account principalsets in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:10:21+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3106](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3106)] Revert "Make automation project in project factory module optional" ([ludoo](https://github.com/ludoo)) <!-- 2025-05-21 13:01:40+00:00 -->

### TOOLS

- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3160)] Add notebooks, appengine and appspot to dns policy routing in FAST networking stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-13 14:46:44+00:00 -->

## [v40.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v40.2.0) - 2025-06-29

### BREAKING CHANGES

- `modules/ai-applications`: renamed `agentspace` module to `ai-applications` [[#3184](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3184)]
- `fast/stages/0-bootstrap`: two new custom roles for KMS keys have been added: re-run stage 0 so that they are available to the resman stage, where they are required. [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)]
- `modules/gke-nodepool`: renamed variable `network_config.additional_pod_network_config` to `network_config.additional_pod_network_configs` [[#3134](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3134)]

### BLUEPRINTS

- [[#3201](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3201)] Update service-agents.yaml ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 17:59:06+00:00 -->
- [[#3200](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3200)] Remove blueprint metadata validation ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 17:06:11+00:00 -->
- [[#3120](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3120)] Bump Terraform to 1.11 ([juliocc](https://github.com/juliocc)) <!-- 2025-05-29 09:11:39+00:00 -->
- [[#3114](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3114)] Allow creation of regional templates in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-27 12:18:40+00:00 -->

### FAST

- [[#3199](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3199)] Rename workflows config variable introduced in #3198 ([ludoo](https://github.com/ludoo)) <!-- 2025-06-28 08:57:56+00:00 -->
- [[#3198](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3198)] Support user-defined tfvar files in resman CI/CD definitions ([ludoo](https://github.com/ludoo)) <!-- 2025-06-27 14:58:54+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3193](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3193)] Only consider active projects to default VPC SC perimeter ([juliocc](https://github.com/juliocc)) <!-- 2025-06-25 16:01:01+00:00 -->
- [[#3190](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3190)] Added option for tag factory in resman ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 21:31:52+00:00 -->
- [[#3180](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3180)] Fixed hard-coded resource management tags (!var.tag_names) ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-20 09:50:58+00:00 -->
- [[#3187](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3187)] Clean fast 2 security from vpcsc ([aumohr](https://github.com/aumohr)) <!-- 2025-06-20 09:22:22+00:00 -->
- [[#3185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3185)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 08:00:01+00:00 -->
- [[#3183](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3183)] Revert "Bypass accounts.google.com in FAST DNS policy rules" ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:19:43+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3174](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3174)] Fixed option to set descriptions for environment tag values ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-19 07:00:17+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3160](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3160)] Add notebooks, appengine and appspot to dns policy routing in FAST networking stage ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-13 14:46:44+00:00 -->
- [[#3162](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3162)] Improve and document org policy tags use in FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2025-06-13 13:57:48+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3147](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3147)] Fix IAM delegation for project factory on security KMS keys ([ludoo](https://github.com/ludoo)) <!-- 2025-06-10 10:56:30+00:00 -->
- [[#3146](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3146)] Bump requests from 2.32.2 to 2.32.4 in /fast/project-templates/secops-anonymization-pipeline/source ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-06-10 08:51:36+00:00 -->
- [[#3145](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3145)] Add KMS keys interpolation to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-10 08:24:25+00:00 -->
- [[#3134](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3134)] fix additional pod networks config creation in GKE node pool ([jacek-jablonski](https://github.com/jacek-jablonski)) <!-- 2025-06-05 11:41:51+00:00 -->
- [[#3126](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3126)] Allow multiple types in JSON schema docs tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-31 09:58:20+00:00 -->
- [[#3120](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3120)] Bump Terraform to 1.11 ([juliocc](https://github.com/juliocc)) <!-- 2025-05-29 09:11:39+00:00 -->
- [[#3114](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3114)] Allow creation of regional templates in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-27 12:18:40+00:00 -->
- [[#3112](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3112)] Add support for service agent expansion to project factory IAM ([ludoo](https://github.com/ludoo)) <!-- 2025-05-24 10:33:20+00:00 -->

### MODULES

- [[#3201](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3201)] Update service-agents.yaml ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 17:59:06+00:00 -->
- [[#3202](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3202)] Fix ai-applications provider_meta ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 17:44:05+00:00 -->
- [[#3197](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3197)] Create (or import) subnets with empty description ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-28 02:15:05+00:00 -->
- [[#3196](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3196)] Added node_pool_auto_config to GKE cluster ([apichick](https://github.com/apichick)) <!-- 2025-06-26 18:26:09+00:00 -->
- [[#3195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3195)] Add default route action to internal app lb path matcher ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-06-26 12:21:32+00:00 -->
- [[#3192](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3192)] Added option to set force_destroy on pf buckets ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-25 23:20:41+00:00 -->
- [[#3191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3191)] fix failing E2E test for net-vpc ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-24 11:20:53+00:00 -->
- [[#3178](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3178)] Added tag factory option for organization module ([lnesteroff](https://github.com/lnesteroff)) <!-- 2025-06-23 06:24:43+00:00 -->
- [[#3189](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3189)] [module/ai-applications] fix module for unexpected updates from APIs ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-06-22 20:59:16+00:00 -->
- [[#3169](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3169)] Addition of Cloud Deploy Module ([vineeteldochan](https://github.com/vineeteldochan)) <!-- 2025-06-22 18:39:14+00:00 -->
- [[#3177](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3177)] Add support for IPv6 only subnets and IP collections ([cmm-cisco](https://github.com/cmm-cisco)) <!-- 2025-06-20 16:22:09+00:00 -->
- [[#3184](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3184)] Rename agentspace module to ai-applications ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-06-20 07:53:18+00:00 -->
- [[#3181](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3181)] Support new style service account principalsets in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 06:10:21+00:00 -->
- [[#3179](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3179)] Bypass accounts.google.com in FAST DNS policy rules ([ludoo](https://github.com/ludoo)) <!-- 2025-06-20 05:55:50+00:00 -->
- [[#3170](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3170)] Add new Agentspace module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-06-19 09:36:28+00:00 -->
- [[#3172](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3172)] feat: Update session affinity validation for ALB ([williamsmt](https://github.com/williamsmt)) <!-- 2025-06-18 13:38:35+00:00 -->
- [[#3165](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3165)] Cloud run direct iap ([msikora-rtb](https://github.com/msikora-rtb)) <!-- 2025-06-18 10:28:54+00:00 -->
- [[#3149](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3149)] Add support for DNS zones to Apigee module ([apichick](https://github.com/apichick)) <!-- 2025-06-18 08:44:00+00:00 -->
- [[#3161](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3161)] feat: ignores labels added by gh action in unmanaged cloud run service / job ([msikora-rtb](https://github.com/msikora-rtb)) <!-- 2025-06-16 08:09:14+00:00 -->
- [[#3163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3163)] Allow custom roles in context, add support for shared VPC IAM to project and project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-15 08:01:22+00:00 -->
- [[#3156](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3156)] Allow to directly specify service agents for CMEK in project module (Composer v2 support) ([jnahelou](https://github.com/jnahelou)) <!-- 2025-06-12 18:27:41+00:00 -->
- [[#3157](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3157)] Fixed problem with backend preference, changed it to boolean. Backend… ([apichick](https://github.com/apichick)) <!-- 2025-06-12 05:40:39+00:00 -->
- [[#3154](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3154)] Allow configuring project key format in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-11 11:18:03+00:00 -->
- [[#3153](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3153)] Bring back master ipv4 cidr block ([jacklever-hub24](https://github.com/jacklever-hub24)) <!-- 2025-06-11 09:51:47+00:00 -->
- [[#3140](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3140)] Added recipe for Apigee X with SWP ([apichick](https://github.com/apichick)) <!-- 2025-06-11 05:40:17+00:00 -->
- [[#3150](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3150)] Added default compute network tier to project module ([apichick](https://github.com/apichick)) <!-- 2025-06-10 21:44:39+00:00 -->
- [[#3151](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3151)] Added network tier to network interfaces in compute-vm module ([apichick](https://github.com/apichick)) <!-- 2025-06-10 21:26:44+00:00 -->
- [[#3145](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3145)] Add KMS keys interpolation to project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-06-10 08:24:25+00:00 -->
- [[#3139](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3139)] Added backend preference to global application load balancers ([apichick](https://github.com/apichick)) <!-- 2025-06-10 06:49:47+00:00 -->
- [[#3144](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3144)] Fix #3142 ([juliocc](https://github.com/juliocc)) <!-- 2025-06-10 06:08:44+00:00 -->
- [[#3143](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3143)] Fixed mistake in net-vpn-ha module docs ([apichick](https://github.com/apichick)) <!-- 2025-06-09 19:45:18+00:00 -->
- [[#3141](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3141)] Improve SWP transparent gateway example ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-09 07:43:23+00:00 -->
- [[#3129](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3129)] Cloud Run with IAP recipe ([apichick](https://github.com/apichick)) <!-- 2025-06-08 12:51:09+00:00 -->
- [[#3137](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3137)] Return instance ID not IP address ([kkrtbhouse](https://github.com/kkrtbhouse)) <!-- 2025-06-06 11:21:34+00:00 -->
- [[#3135](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3135)] CloudSQL - Create password resource only when needed ([wiktorn](https://github.com/wiktorn)) <!-- 2025-06-05 14:28:58+00:00 -->
- [[#3134](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3134)] fix additional pod networks config creation in GKE node pool ([jacek-jablonski](https://github.com/jacek-jablonski)) <!-- 2025-06-05 11:41:51+00:00 -->
- [[#3133](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3133)] Add explicit errors when VPC-SC perimeters reference undefined directional policies ([juliocc](https://github.com/juliocc)) <!-- 2025-06-04 18:50:33+00:00 -->
- [[#3128](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3128)] Added multi-region API Gateway recipe, that was removed by accident ([apichick](https://github.com/apichick)) <!-- 2025-06-01 11:26:16+00:00 -->
- [[#3127](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3127)] Interpolate egress_to resources in enforced perimeter config ([juliocc](https://github.com/juliocc)) <!-- 2025-05-31 16:11:07+00:00 -->
- [[#3126](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3126)] Allow multiple types in JSON schema docs tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-31 09:58:20+00:00 -->
- [[#3125](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3125)] Document x-referencing HCs in net-lb-int ([sruffilli](https://github.com/sruffilli)) <!-- 2025-05-30 16:34:30+00:00 -->
- [[#3124](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3124)] Allow explicit definition of automation prefix in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-05-30 12:30:54+00:00 -->
- [[#3119](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3119)] Expose private_endpoint_enforcement_enabled in gke modules ([juliocc](https://github.com/juliocc)) <!-- 2025-05-29 10:33:03+00:00 -->
- [[#3120](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3120)] Bump Terraform to 1.11 ([juliocc](https://github.com/juliocc)) <!-- 2025-05-29 09:11:39+00:00 -->
- [[#3083](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3083)] Remove default values for access_config.ip_config for gke cluster modules ([jaiakt](https://github.com/jaiakt)) <!-- 2025-05-28 20:07:36+00:00 -->
- [[#3117](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3117)] adds revision label ([msikora-rtb](https://github.com/msikora-rtb)) <!-- 2025-05-28 16:32:06+00:00 -->
- [[#3116](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3116)] Add support for binary authorization policy to cloud function v2 module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-28 15:01:43+00:00 -->
- [[#3114](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3114)] Allow creation of regional templates in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-27 12:18:40+00:00 -->
- [[#3113](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3113)] Allow creating disks with no name in compute-vm ([ludoo](https://github.com/ludoo)) <!-- 2025-05-27 07:19:13+00:00 -->
- [[#3112](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3112)] Add support for service agent expansion to project factory IAM ([ludoo](https://github.com/ludoo)) <!-- 2025-05-24 10:33:20+00:00 -->
- [[#3105](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3105)] Add option to specify any port on https protocol ([Stepanenko-Alexey](https://github.com/Stepanenko-Alexey)) <!-- 2025-05-24 06:31:18+00:00 -->
- [[#3110](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3110)] Support iam_sa_roles in project factory service accounts ([ludoo](https://github.com/ludoo)) <!-- 2025-05-22 08:22:32+00:00 -->

### TOOLS

- [[#3203](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3203)] Add PEP 723 dependencies to tfdoc.py, versions.py and build_service_agents.py ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 18:48:07+00:00 -->
- [[#3200](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3200)] Remove blueprint metadata validation ([juliocc](https://github.com/juliocc)) <!-- 2025-06-28 17:06:11+00:00 -->
- [[#3126](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3126)] Allow multiple types in JSON schema docs tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-31 09:58:20+00:00 -->
- [[#3120](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3120)] Bump Terraform to 1.11 ([juliocc](https://github.com/juliocc)) <!-- 2025-05-29 09:11:39+00:00 -->

## [v40.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v40.1.0) - 2025-05-21

### BLUEPRINTS

- [[#3107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3107)] Add fast_version.txt to FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2025-05-21 13:10:58+00:00 -->

### FAST

- [[#3108](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3108)] Add version tracking files to FAST ([ludoo](https://github.com/ludoo)) <!-- 2025-05-21 14:14:06+00:00 -->
- [[#3107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3107)] Add fast_version.txt to FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2025-05-21 13:10:58+00:00 -->

### MODULES

- [[#3107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3107)] Add fast_version.txt to FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2025-05-21 13:10:58+00:00 -->

### TOOLS

- [[#3107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3107)] Add fast_version.txt to FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2025-05-21 13:10:58+00:00 -->

## [v40.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v40.0.0) - 2025-05-21

### BREAKING CHANGES

- `fast/stages/0-boostrap`: the default set of organization policies now prevents the creation of bridge perimeters. [[#3098](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3098)]
- `modules/vpc-sc`: perimeter bridge are no longer supported. Please migrate to directional policies (ingress/egress rules) for more granular and secure perimeter configurations.
`modules/vpc-sc`: `service_perimeters_regular` renamed to `perimeters` [[#3062](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3062)]

### BLUEPRINTS

- [[#3062](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3062)] VPC SC module refactor ([juliocc](https://github.com/juliocc)) <!-- 2025-05-09 12:37:03+00:00 -->
- [[#3066](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3066)] New FAST data platform ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 21:21:38+00:00 -->

### FAST

- [[#3074](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3074)] Improves fast/data-platform-ng README for clarity ([jayBana](https://github.com/jayBana)) <!-- 2025-05-21 07:30:25+00:00 -->
- [[#3098](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3098)] Disable creation of bridge perimeters ([juliocc](https://github.com/juliocc)) <!-- 2025-05-20 07:13:27+00:00 -->
- [[#3093](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3093)] Add support for additive perimeter resources to vpc-sc module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-19 09:05:06+00:00 -->
- [[#3090](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3090)] Relax WIF org policy in IaC project ([ludoo](https://github.com/ludoo)) <!-- 2025-05-16 07:31:22+00:00 -->
- [[#3089](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3089)] Fix permadiff in FAST bootstrap IAM ([ludoo](https://github.com/ludoo)) <!-- 2025-05-16 07:10:39+00:00 -->
- [[#3080](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3080)] Map secops group to security by default ([juliocc](https://github.com/juliocc)) <!-- 2025-05-12 11:16:46+00:00 -->
- [[#3062](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3062)] VPC SC module refactor ([juliocc](https://github.com/juliocc)) <!-- 2025-05-09 12:37:03+00:00 -->
- [[#3075](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3075)] Fix no VPC composer scenario and roles ([lcaggio](https://github.com/lcaggio)) <!-- 2025-05-09 08:49:45+00:00 -->
- [[#3070](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3070)] JSON schema documentation tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-06 06:17:47+00:00 -->
- [[#3066](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3066)] New FAST data platform ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 21:21:38+00:00 -->

### MODULES

- [[#3100](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3100)] Project Factory: fix reference to automation SAs in IAM block for service accounts ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-05-20 12:01:50+00:00 -->
- [[#3091](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3091)] Make automation project in project factory module optional ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-05-20 06:19:58+00:00 -->
- [[#3094](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3094)] Enable context replacements for IAM principals in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-19 11:57:26+00:00 -->
- [[#3093](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3093)] Add support for additive perimeter resources to vpc-sc module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-19 09:05:06+00:00 -->
- [[#3089](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3089)] Fix permadiff in FAST bootstrap IAM ([ludoo](https://github.com/ludoo)) <!-- 2025-05-16 07:10:39+00:00 -->
- [[#3062](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3062)] VPC SC module refactor ([juliocc](https://github.com/juliocc)) <!-- 2025-05-09 12:37:03+00:00 -->
- [[#3070](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3070)] JSON schema documentation tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-06 06:17:47+00:00 -->
- [[#3066](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3066)] New FAST data platform ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 21:21:38+00:00 -->
- [[#3051](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3051)] Add ability to reuse existing projects in project factory ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-04-21 08:57:53+00:00 -->

### TOOLS

- [[#3070](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3070)] JSON schema documentation tool ([ludoo](https://github.com/ludoo)) <!-- 2025-05-06 06:17:47+00:00 -->

## [v39.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v39.2.0) - 2025-05-21

### FAST

- [[#3088](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3088)] Add GitLab SaaS support in fast/extras/0-cicd-gitlab ([Alhossril](https://github.com/Alhossril)) <!-- 2025-05-18 08:32:40+00:00 -->
- [[#2944](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2944)] fix: remove file starting by 1 and 2 to avoid copying 1-resman-provid… ([Alhossril](https://github.com/Alhossril)) <!-- 2025-05-18 07:14:29+00:00 -->

### MODULES

- [[#3103](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3103)] Added auto-provisioning-locations to gke-cluster-standard module ([apichick](https://github.com/apichick)) <!-- 2025-05-20 15:42:03+00:00 -->
- [[#3102](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3102)] feat: enables blue-green upgrades ([msikora-rtb](https://github.com/msikora-rtb)) <!-- 2025-05-20 14:43:04+00:00 -->
- [[#3101](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3101)] Backup enablement for CloudSQL instance should be only based on user provided settings ([apichick](https://github.com/apichick)) <!-- 2025-05-20 11:24:18+00:00 -->
- [[#3099](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3099)] Fix net vpc firewall module schema ([ludoo](https://github.com/ludoo)) <!-- 2025-05-20 08:59:35+00:00 -->
- [[#3096](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3096)] Enable multi-network GKE ([msikora-rtb](https://github.com/msikora-rtb)) <!-- 2025-05-19 16:43:59+00:00 -->
- [[#3092](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3092)] feat(gke): add kubelet_readonly_port_enabled ([6uellerBpanda](https://github.com/6uellerBpanda)) <!-- 2025-05-19 09:07:15+00:00 -->
- [[#3086](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3086)] bug: mark policy_controller as optional ([FalconerTC](https://github.com/FalconerTC)) <!-- 2025-05-15 16:16:13+00:00 -->
- [[#3077](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3077)] Add ability to optionally update Cloud Run job containers outside Terraform ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-05-10 13:36:34+00:00 -->
- [[#3061](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3061)] AlloyDB read poll support and various usability fixes ([viliampucik](https://github.com/viliampucik)) <!-- 2025-05-09 11:03:58+00:00 -->
- [[#3071](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3071)] [cloud-run-v2] Add ability to deploy OpenTelemetry Collector sidecar ([charles-salmon](https://github.com/charles-salmon)) <!-- 2025-05-08 09:05:59+00:00 -->
- [[#3073](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3073)] Added versions.tf to net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2025-05-08 08:40:45+00:00 -->

## [v39.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v39.1.0) - 2025-05-05

### BLUEPRINTS

- [[#3068](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3068)] vertex-mlops: fix permadiff after apply ([wiktorn](https://github.com/wiktorn)) <!-- 2025-05-04 14:46:39+00:00 -->
- [[#3063](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3063)] Enable repd tag bindings in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 09:29:08+00:00 -->

### FAST

- [[#3063](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3063)] Enable repd tag bindings in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 09:29:08+00:00 -->
- [[#3052](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3052)] Updated network config variables in GKE node pool ([apichick](https://github.com/apichick)) <!-- 2025-04-21 18:44:40+00:00 -->
- [[#3050](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3050)] New Dataplex Aspect Types module ([ludoo](https://github.com/ludoo)) <!-- 2025-04-20 09:25:13+00:00 -->

### MODULES

- [[#3069](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3069)] [cloudsql-instance] Add cloudsql_iam_authentication flag to fix example in readme ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-05-05 06:50:32+00:00 -->
- [[#3067](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3067)] fix reference to boot disk in snapshots when using independent disks ([wiktorn](https://github.com/wiktorn)) <!-- 2025-05-03 12:21:38+00:00 -->
- [[#3063](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3063)] Enable repd tag bindings in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 09:29:08+00:00 -->
- [[#3060](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3060)] Add deletion_policy to project-factory module ([tyler-sommer](https://github.com/tyler-sommer)) <!-- 2025-04-30 16:10:12+00:00 -->
- [[#3059](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3059)] Better cert manager module examples ([ludoo](https://github.com/ludoo)) <!-- 2025-04-29 12:12:40+00:00 -->
- [[#3057](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3057)] [cloud-run-v2] Add ability to control code deployments outside Terraform ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-04-29 08:32:58+00:00 -->
- [[#3056](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3056)] Default vulnerability scanning to null in ar module ([ludoo](https://github.com/ludoo)) <!-- 2025-04-29 07:54:20+00:00 -->
- [[#3054](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3054)] New Managed Kafka module ([juliocc](https://github.com/juliocc)) <!-- 2025-04-24 06:52:03+00:00 -->
- [[#3053](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3053)] Rename Dataplex Aspects module to Dataplex Aspect Types ([ludoo](https://github.com/ludoo)) <!-- 2025-04-22 13:06:40+00:00 -->
- [[#3052](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3052)] Updated network config variables in GKE node pool ([apichick](https://github.com/apichick)) <!-- 2025-04-21 18:44:40+00:00 -->
- [[#3049](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3049)] [#3048] Fix serverless NEG example in net-lb-app-ext ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-04-20 19:17:16+00:00 -->
- [[#3050](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3050)] New Dataplex Aspect Types module ([ludoo](https://github.com/ludoo)) <!-- 2025-04-20 09:25:13+00:00 -->

### TOOLS

- [[#3063](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3063)] Enable repd tag bindings in compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-05-03 09:29:08+00:00 -->

## [v39.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v39.0.0) - 2025-04-18

### UPDATING FAST

- the `1-resman` stage has a new stage 2 definition for secops that depends on a previously not needed group; create the group or edit the groups variable in stage 0 and apply if you need the secops stage, delete the secops stage definition if you don't
- the `1-vpcsc` stage has a moved file to help you transition resources to a new internal naming scheme
- the `2-project-factory` stage is changing internal project keys following the changes to the underlying project factory module; you need to manually move (or re-import) all stage resources and tere's no sane way for us to provide you with pre-made move definitions; to buy time, you can change the source of the only module in the stage to point the previous version's `project-factory` module

### BREAKING CHANGES

- `fast/stages/2-project-factory`: project keys now contain the relative path prefix. [[#3030](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3030)]
- `modules/project-factory`: project keys now contain the relative path prefix. [[#3030](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3030)]
- `fast/stages/1-vpcsc`: the `perimeters` variable now matches the type of the variable `service_perimeters_regular` in `modules/vpc-sc`. To migrate, remove the `dry_run` field and use the `use_explicit_dry_run_spec`, `spec`, and `status` fields [[#2928](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2928)]

### BLUEPRINTS

- [[#3046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3046)] Fix automation object names in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-18 13:42:45+00:00 -->
- [[#3022](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3022)] Replace all instances of stackdriver.googleapis.com with log+mon ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-11 12:04:50+00:00 -->

### FAST

- [[#3038](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3038)] 2-secops stage ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-04-18 13:57:29+00:00 -->
- [[#3046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3046)] Fix automation object names in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-18 13:42:45+00:00 -->
- [[#3042](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3042)] Rename stage_config output/variables to stage_configs ([ludoo](https://github.com/ludoo)) <!-- 2025-04-16 09:34:01+00:00 -->
- [[#3036](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3036)] PF SA fix for budget alert ([karpok78](https://github.com/karpok78)) <!-- 2025-04-13 13:14:32+00:00 -->
- [[#3032](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3032)] Update CICD section of 0-bootstrap. Fixes #2930 ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-12 07:45:59+00:00 -->
- [[#3028](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3028)] add tag binding for stage folder config ([sepehrjavid](https://github.com/sepehrjavid)) <!-- 2025-04-11 15:34:47+00:00 -->
- [[#3026](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3026)] Add FAST to Python linting check ([ludoo](https://github.com/ludoo)) <!-- 2025-04-11 14:48:18+00:00 -->
- [[#3022](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3022)] Replace all instances of stackdriver.googleapis.com with log+mon ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-11 12:04:50+00:00 -->
- [[#3021](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3021)] Allow configuring dns zone names in FAST networking stages ([ludoo](https://github.com/ludoo)) <!-- 2025-04-09 16:53:20+00:00 -->
- [[#3017](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3017)] Restrict HMAC keys in FAST ([juliocc](https://github.com/juliocc)) <!-- 2025-04-08 13:43:26+00:00 -->
- [[#3015](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3015)] feat: Add Okta identity provider definition ([williamsmt](https://github.com/williamsmt)) <!-- 2025-04-08 12:48:07+00:00 -->
- [[#3014](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3014)] Properly support org policy tags in resman/project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-08 12:24:47+00:00 -->
- [[#3010](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3010)] Add trusted images projects ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-06 10:49:16+00:00 -->
- [[#3009](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3009)] Allow configuring base set of restricted services in vpc-sc stage ([ludoo](https://github.com/ludoo)) <!-- 2025-04-04 12:04:15+00:00 -->
- [[#3007](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3007)] Implement support for VPC-SC perimeter membership from project factory  ([ludoo](https://github.com/ludoo)) <!-- 2025-04-04 11:45:23+00:00 -->
- [[#3005](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3005)] Fix stage-3 CICD SA access ([c-jason-kim](https://github.com/c-jason-kim)) <!-- 2025-04-03 19:17:04+00:00 -->
- [[#2995](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2995)] Add requireInvokerIam constraint  ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-31 18:46:48+00:00 -->
- [[#2988](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2988)] Improve SecOps Anonymization pipeline ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-03-29 18:09:38+00:00 -->
- [[#2986](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2986)] Mongodb Atlas cluster project template ([ludoo](https://github.com/ludoo)) <!-- 2025-03-29 08:43:28+00:00 -->
- [[#2961](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2961)] Update FAST stage diagram ([ludoo](https://github.com/ludoo)) <!-- 2025-03-17 12:48:15+00:00 -->
- [[#2947](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2947)] Fix output in VPC-SC FAST stage ([ludoo](https://github.com/ludoo)) <!-- 2025-03-10 11:30:54+00:00 -->
- [[#2922](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2922)] Allow different principal types in bootstrap user variable ([dgourillon](https://github.com/dgourillon)) <!-- 2025-02-25 11:14:25+00:00 -->
- [[#2928](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2928)] Use VPC-SC perimeter factory in FAST 1-vpcsc stage ([juliocc](https://github.com/juliocc)) <!-- 2025-02-24 12:29:52+00:00 -->

### MODULES

- [[#3046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3046)] Fix automation object names in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-18 13:42:45+00:00 -->
- [[#3030](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3030)] Use path as keys in project factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-11 20:30:39+00:00 -->
- [[#3027](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3027)] Apply recent changes to factory-projects-object.tf to vpc-factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-11 14:28:33+00:00 -->
- [[#3022](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3022)] Replace all instances of stackdriver.googleapis.com with log+mon ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-11 12:04:50+00:00 -->
- [[#3014](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3014)] Properly support org policy tags in resman/project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-08 12:24:47+00:00 -->
- [[#3007](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3007)] Implement support for VPC-SC perimeter membership from project factory  ([ludoo](https://github.com/ludoo)) <!-- 2025-04-04 11:45:23+00:00 -->
- [[#2990](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2990)] Merge master to fast dev ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-31 08:08:28+00:00 -->
- [[#2986](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2986)] Mongodb Atlas cluster project template ([ludoo](https://github.com/ludoo)) <!-- 2025-03-29 08:43:28+00:00 -->
- [[#2961](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2961)] Update FAST stage diagram ([ludoo](https://github.com/ludoo)) <!-- 2025-03-17 12:48:15+00:00 -->
- [[#2959](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2959)] Rationalize project factory context interpolations for automation service accounts ([ludoo](https://github.com/ludoo)) <!-- 2025-03-16 15:40:47+00:00 -->
- [[#2958](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2958)] Fix subnet schema in net-vpc module & hybrid subnets example implementation ([SamuPert](https://github.com/SamuPert)) <!-- 2025-03-15 17:29:45+00:00 -->
- [[#2929](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2929)] Expose tags in project factory ([juliocc](https://github.com/juliocc)) <!-- 2025-02-24 22:12:17+00:00 -->
- [[#2928](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2928)] Use VPC-SC perimeter factory in FAST 1-vpcsc stage ([juliocc](https://github.com/juliocc)) <!-- 2025-02-24 12:29:52+00:00 -->
- [[#2926](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2926)] Fix project ids in ingress policy resources ([juliocc](https://github.com/juliocc)) <!-- 2025-02-24 09:22:30+00:00 -->
- [[#2919](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2919)] Add perimeter factory to `modules/vpc-sc` ([karpok78](https://github.com/karpok78)) <!-- 2025-02-22 06:49:06+00:00 -->
- [[#2920](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2920)] Fix KMS service agent when universe is set ([dgourillon](https://github.com/dgourillon)) <!-- 2025-02-21 14:59:49+00:00 -->

### TOOLS

- [[#3038](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3038)] 2-secops stage ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-04-18 13:57:29+00:00 -->
- [[#3046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3046)] Fix automation object names in project factory ([ludoo](https://github.com/ludoo)) <!-- 2025-04-18 13:42:45+00:00 -->
- [[#3026](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3026)] Add FAST to Python linting check ([ludoo](https://github.com/ludoo)) <!-- 2025-04-11 14:48:18+00:00 -->
- [[#2990](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2990)] Merge master to fast dev ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-31 08:08:28+00:00 -->
- [[#2986](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2986)] Mongodb Atlas cluster project template ([ludoo](https://github.com/ludoo)) <!-- 2025-03-29 08:43:28+00:00 -->

## [v38.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v38.2.0) - 2025-04-18

### BREAKING CHANGES

- `modules/iam-service-account`: removed `public_keys_directory` variable. Use bare `google_service_account_key` resources if this functionality is needed. [[#3008](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3008)]
- `modules/gke-cluster-standard`, `modules/gke-cluster-autopilot`: Default value for `access_config.ip_access` changed from `{}` to `null`; explicitly set to keep IP access enabled. [[#2997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2997)]

### BLUEPRINTS

- [[#3043](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3043)] Bump golang.org/x/net from 0.36.0 to 0.38.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/restarter ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-04-17 05:38:23+00:00 -->
- [[#2982](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2982)] Module: net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-10 09:44:40+00:00 -->
- [[#3008](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3008)] Add support to attach tags to service accounts ([juliocc](https://github.com/juliocc)) <!-- 2025-04-04 12:31:19+00:00 -->
- [[#2997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2997)] Allow disabling GKE IP endpoints and setting GKE VPC scope DNS domain ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:03:58+00:00 -->
- [[#2989](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2989)] Fix Cloud SQL deployment and use local remote docker hub for pulling gitlab docker image ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-04-01 12:20:24+00:00 -->

### FAST

- [[#3033](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3033)] Pathexpand all factory data paths ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-16 11:28:10+00:00 -->
- [[#3035](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3035)] Add managed Kafka  ([franpinedab](https://github.com/franpinedab)) <!-- 2025-04-15 18:15:46+00:00 -->
- [[#3013](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3013)] SecOps Anonymization improvements ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-04-11 13:14:06+00:00 -->
- [[#3020](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3020)] [FAST] Remove object creator permission from storage viewer custom role ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-04-09 14:39:20+00:00 -->
- [[#3000](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3000)] Add roles support to VPC-SC ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:39:04+00:00 -->
- [[#2997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2997)] Allow disabling GKE IP endpoints and setting GKE VPC scope DNS domain ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:03:58+00:00 -->

### MODULES

- [[#3033](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3033)] Pathexpand all factory data paths ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-16 11:28:10+00:00 -->
- [[#3040](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3040)] Add vulnerability scanning to artifact registry module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-04-14 16:33:35+00:00 -->
- [[#3034](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3034)] Added recipe HA VPN between AWS and GCP ([apichick](https://github.com/apichick)) <!-- 2025-04-14 10:47:21+00:00 -->
- [[#3031](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3031)] Use path as keys in project factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-11 20:50:50+00:00 -->
- [[#3029](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3029)] Allow IAP configuration with default IdP ([stribioli](https://github.com/stribioli)) <!-- 2025-04-11 16:19:17+00:00 -->
- [[#3023](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3023)] secops-rules module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-04-11 13:44:31+00:00 -->
- [[#3024](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3024)] Use factory-projects-object to normalize inputs for project module in net-vpc-factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-11 08:53:08+00:00 -->
- [[#2982](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2982)] Module: net-vpc-factory ([sruffilli](https://github.com/sruffilli)) <!-- 2025-04-10 09:44:40+00:00 -->
- [[#2999](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2999)] Added variable for activating nat and implementation in google_apigee… ([jacklever-hub24](https://github.com/jacklever-hub24)) <!-- 2025-04-08 12:31:33+00:00 -->
- [[#2998](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2998)] Fix handling of data_overrides in project factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-06 18:17:22+00:00 -->
- [[#3008](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3008)] Add support to attach tags to service accounts ([juliocc](https://github.com/juliocc)) <!-- 2025-04-04 12:31:19+00:00 -->
- [[#3006](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3006)] Better lifecycle management description in VPC-SC module ([ludoo](https://github.com/ludoo)) <!-- 2025-04-04 07:06:26+00:00 -->
- [[#3004](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3004)] Add support for non-destructive tag bindings to compute-vm module ([ludoo](https://github.com/ludoo)) <!-- 2025-04-03 16:20:00+00:00 -->
- [[#3003](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3003)] Cross-project serverless neg example for internal app load balancer ([ludoo](https://github.com/ludoo)) <!-- 2025-04-03 08:53:48+00:00 -->
- [[#3000](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3000)] Add roles support to VPC-SC ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:39:04+00:00 -->
- [[#2997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2997)] Allow disabling GKE IP endpoints and setting GKE VPC scope DNS domain ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:03:58+00:00 -->
- [[#2994](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2994)] Fr/timhiatt/invoker iam disable ([timbohiatt](https://github.com/timbohiatt)) <!-- 2025-04-01 09:41:08+00:00 -->
- [[#2993](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2993)] feat: add gcp_public_cidrs_access_enabled to gke modules ([domcyrus](https://github.com/domcyrus)) <!-- 2025-04-01 06:17:44+00:00 -->
- [[#2987](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2987)] Project object c14n in separate file ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-30 08:39:08+00:00 -->
- [[#2984](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2984)] compute-vm: Add graceful shutdown configuration and some missing GPUs. ([rosmo](https://github.com/rosmo)) <!-- 2025-03-26 12:51:54+00:00 -->

### TOOLS

- [[#3034](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3034)] Added recipe HA VPN between AWS and GCP ([apichick](https://github.com/apichick)) <!-- 2025-04-14 10:47:21+00:00 -->
- [[#3024](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3024)] Use factory-projects-object to normalize inputs for project module in net-vpc-factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-11 08:53:08+00:00 -->
- [[#2997](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2997)] Allow disabling GKE IP endpoints and setting GKE VPC scope DNS domain ([juliocc](https://github.com/juliocc)) <!-- 2025-04-02 07:03:58+00:00 -->
- [[#2996](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2996)] Improve failure message for tests ([wiktorn](https://github.com/wiktorn)) <!-- 2025-04-01 08:40:32+00:00 -->
- [[#2987](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2987)] Project object c14n in separate file ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-30 08:39:08+00:00 -->

## [v38.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v38.1.0) - 2025-03-22

### BREAKING CHANGES

- `modules/cloud-function-v2`: Make function compatible with direct egress settings - allow to specify function egress settings without using a VPC connector. [[#2967](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2967)]
- `modules/dns`: Reverse zones are by default created as unmanaged now. To keep your zone as managed, please set `var.zone_config.private.reverse_managed` to `true` [[#2942](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2942)]

### BLUEPRINTS

- [[#2971](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2971)] Bump google.golang.org/grpc from 1.53.0 to 1.56.3 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-03-19 11:51:08+00:00 -->
- [[#2970](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2970)] Bump google.golang.org/protobuf from 1.28.1 to 1.33.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-03-19 11:37:12+00:00 -->
- [[#2969](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2969)] Bump golang.org/x/net from 0.33.0 to 0.36.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-03-19 11:23:21+00:00 -->
- [[#2966](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2966)] Add custom routes for directpath to net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2025-03-19 10:22:48+00:00 -->
- [[#2965](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2965)] Revert "Fix broken upgrades of TF provider for routes" ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 10:06:46+00:00 -->
- [[#2964](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2964)] Fix broken upgrades of TF provider for routes ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 08:41:57+00:00 -->
- [[#2953](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2953)] Bump golang.org/x/net from 0.33.0 to 0.36.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/restarter ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-03-13 08:22:45+00:00 -->
- [[#2936](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2936)] Fix broken link in GCP Data Services blueprints ([javiergp](https://github.com/javiergp)) <!-- 2025-03-03 09:01:41+00:00 -->

### FAST

- [[#2967](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2967)] Allow to specify function egress settings without using a VPC connector ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-03-19 10:38:33+00:00 -->
- [[#2941](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2941)] Fast 2-networking-a README update ([sruffilli](https://github.com/sruffilli)) <!-- 2025-03-05 06:56:00+00:00 -->
- [[#2938](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2938)] Fix localfile project factory readme ([Alhossril](https://github.com/Alhossril)) <!-- 2025-03-04 08:06:27+00:00 -->
- [[#2927](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2927)] fix(bootstrap): fix custom roles billing viewer duplicate permissions ([Ameausoone](https://github.com/Ameausoone)) <!-- 2025-02-24 11:52:31+00:00 -->
- [[#2924](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2924)] Add limits for stage_names and environment ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-23 17:33:32+00:00 -->
- [[#2923](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2923)] Fix CICD SA access ([c-jason-kim](https://github.com/c-jason-kim)) <!-- 2025-02-23 07:04:10+00:00 -->
- [[#2918](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2918)] Bump requests from 2.27.1 to 2.32.2 in /fast/project-templates/secops-anonymization-pipeline/source ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-02-21 09:03:12+00:00 -->

### MODULES

- [[#2981](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2981)] Add dependency on VPC-SC resources to project factory ([LFicteam](https://github.com/LFicteam)) <!-- 2025-03-21 22:20:36+00:00 -->
- [[#2974](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2974)] Fix push subscription in pubsub module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-03-20 19:22:43+00:00 -->
- [[#2973](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2973)] Add support for any ports to net-lb-app modules ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-20 10:28:17+00:00 -->
- [[#2968](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2968)] Add transparent proxy example and e2e test to net-swp module ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-19 11:00:21+00:00 -->
- [[#2967](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2967)] Allow to specify function egress settings without using a VPC connector ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-03-19 10:38:33+00:00 -->
- [[#2966](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2966)] Add custom routes for directpath to net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2025-03-19 10:22:48+00:00 -->
- [[#2965](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2965)] Revert "Fix broken upgrades of TF provider for routes" ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 10:06:46+00:00 -->
- [[#2964](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2964)] Fix broken upgrades of TF provider for routes ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 08:41:57+00:00 -->
- [[#2962](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2962)] Adding enterprise_config -> desired_tier feature to GKE autopilot and… ([fpreli](https://github.com/fpreli)) <!-- 2025-03-17 16:41:48+00:00 -->
- [[#2960](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2960)] cloudsql: Align replica attributes to primary instance ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-17 10:46:01+00:00 -->
- [[#2956](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2956)] Update GKE addons and features ([juliocc](https://github.com/juliocc)) <!-- 2025-03-14 19:07:16+00:00 -->
- [[#2952](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2952)] feat(artifact-registry): Add possibility to setup Docker common remote repository configuration ([anthonyhaussman](https://github.com/anthonyhaussman)) <!-- 2025-03-13 12:30:35+00:00 -->
- [[#2949](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2949)] `net-vpc`: fix permadiff in docs ([sruffilli](https://github.com/sruffilli)) <!-- 2025-03-12 09:09:08+00:00 -->
- [[#2948](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2948)] Use full type definition in project-factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-10 14:34:13+00:00 -->
- [[#2942](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2942)] **incompatible change:** Allow un-managed reverse lookup zones ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-06 07:28:51+00:00 -->
- [[#2935](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2935)] Introduce test isolation and fix missing GCS service account ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-01 13:45:16+00:00 -->
- [[#2933](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2933)] Fix failing E2E test for module/project ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-28 17:45:14+00:00 -->
- [[#2931](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2931)] Fixed title: from Artifact Registry to Binary Authorization ([ggalloro](https://github.com/ggalloro)) <!-- 2025-02-26 11:18:10+00:00 -->
- [[#2925](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2925)] Fix E2E tests using modules/project project_create ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-23 17:19:29+00:00 -->
- [[#2921](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2921)] Add execution/invocation commands to outputs ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-21 16:53:42+00:00 -->

### TOOLS

- [[#2965](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2965)] Revert "Fix broken upgrades of TF provider for routes" ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 10:06:46+00:00 -->
- [[#2964](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2964)] Fix broken upgrades of TF provider for routes ([wiktorn](https://github.com/wiktorn)) <!-- 2025-03-18 08:41:57+00:00 -->

## [v38.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v38.0.0) - 2025-02-21

### BREAKING CHANGES

- `modules/vpc-sc`: Referencing ingress/egress policies that are not defined results in an error (previously, undefined directional policies were silently ignored) [[#2909](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2909)]
- `modules/project-factory`: The `automation.buckets` attribute has been changed to `automation.bucket` and support for multiple state buckets has been dropped. Save your state to a local file for any automation-enabled project before applying changes in the project factory. [[#2914](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2914)]
- `modules/project`: move input variable `service_agents_config.services_enabled` to `project_reuse.project_attributes.services_enabled` [[#2900](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2900)]
- fast/stages/0-boostrap: enabled restrictProtocolForwardingCreationForTypes to internal only by default [[#2884](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2884)]
- fast/stages/0-boostrap/data/org-policies-managed: new set of org policies using managed constraints [[#2884](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2884)]
- fast/stages/0-boostrap: if you use `var.org_policies_config.constraints.allowed_policy_member_domains` or `var.org_policies_config.constraints.allowed_policy_member_domains`, move their values to a YAML file under bootstrap's org policy factory. [[#2878](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2878)]

### BLUEPRINTS

- [[#2909](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2909)] Add title to VPC-SC directional policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-20 08:48:09+00:00 -->
- [[#2794](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2794)] New SecOps anonymization pipeline ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-02-17 18:23:20+00:00 -->
- [[#2899](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2899)] Project factory additions, project module reuse implementation ([ludoo](https://github.com/ludoo)) <!-- 2025-02-15 19:37:46+00:00 -->
- [[#2894](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2894)] Make service agents work in different universes ([juliocc](https://github.com/juliocc)) <!-- 2025-02-14 12:16:07+00:00 -->

### FAST

- [[#2909](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2909)] Add title to VPC-SC directional policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-20 08:48:09+00:00 -->
- [[#2914](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2914)] **incompatible change:** Add provider output files to project factory stage, single automation bucket in module ([ludoo](https://github.com/ludoo)) <!-- 2025-02-19 17:45:56+00:00 -->
- [[#2906](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2906)] Update default FAST org policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-18 15:34:44+00:00 -->
- [[#2904](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2904)] Fix default compute.restrictProtocolForwardingCreationForTypes value ([juliocc](https://github.com/juliocc)) <!-- 2025-02-18 13:28:33+00:00 -->
- [[#2902](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2902)] Allow passing explicit regions in net test addon subnets ([ludoo](https://github.com/ludoo)) <!-- 2025-02-18 09:26:39+00:00 -->
- [[#2794](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2794)] New SecOps anonymization pipeline ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-02-17 18:23:20+00:00 -->
- [[#2899](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2899)] Project factory additions, project module reuse implementation ([ludoo](https://github.com/ludoo)) <!-- 2025-02-15 19:37:46+00:00 -->
- [[#2897](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2897)] FAST project templates example ([ludoo](https://github.com/ludoo)) <!-- 2025-02-14 19:14:27+00:00 -->
- [[#2893](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2893)] Add support for project-level log sinks to FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-02-14 10:58:18+00:00 -->
- [[#2887](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2887)] Update VPC-SC module and FAST stage ([juliocc](https://github.com/juliocc)) <!-- 2025-02-13 18:04:09+00:00 -->
- [[#2891](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2891)] Address DNS issues with googleapis RPZ and forwarding ([ludoo](https://github.com/ludoo)) <!-- 2025-02-13 16:08:28+00:00 -->
- [[#2888](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2888)] Add restrictProtocolForwardingCreationForTypes to FAST import policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-13 13:00:26+00:00 -->
- [[#2884](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2884)] Add new set of org policies with managed constraints to FAST bootstrap ([juliocc](https://github.com/juliocc)) <!-- 2025-02-12 19:38:44+00:00 -->
- [[#2878](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2878)] Move DRS and essential contact domains to factory ([juliocc](https://github.com/juliocc)) <!-- 2025-02-11 16:36:17+00:00 -->
- [[#2875](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2875)] New FAST stages diagram ([ludoo](https://github.com/ludoo)) <!-- 2025-02-10 13:39:28+00:00 -->
- [[#2872](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2872)] Add bucket IAM policy read ([karpok78](https://github.com/karpok78)) <!-- 2025-02-09 23:55:55+00:00 -->
- [[#2864](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2864)] Workflow fix ([karpok78](https://github.com/karpok78)) <!-- 2025-02-03 15:31:59+00:00 -->
- [[#2854](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2854)] Expose custom constraint factory in bootstrap ([juliocc](https://github.com/juliocc)) <!-- 2025-01-31 06:03:29+00:00 -->
- [[#2853](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2853)] Allow addons to any flex stage 2 ([juliocc](https://github.com/juliocc)) <!-- 2025-01-30 18:04:28+00:00 -->
- [[#2851](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2851)] Support mulitple universes in bootstrap  ([juliocc](https://github.com/juliocc)) <!-- 2025-01-30 11:35:57+00:00 -->
- [[#2840](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2840)] Flexible stage 2s in FAST resource manager ([ludoo](https://github.com/ludoo)) <!-- 2025-01-29 12:16:36+00:00 -->

### MODULES

- [[#2917](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2917)] Add error messages for failing interpolations ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-21 08:20:44+00:00 -->
- [[#2909](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2909)] Add title to VPC-SC directional policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-20 08:48:09+00:00 -->
- [[#2914](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2914)] **incompatible change:** Add provider output files to project factory stage, single automation bucket in module ([ludoo](https://github.com/ludoo)) <!-- 2025-02-19 17:45:56+00:00 -->
- [[#2900](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2900)] **incompatible change:** Add ability to refer to other project service accounts in Project Factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-19 15:47:15+00:00 -->
- [[#2906](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2906)] Update default FAST org policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-18 15:34:44+00:00 -->
- [[#2899](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2899)] Project factory additions, project module reuse implementation ([ludoo](https://github.com/ludoo)) <!-- 2025-02-15 19:37:46+00:00 -->
- [[#2897](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2897)] FAST project templates example ([ludoo](https://github.com/ludoo)) <!-- 2025-02-14 19:14:27+00:00 -->
- [[#2894](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2894)] Make service agents work in different universes ([juliocc](https://github.com/juliocc)) <!-- 2025-02-14 12:16:07+00:00 -->
- [[#2893](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2893)] Add support for project-level log sinks to FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2025-02-14 10:58:18+00:00 -->
- [[#2892](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2892)] Add universe support to iam-service-account ([juliocc](https://github.com/juliocc)) <!-- 2025-02-14 08:06:23+00:00 -->
- [[#2887](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2887)] Update VPC-SC module and FAST stage ([juliocc](https://github.com/juliocc)) <!-- 2025-02-13 18:04:09+00:00 -->

### TOOLS

- [[#2909](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2909)] Add title to VPC-SC directional policies ([juliocc](https://github.com/juliocc)) <!-- 2025-02-20 08:48:09+00:00 -->
- [[#2900](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2900)] Add ability to refer to other project service accounts in Project Factory ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-19 15:47:15+00:00 -->
- [[#2794](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2794)] New SecOps anonymization pipeline ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-02-17 18:23:20+00:00 -->
- [[#2899](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2899)] Project factory additions, project module reuse implementation ([ludoo](https://github.com/ludoo)) <!-- 2025-02-15 19:37:46+00:00 -->
- [[#2894](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2894)] Make service agents work in different universes ([juliocc](https://github.com/juliocc)) <!-- 2025-02-14 12:16:07+00:00 -->

## [v37.4.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v37.4.0) - 2025-02-21

### BREAKING CHANGES

- `modules/workstation-cluster`: changed the interface for configuration timeouts to object, timeouts are now specified as numbers. [[#2911](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2911)]
- `modules/cloudsql-instance`: changed the name of the `var.ssl.ssl_mode` attribute to `var.ssl.mode`. [[#2910](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2910)]
- `modules/iam-service-account`: Removed service account key generation functionality [[#2907](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2907)]
- `modules/net-lb-app-ext`: Adds the two missing fields for locality_lb_policy and locality_lb_policies with field and block set, validation for both and tests. [[#2898](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2898)]

### BLUEPRINTS

- [[#2907](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2907)] Remove Service Account key generation ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-18 17:02:39+00:00 -->

### MODULES

- [[#2916](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2916)] Add support for custom error response policies to net_lb_app_ext module ([peter-norton](https://github.com/peter-norton)) <!-- 2025-02-20 19:32:24+00:00 -->
- [[#2915](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2915)] Fix dns_keys output in dns module ([nathou](https://github.com/nathou)) <!-- 2025-02-20 09:56:58+00:00 -->
- [[#2913](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2913)] Add generated_id backends output to net-lb-app-ext ([danistrebel](https://github.com/danistrebel)) <!-- 2025-02-19 17:16:06+00:00 -->
- [[#2911](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2911)] **incompatible change:** Add support for max workstations, refactor timeouts in workstation-cluster module ([ludoo](https://github.com/ludoo)) <!-- 2025-02-19 09:45:38+00:00 -->
- [[#2910](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2910)] **incompatible change:** Add ssl_mode support to cloudsql-instance replicas ([sruffilli](https://github.com/sruffilli)) <!-- 2025-02-19 09:31:36+00:00 -->
- [[#2907](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2907)] **incompatible change:** Remove Service Account key generation ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-18 17:02:39+00:00 -->
- [[#2886](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2886)] Increase the default complexity of Cloud SQL DB passwords ([lyricnz](https://github.com/lyricnz)) <!-- 2025-02-18 10:46:29+00:00 -->
- [[#2901](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2901)] Add CA chain output to CAS module ([ludoo](https://github.com/ludoo)) <!-- 2025-02-18 07:05:29+00:00 -->
- [[#2898](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2898)] Add support for locality policies to net-lb-app-ext module ([jacklever-hub24](https://github.com/jacklever-hub24)) <!-- 2025-02-18 06:25:45+00:00 -->

### TOOLS

- [[#2908](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2908)] Add breaking changes to changelog ([juliocc](https://github.com/juliocc)) <!-- 2025-02-18 18:09:13+00:00 -->

## [v37.3.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v37.3.0) - 2025-02-12

### BLUEPRINTS

- [[#2883](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2883)] **incompatible change:** Fix ipv6 and align loadbalancer address types ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-12 13:09:31+00:00 -->

### MODULES

- [[#2883](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2883)] **incompatible change:** Fix ipv6 and align loadbalancer address types ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-12 13:09:31+00:00 -->

## [v37.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v37.2.0) - 2025-02-11

### BLUEPRINTS

- [[#2879](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2879)] Address outstanding load balancer FRs ([ludoo](https://github.com/ludoo)) <!-- 2025-02-11 17:09:02+00:00 -->
- [[#2869](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2869)] Expose org policy parameters ([juliocc](https://github.com/juliocc)) <!-- 2025-02-07 09:55:06+00:00 -->
- [[#2863](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2863)] Deprecate composer-2 blueprint ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-03 10:27:15+00:00 -->
- [[#2841](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2841)] Add cAdvisor Metrics to Autopilot/Standard GKE Cluster ([HeiglAnna](https://github.com/HeiglAnna)) <!-- 2025-01-30 13:29:07+00:00 -->

### FAST

- [[#2874](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2874)] Add note about the use of n-stagename/moved/ files during upgrade ([lyricnz](https://github.com/lyricnz)) <!-- 2025-02-10 07:34:37+00:00 -->
- [[#2862](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2862)] update docs: clarify 0-bootstrap.auto.tfvars creation and outputs_loc… ([ZoranBatman](https://github.com/ZoranBatman)) <!-- 2025-02-03 15:44:47+00:00 -->

### MODULES

- [[#2879](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2879)] Address outstanding load balancer FRs ([ludoo](https://github.com/ludoo)) <!-- 2025-02-11 17:09:02+00:00 -->
- [[#2876](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2876)] Add context to organization policy factories ([juliocc](https://github.com/juliocc)) <!-- 2025-02-10 22:24:02+00:00 -->
- [[#2871](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2871)] Fix KMS E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-09 23:56:20+00:00 -->
- [[#2870](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2870)] Add dependency for compute-vm schedule ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-07 11:02:40+00:00 -->
- [[#2869](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2869)] Expose org policy parameters ([juliocc](https://github.com/juliocc)) <!-- 2025-02-07 09:55:06+00:00 -->
- [[#2867](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2867)] Disable E2E test for direct VPC Egress ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-05 08:56:04+00:00 -->
- [[#2855](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2855)] Add support for advanced machine features to compute-vm ([ludoo](https://github.com/ludoo)) <!-- 2025-01-31 09:27:29+00:00 -->
- [[#2841](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2841)] Add cAdvisor Metrics to Autopilot/Standard GKE Cluster ([HeiglAnna](https://github.com/HeiglAnna)) <!-- 2025-01-30 13:29:07+00:00 -->
- [[#2852](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2852)] Allow universe-bound projects to exclude services ([juliocc](https://github.com/juliocc)) <!-- 2025-01-30 07:48:58+00:00 -->
- [[#2848](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2848)] Support project creation in different universes ([juliocc](https://github.com/juliocc)) <!-- 2025-01-29 11:40:41+00:00 -->
- [[#2842](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2842)] Refactor data catalog tag template module ([ludoo](https://github.com/ludoo)) <!-- 2025-01-28 09:30:42+00:00 -->

### TOOLS

- [[#2871](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2871)] Fix KMS E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2025-02-09 23:56:20+00:00 -->
- [[#2869](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2869)] Expose org policy parameters ([juliocc](https://github.com/juliocc)) <!-- 2025-02-07 09:55:06+00:00 -->

## [v37.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v37.1.0) - 2025-01-26

### FAST

- [[#2839](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2839)] Revert "Allow multiple stage-2 project factories" ([ludoo](https://github.com/ludoo)) <!-- 2025-01-26 09:37:43+00:00 -->

## [v37.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v37.0.0) - 2025-01-24

### FAST

- [[#2836](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2836)] Interpolate SAs in tag-level iam ([juliocc](https://github.com/juliocc)) <!-- 2025-01-24 09:39:03+00:00 -->
- [[#2834](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2834)] **incompatible change:** Allow multiple stage-2 project factories ([juliocc](https://github.com/juliocc)) <!-- 2025-01-23 23:38:22+00:00 -->
- [[#2831](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2831)] Allow networking stage to be disabled ([juliocc](https://github.com/juliocc)) <!-- 2025-01-22 06:45:23+00:00 -->
- [[#2828](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2828)] Small fix to net test add-on context expansion ([ludoo](https://github.com/ludoo)) <!-- 2025-01-21 10:14:43+00:00 -->
- [[#2826](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2826)] Fix stage 1 addons provider outputs ([juliocc](https://github.com/juliocc)) <!-- 2025-01-21 06:55:40+00:00 -->
- [[#2825](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2825)] FAST add-on for networking test resources ([ludoo](https://github.com/ludoo)) <!-- 2025-01-20 08:41:35+00:00 -->
- [[#2823](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2823)] Update service activation in ngfw add-on ([ludoo](https://github.com/ludoo)) <!-- 2025-01-18 13:23:23+00:00 -->
- [[#2821](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2821)] FAST SWP networking add-on, refactor CAS module interface ([ludoo](https://github.com/ludoo)) <!-- 2025-01-18 07:12:41+00:00 -->
- [[#2818](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2818)] Top level folder factory support for automation SA IAM ([sruffilli](https://github.com/sruffilli)) <!-- 2025-01-16 09:33:00+00:00 -->
- [[#2817](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2817)] Fix permadiff in stage 0 vpc-sc service account, add schemas to hierarchical policy YAML files ([ludoo](https://github.com/ludoo)) <!-- 2025-01-15 09:47:04+00:00 -->
- [[#2815](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2815)] [FAST] Add missing permission to ngfwEnterprise org ([LucaPrete](https://github.com/LucaPrete)) <!-- 2025-01-14 08:40:58+00:00 -->
- [[#2813](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2813)] feat: restructure how var files are provided to workflow templates ([Liam-Johnston](https://github.com/Liam-Johnston)) <!-- 2025-01-14 06:29:38+00:00 -->
- [[#2810](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2810)] Small fixes and improvements to FAST netsec/net ([ludoo](https://github.com/ludoo)) <!-- 2025-01-11 12:48:45+00:00 -->
- [[#2800](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2800)] Implement FAST stage add-ons, refactor netsec as add-on ([ludoo](https://github.com/ludoo)) <!-- 2025-01-09 18:14:12+00:00 -->
- [[#2801](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2801)] Add optional support for fw policies via new vpc_configs variable, refactor factories variable in net stages ([ludoo](https://github.com/ludoo)) <!-- 2025-01-09 16:14:56+00:00 -->
- [[#2787](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2787)] Leverage environments for folder and project creation in FAST resman and security ([ludoo](https://github.com/ludoo)) <!-- 2024-12-27 20:03:31+00:00 -->

### MODULES

- [[#2821](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2821)] **incompatible change:** FAST SWP networking add-on, refactor CAS module interface ([ludoo](https://github.com/ludoo)) <!-- 2025-01-18 07:12:41+00:00 -->
- [[#2820](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2820)] **incompatible change:** Do not create service agent resources in project module for services not explicitly enabled ([ludoo](https://github.com/ludoo)) <!-- 2025-01-17 15:55:41+00:00 -->

## [v36.2.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v36.2.0) - 2025-01-24

### BLUEPRINTS

- [[#2837](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2837)] Update module metadata format and prep v36.2.0 ([juliocc](https://github.com/juliocc)) <!-- 2025-01-24 15:45:17+00:00 -->
- [[#2827](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2827)] Add `bucket_create` to `modules/gcs` ([juliocc](https://github.com/juliocc)) <!-- 2025-01-21 22:48:36+00:00 -->
- [[#2816](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2816)] Update `logging_data_access` type ([juliocc](https://github.com/juliocc)) <!-- 2025-01-14 16:00:35+00:00 -->

### FAST

- [[#2831](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2831)] Allow networking stage to be disabled ([juliocc](https://github.com/juliocc)) <!-- 2025-01-22 06:45:23+00:00 -->
- [[#2828](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2828)] Small fix to net test add-on context expansion ([ludoo](https://github.com/ludoo)) <!-- 2025-01-21 10:14:43+00:00 -->
- [[#2826](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2826)] Fix stage 1 addons provider outputs ([juliocc](https://github.com/juliocc)) <!-- 2025-01-21 06:55:40+00:00 -->
- [[#2825](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2825)] FAST add-on for networking test resources ([ludoo](https://github.com/ludoo)) <!-- 2025-01-20 08:41:35+00:00 -->
- [[#2823](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2823)] Update service activation in ngfw add-on ([ludoo](https://github.com/ludoo)) <!-- 2025-01-18 13:23:23+00:00 -->

## [v36.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v36.1.0) - 2025-01-10

- [[#2777](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2777)] Document `tag_bindings` definition as `map(string)` ([juliocc](https://github.com/juliocc)) <!-- 2024-12-19 13:47:32+00:00 -->

### BLUEPRINTS

- [[#2808](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2808)] Bump golang.org/x/net from 0.23.0 to 0.33.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-01-10 15:48:39+00:00 -->
- [[#2807](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2807)] Bump golang.org/x/net from 0.23.0 to 0.33.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/restarter ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2025-01-09 14:02:26+00:00 -->
- [[#2803](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2803)] New tool `versions.py` to manage versions.tf/tofu  ([juliocc](https://github.com/juliocc)) <!-- 2025-01-09 08:57:49+00:00 -->
- [[#2796](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2796)] Add docker image tag to bindplane config variable ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2025-01-03 15:52:51+00:00 -->
- [[#2792](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2792)] fix non-empty plan after apply for vertex mlops ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-31 16:27:47+00:00 -->
- [[#2791](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2791)] Fabric e2e fixes ([juliocc](https://github.com/juliocc)) <!-- 2024-12-31 14:25:36+00:00 -->
- [[#2790](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2790)] Fix cycle in the autopilot-cluster blueprint ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-29 19:30:59+00:00 -->
- [[#2721](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2721)] New BindPlane OP Management console on GKE SecOps blueprint ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-12-17 21:16:40+00:00 -->
- [[#2771](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2771)] Use separate versions.tofu for OpenTofu constraints ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-17 11:29:04+00:00 -->
- [[#2768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2768)] Support customizable resource names in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 16:46:34+00:00 -->
- [[#2761](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2761)] Refactor GKE cluster modules access configurations, add support for DNS endpoint ([ludoo](https://github.com/ludoo)) <!-- 2024-12-12 10:02:24+00:00 -->
- [[#2736](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2736)] Add confidential compute support to google_dataproc_cluster module, bump provider versions ([steenblik](https://github.com/steenblik)) <!-- 2024-12-10 15:39:48+00:00 -->
- [[#2752](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2752)] Bump path-to-regexp and express in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-12-08 09:34:19+00:00 -->
- [[#2748](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2748)] Add ability to autogenerate md5 keys in net-vpn-ha ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-06 07:34:56+00:00 -->
- [[#2749](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2749)] Bump path-to-regexp and express in /blueprints/gke/binauthz/image ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-12-06 05:54:12+00:00 -->
- [[#2745](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2745)] Add optional automated MD5 generation to net-vlan-attachment module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-05 16:55:16+00:00 -->

### FAST

- [[#2798](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2798)] ADR proposal for FAST add-on stages ([ludoo](https://github.com/ludoo)) <!-- 2025-01-05 15:02:47+00:00 -->
- [[#2774](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2774)] [FAST] Remove unused stage 1 CICD variables ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-17 16:26:02+00:00 -->
- [[#2769](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2769)] Support customizable resource names to fast stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 18:07:28+00:00 -->
- [[#2768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2768)] Support customizable resource names in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 16:46:34+00:00 -->
- [[#2767](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2767)] Fix workspace logs sink in FAST bootstrap stage ([ludoo](https://github.com/ludoo)) <!-- 2024-12-13 13:22:42+00:00 -->
- [[#2766](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2766)] Allow optional creation of billing resources in FAST boostrap stage ([ludoo](https://github.com/ludoo)) <!-- 2024-12-13 11:32:17+00:00 -->
- [[#2761](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2761)] **incompatible change:** Refactor GKE cluster modules access configurations, add support for DNS endpoint ([ludoo](https://github.com/ludoo)) <!-- 2024-12-12 10:02:24+00:00 -->
- [[#2744](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2744)] Fix parent id lookup for networking and security in resource management stage ([ludoo](https://github.com/ludoo)) <!-- 2024-12-04 20:08:31+00:00 -->
- [[#2733](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2733)] **incompatible change:** Updating yaml naming in prod subnet folder to match other lifecycles ([mtndrew404](https://github.com/mtndrew404)) <!-- 2024-11-26 06:40:22+00:00 -->

### MODULES

- [[#2799](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2799)] Add intercepting sinks to the organization and folder modules ([rshokati2](https://github.com/rshokati2)) <!-- 2025-01-10 10:36:08+00:00 -->
- [[#2806](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2806)] ASN should be optional in router_config variable as it is not necessa… ([apichick](https://github.com/apichick)) <!-- 2025-01-09 14:46:43+00:00 -->
- [[#2803](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2803)] New tool `versions.py` to manage versions.tf/tofu  ([juliocc](https://github.com/juliocc)) <!-- 2025-01-09 08:57:49+00:00 -->
- [[#2802](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2802)] Added BGP priority variable for dedicated interconnect because it was… ([apichick](https://github.com/apichick)) <!-- 2025-01-07 17:07:55+00:00 -->
- [[#2758](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2758)] Add Alerts, Logging, Channels Factories ([joshw123](https://github.com/joshw123)) <!-- 2025-01-05 19:49:21+00:00 -->
- [[#2791](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2791)] Fabric e2e fixes ([juliocc](https://github.com/juliocc)) <!-- 2024-12-31 14:25:36+00:00 -->
- [[#2786](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2786)] Make PSA connection more robust ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-26 15:37:25+00:00 -->
- [[#2784](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2784)] Fix validation message in cas module ([ludoo](https://github.com/ludoo)) <!-- 2024-12-25 07:25:07+00:00 -->
- [[#2783](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2783)] Update net-lb-app-ext security_settings variables ([wenzizone](https://github.com/wenzizone)) <!-- 2024-12-25 06:52:31+00:00 -->
- [[#2781](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2781)] Fix bindplane cos module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-12-23 09:37:09+00:00 -->
- [[#2780](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2780)] Fix handling of SSL certificates in external load balancer modules ([rodriguezsergio](https://github.com/rodriguezsergio)) <!-- 2024-12-21 10:26:29+00:00 -->
- [[#2776](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2776)] Add support for log views and log scopes ([juliocc](https://github.com/juliocc)) <!-- 2024-12-18 17:29:45+00:00 -->
- [[#2772](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2772)] Fix for perma-diff when using PSC NEGs. ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-17 13:28:48+00:00 -->
- [[#2771](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2771)] Use separate versions.tofu for OpenTofu constraints ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-17 11:29:04+00:00 -->
- [[#2768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2768)] Support customizable resource names in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 16:46:34+00:00 -->
- [[#2761](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2761)] **incompatible change:** Refactor GKE cluster modules access configurations, add support for DNS endpoint ([ludoo](https://github.com/ludoo)) <!-- 2024-12-12 10:02:24+00:00 -->
- [[#2764](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2764)] Ignore ssl certificates if none are passed in net-lb-app-int module ([ludoo](https://github.com/ludoo)) <!-- 2024-12-12 09:37:37+00:00 -->
- [[#2757](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2757)] Update net-vlan-attachment module readme ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-11 08:00:28+00:00 -->
- [[#2736](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2736)] Add confidential compute support to google_dataproc_cluster module, bump provider versions ([steenblik](https://github.com/steenblik)) <!-- 2024-12-10 15:39:48+00:00 -->
- [[#2740](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2740)] Add support for password validation policy to cloudsql module ([ludoo](https://github.com/ludoo)) <!-- 2024-12-09 09:44:15+00:00 -->
- [[#2750](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2750)] Add disk encyption key to the google_compute_instance_template - Sovereign support ([rune92](https://github.com/rune92)) <!-- 2024-12-09 09:30:58+00:00 -->
- [[#2718](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2718)] Add path_template_match and path_template_rewrite support to net-lb-app-ext  ([rosmo](https://github.com/rosmo)) <!-- 2024-12-09 08:32:48+00:00 -->
- [[#2755](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2755)] remove default location in tag value - cloud-run-v2 tags.tf ([Mattible](https://github.com/Mattible)) <!-- 2024-12-09 07:48:23+00:00 -->
- [[#2751](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2751)] Add support for routing mode to net-swp module ([ludoo](https://github.com/ludoo)) <!-- 2024-12-08 13:26:02+00:00 -->
- [[#2748](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2748)] Add ability to autogenerate md5 keys in net-vpn-ha ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-06 07:34:56+00:00 -->
- [[#2745](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2745)] Add optional automated MD5 generation to net-vlan-attachment module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-12-05 16:55:16+00:00 -->
- [[#2741](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2741)] Add support for secret manager config to gke cluster modules ([ludoo](https://github.com/ludoo)) <!-- 2024-11-29 08:24:18+00:00 -->
- [[#2734](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2734)] Allow override of GKE Nodepool SA Display Name ([robrankin](https://github.com/robrankin)) <!-- 2024-11-28 06:47:17+00:00 -->
- [[#2738](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2738)] Support switchover in alloydb module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-11-27 15:57:33+00:00 -->
- [[#2739](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2739)] Add basename to SWP policy rules factory ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-11-27 14:42:33+00:00 -->
- [[#2737](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2737)] **incompatible change:** SWP module refactor ([ludoo](https://github.com/ludoo)) <!-- 2024-11-27 12:54:59+00:00 -->

### TOOLS

- [[#2803](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2803)] New tool `versions.py` to manage versions.tf/tofu  ([juliocc](https://github.com/juliocc)) <!-- 2025-01-09 08:57:49+00:00 -->
- [[#2791](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2791)] Fabric e2e fixes ([juliocc](https://github.com/juliocc)) <!-- 2024-12-31 14:25:36+00:00 -->
- [[#2778](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2778)] Fix failing tests for OpenTofu ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-20 09:19:01+00:00 -->
- [[#2721](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2721)] New BindPlane OP Management console on GKE SecOps blueprint ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-12-17 21:16:40+00:00 -->
- [[#2771](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2771)] Use separate versions.tofu for OpenTofu constraints ([wiktorn](https://github.com/wiktorn)) <!-- 2024-12-17 11:29:04+00:00 -->
- [[#2769](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2769)] Support customizable resource names to fast stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 18:07:28+00:00 -->
- [[#2768](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2768)] Support customizable resource names in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-12-16 16:46:34+00:00 -->
- [[#2765](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2765)] Update issue templates ([juliocc](https://github.com/juliocc)) <!-- 2024-12-12 12:40:47+00:00 -->
- [[#2736](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2736)] Add confidential compute support to google_dataproc_cluster module, bump provider versions ([steenblik](https://github.com/steenblik)) <!-- 2024-12-10 15:39:48+00:00 -->

## [v36.0.1](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v36.0.1) - 2024-11-23

### FAST

- [[#2731](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2731)] Add missing role to FAST stage 0 org-level delegated IAM grants ([ludoo](https://github.com/ludoo)) <!-- 2024-11-23 06:58:13+00:00 -->

### TOOLS

- [[#2730](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2730)] Run tests and linting when pushing to master or fast-dev ([juliocc](https://github.com/juliocc)) <!-- 2024-11-22 19:21:38+00:00 -->

## [v36.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v36.0.0) - 2024-11-22

### BLUEPRINTS

- [[#2648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2648)] Refactor of FAST resource management and subsequent stages ([ludoo](https://github.com/ludoo)) <!-- 2024-10-31 15:55:55+00:00 -->

### FAST

- [[#2714](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2714)] Remove stale resman validation ([juliocc](https://github.com/juliocc)) <!-- 2024-11-18 16:00:06+00:00 -->
- [[#2707](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2707)] Expose `factories_config` for resman top level folders ([juliocc](https://github.com/juliocc)) <!-- 2024-11-17 22:54:56+00:00 -->
- [[#2701](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2701)] Allow disabling network security stage ([juliocc](https://github.com/juliocc)) <!-- 2024-11-17 09:04:18+00:00 -->
- [[#2697](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2697)] Remove REGIONAL/MULTI_REGIONAL buckets from FAST ([juliocc](https://github.com/juliocc)) <!-- 2024-11-16 10:14:47+00:00 -->
- [[#2693](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2693)] Unify usage of top level folders short_name ([juliocc](https://github.com/juliocc)) <!-- 2024-11-15 12:56:46+00:00 -->
- [[#2694](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2694)] Make project iam viewer name consistent with GCP naming ([juliocc](https://github.com/juliocc)) <!-- 2024-11-15 10:48:37+00:00 -->
- [[#2688](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2688)] Streamline environments variable across stages ([ludoo](https://github.com/ludoo)) <!-- 2024-11-15 09:22:18+00:00 -->
- [[#2685](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2685)] Add missing billing roles to project factory ro SA in stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-11-14 10:41:30+00:00 -->
- [[#2683](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2683)] Add missing roles to project factory ro SA in stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-11-14 09:25:51+00:00 -->
- [[#2656](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2656)] Fix permadiff in bootstrap IAM ([ludoo](https://github.com/ludoo)) <!-- 2024-11-01 14:56:07+00:00 -->
- [[#2652](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2652)] Final fixes for v36.0.0-rc1 ([ludoo](https://github.com/ludoo)) <!-- 2024-10-31 16:47:11+00:00 -->
- [[#2648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2648)] **incompatible change:** Refactor of FAST resource management and subsequent stages ([ludoo](https://github.com/ludoo)) <!-- 2024-10-31 15:55:55+00:00 -->

### MODULES

- [[#2648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2648)] Refactor of FAST resource management and subsequent stages ([ludoo](https://github.com/ludoo)) <!-- 2024-10-31 15:55:55+00:00 -->

### TOOLS

- [[#2688](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2688)] Streamline environments variable across stages ([ludoo](https://github.com/ludoo)) <!-- 2024-11-15 09:22:18+00:00 -->
- [[#2660](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2660)] Refactor changelog for the new release process ([ludoo](https://github.com/ludoo)) <!-- 2024-11-11 10:59:45+00:00 -->
- [[#2648](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2648)] Refactor of FAST resource management and subsequent stages ([ludoo](https://github.com/ludoo)) <!-- 2024-10-31 15:55:55+00:00 -->

## [v35.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v35.1.0) - 2024-11-22

### BLUEPRINTS

- [[#2706](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2706)] Added min_instances, max_instances, min_throughput and max_throughtpu… ([apichick](https://github.com/apichick)) <!-- 2024-11-21 08:05:12+00:00 -->
- [[#2712](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2712)] Add hierarchical namespace support to GCS module ([juliocc](https://github.com/juliocc)) <!-- 2024-11-18 11:41:49+00:00 -->
- [[#2705](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2705)] Added outputs to apigee-x-foundations blueprint (PSC NEGs) ([apichick](https://github.com/apichick)) <!-- 2024-11-18 07:36:49+00:00 -->
- [[#2704](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2704)] Added outputs to apigee-x-foundations blueprint (instances and lbs) ([apichick](https://github.com/apichick)) <!-- 2024-11-17 16:28:30+00:00 -->
- [[#2514](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2514)] New SecOps blueprints section and SecOps GKE Forwarder ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-11-05 13:41:37+00:00 -->
- [[#2658](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2658)] Update service agents spec ([juliocc](https://github.com/juliocc)) <!-- 2024-11-05 11:10:23+00:00 -->
- [[#2659](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2659)] Fix Vertex MLOps blueprint  ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-05 10:22:43+00:00 -->
- [[#2632](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2632)] Migrate blueprints/data-solutions/vertex-mlops to google_workbench_instance ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-04 09:34:54+00:00 -->
- [[#2631](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2631)] fix Vertex-ML-Ops e2e tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-04 09:13:33+00:00 -->

### FAST

- [[#2715](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2715)] Allow setting GCS location default/override in project factory ([ludoo](https://github.com/ludoo)) <!-- 2024-11-18 16:45:52+00:00 -->
- [[#2640](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2640)] Add Automation Service Accounts Output ([joshw123](https://github.com/joshw123)) <!-- 2024-11-17 17:29:06+00:00 -->
- [[#2681](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2681)] Keeping my contributor status :) ([drebes](https://github.com/drebes)) <!-- 2024-11-13 20:28:44+00:00 -->
- [[#2680](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2680)] Swap groups_iam/iam_group for iam_by_principals in bootstrap README ([robrankin](https://github.com/robrankin)) <!-- 2024-11-13 15:33:41+00:00 -->

### MODULES

- [[#2726](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2726)] enable_private_path_for_google_cloud_services added to CloudSQL ([fulyagonultas](https://github.com/fulyagonultas)) <!-- 2024-11-22 13:08:34+00:00 -->
- [[#2727](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2727)] Fix typo on maintenance config ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-11-22 09:35:45+00:00 -->
- [[#2706](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2706)] Added min_instances, max_instances, min_throughput and max_throughtpu… ([apichick](https://github.com/apichick)) <!-- 2024-11-21 08:05:12+00:00 -->
- [[#2719](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2719)] Allow factory files to be empty ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-11-21 07:41:24+00:00 -->
- [[#2723](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2723)] Fix not setting user defined password ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-20 09:55:00+00:00 -->
- [[#2716](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2716)] Add support for workload_metadata_config in Standard GKE clusters ([Tirthankar17](https://github.com/Tirthankar17)) <!-- 2024-11-20 09:36:10+00:00 -->
- [[#2720](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2720)] Add location to cert-manager issuance config and fix issuance config reference ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-11-19 12:27:11+00:00 -->
- [[#2715](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2715)] Allow setting GCS location default/override in project factory ([ludoo](https://github.com/ludoo)) <!-- 2024-11-18 16:45:52+00:00 -->
- [[#2689](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2689)] add GPU options to compute-vm module ([ooshrioo](https://github.com/ooshrioo)) <!-- 2024-11-18 15:40:38+00:00 -->
- [[#2712](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2712)] Add hierarchical namespace support to GCS module ([juliocc](https://github.com/juliocc)) <!-- 2024-11-18 11:41:49+00:00 -->
- [[#2711](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2711)] Allow providing network for Direct VPC access ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-18 09:25:20+00:00 -->
- [[#2640](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2640)] Add Automation Service Accounts Output ([joshw123](https://github.com/joshw123)) <!-- 2024-11-17 17:29:06+00:00 -->
- [[#2702](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2702)] Move direct vpc out of BETA ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-16 11:52:50+00:00 -->
- [[#2700](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2700)] Fix non-empty plan after mixing CloudSQL with other mounts ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-16 10:55:37+00:00 -->
- [[#2699](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2699)] Fix E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-16 10:02:16+00:00 -->
- [[#2692](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2692)] Fix examples for GCS mount ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-15 08:58:01+00:00 -->
- [[#2687](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2687)] Fix initial user on secondary cluster issue ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-11-14 21:20:38+00:00 -->
- [[#2686](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2686)] Fix gcs & NFS mounts for cloud-run-v2 service ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-14 12:33:21+00:00 -->
- [[#2682](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2682)] Add support for service account in pubsub module bigquery subscriptions ([ludoo](https://github.com/ludoo)) <!-- 2024-11-14 11:05:37+00:00 -->
- [[#2676](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2676)] Fix "inconsistent conditional result types" error in `modules/vpc-sc` ([joelvoss](https://github.com/joelvoss)) <!-- 2024-11-12 09:27:51+00:00 -->
- [[#2673](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2673)] bump modules/README github tag reference ([kaue](https://github.com/kaue)) <!-- 2024-11-11 18:13:12+00:00 -->
- [[#2670](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2670)] Fix the location of the GCS and NFS attributes ([wintermi](https://github.com/wintermi)) <!-- 2024-11-11 09:01:16+00:00 -->
- [[#2669](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2669)] Additional examples for Cloud Run and Cloud SQL ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-10 06:02:30+00:00 -->
- [[#2668](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2668)] SWP: remove condition from `addresses` variable and make it null by default ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-11-09 21:50:47+00:00 -->
- [[#2666](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2666)] Update SWP ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-11-09 12:54:13+00:00 -->
- [[#2657](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2657)] add enable_object_retention argument ([kejti23](https://github.com/kejti23)) <!-- 2024-11-05 16:27:29+00:00 -->
- [[#2658](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2658)] Update service agents spec ([juliocc](https://github.com/juliocc)) <!-- 2024-11-05 11:10:23+00:00 -->
- [[#2632](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2632)] Migrate blueprints/data-solutions/vertex-mlops to google_workbench_instance ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-04 09:34:54+00:00 -->
- [[#2631](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2631)] fix Vertex-ML-Ops e2e tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-11-04 09:13:33+00:00 -->
- [[#2653](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2653)] Add required enabled field introduced in Terraform version 5.41.0 ([jacobmammoliti](https://github.com/jacobmammoliti)) <!-- 2024-11-01 07:01:14+00:00 -->

## [v35.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v35.0.0) - 2024-10-30
<!-- None < 2024-09-05 10:07:19+00:00 -->

### BLUEPRINTS

- [[#2643](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2643)] Add codespell to pre-commit  ([wiktorn](https://github.com/wiktorn)) <!-- 2024-10-30 09:30:37+00:00 -->
- [[#2629](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2629)] Bump cookie and express in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-10-17 07:11:45+00:00 -->
- [[#2623](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2623)] Bump cookie and express in /blueprints/gke/binauthz/image ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-10-15 14:05:52+00:00 -->
- [[#2609](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2609)] Add support for bundling net monitoring tool in a Docker image, and deploying via CR Job ([ludoo](https://github.com/ludoo)) <!-- 2024-10-07 12:56:09+00:00 -->
- [[#2585](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2585)] Apigee x foundations certificate manager ([apichick](https://github.com/apichick)) <!-- 2024-09-24 06:49:36+00:00 -->
- [[#2584](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2584)] README fixes to FAST docs ([skalolazka](https://github.com/skalolazka)) <!-- 2024-09-19 13:23:40+00:00 -->
- [[#2574](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2574)] Bump path-to-regexp and express in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-09-18 08:21:22+00:00 -->
- [[#2573](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2573)] Bump path-to-regexp and express in /blueprints/gke/binauthz/image ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-09-18 08:09:06+00:00 -->
- [[#2536](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2536)] **incompatible change:** Add support for google provider 6.x ([sruffilli](https://github.com/sruffilli)) <!-- 2024-09-05 10:35:59+00:00 -->

### FAST

- [[#2649](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2649)] Clarify fast-dev purpose ([juliocc](https://github.com/juliocc)) <!-- 2024-10-30 14:08:04+00:00 -->
- [[#2643](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2643)] Add codespell to pre-commit  ([wiktorn](https://github.com/wiktorn)) <!-- 2024-10-30 09:30:37+00:00 -->
- [[#2641](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2641)] Adding DNS for GKE control plane to private google access APIs ([aurelienlegrand](https://github.com/aurelienlegrand)) <!-- 2024-10-29 13:09:26+00:00 -->
- [[#2630](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2630)] [FAST] Fix stage 2 simple NVA wrong location - causing test failures ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-10-18 12:43:03+00:00 -->
- [[#2611](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2611)] Add TFE integration for backend and CICD ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-10-16 06:01:39+00:00 -->
- [[#2620](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2620)] added output for tfvars_globals ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-10-15 07:39:09+00:00 -->
- [[#2544](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2544)] GCVE network mode for 2-networking-b-nva  stage ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-10-15 06:28:15+00:00 -->
- [[#2616](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2616)] Support log exclusions in FAST bootstrap log sinks ([ludoo](https://github.com/ludoo)) <!-- 2024-10-09 07:22:28+00:00 -->
- [[#2604](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2604)] fixed tfe wif definition variables ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-10-03 13:41:31+00:00 -->
- [[#2600](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2600)] FAST: Adds support for PSC transitivity to 2-a ([sruffilli](https://github.com/sruffilli)) <!-- 2024-10-02 09:39:24+00:00 -->
- [[#2598](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2598)] added terraform enterprise/hcp terraform def to wif providers ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-10-01 23:12:49+00:00 -->
- [[#2584](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2584)] README fixes to FAST docs ([skalolazka](https://github.com/skalolazka)) <!-- 2024-09-19 13:23:40+00:00 -->
- [[#2582](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2582)] Make it explicit in FAST docs that stages need to be run once before CI/CD setup ([ludoo](https://github.com/ludoo)) <!-- 2024-09-19 07:43:36+00:00 -->
- [[#2581](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2581)] Update FAST stage diagrams ([ludoo](https://github.com/ludoo)) <!-- 2024-09-19 07:39:35+00:00 -->
- [[#2579](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2579)] FAST resman mt fixes ([ludoo](https://github.com/ludoo)) <!-- 2024-09-19 07:02:04+00:00 -->
- [[#2568](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2568)] Update a few references from 3-project-factory to 2-project-factory ([lyricnz](https://github.com/lyricnz)) <!-- 2024-09-19 05:11:32+00:00 -->
- [[#2558](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2558)] Update variables.tf ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-09-16 08:28:22+00:00 -->
- [[#2564](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2564)] Enables compute.setNewProjectDefaultToZonalDNSOnly and essentialcontacts.allowedContactDomains ([sruffilli](https://github.com/sruffilli)) <!-- 2024-09-13 09:09:55+00:00 -->
- [[#2563](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2563)] Update list of imported org policies ([sruffilli](https://github.com/sruffilli)) <!-- 2024-09-13 07:05:01+00:00 -->

### MODULES

- [[#2642](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2642)] Reorganize ADRs and new versioning ADR ([juliocc](https://github.com/juliocc)) <!-- 2024-10-30 11:39:53+00:00 -->
- [[#2643](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2643)] Add codespell to pre-commit  ([wiktorn](https://github.com/wiktorn)) <!-- 2024-10-30 09:30:37+00:00 -->
- [[#2645](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2645)] feat(modules/secret-manager): add support for version_destroy_ttl ([frits-v](https://github.com/frits-v)) <!-- 2024-10-30 08:54:31+00:00 -->
- [[#2639](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2639)] **incompatible change:** Add option to attach multiple snapshot schedule to disks ([shujaatsscripts](https://github.com/shujaatsscripts)) <!-- 2024-10-28 17:53:43+00:00 -->
- [[#2638](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2638)] Fix ipv6 output in net-vpc module, add support for extra volumes in cloud run v2 module ([ludoo](https://github.com/ludoo)) <!-- 2024-10-24 06:36:21+00:00 -->
- [[#2625](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2625)] Add Project Factory Logging Data Option ([joshw123](https://github.com/joshw123)) <!-- 2024-10-17 10:54:42+00:00 -->
- [[#2617](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2617)] fix(artifact-registry): fix a move issue with tf>1.7 ([NitriKx](https://github.com/NitriKx)) <!-- 2024-10-11 09:41:06+00:00 -->
- [[#2608](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2608)] Additional job attributes in cloud run v2 module ([ludoo](https://github.com/ludoo)) <!-- 2024-10-07 09:45:59+00:00 -->
- [[#2599](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2599)] **incompatible change:** Alloydb variables refactor ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-10-06 09:49:16+00:00 -->
- [[#2606](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2606)] feat: implement the new iam interface in `artifact-registry` ([NitriKx](https://github.com/NitriKx)) <!-- 2024-10-04 13:49:48+00:00 -->
- [[#2595](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2595)] Allow manage existing SSM instance ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-09-27 10:13:30+00:00 -->
- [[#2572](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2572)] Added biglake-catalog module ([apichick](https://github.com/apichick)) <!-- 2024-09-24 15:39:29+00:00 -->
- [[#2593](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2593)] Fix looker README and add custom url for looker instance module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-09-23 09:12:24+00:00 -->
- [[#2590](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2590)] Fix permadiff on iap attribute in net-lb-app-int module ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-09-20 11:35:18+00:00 -->
- [[#2565](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2565)] New looker core module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-09-20 10:12:09+00:00 -->
- [[#2587](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2587)] Project Module CMEK: added CloudRun ([artemBogdantsev](https://github.com/artemBogdantsev)) <!-- 2024-09-20 08:30:06+00:00 -->
- [[#2586](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2586)] Add location for each SSM IAM resource ([lnesteroff](https://github.com/lnesteroff)) <!-- 2024-09-20 07:30:46+00:00 -->
- [[#2569](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2569)] Secure source manager ([apichick](https://github.com/apichick)) <!-- 2024-09-19 10:29:01+00:00 -->
- [[#2570](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2570)] Bigquery dataset routines ([apichick](https://github.com/apichick)) <!-- 2024-09-19 09:13:32+00:00 -->
- [[#2583](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2583)] **incompatible change:** Support secret-level expire time in secret manager module ([ludoo](https://github.com/ludoo)) <!-- 2024-09-19 08:35:44+00:00 -->
- [[#2559](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2559)] Fix e2e tests for cloud run ([wiktorn](https://github.com/wiktorn)) <!-- 2024-09-10 10:04:40+00:00 -->
- [[#2536](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2536)] **incompatible change:** Add support for google provider 6.x ([sruffilli](https://github.com/sruffilli)) <!-- 2024-09-05 10:35:59+00:00 -->

### TOOLS

- [[#2536](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2536)] **incompatible change:** Add support for google provider 6.x ([sruffilli](https://github.com/sruffilli)) <!-- 2024-09-05 10:35:59+00:00 -->

## [v34.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v34.1.0) - 2024-09-05
<!-- 2024-09-05 10:07:19+00:00 < 2024-08-30 08:18:13+00:00 -->

### BLUEPRINTS

- [[#2557](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2557)] Bump provider to 5.43.1 ahead of next release ([juliocc](https://github.com/juliocc)) <!-- 2024-09-04 17:58:07+00:00 -->

### FAST

- [[#2545](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2545)] Add documentation instructions for potential issues in cicd-github and bootstrap stages ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 12:04:44+00:00 -->

### MODULES

- [[#2557](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2557)] Bump provider to 5.43.1 ahead of next release ([juliocc](https://github.com/juliocc)) <!-- 2024-09-04 17:58:07+00:00 -->
- [[#2556](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2556)] Updated the auto pilot gke security posture configuration ([oluakingcp](https://github.com/oluakingcp)) <!-- 2024-09-04 13:53:07+00:00 -->
- [[#2553](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2553)] Added the GKE security_posture configuration ([oluakingcp](https://github.com/oluakingcp)) <!-- 2024-09-04 13:29:18+00:00 -->
- [[#2546](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2546)] Full examples for CMEK examples ([wiktorn](https://github.com/wiktorn)) <!-- 2024-09-04 10:16:50+00:00 -->

### TOOLS

- [[#2557](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2557)] Bump provider to 5.43.1 ahead of next release ([juliocc](https://github.com/juliocc)) <!-- 2024-09-04 17:58:07+00:00 -->
- [[#2552](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2552)] Upload hidden files ([wiktorn](https://github.com/wiktorn)) <!-- 2024-09-03 15:18:21+00:00 -->

## [v34.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v34.0.0) - 2024-08-30
<!-- 2024-08-30 08:18:13+00:00 < 2024-08-01 11:45:37+00:00 -->

### BLUEPRINTS

- [[#2543](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2543)] Prepare v34.0.0 release ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 08:06:33+00:00 -->
- [[#2542](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2542)] Use generic project name in HA VPN over IC blueprint ([juliocc](https://github.com/juliocc)) <!-- 2024-08-30 07:32:21+00:00 -->
- [[#2530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2530)] Add managed folders support to `gcs` module ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 07:30:53+00:00 -->
- [[#2531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2531)] Update stable provider too to 5.43 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 06:49:46+00:00 -->
- [[#2525](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2525)] Bump provider to last release of version 5 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-27 14:50:59+00:00 -->
- [[#2502](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2502)] Add `deletion_policy` to project module ([juliocc](https://github.com/juliocc)) <!-- 2024-08-16 16:33:39+00:00 -->
- [[#2469](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2469)] Fix  E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-08-06 09:49:30+00:00 -->
- [[#2463](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2463)] Typo in README: well know -> well-known ([derailed-dash](https://github.com/derailed-dash)) <!-- 2024-08-03 07:54:55+00:00 -->

### FAST

- [[#2543](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2543)] Prepare v34.0.0 release ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 08:06:33+00:00 -->
- [[#2541](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2541)] Moved blocks and fix to resman for FAST v33-v34 transition ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 07:44:27+00:00 -->
- [[#2484](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2484)] [FAST] TLS inspection support for NGFW Enterprise ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-30 07:15:17+00:00 -->
- [[#2530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2530)] Add managed folders support to `gcs` module ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 07:30:53+00:00 -->
- [[#2511](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2511)] [FAST] Add permissions to nsec-r SA ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-21 18:26:32+00:00 -->
- [[#2509](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2509)] Depend network security stage from fast features in FAST resman stage ([ludoo](https://github.com/ludoo)) <!-- 2024-08-21 06:38:43+00:00 -->
- [[#2505](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2505)] **incompatible change:** Refactor FAST project factory and supporting documentation ([ludoo](https://github.com/ludoo)) <!-- 2024-08-20 16:45:42+00:00 -->
- [[#2499](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2499)] Firewall policy module factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-11 08:12:03+00:00 -->
- [[#2498](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2498)] DNS rpz module factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-10 15:19:28+00:00 -->
- [[#2497](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2497)] Net vpc firewall factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-10 13:04:50+00:00 -->
- [[#2494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2494)] Additional module schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-09 13:58:06+00:00 -->
- [[#2491](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2491)] Organization module factory schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-09 10:22:57+00:00 -->
- [[#2483](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2483)] Add bootstrap output with log destination ids ([juliocc](https://github.com/juliocc)) <!-- 2024-08-08 14:23:38+00:00 -->
- [[#2482](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2482)] [FAST] Rename netsec stage to nsec ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-08 12:30:09+00:00 -->
- [[#2477](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2477)] VPC-SC factory JSON Schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-07 12:09:38+00:00 -->
- [[#2471](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2471)] Rename 1-vpc-sc stage to 1-vpcsc ([juliocc](https://github.com/juliocc)) <!-- 2024-08-06 11:21:55+00:00 -->
- [[#2470](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2470)] Make policyReader binding additive in bootstrap ([juliocc](https://github.com/juliocc)) <!-- 2024-08-06 09:35:38+00:00 -->
- [[#2466](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2466)] [FAST] Sets projects_data_path optional, as in the project factory module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-06 06:27:34+00:00 -->
- [[#2464](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2464)] Fix peering routes config in fast a network stage ([ludoo](https://github.com/ludoo)) <!-- 2024-08-03 20:18:45+00:00 -->
- [[#2460](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2460)] **incompatible change:** VPC-SC as separate FAST stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-08-02 16:04:36+00:00 -->

### MODULES

- [[#2543](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2543)] Prepare v34.0.0 release ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 08:06:33+00:00 -->
- [[#2538](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2538)] Module net-vpc fix for reserved ranges ([jamesdalf](https://github.com/jamesdalf)) <!-- 2024-08-30 05:10:28+00:00 -->
- [[#2539](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2539)] Exposing aws_v4_authentication configuration in global external alb ([okguru1](https://github.com/okguru1)) <!-- 2024-08-29 13:45:50+00:00 -->
- [[#2537](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2537)] Add send_secondary_ip_range_if_empty=true to google_compute_subnetwork ([sruffilli](https://github.com/sruffilli)) <!-- 2024-08-28 14:00:09+00:00 -->
- [[#2533](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2533)] Added the possibility of setting the duration of a GCE instance. ([luigi-bitonti](https://github.com/luigi-bitonti)) <!-- 2024-08-28 09:36:45+00:00 -->
- [[#2535](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2535)] Allow customizable prefix in net-vpc module PSA configs ([ludoo](https://github.com/ludoo)) <!-- 2024-08-28 09:24:13+00:00 -->
- [[#2528](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2528)] Support budget restriction read only ([kejti23](https://github.com/kejti23)) <!-- 2024-08-28 09:08:14+00:00 -->
- [[#2530](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2530)] Add managed folders support to `gcs` module ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 07:30:53+00:00 -->
- [[#2531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2531)] Update stable provider too to 5.43 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 06:49:46+00:00 -->
- [[#2525](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2525)] Bump provider to last release of version 5 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-27 14:50:59+00:00 -->
- [[#2523](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2523)] feat: Add security_policy to backend service configuration ([EmileHofsink](https://github.com/EmileHofsink)) <!-- 2024-08-27 12:19:14+00:00 -->
- [[#2521](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2521)] net-vpc module add overlap CIDR subnet attribute ([jamesdalf](https://github.com/jamesdalf)) <!-- 2024-08-26 19:48:26+00:00 -->
- [[#2518](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2518)] Fix CMEK typo in project module. Part 2 :) ([artemBogdantsev](https://github.com/artemBogdantsev)) <!-- 2024-08-23 17:16:17+00:00 -->
- [[#2517](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2517)] Fix CMEK typo in project module  ([artemBogdantsev](https://github.com/artemBogdantsev)) <!-- 2024-08-23 16:39:21+00:00 -->
- [[#2516](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2516)] Key inconsistency in project-factory ([V0idC0de](https://github.com/V0idC0de)) <!-- 2024-08-23 15:47:51+00:00 -->
- [[#2515](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2515)] Add ca pool object to certification-authority-service module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-23 09:43:01+00:00 -->
- [[#2508](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2508)] Add support for disable default snat ([okguru1](https://github.com/okguru1)) <!-- 2024-08-21 09:43:28+00:00 -->
- [[#2510](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2510)] net-swp module cleanup ([sruffilli](https://github.com/sruffilli)) <!-- 2024-08-21 09:28:20+00:00 -->
- [[#2505](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2505)] **incompatible change:** Refactor FAST project factory and supporting documentation ([ludoo](https://github.com/ludoo)) <!-- 2024-08-20 16:45:42+00:00 -->
- [[#2501](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2501)] Use the `google_tags_location_tag_binding` Terraform resource to bind tags on KMS key rings ([arnodasilva](https://github.com/arnodasilva)) <!-- 2024-08-20 05:43:18+00:00 -->
- [[#2502](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2502)] Add `deletion_policy` to project module ([juliocc](https://github.com/juliocc)) <!-- 2024-08-16 16:33:39+00:00 -->
- [[#2420](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2420)] Add name overrides for Internal and External Load Balancers ([cvanwijck-hub24](https://github.com/cvanwijck-hub24)) <!-- 2024-08-16 06:45:30+00:00 -->
- [[#2499](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2499)] Firewall policy module factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-11 08:12:03+00:00 -->
- [[#2498](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2498)] DNS rpz module factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-10 15:19:28+00:00 -->
- [[#2497](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2497)] Net vpc firewall factory schema ([ludoo](https://github.com/ludoo)) <!-- 2024-08-10 13:04:50+00:00 -->
- [[#2496](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2496)] [fix] certificate authority service returning bad pool id ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-09 16:20:53+00:00 -->
- [[#2493](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2493)] [fix] Fixes errors in certificate-authority-service module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-09 14:58:53+00:00 -->
- [[#2495](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2495)] ensure dns_keys output freshness ([nathou](https://github.com/nathou)) <!-- 2024-08-09 14:33:55+00:00 -->
- [[#2494](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2494)] Additional module schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-09 13:58:06+00:00 -->
- [[#2491](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2491)] Organization module factory schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-09 10:22:57+00:00 -->
- [[#2490](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2490)] Bind schemas to factory files, add support for groups in VPC-SC schema ([wiktorn](https://github.com/wiktorn)) <!-- 2024-08-09 10:08:22+00:00 -->
- [[#2489](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2489)] Extend test collector to include yaml files under tests/schemas/ and fast data files ([juliocc](https://github.com/juliocc)) <!-- 2024-08-09 08:59:00+00:00 -->
- [[#2486](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2486)] Fix failing tests for CloudSQL ([wiktorn](https://github.com/wiktorn)) <!-- 2024-08-08 18:16:53+00:00 -->
- [[#2485](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2485)] Project factory module JSON schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-08 16:43:11+00:00 -->
- [[#2481](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2481)] Adds a new certification authority service (CAS) module ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-08 07:55:49+00:00 -->
- [[#2480](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2480)] Add support for PSC global access to net-address ([juliocc](https://github.com/juliocc)) <!-- 2024-08-07 17:27:03+00:00 -->
- [[#2477](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2477)] VPC-SC factory JSON Schemas ([ludoo](https://github.com/ludoo)) <!-- 2024-08-07 12:09:38+00:00 -->
- [[#2474](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2474)] [fix] Pass optional location variable at certificates creation ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-07 07:05:57+00:00 -->
- [[#2476](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2476)] Cloud run v2 custom audiences ([apichick](https://github.com/apichick)) <!-- 2024-08-07 06:54:36+00:00 -->
- [[#2475](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2475)] Cloud run v2 output uri ([apichick](https://github.com/apichick)) <!-- 2024-08-06 20:09:19+00:00 -->
- [[#2472](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2472)] Fix grammar in net-vpc-peering preconditions ([juliocc](https://github.com/juliocc)) <!-- 2024-08-06 12:27:31+00:00 -->
- [[#2469](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2469)] Fix  E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-08-06 09:49:30+00:00 -->
- [[#2460](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2460)] **incompatible change:** VPC-SC as separate FAST stage 1 ([ludoo](https://github.com/ludoo)) <!-- 2024-08-02 16:04:36+00:00 -->

### TOOLS

- [[#2543](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2543)] Prepare v34.0.0 release ([ludoo](https://github.com/ludoo)) <!-- 2024-08-30 08:06:33+00:00 -->
- [[#2531](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2531)] Update stable provider too to 5.43 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-28 06:49:46+00:00 -->
- [[#2525](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2525)] Bump provider to last release of version 5 ([juliocc](https://github.com/juliocc)) <!-- 2024-08-27 14:50:59+00:00 -->
- [[#2520](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2520)] Add e2e pubusb errors ([juliocc](https://github.com/juliocc)) <!-- 2024-08-26 17:55:33+00:00 -->
- [[#2492](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2492)] Add schema testing to PR workflow ([juliocc](https://github.com/juliocc)) <!-- 2024-08-09 13:43:11+00:00 -->
- [[#2488](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2488)] Introduce YAML schema validation for YAML examples ([juliocc](https://github.com/juliocc)) <!-- 2024-08-08 21:09:22+00:00 -->
- [[#2487](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2487)] Example testing improvements ([juliocc](https://github.com/juliocc)) <!-- 2024-08-08 19:22:27+00:00 -->

## [v33.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v33.0.0) - 2024-08-01

### BLUEPRINTS

- [[#2450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2450)] Remove "constraints/" from org policy names ([juliocc](https://github.com/juliocc)) <!-- 2024-07-29 13:15:04+00:00 -->
- [[#2448](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2448)] Add generic URL output to modules/artifiact-registry ([juliocc](https://github.com/juliocc)) <!-- 2024-07-25 08:33:01+00:00 -->
- [[#2423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2423)] **incompatible change:** Refactor service agent management ([juliocc](https://github.com/juliocc)) <!-- 2024-07-23 20:05:38+00:00 -->
- [[#2433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2433)] **incompatible change:** Reintroduce docker image path output in AR module ([ludoo](https://github.com/ludoo)) <!-- 2024-07-20 06:49:59+00:00 -->
- [[#2416](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2416)] Add support for sqlAssertion AutoDQ rule type in dataplex-datascan ([jayBana](https://github.com/jayBana)) <!-- 2024-07-09 21:29:45+00:00 -->
- [[#2395](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2395)] Fix tutorial error. ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-29 06:55:33+00:00 -->
- [[#2396](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2396)] **incompatible change:** Update `modules/artifact-registry` with newly-released features. ([juliocc](https://github.com/juliocc)) <!-- 2024-06-28 17:52:25+00:00 -->
- [[#2392](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2392)] Added forward_proxy_uri to apigee environments in apigee-x-foundation… ([apichick](https://github.com/apichick)) <!-- 2024-06-27 17:48:24+00:00 -->
- [[#2389](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2389)] Several wording and typos updates  ([bluPhy](https://github.com/bluPhy)) <!-- 2024-06-27 05:36:19+00:00 -->
- [[#2382](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2382)] Fixes related to Apigee KMS keys ([apichick](https://github.com/apichick)) <!-- 2024-06-26 06:12:26+00:00 -->
- [[#2372](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2372)] Added spanner-instance module ([apichick](https://github.com/apichick)) <!-- 2024-06-23 17:25:22+00:00 -->

### FAST

- [[#2410](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2410)] [FAST] Add basic NGFW enterprise stage ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-08-01 09:41:31+00:00 -->
- [[#2450](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2450)] Remove "constraints/" from org policy names ([juliocc](https://github.com/juliocc)) <!-- 2024-07-29 13:15:04+00:00 -->
- [[#2397](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2397)] NCC in 2-net-a-simple ([sruffilli](https://github.com/sruffilli)) <!-- 2024-07-25 16:03:09+00:00 -->
- [[#2446](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2446)] Remove alpha from gcloud storage cp as it moved to GA ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-07-24 20:46:43+00:00 -->
- [[#2444](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2444)] Add context to net-vpc factory ([sruffilli](https://github.com/sruffilli)) <!-- 2024-07-24 13:54:20+00:00 -->
- [[#2423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2423)] **incompatible change:** Refactor service agent management ([juliocc](https://github.com/juliocc)) <!-- 2024-07-23 20:05:38+00:00 -->
- [[#2440](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2440)] FAST ng: stage 0 environments and VPC-SC IaC resources ([ludoo](https://github.com/ludoo)) <!-- 2024-07-23 09:52:39+00:00 -->
- [[#2430](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2430)] FAST: IAM cleanups to reflect PF changes ([sruffilli](https://github.com/sruffilli)) <!-- 2024-07-18 12:59:30+00:00 -->
- [[#2417](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2417)] Allow description to be set for FAST-managed tags ([juliocc](https://github.com/juliocc)) <!-- 2024-07-09 16:55:21+00:00 -->
- [[#2412](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2412)] [FAST] Housekeeping in CICD workflow templates and extra stage ([jayBana](https://github.com/jayBana)) <!-- 2024-07-08 12:40:33+00:00 -->
- [[#2411](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2411)] [FAST] Fix IAM bindings to impersonate resman CICD SAs at bootstrap stage ([jayBana](https://github.com/jayBana)) <!-- 2024-07-08 10:58:41+00:00 -->
- [[#2404](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2404)] Documented new GCVE design options ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-07-02 14:46:55+00:00 -->
- [[#2402](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2402)] gitlab workflow template fixes #2401 ([sudhirrs](https://github.com/sudhirrs)) <!-- 2024-07-01 09:42:55+00:00 -->
- [[#2389](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2389)] Several wording and typos updates  ([bluPhy](https://github.com/bluPhy)) <!-- 2024-06-27 05:36:19+00:00 -->
- [[#2378](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2378)] Add wording for SCC Enterprise to FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-06-24 17:03:07+00:00 -->

### MODULES

- [[#2459](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2459)] Allow user to override peerings names ([juliocc](https://github.com/juliocc)) <!-- 2024-07-31 15:13:22+00:00 -->
- [[#2457](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2457)] update readme with cross project backend external regional/global LB - review ([vivianvarela](https://github.com/vivianvarela)) <!-- 2024-07-30 15:28:14+00:00 -->
- [[#2454](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2454)] Add support for dry-run org policies ([juliocc](https://github.com/juliocc)) <!-- 2024-07-30 13:12:57+00:00 -->
- [[#2456](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2456)] Manage lifecycle of cloud functions v2 IAM ([ludoo](https://github.com/ludoo)) <!-- 2024-07-30 12:08:05+00:00 -->
- [[#2449](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2449)] Add moved blocks for the service networking service agent and IAM ([juliocc](https://github.com/juliocc)) <!-- 2024-07-25 12:01:21+00:00 -->
- [[#2448](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2448)] **incompatible change:** Add generic URL output to modules/artifact-registry ([juliocc](https://github.com/juliocc)) <!-- 2024-07-25 08:33:01+00:00 -->
- [[#2447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2447)] Fix wrong expression in compute-mig module ([bz-canva](https://github.com/bz-canva)) <!-- 2024-07-25 05:26:26+00:00 -->
- [[#2445](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2445)] Override primary flag for the storage transfer service agent ([juliocc](https://github.com/juliocc)) <!-- 2024-07-24 14:12:56+00:00 -->
- [[#2444](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2444)] Add context to net-vpc factory ([sruffilli](https://github.com/sruffilli)) <!-- 2024-07-24 13:54:20+00:00 -->
- [[#2443](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2443)] Project service agents moved block and enabled services ([ludoo](https://github.com/ludoo)) <!-- 2024-07-24 12:02:53+00:00 -->
- [[#2423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2423)] **incompatible change:** Refactor service agent management ([juliocc](https://github.com/juliocc)) <!-- 2024-07-23 20:05:38+00:00 -->
- [[#2439](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2439)] **incompatible change:** Remove default values to secondary range names in GKE cluster modules ([fulyagonultas](https://github.com/fulyagonultas)) <!-- 2024-07-22 20:20:58+00:00 -->
- [[#2437](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2437)] Add coalesce to factory fw policies to support empty yaml files ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-07-22 15:40:22+00:00 -->
- [[#2436](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2436)] Allow disabling topic creation in GCS module notification ([ludoo](https://github.com/ludoo)) <!-- 2024-07-22 10:51:26+00:00 -->
- [[#2433](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2433)] **incompatible change:** Reintroduce docker image path output in AR module ([ludoo](https://github.com/ludoo)) <!-- 2024-07-20 06:49:59+00:00 -->
- [[#2424](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2424)] E2E tests for ncc-spoke-ra ([wiktorn](https://github.com/wiktorn)) <!-- 2024-07-13 11:54:34+00:00 -->
- [[#2427](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2427)] Fix Cloud Function v1/v2 E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-07-13 11:43:05+00:00 -->
- [[#2421](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2421)] fix cloudbuild service account email ([nathou](https://github.com/nathou)) <!-- 2024-07-11 13:31:04+00:00 -->
- [[#2418](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2418)] Adding support for DWS for GKE nodepools ([aurelienlegrand](https://github.com/aurelienlegrand)) <!-- 2024-07-10 13:18:12+00:00 -->
- [[#2416](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2416)] Add support for sqlAssertion AutoDQ rule type in dataplex-datascan ([jayBana](https://github.com/jayBana)) <!-- 2024-07-09 21:29:45+00:00 -->
- [[#2406](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2406)] **incompatible change:** Adding TPU limits for GKE cluster node auto-provisioning (NAP) ([aurelienlegrand](https://github.com/aurelienlegrand)) <!-- 2024-07-09 09:26:30+00:00 -->
- [[#2415](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2415)] Added certificate_manager_certificates to app load balancers ([apichick](https://github.com/apichick)) <!-- 2024-07-09 05:36:06+00:00 -->
- [[#2413](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2413)] **incompatible change:** Add E2E tests for Cloud Functions and fix perma-diff ([wiktorn](https://github.com/wiktorn)) <!-- 2024-07-08 14:14:21+00:00 -->
- [[#2409](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2409)] Adds support for external SPGs to net-firewall-policy ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-07-06 10:33:09+00:00 -->
- [[#2407](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2407)] Allow project factory projects to override name ([juliocc](https://github.com/juliocc)) <!-- 2024-07-04 18:14:04+00:00 -->
- [[#2405](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2405)] Adding placement_policy for GKE nodepools (ex: GPU compact placement or TPU topology) ([aurelienlegrand](https://github.com/aurelienlegrand)) <!-- 2024-07-03 10:21:31+00:00 -->
- [[#2400](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2400)] Add info about roles for connectors service agent ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-30 18:17:51+00:00 -->
- [[#2396](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2396)] **incompatible change:** Update `modules/artifact-registry` with newly-released features. ([juliocc](https://github.com/juliocc)) <!-- 2024-06-28 17:52:25+00:00 -->
- [[#2393](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2393)] Add support for SSL policy to net-lb-app-int module ([ludoo](https://github.com/ludoo)) <!-- 2024-06-28 07:03:10+00:00 -->
- [[#2387](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2387)] Added certificate-manager module ([apichick](https://github.com/apichick)) <!-- 2024-06-27 13:05:35+00:00 -->
- [[#2390](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2390)] Add AssuredWorkload support to the folder module ([averbuks](https://github.com/averbuks)) <!-- 2024-06-27 12:28:17+00:00 -->
- [[#2384](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2384)] Allow Cloud NAT to only use secondary ranges ([juliocc](https://github.com/juliocc)) <!-- 2024-06-27 08:05:45+00:00 -->
- [[#2388](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2388)] Added missing links to firestore module is READMEs. ([apichick](https://github.com/apichick)) <!-- 2024-06-27 06:54:03+00:00 -->
- [[#2389](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2389)] Several wording and typos updates  ([bluPhy](https://github.com/bluPhy)) <!-- 2024-06-27 05:36:19+00:00 -->
- [[#2374](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2374)] Added firestore module ([apichick](https://github.com/apichick)) <!-- 2024-06-26 12:18:42+00:00 -->
- [[#2380](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2380)] Added private_endpoint_subnetwork parameters to GKE standard and autopilot modules ([luigi-bitonti](https://github.com/luigi-bitonti)) <!-- 2024-06-25 14:16:01+00:00 -->
- [[#2370](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2370)] Apigee - Add forward_proxy_uri support on environment resource ([diogo-j-n-teixeira](https://github.com/diogo-j-n-teixeira)) <!-- 2024-06-25 07:50:19+00:00 -->
- [[#2376](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2376)] Removed advertised_groups ALL_VPC_SUBNETS, ALL_VPC_SUBNETS as they ar… ([apichick](https://github.com/apichick)) <!-- 2024-06-24 07:15:20+00:00 -->
- [[#2375](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2375)] Minor fixes in workstations IAM ([apichick](https://github.com/apichick)) <!-- 2024-06-24 06:59:29+00:00 -->
- [[#2372](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2372)] Added spanner-instance module ([apichick](https://github.com/apichick)) <!-- 2024-06-23 17:25:22+00:00 -->
- [[#2373](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2373)] Added expire_time option to the secret-manager module ([deanosaurx](https://github.com/deanosaurx)) <!-- 2024-06-23 15:20:10+00:00 -->
- [[#2371](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2371)] Support build service account in cloud function v2 module ([ludoo](https://github.com/ludoo)) <!-- 2024-06-21 18:19:29+00:00 -->
- [[#2369](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2369)] Add example, tests and fix for Google APIs PSC endpoint ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-20 10:44:43+00:00 -->
- [[#2368](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2368)] Fix for plan not in sync when creating billing budgets in project factory #2365 ([sudhirrs](https://github.com/sudhirrs)) <!-- 2024-06-20 05:23:20+00:00 -->
- [[#2366](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2366)] Added additional range field to GKE standand and autopilot ([luigi-bitonti](https://github.com/luigi-bitonti)) <!-- 2024-06-18 12:17:09+00:00 -->

### TOOLS

- [[#2452](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2452)] Add `--extra-files` option to plan_summary.py cmd ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-07-30 09:29:19+00:00 -->
- [[#2445](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2445)] Override primary flag for the storage transfer service agent ([juliocc](https://github.com/juliocc)) <!-- 2024-07-24 14:12:56+00:00 -->
- [[#2423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2423)] **incompatible change:** Refactor service agent management ([juliocc](https://github.com/juliocc)) <!-- 2024-07-23 20:05:38+00:00 -->
- [[#2441](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2441)] Add commit id at the end of README ([juliocc](https://github.com/juliocc)) <!-- 2024-07-23 10:04:18+00:00 -->
- [[#2413](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2413)] **incompatible change:** Add E2E tests for Cloud Functions and fix perma-diff ([wiktorn](https://github.com/wiktorn)) <!-- 2024-07-08 14:14:21+00:00 -->
- [[#2399](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2399)] Test different versions of Terraform ([wiktorn](https://github.com/wiktorn)) <!-- 2024-07-05 11:21:41+00:00 -->

## [v32.0.1](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v32.0.1) - 2024-07-26
<!-- 2024-07-26 05:52:59+00:00 < 2024-06-16 07:51:14+00:00 -->

### MODULES

- [[#2447](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2447)] Fix wrong expression in compute-mig module ([bz-canva](https://github.com/bz-canva)) <!-- 2024-07-25 05:26:26+00:00 -->

## [v32.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v32.0.0) - 2024-06-16

### BLUEPRINTS

- [[#2361](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2361)] **incompatible change:** Support GCS objects in cloud function modules bundles ([ludoo](https://github.com/ludoo)) <!-- 2024-06-14 11:44:01+00:00 -->
- [[#2358](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2358)] **incompatible change:** Support pre-made bundle archives in cloud function modules ([ludoo](https://github.com/ludoo)) <!-- 2024-06-13 12:58:23+00:00 -->
- [[#2347](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2347)] Add GCVE Logging and Monitoring Blueprint ([KonradSchieban](https://github.com/KonradSchieban)) <!-- 2024-06-11 14:36:23+00:00 -->
- [[#2356](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2356)] Add Terraform installation step to meet the versions.tf requirements ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-11 13:40:31+00:00 -->
- [[#2355](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2355)] Bump @grpc/grpc-js from 1.10.7 to 1.10.9 in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-06-11 05:21:41+00:00 -->
- [[#2341](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2341)] Alloydb add support for psc ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-06-05 11:39:03+00:00 -->
- [[#2328](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2328)] [FAST] Rename stage 2-networking-d-separate-envs to 2-networking-c-separate-envs ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-05-31 06:09:31+00:00 -->
- [[#2326](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2326)] Add pre-commit hook configuration ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-30 17:35:09+00:00 -->
- [[#2299](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2299)] Kong Gateway on GKE offloading to Cloud Run ([juliodiez](https://github.com/juliodiez)) <!-- 2024-05-29 14:26:25+00:00 -->
- [[#2317](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2317)] resource_labels added to the node_config nodepool ([fulyagonultas](https://github.com/fulyagonultas)) <!-- 2024-05-29 12:56:15+00:00 -->
- [[#2106](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2106)] Gitlab Runner blueprint ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-27 08:34:35+00:00 -->
- [[#2303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2303)] **incompatible change:** Remove default location from gcs module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-24 07:02:33+00:00 -->
- [[#2296](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2296)] Bump requests from 2.31.0 to 2.32.0 in /blueprints/cloud-operations/network-quota-monitoring/src ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-05-21 07:20:53+00:00 -->
- [[#2284](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2284)] **incompatible change:** Unify VPN and Peering FAST stages ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-16 09:18:32+00:00 -->

### DOCUMENTATION

- [[#2106](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2106)] Gitlab Runner blueprint ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-27 08:34:35+00:00 -->

### FAST

- [[#2353](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2353)] Add main project factory service account ([ludoo](https://github.com/ludoo)) <!-- 2024-06-10 10:23:30+00:00 -->
- [[#2352](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2352)] **incompatible change:** Remove support for source repositories from FAST CI/CD ([ludoo](https://github.com/ludoo)) <!-- 2024-06-10 09:02:55+00:00 -->
- [[#2344](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2344)] Fix typos in documentation ([albertogeniola](https://github.com/albertogeniola)) <!-- 2024-06-07 14:32:06+00:00 -->
- [[#2340](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2340)] Fix wrong documentation reference to tfvars ([albertogeniola](https://github.com/albertogeniola)) <!-- 2024-06-04 14:23:08+00:00 -->
- [[#2337](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2337)] DNS policy fix ([sruffilli](https://github.com/sruffilli)) <!-- 2024-06-03 06:25:35+00:00 -->
- [[#2335](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2335)] Add perimeter ids in vpc-sc module outputs, fix vpc-sc in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-31 18:08:00+00:00 -->
- [[#2334](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2334)] Support setting IAM for FAST tags in resource management stage ([ludoo](https://github.com/ludoo)) <!-- 2024-05-31 12:57:14+00:00 -->
- [[#2333](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2333)] Fix resman top-level folders variable types ([ludoo](https://github.com/ludoo)) <!-- 2024-05-31 12:45:32+00:00 -->
- [[#2332](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2332)] Fix dns policy ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-31 11:27:31+00:00 -->
- [[#2331](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2331)] Enable hierarchy in fast project factory ([ludoo](https://github.com/ludoo)) <!-- 2024-05-31 11:11:13+00:00 -->
- [[#2330](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2330)] Update PGA domains ([juliocc](https://github.com/juliocc)) <!-- 2024-05-31 10:53:50+00:00 -->
- [[#2329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2329)] FAST: Enable networkconnectivity when using NCC-RA in 2-b ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-31 08:22:24+00:00 -->
- [[#2328](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2328)] [FAST] Rename stage 2-networking-d-separate-envs to 2-networking-c-separate-envs ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-05-31 06:09:31+00:00 -->
- [[#2325](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2325)] Fix restrictAllowedGenerations org policy example ([juliocc](https://github.com/juliocc)) <!-- 2024-05-30 12:19:24+00:00 -->
- [[#2317](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2317)] resource_labels added to the node_config nodepool ([fulyagonultas](https://github.com/fulyagonultas)) <!-- 2024-05-29 12:56:15+00:00 -->
- [[#2319](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2319)] Pbrumblay/clarify org policy tags ([pbrumblay](https://github.com/pbrumblay)) <!-- 2024-05-29 06:19:39+00:00 -->
- [[#2309](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2309)] **incompatible change:** Merge FAST C and E network stages into a new B stage. ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-28 15:27:28+00:00 -->
- [[#2315](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2315)] FAST: Obsolete assets cleanup ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-28 09:35:13+00:00 -->
- [[#2305](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2305)] FAST MT: Readme updates and more prefix validation  ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-24 10:01:55+00:00 -->
- [[#2232](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2232)] New extra stage for FAST gitlab setup ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-22 07:17:14+00:00 -->
- [[#2294](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2294)] Avoid unnecessary terraform plans for closed (unmerged) PRs ([pbrumblay](https://github.com/pbrumblay)) <!-- 2024-05-21 13:03:07+00:00 -->
- [[#2298](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2298)] Adjust list of imported org policies to official docs ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-21 09:27:57+00:00 -->
- [[#2297](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2297)] Add support for tenant factory CI/CD ([ludoo](https://github.com/ludoo)) <!-- 2024-05-21 08:39:47+00:00 -->
- [[#2292](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2292)] [FAST] fix: tenant-factory logging bucket project ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-05-20 16:51:12+00:00 -->
- [[#2290](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2290)] Add wif permissions to bootstrap tf SA ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-20 16:15:23+00:00 -->
- [[#2289](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2289)] Fix mt diagram and broken link ([ludoo](https://github.com/ludoo)) <!-- 2024-05-18 21:53:49+00:00 -->
- [[#2288](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2288)] Ignore test resource data in new network stage, split out fast variables ([ludoo](https://github.com/ludoo)) <!-- 2024-05-17 13:30:57+00:00 -->
- [[#2286](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2286)] Switch FAST stages 0-1s to excalidraw diagrams ([ludoo](https://github.com/ludoo)) <!-- 2024-05-17 09:10:13+00:00 -->
- [[#2287](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2287)] **incompatible change:** FAST: Cleanup/harmonization of Simple and NVA net stages ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-16 13:49:16+00:00 -->
- [[#2284](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2284)] **incompatible change:** Unify VPN and Peering FAST stages ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-16 09:18:32+00:00 -->
- [[#2254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2254)] **incompatible change:** FAST: add top-level folders and restructure teams/tenants in resman ([ludoo](https://github.com/ludoo)) <!-- 2024-05-15 09:17:13+00:00 -->

### MODULES

- [[#2364](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2364)] Relax dataproc master config type ([ludoo](https://github.com/ludoo)) <!-- 2024-06-14 14:19:57+00:00 -->
- [[#2363](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2363)] Add support for different endpoint types for Cloud NAT ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-14 13:37:58+00:00 -->
- [[#2362](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2362)] Strip bucket name from bundle URI in cloud function modules ([ludoo](https://github.com/ludoo)) <!-- 2024-06-14 12:31:01+00:00 -->
- [[#2361](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2361)] **incompatible change:** Support GCS objects in cloud function modules bundles ([ludoo](https://github.com/ludoo)) <!-- 2024-06-14 11:44:01+00:00 -->
- [[#2360](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2360)] Validate bundle, use pathexpand in cloud function modules ([ludoo](https://github.com/ludoo)) <!-- 2024-06-14 07:23:50+00:00 -->
- [[#2359](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2359)] Don't compute checksum in cloud function modules for static bundles ([ludoo](https://github.com/ludoo)) <!-- 2024-06-13 16:08:12+00:00 -->
- [[#2358](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2358)] **incompatible change:** Support pre-made bundle archives in cloud function modules ([ludoo](https://github.com/ludoo)) <!-- 2024-06-13 12:58:23+00:00 -->
- [[#2357](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2357)] Add use_table_schema parameter for PubSub subscription to BigQuery ([mdaddetta](https://github.com/mdaddetta)) <!-- 2024-06-12 22:36:19+00:00 -->
- [[#2354](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2354)] Use var.vpc_config.subnetwork in NEGs when var.neg_config.*.subnetwork is not provided ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-10 14:57:12+00:00 -->
- [[#2351](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2351)] Added missing validation values for backend services ([deanosaurx](https://github.com/deanosaurx)) <!-- 2024-06-09 07:15:22+00:00 -->
- [[#2350](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2350)] Add network tags outputs and examples to project module ([ludoo](https://github.com/ludoo)) <!-- 2024-06-09 05:52:15+00:00 -->
- [[#2341](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2341)] Alloydb add support for psc ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-06-05 11:39:03+00:00 -->
- [[#2339](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2339)] Enable stateful ha in gke cluster standard module ([ludoo](https://github.com/ludoo)) <!-- 2024-06-04 07:51:20+00:00 -->
- [[#2336](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2336)] Add documentation for load balancer changes ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-03 06:47:49+00:00 -->
- [[#2335](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2335)] Add perimeter ids in vpc-sc module outputs, fix vpc-sc in project factory module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-31 18:08:00+00:00 -->
- [[#2321](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2321)] Fixed e2e tests for alloydb module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-30 09:41:15+00:00 -->
- [[#2312](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2312)] Fixes for Alloydb E2E tests ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-29 14:46:15+00:00 -->
- [[#2317](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2317)] resource_labels added to the node_config nodepool ([fulyagonultas](https://github.com/fulyagonultas)) <!-- 2024-05-29 12:56:15+00:00 -->
- [[#2280](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2280)] Secret manager e2etests ([dibaskar-google](https://github.com/dibaskar-google)) <!-- 2024-05-28 07:28:09+00:00 -->
- [[#2307](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2307)] Extend support for tag bindings to more modules ([ludoo](https://github.com/ludoo)) <!-- 2024-05-25 08:42:45+00:00 -->
- [[#2306](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2306)] Internet NEG for internal proxy LB ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-24 10:56:28+00:00 -->
- [[#2304](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2304)] **incompatible change:** Remove default location from container-registry, datacatalog-policy-tag, workstation-cluster ([ludoo](https://github.com/ludoo)) <!-- 2024-05-24 07:20:53+00:00 -->
- [[#2303](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2303)] **incompatible change:** Remove default location from gcs module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-24 07:02:33+00:00 -->
- [[#2301](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2301)] Fix permadiff in cloud nat module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-23 06:38:03+00:00 -->
- [[#2300](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2300)] Add support for shared vpc host to project factory ([ludoo](https://github.com/ludoo)) <!-- 2024-05-22 07:56:34+00:00 -->
- [[#2285](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2285)] New alloydb module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-22 07:40:26+00:00 -->
- [[#2291](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2291)] IPS support for Firewall Policy ([rickygodoy](https://github.com/rickygodoy)) <!-- 2024-05-21 04:38:43+00:00 -->
- [[#2293](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2293)] Internet NEG for net-lb-app-int ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-20 19:12:39+00:00 -->

### TOOLS

- [[#2363](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2363)] Add support for different endpoint types for Cloud NAT ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-14 13:37:58+00:00 -->
- [[#2346](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2346)] use /bin/sh for pre-commit script for portability ([wiktorn](https://github.com/wiktorn)) <!-- 2024-06-07 06:15:33+00:00 -->
- [[#2343](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2343)] Change shebang on pre-commit checks ([albertogeniola](https://github.com/albertogeniola)) <!-- 2024-06-05 17:55:09+00:00 -->
- [[#2327](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2327)] Add outstanding checks from lint.sh to pre-commit ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-31 10:22:21+00:00 -->
- [[#2326](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2326)] Add pre-commit hook configuration ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-30 17:35:09+00:00 -->
- [[#2315](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2315)] FAST: Obsolete assets cleanup ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-28 09:35:13+00:00 -->
- [[#2314](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2314)] Explicit YAPF style ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-28 08:53:14+00:00 -->
- [[#2302](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2302)] Add AlloyDB service for e2e tests harness ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-23 09:44:41+00:00 -->
- [[#2285](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2285)] New alloydb module ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-22 07:40:26+00:00 -->
- [[#2254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2254)] **incompatible change:** FAST: add top-level folders and restructure teams/tenants in resman ([ludoo](https://github.com/ludoo)) <!-- 2024-05-15 09:17:13+00:00 -->

## [v31.1.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v31.1.0) - 2024-05-15
<!-- 2024-05-15 09:01:39+00:00 < 2024-05-14 19:52:57+00:00 -->

### BLUEPRINTS

- [[#2282](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2282)] Disable reserved_internal_range in net-vpc due to provider bug ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-15 05:46:18+00:00 -->

### MODULES

- [[#2282](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2282)] Disable reserved_internal_range in net-vpc due to provider bug ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-15 05:46:18+00:00 -->

## [v31.0.0](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/releases/tag/v31.0.0) - 2024-05-14
<!-- 2024-05-14 19:52:57+00:00 < 2024-03-20 13:57:56+00:00 -->

### BLUEPRINTS

- [[#2278](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2278)] Bump express from 4.18.2 to 4.19.2 in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-05-14 19:30:35+00:00 -->
- [[#2275](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2275)] Add support for reserved_internal_range in net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-14 19:19:45+00:00 -->
- [[#2277](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2277)] Added missing apigee org attributes to apigee x foundations blueprint ([apichick](https://github.com/apichick)) <!-- 2024-05-14 18:48:05+00:00 -->
- [[#2279](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2279)] Bump protobufjs, @google-cloud/logging-bunyan and @google-cloud/monitoring in /blueprints/apigee/apigee-x-foundations/functions/instance-monitor ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-05-14 18:37:16+00:00 -->
- [[#2274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2274)] Added apigee-x-foundations blueprint ([apichick](https://github.com/apichick)) <!-- 2024-05-14 14:53:38+00:00 -->
- [[#2243](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2243)] Added new attributes Apigee organization and bumped up providers version ([apichick](https://github.com/apichick)) <!-- 2024-04-28 15:31:42+00:00 -->
- [[#2239](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2239)] Update README.md ([vicenteg](https://github.com/vicenteg)) <!-- 2024-04-25 23:14:32+00:00 -->
- [[#2230](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2230)] docs: :memo: fix error in phpIPAM terraform config by updating VPC pe… ([PapaPeskwo](https://github.com/PapaPeskwo)) <!-- 2024-04-22 10:55:03+00:00 -->
- [[#2227](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2227)] Bump golang.org/x/net from 0.17.0 to 0.23.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/healthchecker ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-04-19 12:26:14+00:00 -->
- [[#2228](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2228)] Bump golang.org/x/net from 0.17.0 to 0.23.0 in /blueprints/cloud-operations/unmanaged-instances-healthcheck/function/restarter ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-04-19 12:25:52+00:00 -->
- [[#2226](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2226)] fix cloud sql PSA after module upgrade ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-04-19 10:41:02+00:00 -->
- [[#2220](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2220)] Add tflint to pipelines ([juliocc](https://github.com/juliocc)) <!-- 2024-04-17 08:23:49+00:00 -->
- [[#2218](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2218)] **incompatible change:** Allow multiple PSA service providers in net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-16 15:02:36+00:00 -->
- [[#2208](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2208)] Updated diagram to better reflect PSC terminology ([bswenka](https://github.com/bswenka)) <!-- 2024-04-09 15:18:43+00:00 -->
- [[#2207](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2207)] feat(gke-cluster-standard): Add optional `CiliumClusterWideNetworkPolicy` ([anthonyhaussman](https://github.com/anthonyhaussman)) <!-- 2024-04-09 15:08:36+00:00 -->
- [[#2201](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2201)] Updating cloud-run-v2 terraform and some typos ([bluPhy](https://github.com/bluPhy)) <!-- 2024-04-07 09:49:07+00:00 -->
- [[#2191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2191)] FAST GCVE stage ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-04-03 15:25:12+00:00 -->
- [[#2181](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2181)] Bump express from 4.17.3 to 4.19.2 in /blueprints/gke/binauthz/image ([dependabot[bot]](https://github.com/dependabot[bot])) <!-- 2024-03-28 06:14:50+00:00 -->
- [[#2174](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2174)] Bump provider version to 5.18 to fix non-empty plan for google_notebooks_instance ([wiktorn](https://github.com/wiktorn)) <!-- 2024-03-25 18:57:14+00:00 -->
- [[#2171](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2171)] **incompatible change:** Fix subnet configuration in cloud nat module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 14:59:02+00:00 -->
- [[#2168](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2168)] Support advanced_datapath_observability in gke cluster standard module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 07:25:43+00:00 -->
- [[#2169](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2169)] Add stub READMEs for the removed hub and spoke blueprints ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 06:48:46+00:00 -->

### DOCUMENTATION

- [[#2164](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2164)] Updated CONTRIBUTING.md with a guide to cut a new release ([sruffilli](https://github.com/sruffilli)) <!-- 2024-03-20 17:08:27+00:00 -->

### FAST

- [[#2267](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2267)] Fix 0-bootstrap iam_by_principals not taking into account all principals ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-12 19:02:04+00:00 -->
- [[#2263](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2263)] Update docs - gcp-network-admins -> gcp-vpc-network-admins ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-10 08:04:25+00:00 -->
- [[#2260](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2260)] Remove data source from folder module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-09 13:09:54+00:00 -->
- [[#2253](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2253)] Misc FAST fixes ([juliocc](https://github.com/juliocc)) <!-- 2024-05-02 06:56:26+00:00 -->
- [[#2235](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2235)] Update FAST logging ([juliocc](https://github.com/juliocc)) <!-- 2024-04-25 06:31:52+00:00 -->
- [[#2233](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2233)] Fix permissions for branch network dev - read sa ([LucaPrete](https://github.com/LucaPrete)) <!-- 2024-04-23 13:19:39+00:00 -->
- [[#2221](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2221)] Enable TFLint in FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2024-04-18 08:06:24+00:00 -->
- [[#2220](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2220)] Add tflint to pipelines ([juliocc](https://github.com/juliocc)) <!-- 2024-04-17 08:23:49+00:00 -->
- [[#2218](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2218)] **incompatible change:** Allow multiple PSA service providers in net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-16 15:02:36+00:00 -->
- [[#2219](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2219)] Remove unused variables/locals from FAST ([juliocc](https://github.com/juliocc)) <!-- 2024-04-16 14:14:24+00:00 -->
- [[#2215](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2215)] Add new org policies to FAST ([juliocc](https://github.com/juliocc)) <!-- 2024-04-15 13:29:24+00:00 -->
- [[#2210](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2210)] Add support for quotas to project module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-10 17:03:04+00:00 -->
- [[#2206](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2206)] Update the description and README for the tags variable ([timothy-jabez](https://github.com/timothy-jabez)) <!-- 2024-04-10 13:08:59+00:00 -->
- [[#2204](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2204)] Align exported tfvars in FAST networking stages, add psc and proxy only subnets ([ludoo](https://github.com/ludoo)) <!-- 2024-04-08 07:26:47+00:00 -->
- [[#2203](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2203)] **incompatible change:** FAST security stage refactor ([ludoo](https://github.com/ludoo)) <!-- 2024-04-08 03:14:39+00:00 -->
- [[#2196](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2196)] Add variable to resman to control top-level folder IAM ([juliocc](https://github.com/juliocc)) <!-- 2024-04-04 08:26:35+00:00 -->
- [[#2195](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2195)] Allow r/o project factory SAs access to folder-level IAM ([ludoo](https://github.com/ludoo)) <!-- 2024-04-03 19:51:47+00:00 -->
- [[#2191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2191)] FAST GCVE stage ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-04-03 15:25:12+00:00 -->
- [[#2178](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2178)] Add missing permission to org viewer custom role in FAST stage 0 ([ludoo](https://github.com/ludoo)) <!-- 2024-03-27 08:06:25+00:00 -->
- [[#2172](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2172)] Fix subnet names in FAST net stage c nva ([ludoo](https://github.com/ludoo)) <!-- 2024-03-24 11:54:29+00:00 -->

### MODULES

- [[#2275](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2275)] Add support for reserved_internal_range in net-vpc ([sruffilli](https://github.com/sruffilli)) <!-- 2024-05-14 19:19:45+00:00 -->
- [[#2274](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2274)] Added apigee-x-foundations blueprint ([apichick](https://github.com/apichick)) <!-- 2024-05-14 14:53:38+00:00 -->
- [[#2270](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2270)] Cloud function CMEK key support ([luigi-bitonti](https://github.com/luigi-bitonti)) <!-- 2024-05-14 12:56:10+00:00 -->
- [[#2272](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2272)] New Bindplane cloud-config-container setup ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-14 12:45:40+00:00 -->
- [[#2269](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2269)] Implement the full IAM interface for tags ([ludoo](https://github.com/ludoo)) <!-- 2024-05-13 18:18:52+00:00 -->
- [[#2268](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2268)] Add logging settings to folder module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-13 07:24:17+00:00 -->
- [[#2242](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2242)] CloudSQL PSC Endpoints support ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-12 10:00:40+00:00 -->
- [[#2265](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2265)] Fix failing E2E net-vpc test ([wiktorn](https://github.com/wiktorn)) <!-- 2024-05-11 15:29:35+00:00 -->
- [[#2264](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2264)] Fix bug from output typo in new project-factory module ([JanCVanB](https://github.com/JanCVanB)) <!-- 2024-05-10 22:19:36+00:00 -->
- [[#2262](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2262)] Make Simple NVA route IAP traffic through NIC 0 ([juliocc](https://github.com/juliocc)) <!-- 2024-05-09 16:29:25+00:00 -->
- [[#2261](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2261)] Add Hybrid NAT support ([juliocc](https://github.com/juliocc)) <!-- 2024-05-09 13:24:41+00:00 -->
- [[#2260](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2260)] Remove data source from folder module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-09 13:09:54+00:00 -->
- [[#2247](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2247)] Fix workstation-cluster module for private deployment ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-05-02 06:09:10+00:00 -->
- [[#2252](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2252)] Add support for labels to GKE backup plans ([ludoo](https://github.com/ludoo)) <!-- 2024-05-01 18:20:22+00:00 -->
- [[#2251](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2251)] Fix factory ingress policy services in vpc-sc module ([ludoo](https://github.com/ludoo)) <!-- 2024-05-01 16:50:30+00:00 -->
- [[#2248](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2248)] Added missing identity when connectors API is enabled ([jnahelou](https://github.com/jnahelou)) <!-- 2024-04-30 17:21:35+00:00 -->
- [[#2246](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2246)] Fixed issue with service networking DNS peering ([apichick](https://github.com/apichick)) <!-- 2024-04-28 20:18:02+00:00 -->
- [[#2243](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2243)] Added new attributes Apigee organization and bumped up providers version ([apichick](https://github.com/apichick)) <!-- 2024-04-28 15:31:42+00:00 -->
- [[#2244](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2244)] **incompatible change:** Removed BFD settings from net-vpn-ha module as it is not supported ([apichick](https://github.com/apichick)) <!-- 2024-04-28 10:11:08+00:00 -->
- [[#2241](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2241)] Use default labels on pubsub subscription when no override is provided ([wiktorn](https://github.com/wiktorn)) <!-- 2024-04-27 07:22:41+00:00 -->
- [[#2238](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2238)] fix: allow disabling node autoprovisioning ([kumadee](https://github.com/kumadee)) <!-- 2024-04-26 07:17:48+00:00 -->
- [[#2234](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2234)] Added build environment variables in cloud function v1 ([luigi-bitonti](https://github.com/luigi-bitonti)) <!-- 2024-04-23 17:20:38+00:00 -->
- [[#2229](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2229)] **incompatible change:** Refactor vpc-sc support in project module, add support for dry run ([ludoo](https://github.com/ludoo)) <!-- 2024-04-22 07:28:01+00:00 -->
- [[#2226](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2226)] fix cloud sql PSA after module upgrade ([simonebruzzechesse](https://github.com/simonebruzzechesse)) <!-- 2024-04-19 10:41:02+00:00 -->
- [[#2224](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2224)] added missing option for exclusion scope ([cmalpe](https://github.com/cmalpe)) <!-- 2024-04-18 11:12:16+00:00 -->
- [[#2220](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2220)] Add tflint to pipelines ([juliocc](https://github.com/juliocc)) <!-- 2024-04-17 08:23:49+00:00 -->
- [[#2218](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2218)] **incompatible change:** Allow multiple PSA service providers in net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-16 15:02:36+00:00 -->
- [[#2216](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2216)] Remove data source from net-vpc module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-16 11:11:12+00:00 -->
- [[#2214](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2214)] Net LB App Internal Cross-Region recipe ([ludoo](https://github.com/ludoo)) <!-- 2024-04-14 16:38:05+00:00 -->
- [[#2213](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2213)] Add support for tags to GCS module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-11 13:19:06+00:00 -->
- [[#2211](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2211)] Add project quotas factory ([wiktorn](https://github.com/wiktorn)) <!-- 2024-04-11 09:51:19+00:00 -->
- [[#2212](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2212)] Add support for GCS soft-delete retention period ([sruffilli](https://github.com/sruffilli)) <!-- 2024-04-11 07:31:00+00:00 -->
- [[#2210](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2210)] Add support for quotas to project module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-10 17:03:04+00:00 -->
- [[#2209](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2209)] Add support for data cache to cloud sql module ([ludoo](https://github.com/ludoo)) <!-- 2024-04-10 06:24:01+00:00 -->
- [[#2207](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2207)] feat(gke-cluster-standard): Add optional `CiliumClusterWideNetworkPolicy` ([anthonyhaussman](https://github.com/anthonyhaussman)) <!-- 2024-04-09 15:08:36+00:00 -->
- [[#2205](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2205)] Add validation rule for DNS module health check targets ([ludoo](https://github.com/ludoo)) <!-- 2024-04-08 11:30:42+00:00 -->
- [[#2201](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2201)] Updating cloud-run-v2 terraform and some typos ([bluPhy](https://github.com/bluPhy)) <!-- 2024-04-07 09:49:07+00:00 -->
- [[#2202](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2202)] added force_destroy to dns module ([nika-pr](https://github.com/nika-pr)) <!-- 2024-04-05 09:20:51+00:00 -->
- [[#2191](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2191)] FAST GCVE stage ([eliamaldini](https://github.com/eliamaldini)) <!-- 2024-04-03 15:25:12+00:00 -->
- [[#2190](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2190)] VPC module - PSA configurable service producer ([spica29](https://github.com/spica29)) <!-- 2024-04-02 18:23:25+00:00 -->
- [[#2185](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2185)] Fix failing e2e tests for Cloud Run CMEK ([wiktorn](https://github.com/wiktorn)) <!-- 2024-03-28 14:02:56+00:00 -->
- [[#2182](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2182)] **incompatible change:** Fix default nodepool defaults in gke standard module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-28 10:22:15+00:00 -->
- [[#2177](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2177)] add cmek option for cloud_run_v2 ([SalehElnagarSecurrency](https://github.com/SalehElnagarSecurrency)) <!-- 2024-03-27 09:15:03+00:00 -->
- [[#2175](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2175)] feat(gke-cluster-standard): Set optional `default_node_pool` configuration ([anthonyhaussman](https://github.com/anthonyhaussman)) <!-- 2024-03-26 17:05:35+00:00 -->
- [[#2174](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2174)] Bump provider version to 5.18 to fix non-empty plan for google_notebooks_instance ([wiktorn](https://github.com/wiktorn)) <!-- 2024-03-25 18:57:14+00:00 -->
- [[#2171](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2171)] **incompatible change:** Fix subnet configuration in cloud nat module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 14:59:02+00:00 -->
- [[#2170](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2170)] Support optional secondary ranges in net-cloudnat module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 11:10:48+00:00 -->
- [[#2168](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2168)] Support advanced_datapath_observability in gke cluster standard module ([ludoo](https://github.com/ludoo)) <!-- 2024-03-22 07:25:43+00:00 -->
- [[#2166](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2166)] feat(net-cloudnat): add `tcp_time_wait` to `config_timeouts` ([frits-v](https://github.com/frits-v)) <!-- 2024-03-20 21:26:28+00:00 -->

### TOOLS

- [[#2225](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2225)] Generalization of tflint call for FAST stages ([wiktorn](https://github.com/wiktorn)) <!-- 2024-04-18 19:04:24+00:00 -->
- [[#2221](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2221)] Enable TFLint in FAST stages ([juliocc](https://github.com/juliocc)) <!-- 2024-04-18 08:06:24+00:00 -->
- [[#2220](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2220)] Add tflint to pipelines ([juliocc](https://github.com/juliocc)) <!-- 2024-04-17 08:23:49+00:00 -->
- [[#2214](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2214)] Net LB App Internal Cross-Region recipe ([ludoo](https://github.com/ludoo)) <!-- 2024-04-14 16:38:05+00:00 -->
- [[#2192](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2192)] Update labeler version ([ludoo](https://github.com/ludoo)) <!-- 2024-04-03 09:24:10+00:00 -->
- [[#2189](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2189)] Use explicit UTF-8 encoding in tfdoc.py ([wiktorn](https://github.com/wiktorn)) <!-- 2024-04-02 18:34:51+00:00 -->
- [[#2163](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/2163)] feat: add e2e test for pubsub module ([andybubu](https://github.com/andybubu)) <!-- 2024-03-20 16:30:30+00:00 -->
