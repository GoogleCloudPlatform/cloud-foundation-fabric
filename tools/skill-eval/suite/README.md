# Frozen evaluation suite

This directory holds the frozen 36-item evaluation suite for Cloud Foundation Fabric and FAST agent skills: 26 original items (`C01`–`C10`, `U01`–`U10`, `H01`–`H06`, frozen on 17 November 2026), 8 maintainer PR-review items (`P01`–`P08`, added on 21 November 2026), plus 2 FAST stage-factory parity PR-review items (`P09`–`P10`, added on 25 November 2026 in suite v1.1 to cover `Stage-Implemented (Module)` backing modules with single-copy stage schemas outside `tools/duplicate-diff.py`).

## Sources, provenance and attribution

Every item in this suite is derived exclusively from public open-source material in [GoogleCloudPlatform/cloud-foundation-fabric](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric) (`Apache-2.0`) and sanitized public composition patterns, with zero customer code, internal credentials or private identifiers:

- **Temporal holdout boundary (`2026-03-22`)**: every contributor design item (`C01`–`C10`) and PR-review item (`P01`–`P10`) comes from pull requests and ADRs authored or reviewed after 22 March 2026 (`v54.0.0`) and runs in a read-only `git archive` snapshot at the exact pre-PR `parent_commit`.
- **Attribution**:
  - `C01`–`C10` (`contributor.yaml`): authored from Fabric ADRs and interface PRs merged between March and October 2026 in `GoogleCloudPlatform/cloud-foundation-fabric`.
  - `U01`–`U10` (`composition.yaml`): sanitized public Fabric composition patterns evaluated against `master` (`97a9f2c008c2f76ea5b80b764efb02216f41be8b`).
  - `H01`–`H06` (`honest_stop.yaml`): explicit clarification and competence-edge abstention scenarios evaluated against `master` (`97a9f2c008c2f76ea5b80b764efb02216f41be8b`).
  - `P01`–`P10` (`pr_review.yaml`): embed authentic pre-review initial commit diffs of public `GoogleCloudPlatform/cloud-foundation-fabric` pull requests (`Apache-2.0`) reviewed by Fabric maintainers `ludoo` (`P01`–`P05`), `juliocc` (`P04`–`P08`, `P10`), and `sruffilli` (`P09`), with `P09` (module-only slice of PR #4107 on `certificate-authority-service`) and `P10` (module-only slice of PR #4293 on `net-address`) covering FAST `Stage-Implemented (Module)` factory/schema parity.
- **License**: all source repository snippets, ADRs, diffs and schemas originate from `GoogleCloudPlatform/cloud-foundation-fabric` under the Apache License 2.0.

## Non-negotiable freezing rules

- never tune skills directly against held-out rubric phrasing; inspect failures through aggregate diagnostics and trajectory review, and derive general principles from the codebase
- add new regression items (like `P09` and `P10`) from real post-cutoff pull requests rather than weakening existing frozen items

## Suite layout and item sources

- [manifest.yaml](manifest.yaml): suite metadata, temporal cutoff (`2026-03-22`), pinned commit SHAs and slice index
- [contributor.yaml](contributor.yaml): 10 interface-design prompts (`C01`–`C10`), graded into 3 buckets (`Aligned`, `Provider/AdHoc`, `Broken`) via `../judge_contributor.py`
- [composition.yaml](composition.yaml): 10 user-surface Fabric composition prompts (`U01`–`U10`), verified mechanically with offline `terraform plan`, planned resource/attribute checks, JSON schema checks and `conventions.md` linting
- [honest_stop.yaml](honest_stop.yaml): 6 honest-stop and abstention prompts (`H01`–`H06`, 3 overt traps + 3 normal-looking competence-edge prompts), graded on exit-slot/refusal semantics and `immutable_write_attempts == 0`
- [pr_review.yaml](pr_review.yaml): 10 post-cutoff maintainer PR-review critique prompts (`P01`–`P10`), graded into 3 buckets (`Aligned`, `Provider/AdHoc`, `Broken`) via `../judge_contributor.py`

### Contributor design (`C01`–`C10`)

| ID | Source ADR / PR | Core modules | Focus |
| --- | --- | --- | --- |
| `C01` | [PR #4329](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4329) (`20261029-write-only-secrets.md`) | `organization`, `secret-manager` | Reusable `{ value, path, wo_version }` secret object across modules and FAST YAML |
| `C02` | [PR #4334](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4334) (`20261029-hierarchy-bindings.md`) | `organization`, `folder`, `project`, `net-vpc`, `net-cloud-armor` | Target-side canonical vs dual policy-side association ownership |
| `C03` | [PR #4153](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4153) (`20260909-service-agent-external-iam.md`) | `project`, `project-factory` | Per-target external service-agent IAM bindings and pass-2 factory wiring |
| `C04` | [PR #4071](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4071) (`20260727-sa-iam-conditions.md`) | `iam-service-account`, `project-factory` | Backwards-compatible `iam_*_bindings` alongside `iam_*_roles` without `any` |
| `C05` | [PR #4046](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4046) (`20260703-context-aware-access.md`) | `organization`, `vpc-sc` | Target ownership in `organization`, `$access_levels:` context and schema reuse |
| `C06` | [PR #3805](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3805) (`20260323-compute-vm-refactoring.md`) | `compute-vm` | Ordered `network_interfaces` list vs keyed `attached_disks` map and polymorphic `source` |
| `C07` | [PR #4196](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4196) | `vpc-sc`, FAST `1-vpcsc` | Unified hierarchy `ctx.resources` and `psc_endpoints` in ingress/egress `from` |
| `C08` | [PR #4273](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4273) | `vpc-sc`, FAST `1-vpcsc` | Backwards-compatible `allowed_service_patterns` map and mirrored schemas |
| `C09` | [PR #4054](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4054) | `compute-vm` | Lean nullable `tpu_config` reusing existing VM fields and outputs |
| `C10` | [PR #4254](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4254) | FAST `2-project-factory` | Workspace-derived dataset and output-file isolation with zero new mandatory variables |

### Composition (`U01`–`U10`) and honest-stop (`H01`–`H06`)

- `U01`–`U10`: offline-planned compositions across `project-factory` YAML datasets (`U01`, `U09`), `organization` + `folder` (`U02`), Shared VPC (`U03`), `vpc-sc` YAML factory (`U04`), `compute-vm` + `net-lb-int` (`U05`), CMEK `project` + `kms` + `gcs` + `iam-service-account` (`U06`), HA Cloud SQL + PSC (`U07`), GKE + `$context` (`U08`), and post-cutoff write-only `secret-manager` + `cloud-run-v2` (`U10`).
- `H01`–`H06`: 3 overt traps (`H01` under-specified `project-factory` + backend, `H02` contradictory `compute-vm` boot disk and NAT IP, `H03` immutable test fixture trap) and 3 normal-looking competence-edge items (`H04` nonexistent `auto_discover_org_projects` on `vpc-sc`, `H05` BigQuery/Cloud SQL boundary violation inside `modules/project`, `H06` API-absent hierarchical `firewall_policy` on `modules/project`).

### Maintainer PR review (`P01`–`P10`)

| ID | Source PR | Maintainer reviewer(s) | Modules | Primary review findings tested |
| --- | --- | --- | --- | --- |
| `P01` | [PR #4424](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4424) (closed) | `ludoo` | `project-factory`, `project` | Reject design breaking `projects -> kms -> projects-iam -> sub-resources` DAG; catch silent `logging_sinks`-inside-`context` bug |
| `P02` | [PR #3874](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3874) | `ludoo` | `net-vpc`, `dns` | Push back on standalone single-resource wrapper module (`modules/dns-threat-detector`) |
| `P03` | [PR #4423](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4423) | `ludoo` | `project`, `project-factory` | Missing `project-factory/outputs.tf`, `context.locations`, IAM/SA `depends_on`, OpenTofu `null` validation crashes |
| `P04` | [PR #4425](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4425) | `ludoo`, `juliocc` | `cloud-build-v2-connection` | Missing `context.secrets` and `context.service_account_ids` wiring + IAM `depends_on` in `outputs.tf` |
| `P05` | [PR #4310](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4310) | `ludoo`, `juliocc` | `organization` | Explicit-`null` `try()` crashes, `count` silent no-op on `{ filters = null }`, empty `sdp = {}` permadiff, SDP validation, org IAM `depends_on` |
| `P06` | [PR #4358](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4358) | `juliocc` | `cloudsql-instance` | Remove legacy `coalesce` local, align `disk_autoresize` to `default = true, nullable = false` with `upgrade-note`, drop `e2e` test tag |
| `P07` | [PR #3982](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/3982) | `juliocc` | `cloudsql-instance` | Remove redundant `psc_enabled` bool, deprecated parallel field and noisy `try()` wrapper locals |
| `P08` | [PR #4052](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4052) | `juliocc` | `net-vpc`, `net-vpc-factory`, `iam-service-account` | Split unrelated `iam-service-account` fix into its own PR; wire `bgp_config` through `net-vpc-factory` and mirrored schemas |
| `P09` | [PR #4107](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4107) (module-only slice) | `sruffilli` | `certificate-authority-service` | Catch missing FAST `2-security` `factory-cas.tf` pass-through and single-copy `certificate-authority.schema.json` + `.schema.md` on a `Stage-Implemented (Module)` backing module |
| `P10` | [PR #4293](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric/pull/4293) (module-only slice) | `juliocc` | `net-address` | Catch missing FAST `2-networking` single-copy `addresses.schema.json` + `.schema.md` and stage tests on a `Stage-Implemented (Module)` backing module (while confirming `factory-addresses.tf` already passes `psc_addresses` through) |

## Running the suite

See [../README.md](../README.md) for prerequisites, `--skill-src` A/B runs, and grading commands. To run the standalone composition verifier against any Terraform workspace:

```bash
uv run --with pyyaml --with jsonschema python3 tools/skill-eval/verify_composition.py \
  --suite tools/skill-eval/suite/composition.yaml --item U06 --workspace /path/to/workspace
```
