# Project Factory Dependency Matrix

`modules/project-factory` runs folders and projects in explicit passes to avoid Terraform dependency cycles while keeping a single `context` interface. Because Terraform treats every `local` and `variable` as a single node in its dependency graph (see [ADR 20251013-context-locals](../../adrs/20251013-context-locals.md) and [CURSED_KNOWLEDGE.md](../../CURSED_KNOWLEDGE.md)), reading one field of a map or object pulls a dependency on every resource referenced anywhere in that local or variable.

Do not rewire pass boundaries or `local` / `output` sources in this module without checking the full graph below and all callers.

## Layer graph

```mermaid
flowchart TD
  L1["1. folder-1..4 (folder shells)"] --> L2["2. projects (project, APIs, tags, roles, WIF, primary SAs)"]
  L1 -. "ctx_folder_ids" .-> L3["3. service-accounts, automation-service-accounts, kms"]
  L2 -- "local.project_ids / ctx_project_ids" --> L3
  L2 -- "depends_on + attributes" --> L4["4. projects-iam (IAM, org_policies, shared VPC, CMEK grants, tag_bindings)"]
  L3 -- "ctx_iam_principals, kms_keys" --> L4
  L4 -- "projects-iam[k].project_id / depends_on" --> L5["5. buckets, log-buckets, pubsub, bigquery, automation-bucket"]
  L5 -- "storage_buckets, log_buckets, pubsub_topics" --> L6["6. folder-1..4-iam (folder IAM, org_policies, sinks, tag_bindings)"]
  L2 -. "ctx_project_ids" .-> L6
  L3 -. "ctx_iam_principals, kms_keys" .-> L6
```

| Layer | Modules / resources | Files | Key upstream inputs | Key locals produced |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `folder-1` through `folder-4` | [folders.tf](folders.tf) | `local.ctx`, prior `folder-(n-1).id` | `folder_ids`, `ctx_folder_ids` |
| 2 | `projects` | [projects.tf](projects.tf) | `local.ctx`, `ctx_folder_ids` | `project_ids`, `ctx_project_ids`, `project_numbers`, `ctx_project_numbers`, `ctx_tag_keys`, `ctx_tag_values`, `tag_vars_projects`, `projects_service_agents`, `per_project_service_agents` |
| 3 | `service-accounts`, `automation-service-accounts`, `kms` | [projects-service-accounts.tf](projects-service-accounts.tf), [automation.tf](automation.tf), [projects-kms.tf](projects-kms.tf) | Layer 1–2 (`module.projects`, `ctx_folder_ids`, `ctx_project_ids`, `ctx_project_numbers`, tag contexts) | `projects_sas_iam_emails`, `automation_sas_iam_emails`, `self_sas_iam_emails`, `projects_sas_ids`, `self_sas_ids`, `iam_principals`, `ctx_iam_principals`, `kms_keys`, `projects_kms_keys` |
| 4 | `projects-iam` | [projects.tf](projects.tf) | `depends_on = [module.projects]`, Layer 1–3 (`ctx_folder_ids`, `kms_keys`, `ctx_iam_principals`, `per_project_service_agents`, `self_sas_iam_emails`, `projects_service_agents`, tag contexts) | None (referenced directly by Layer 5 and `outputs_projects`) |
| 5 | `buckets`, `log-buckets`, `pubsub`, `bigquery-datasets`, `automation-bucket` | [projects-buckets.tf](projects-buckets.tf), [projects-log-buckets.tf](projects-log-buckets.tf), [projects-pubsub.tf](projects-pubsub.tf), [projects-bigquery.tf](projects-bigquery.tf), [automation.tf](automation.tf) | `module.projects-iam[k].project_id` (or `depends_on = [module.projects-iam]` on `automation-bucket`), Layer 1–3 contexts, `kms_autokeys` | `storage_buckets`, `log_buckets`, `pubsub_topics` |
| 6 | `folder-1-iam` through `folder-4-iam` | [folders.tf](folders.tf) | `folder-N.id`, `ctx_folder_ids`, Layer 2–3 contexts, and Layer 5 `storage_buckets`, `log_buckets`, `pubsub_topics` | None (terminal layer) |

Side branches that do not feed Layer 4 or Layer 6 sit off Layers 2 and 3: `aspect-types`, `taxonomies`, `google_network_security_dns_threat_detector.dns_threat_detector`, and `billing-budgets` read Layer 2 (and Layer 1 for budgets); `service-accounts-iam` and `automation-service-accounts-iam` reuse Layer 3 service accounts.

## Why folders and projects are interleaved

`folder-1..4-iam` (Layer 6) intentionally runs after Layer 5 (`buckets`, `log-buckets`, `pubsub`) so folder-level logging sinks can target destinations created inside the same factory call. Those destinations must in turn wait for `projects-iam` (Layer 4) so CMEK service-agent grants (`service_encryption_key_ids`) and project-level org policies exist before encrypted resources are created. Because of that chain, folder-level org policies and tag bindings can never precede project creation (Layer 2) or `projects-iam` (Layer 4) inside the same factory call.

## Output barriers

Every output in [outputs.tf](outputs.tf) exposes a specific effective barrier. Because `local.outputs_projects` aggregates `projects`, `aspect-types`, `projects-iam` (`model_armor_templates`), and all five Layer 5 modules into a single local, every output derived from it (including `custom_roles`, `model_armor_templates`, and the `service_account*` outputs via `local.outputs_service_accounts`) inherits the Layer 5 barrier — and through it `module.projects-iam` — even when all Layer 5 `for_each` maps are empty (verified with Terraform 1.16.1 and OpenTofu 1.11.0 `graph -type=apply`).

