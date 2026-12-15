# Security Command Center Support Across Modules and FAST

**authors:** [Ludo](https://github.com/ludoo) \
**date:** Dec 15, 2026

## Status

Proposed. Serves as the staged design and implementation plan for SCC support across `modules/organization`, `modules/folder`, `modules/project`, `modules/project-factory`, and FAST (`0-org-setup`, `2-security`).

## Context

Google Cloud Security Command Center (SCC) resources in `hashicorp/google` (`>= 8.12.0`, ignoring superseded v1 `google_scc_*` duplicates) split into two distinct API shapes:

- **Shape 1 — Hierarchy-parented SCC v2 and Management resources:** configs directly parented under an organization, folder, or project with no separate policy/attachment split, all location-scoped to support regional SCC endpoints (for example, `global`, `eu`, `us`, or regional data-residency endpoints such as KSA):
  - Mute configs (`google_scc_v2_{organization,folder,project}_mute_config`)
  - Security Health Analytics (SHA) custom modules (`google_scc_management_{organization,folder,project}_security_health_analytics_custom_module`)
  - Event Threat Detection (ETD) custom modules (`google_scc_management_organization_event_threat_detection_custom_module`, organization-only)
  - BigQuery exports (`google_scc_v2_{organization,folder,project}_scc_big_query_export`)
  - Notification configs (`google_scc_v2_{organization,folder,project}_notification_config`)
  - Custom finding sources (`google_scc_v2_organization_source` and `_iam_*`, organization-only)
- **Shape 2 — Standalone policy/framework + separate deployment bindings:** Security Posture (`google_securityposture_posture` + `_posture_deployment`) and Compliance Manager (`google_cloud_security_compliance_{cloud_control,framework,framework_deployment}`), where a policy or framework is defined at the organization and attached to org/folder/project targets via a separate deployment resource.

Fabric currently implements two Shape 1 features — `scc_sha_custom_modules` and `scc_mute_configs` (added in [#3694](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3694)) — across `modules/organization`, `modules/folder`, and `modules/project`, with several gaps:

- `location` is hardcoded to `"global"` in both features across all three modules, blocking regional SCC deployments.
- `modules/folder` lacks `context.locations`, and neither `scc_mute_configs.filter` nor `scc_sha_custom_modules.predicate.expression` supports `templatestring` interpolation via `context.condition_vars`.
- `output "scc_mute_configs"` exists only in `modules/organization`, not in `modules/folder` or `modules/project`.
- `scc-mute-config.schema.json` is not tracked in `tools/duplicate-diff.py`, `scc-sha-custom-modules.schema.json` omits `enablement_state` in `properties` and `recommendation` in `required`, and neither schema sets `additionalProperties: false` (which let camelCase `muteHighSeverity` README examples bypass the lowercase key pattern).
- `modules/project-factory` forwards `factories_config.scc_mute_configs` for projects only (unlisted in `project.schema.json`), omits `scc_mute_configs` completely on folders, and omits inline `scc_mute_configs` / `scc_sha_custom_modules` maps on both folders and projects.
- FAST wires `scc_sha_custom_modules` only in `0-org-setup` (and `project-factory` stages), and does not wire `scc_mute_configs` anywhere (`0-org-setup` or `2-security`).

On the FAST ownership side, security teams operate SCC mute rules continuously across the whole hierarchy (organization, folders, and projects) from `2-security`, while the hierarchy nodes themselves are owned by `0-org-setup`, `2-project-factory`, and team stages. Furthermore, SCC and Threat Detection must often be activated in the Cloud Console before mute configs can be applied, so mute-config deployment must remain opt-in and decoupled from initial org bootstrap.

Note on provider capabilities: `google_scc_v2_{organization,folder,project}_mute_config` in `hashicorp/google` (`>= 8.12.0`) exposes `location`, `type` (`STATIC` / `DYNAMIC`), `filter`, `description`, and `deletion_policy`, and does **not** expose `expiry_time` (which exists only on the legacy v1 `google_scc_mute_config` resource lacking `location`).

## Decision

### 1. Module Boundary

Shape 1 SCC resources remain on the resource-manager trio (`modules/organization`, `modules/folder`, `modules/project`) moving in unison, with `modules/project-factory` exposing the corresponding folder and project interfaces. Fabric will **not** introduce a standalone `modules/scc` wrapper module for Shape 1 resources.

Shape 2 (Security Posture and Compliance Manager) is explicitly out of scope for this ADR. When added later, those resources follow the standalone-module + target-side-binding pattern in [20261029-hierarchy-bindings.md](modules/20261029-hierarchy-bindings.md).

### 2. Centralized vs. Target-Side Ownership in FAST

Applying the dual-interface ownership principle from [20261029-hierarchy-bindings.md](modules/20261029-hierarchy-bindings.md) at the FAST stage layer:

- **Target-side (canonical, optional):** `0-org-setup` and `project-factory` consumers retain target-side SCC configuration for teams that manage SCC alongside the org, folder, or project definition.
- **Centralized security-ops side (`2-security`):** `fast/stages/2-security` implements a cross-hierarchy YAML factory (`factory-scc-mute-configs.tf`, extensible to other Shape 1 SCC resources) where rules declare a `parent` (`$folder_ids:organization`, `$folder_ids:<key>`, `$project_ids:<key>`, or literal `organizations/...`, `folders/...`, `projects/...`). The stage groups rules by parent type and dispatches them into the existing target modules in reuse mode (`modules/organization`, `modules/folder` with `folder_create = false`, `modules/project` with `project_reuse = { use_data_source = false, ... }`).
- **Single-writer rule:** Any given SCC config is managed from one side only (target stage or `2-security`), never both.

### 3. Shared Conventions for Shape 1 SCC Resources

- **Location & context resolution:** Every Shape 1 SCC resource exposes `location = optional(string, "global")` in both its variable and YAML schema, resolved through `local.ctx.locations` (`$locations:<key>`). `modules/folder` adds `locations = optional(map(string), {})` to `var.context` to match `modules/organization` and `modules/project`.
- **Expression templating:** Filter and CEL predicate expressions (`scc_mute_configs.filter`, `scc_sha_custom_modules.predicate.expression`, and future BQ export / notification filters) are evaluated with `templatestring(..., var.context.condition_vars)` per [20260424-templatestring-vars-convention.md](20260424-templatestring-vars-convention.md), allowing references to projects, folders, and IAM principals without hardcoding IDs.
- **Multi-pass placement in `project-factory` and `0-org-setup`:**
  - `scc_mute_configs` (and future Stage 3 resources that reference downstream Pub/Sub topics or BigQuery datasets) runs in **Pass 2** (`module.organization-iam` in `0-org-setup`; `module.projects-iam` and `module.folder-*-iam` in `project-factory`) so expanded `condition_vars`, APIs, and IAM bindings are already settled. No existing FAST stage or `project-factory` test uses `scc_mute_configs`, so Pass 2 placement is non-breaking.
  - Existing `scc_sha_custom_modules` stays in **Pass 1** (`module.organization`, `module.projects`, `module.folder-*`) to preserve state addresses for existing `hardened` dataset deployments.
- **Schema hygiene:** Every SCC factory schema is tracked in `tools/duplicate-diff.py`, sets `additionalProperties: false`, and stays aligned with its HCL variable and README examples.

## Staged Plan

### Stage 1 — Existing SCC Features (`scc_mute_configs`, `scc_sha_custom_modules`) & `project-factory` Parity

1. **`modules/organization`, `modules/folder`, `modules/project`:**
   - Add `locations = optional(map(string), {})` to `modules/folder` `var.context`.
   - Add `location = optional(string, "global")` to `scc_mute_configs` and `scc_sha_custom_modules` variables, locals (resolving via `local.ctx.locations`), and resources across all three modules.
   - Wrap `scc_mute_configs.filter` and `scc_sha_custom_modules.predicate.expression` with `templatestring(..., var.context.condition_vars)` across all three modules.
   - Add `output "scc_mute_configs"` to `modules/folder/outputs.tf` and `modules/project/outputs.tf` (matching `modules/organization/outputs.tf`).
   - Update `scc-mute-config.schema.json` (add `location`, add `additionalProperties: false`, register in `tools/duplicate-diff.py`) and `scc-sha-custom-modules.schema.json` (add `location` and `enablement_state`, add `recommendation` to `required`, add `additionalProperties: false`), regenerate `*.schema.md`, and fix `muteHighSeverity` README examples in `folder` and `project` to match the lowercase key regex.
   - Add unit/example tests covering regional `location` (with `$locations:` context), `templatestring` filter/predicate interpolation, and `project-factory` folder/project wiring.
2. **`modules/project-factory`:**
   - Wire both inline maps (`scc_mute_configs`, `scc_sha_custom_modules`) and `factories_config` (`scc_mute_configs`, `scc_sha_custom_modules`) on both projects and folders (levels 1–4).
   - Route `scc_mute_configs` (inline + factory) to Pass 2 (`module.projects-iam`, `module.folder-*-iam`); keep `scc_sha_custom_modules` (inline + factory) in Pass 1 (`module.projects`, `module.folder-*`).
   - Update `modules/project-factory/schemas/project.schema.json`, `folder.schema.json`, their mirrors via `tools/duplicate-diff.py`, and regenerated `*.schema.md` / `README.md`.

### Stage 2 — FAST Integration

*(Exact YAML schema, IAM role granularity, and optional default mute-rule dataset entries are **candidates** to be settled when opening Stage 2.)*

1. **`fast/stages/0-org-setup`:**
   - Wire `factories_config.scc_mute_configs` (and inline `scc_mute_configs` if supported on `organization/.config.yaml`) on `module.organization-iam` (Pass 2), mirroring `scc_sha_custom_modules` as an optional factory path.
   - Candidate: define the opt-in org-level SCC IAM grant(s) for the `2-security` stage service account (e.g., `roles/securitycenter.muteConfigsAdmin` or a narrow custom/predefined role vs. `roles/securitycenter.admin`) so `2-security` can manage mute rules across org, folders, and projects without over-granting by default.
2. **`fast/stages/2-security`:**
   - Add `factories_config.paths.scc_mute_configs` (defaulting to an empty/optional path so deployments without SCC enabled are unaffected) and `factory-scc-mute-configs.tf` dispatching by `parent` to `modules/organization`, `modules/folder` (`folder_create = false`), and `modules/project` (`project_reuse`), passing `context.locations` and `context.condition_vars` (`organization`, `folder_ids`, `project_ids`, `iam_principals`).
   - Add single-copy schema `fast/stages/2-security/schemas/scc-mute-config.schema.json` and tests.
   - Candidate: consider whether `2-security` should also offer opt-in starter mute rule templates for known FAST false positives (e.g., FAST stage automation service accounts).

### Stage 3 — Missing Shape 1 SCC Features

Add remaining Shape 1 SCC resources to the resource-manager trio, `project-factory`, and FAST following the exact Stage 1–2 conventions (`location` via `context.locations`, `templatestring` filters via `condition_vars`, Pass 2 placement where referencing downstream Pub/Sub/BigQuery resources):

- `scc_bq_exports` (`google_scc_v2_{organization,folder,project}_scc_big_query_export`) across `organization`, `folder`, `project`, `project-factory`, and FAST.
- `scc_notification_configs` (`google_scc_v2_{organization,folder,project}_notification_config`) across `organization`, `folder`, `project`, `project-factory`, and FAST.
- `scc_etd_custom_modules` (`google_scc_management_organization_event_threat_detection_custom_module`) on `organization` and FAST.
- Candidate: `scc_sources` (`google_scc_v2_organization_source` + `_iam_*`) on `organization` if a concrete consumer need arises.

## Consequences

- `organization`, `folder`, `project`, and `project-factory` reach clean parity on `scc_mute_configs` and `scc_sha_custom_modules`, including regional SCC endpoints (`location`) and `condition_vars` templating.
- FAST `2-security` gains centralized cross-hierarchy SCC mute-rule management without introducing a thin `modules/scc` wrapper, consistent with [20261029-hierarchy-bindings.md](modules/20261029-hierarchy-bindings.md).
- Existing `hardened` FAST deployments keep their `scc_sha_custom_modules` Terraform state addresses intact.
- Stage 3 features plug into an established module, schema, and `2-security` factory pattern with no structural redesign.