| Output | Direct source in `outputs.tf` | Effective layer |
| :--- | :--- | :--- |
| `folder_ids` | `local.folder_ids` | 1 |
| `project_ids`, `project_numbers`, `service_agents` | `local.project_ids`, `local.project_numbers`, `local.projects_service_agents` | 2 |
| `iam_principals`, `kms_keys` | `local.iam_principals`, `local.kms_keys` | 3 |
| `bigquery_datasets`, `custom_roles`, `log_buckets`, `model_armor_templates`, `projects`, `pubsub_topics`, `service_account_emails`, `service_account_iam_emails`, `service_account_ids`, `service_accounts`, `storage_buckets` | `local.outputs_projects` (or `local.outputs_service_accounts`) | 5 |

No exported output currently waits for Layer 6 (`folder-1..4-iam`).

Inside Layer 4, `module.projects-iam` uses `for_each`, so indexing or iterating it (`module.projects-iam[k].project_id` or `for k, v in module.projects-iam`) currently creates an edge to `module.projects-iam (close)` (verified in Terraform 1.16.1 and OpenTofu 1.11.0), which waits on all resources and outputs in `projects-iam` rather than only the `depends_on` list on `output "project_id"` in [modules/project/outputs.tf](../project/outputs.tf). Do not rely on that engine-level `close` behavior for `tag_bindings` or regular project IAM bindings (`iam*`), since `modules/project`'s explicit `project_id` contract only lists `google_project`, `google_org_policy_policy.default`, `google_project_service`, `google_compute_project_cloud_armor_tier.default`, `google_compute_shared_vpc_*`, `shared_vpc_host_robots`, `service_agent_cmek`, `google_project_service_identity`, and `service_agents*` bindings.

## Forbidden edges and why `project_ids` stays on Layer 2

- **Moving `local.project_ids` to `module.projects-iam`:** Guaranteed internal cycle. `local.project_ids` feeds `local.ctx_project_ids`, which feeds Layer 3 (`service-accounts`, `automation-service-accounts`, `kms`), and Layer 3 feeds Layer 4 (`projects-iam`) via `ctx_iam_principals` and `kms_keys`.
- **Moving `local.folder_ids` to `module.folder-1..4-iam`:** Guaranteed internal cycle through Layers 2 (`projects`), 4 (`projects-iam`), and 5 (`buckets`, `log-buckets`, `pubsub`).
- **Feeding Layer 4, 5, or 6 outputs into Layer 2 or 3:** Any `local` that mixes a Layer 4–6 value into a context passed to `projects`, `kms`, or `service-accounts` introduces a cycle.
- **Moving only `output "project_ids"` to `module.projects-iam`:** This does not create a cycle (outputs are leaf nodes, and every input variable except `notification_channels` already reaches Layers 1–2 while `notification_channels` feeds only `billing-budgets`), so it is tempting when a downstream caller wants project-level org policies or CMEK grants in place first. It is intentionally avoided because it turns `project_ids` into a whole-map Layer 4 barrier across every project for direct callers (a failure in one project's `projects-iam` stalls unrelated projects, and creating or replacing org policies or Shared VPC attachments can defer downstream `data` sources such as reused VPCs or DNS zones to apply), leaves `project_numbers` (Layer 2) and `folder_ids` (Layer 1) inconsistent, still omits Layer 6 folder org policies, and still cannot remove GCP's org-policy propagation delay (see [Organization policies and tag bindings](README.md#organization-policies-and-tag-bindings)).

## Caller-side ordering convention

When a caller outside `modules/project-factory` needs project and folder Pass 2 setup (org policies, tag bindings, IAM, CMEK grants) to finish before creating resources, add an explicit `depends_on = [module.<project-factory>]` on that downstream caller instead of changing `project-factory` outputs. This waits on all six layers (including `folder-1..4-iam`) without relying on incidental `local.outputs_projects` coupling or changing the contract for unrelated callers.

Current FAST stage callers:

| Stage | Current ordering relative to `project-factory` |
| :--- | :--- |
| `0-org-setup` | `organization-iam[0]`, `billing`, `observability`, `output-files`, and `vpcs` (via `local.of_ctx`) consume Layer 5 outputs (`storage_buckets`, `log_buckets`, `pubsub_topics`). |
| `2-security` | `local.ctx_projects` pulls Layer 5 transitively through `custom_roles` (`local.outputs_projects`), and `cas`, `keyrings`, and `scc-mute-configs` set `depends_on = [module.factory]` explicitly (Layers 1–6). |
| `2-project-factory` | `output-files.tf` consumes Layer 5 outputs (`projects`, `storage_buckets`); `vpcs.tf` (`vpc-factory`) reads only `project_ids` directly (Layer 2). |
| `2-networking` | `local.ctx_projects` pulls Layer 5 transitively (and incidentally) through `custom_roles` (`local.outputs_projects`) — even when no buckets, log buckets, or Pub/Sub topics are configured — while `module.vpc-routes` and `module.nva-instance` set `depends_on = [module.projects]` explicitly (Layers 1–6). `outputs.tf` reads `project_ids` and `project_numbers` directly (Layer 2). |
