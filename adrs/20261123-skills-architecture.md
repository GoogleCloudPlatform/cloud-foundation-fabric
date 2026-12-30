# Skills architecture, naming and contributor revamp

**authors:** [Ludo](https://github.com/ludoo) \
**date:** 23 November 2026

## Status

Ready

## Contents

- [Context](#context)
- [Decision](#decision)
  - [Flat layout with prefix-encoded grouping](#flat-layout-with-prefix-encoded-grouping)
  - [Auto-discovery publication via `.agents/skills/` and `.claude/skills`](#auto-discovery-publication-via-agentsskills-and-claudeskills)
  - [Consumer skills in Wave 1](#consumer-skills-in-wave-1)
  - [Repository skills for contributors](#repository-skills-for-contributors)
  - [Repository skills for maintainers](#repository-skills-for-maintainers)
  - [Root instructions, manifests and contract tests](#root-instructions-manifests-and-contract-tests)
  - [Repeatable skill authoring and evaluation gate](#repeatable-skill-authoring-and-evaluation-gate)
  - [Keeping the evaluation suite fresh (provisional)](#keeping-the-evaluation-suite-fresh-provisional)
- [Rollout plan](#rollout-plan)
- [Consequences](#consequences)
- [Validation](#validation)
  - [Suite and measurement protocol](#suite-and-measurement-protocol)
  - [Results across models](#results-across-models)
  - [Design lessons from ablations](#design-lessons-from-ablations)
  - [Next steps for Wave 2](#next-steps-for-wave-2)
  - [Skill change backlog](#skill-change-backlog)

## Context

Cloud Foundation Fabric previously shipped 6 skills under `skills/` (`contributing`, `fabric-builder`, `fabric-importer`, `fast/networking`, `fast/prerequisites` and `maintenance/release-process`). Those skills grew independently and organically over the past months as individual needs came up, so their folder layout, install names, architectural depth and authoring habits diverged (for example, `skills/fast/networking` declared `name: fast-networking` and needed manual remapping in `agents-cli-extension.yaml`). This ADR rationalizes them into one deliberate architecture, naming convention and maintenance lifecycle.

Multi-model evaluations and daily maintainer use exposed 2 structural gaps in those skills.

First, consumer skills covered HCL module composition well in `fabric-builder` and left YAML factories uncovered. Authoring and validating YAML datasets for `project-factory`, `net-vpc-factory`, `vpc-sc`, in-module `factories_config` options in `FACTORIES.md` and FAST stages relies on JSON schemas, modelines, `$context:` interpolation, `data_defaults` / `data_overrides` / `data_merges` precedence and the two-pass module split, so consumer agents lacked guidance on that entire layer.

Second, repository skills buried design guidance inside a 25 KB `skills/contributing/SKILL.md` pull-request checklist and omitted pull-request review altogether. Operational design rules lived across a 66 KB `CONTRIBUTING.md`, `GEMINI.md`, ADRs and maintainer review habits, which meant that even capable models produced raw provider-schema translations or ad-hoc wrappers on module design and pull-request review.

We set 3 goals for this revamp:

- rationalize existing and new Fabric skills into a clean hierarchy with consistent flat-install naming and clear boundaries at current `master`
- replace ad-hoc skill editing and manual spot checks with a repeatable authoring workflow and quality gate backed by an evaluation bundle, so every future skill addition or revision is measured deterministically and qualitatively before merge
- publish the sanitized evaluation harness and frozen suite directly in the repository under [`tools/skill-eval/`](../tools/skill-eval/README.md) (task definitions, deterministic offline verifiers and rubric grading, excluding contributor session traces) so maintainers can test skills mechanically across agents and frozen snapshots

## Decision

### Flat layout with prefix-encoded grouping

We reorganize `skills/` into a single flat directory of skills whose directory names and `SKILL.md` frontmatter `name:` fields encode their audience prefix (`fabric-`, `fast-`, or `cff-`), moving every existing and new skill into this layout immediately:

```text
skills/
├── fabric-builder/                      # consumer: module composition and YAML factory authoring/validation
├── fabric-importer/                     # consumer (incubating): live GCP resource import
├── fast-networking/                     # consumer: renamed from skills/fast/networking/
├── fast-prerequisites/                  # consumer: renamed from skills/fast/prerequisites/
├── cff-contributing/                    # repo contributor: replaces skills/contributing/
├── cff-issue-triage/                    # repo maintainer: issue triage with handoff into cff-contributing
├── cff-pr-review/                       # repo maintainer: pull-request review
└── cff-release/                         # repo maintainer: moved/renamed from skills/maintenance/release-process/
```

Every skill directory name must match the `name:` field in its `SKILL.md` frontmatter and carry its audience prefix (`fabric-`, `fast-`, or `cff-`). That rule allows any harness or user to copy or symlink any skill or prefix group (`cp -r skills/fabric-* ~/.agents/skills/`, `cp -r skills/cff-* ~/.agents/skills/`) straight into a flat `.agents/skills/<name>` or `~/.agents/skills/<name>` directory without path remapping or name collisions with other repositories. Using `fabric-` and `fast-` for consumer skills and `cff-` for repository skills keeps both groups visually distinct in `<available_skills>`. `fabric-builder` keeps its existing name so current `agents-cli` users face no breaking change, while its frontmatter description now names both module composition and YAML factory datasets.

### Auto-discovery publication via `.agents/skills/` and `.claude/skills`

Canonical skill sources remain visible under `skills/`, rather than moving into a hidden dot-directory. To give anyone cloning Fabric zero-setup skill auto-discovery across standard coding agents, we track `.agents/skills/` as a curated publication layer containing per-skill relative symlinks (`../../skills/<name>`) and alias `.claude/skills` to `../.agents/skills` for Claude Code:

```text
.agents/skills/
├── cff-contributing -> ../../skills/cff-contributing
├── fabric-builder -> ../../skills/fabric-builder
├── fast-networking -> ../../skills/fast-networking
└── fast-prerequisites -> ../../skills/fast-prerequisites

.claude/skills -> ../.agents/skills
```

Publishing per-skill symlinks rather than exposing the full `skills/` tree solves 2 constraints at once:

- graduation gate for incubating skills: beta skills such as `fabric-importer` live under `skills/` without being auto-discovered by cloners until ready, matching `agents-cli-extension.yaml`
- separation of contributor and maintainer surfaces: cloners (both fork-and-own FAST/Fabric consumers and contributors) auto-discover the stable consumer skills plus `cff-contributing`, while maintainer-only skills (`cff-issue-triage`, `cff-pr-review`, and `cff-release`) stay opt-in; `.gitignore` allowlists only the published symlinks under `.agents/skills/` and `.claude/skills` so personal local `.agents/` or `.claude/` files and maintainer symlinks remain untracked

Cross-skill and repository links under a flat layout: consumer skills (`fabric-*` and `fast-*`) have zero links outside their own directory and resolve any bundled scripts relative to `<skill-dir>`, so they work standalone anywhere. Repo-facing contributor and maintainer skills (`cff-contributing`, `cff-pr-review`, and `cff-issue-triage`) cross-link using flat sibling paths (`../cff-contributing/...`, `../cff-pr-review/SKILL.md`, `../../cff-issue-triage/SKILL.md`), which resolve identically in `skills/`, via `.agents/skills/` and `.claude/skills/`, and when copied together (`cp -r skills/cff-* ~/.agents/skills/`) into any system skills folder.

For references to repository files outside `skills/` (`adrs/`, `CURSED_KNOWLEDGE.md`, `default-versions.*`, `FACTORIES.md`, `modules/*`, `tools/*`), we keep relative Markdown links from `skills/<name>/` (`../../...` in `SKILL.md` and `../../../...` in subguides) so links remain clickable on GitHub and verified by `tools/check_links.py`, while putting the exact repo-root path in backticks as the link text (for example, ``[`default-versions.tf`](../../default-versions.tf)`` and ``[`adrs/20251013-context-locals.md`](../../../adrs/20251013-context-locals.md)``). We considered nesting skills inside 4 audience buckets (`skills/{fabric,fast,contributor,maintainer}/<name>/`) so canonical sources sat at depth 3 matching `.agents/skills/<name>/`, but extra directory nesting complicated plain-copy installation into system folders and broke cross-skill links whenever `cff-*` skills were copied into a flat directory. Putting the literal repo-root path in backticks inside the link text plus a short path-resolution fallback note at the end of each `cff-*` `SKILL.md` gives both frontier and local models unambiguous paths whether loaded from `skills/`, `.agents/skills/`, or a system skills folder, without giving up GitHub clickability or `tools/check_links.py` coverage.

### Consumer skills in Wave 1

Consumer skills (`fabric-*` and `fast-*`) stay self-contained and never reference repository-only files such as `CONTRIBUTING.md` or `AGENTS.md`, because users install them into external repositories through `agents-cli` or plain copy.

We keep module composition and YAML factories together inside `skills/fabric-builder/` (`SKILL.md`, `references/conventions.md`, `references/factories.md`, and `scripts/fabric.py`). Users routinely mix HCL root modules and YAML factory datasets in the same workspace, so keeping both in one lean skill ensures that an agent loading factory guidance also sees root-module conventions. We extended `scripts/fabric.py` so agents can look up `FACTORIES.md` entries on demand (`factories [target]`), fetch module or FAST stage schemas (`fetch schemas [--stage] [--ref] [--out]`), and validate YAML modelines against JSON schemas (`validate`) without ingesting a static catalog table. Both reference files stay short and orthogonal so agents load only the file that applies.

We moved `fabric-importer`, `fast-networking`, and `fast-prerequisites` into the flat `skills/` layout in Wave 1 while keeping their core workflows unchanged (updating `fast-networking` script invocations to `<skill-dir>/scripts/validate_dataset.py` so plain-copy installs work cleanly), because interactive FAST skills follow a separate track.

### Repository skills for contributors

In Fabric, modules and factories are tightly coupled (21 modules under `modules/` declare `variable "factories_config"` as of `master` `2fd071954`). Splitting contributor rules into separate module and factory skills risks an agent editing a module and missing schema synchronization or `duplicate-diff.py` copies. We therefore use `skills/cff-contributing/` as one lean, design-first router whose subdirectories separate architecture, HCL craft, and pull-request mechanics:

```text
skills/cff-contributing/
├── SKILL.md                             # lean router: Step 0 fit check, Fabric Zen, verification habit, routing table
├── design/                              # architectural and interface design
│   ├── interfaces.md                    # caller-facing ergonomics, compact optional(), canonical IAM/context/secrets
│   ├── modules.md                       # logical-entity boundaries, ownership, outputs and when to reject a module
│   ├── factories.md                     # in-module and pure factories, two-pass DAG invariants, schemas
│   └── fast.md                          # concise module-to-FAST contract for Wave 1 (deep FAST internals deferred)
├── conventions/                         # HCL craft and runtime safety
│   └── hcl.md                           # context lookups, OpenTofu null traps, permadiffs, style
└── workflow/                            # testing and mechanical pull-request lifecycle
    ├── testing.md                       # README # tftest, tftest.yaml, inventory audits, debug dumps, pytest
    └── pr-lifecycle.md                  # branches, lint.sh, tfdoc, schema_docs, duplicate-diff, versions.py, PR body
```

Wave 1 scopes `design/fast.md` to cross-cutting module-to-FAST boundaries (where factories belong, `duplicate-diff.py` schema copies into FAST stages, and `tftest.yaml` coverage), so deep FAST stage architecture (`0-org-setup`, `1-vpcsc`, `2-networking`, and `2-security` internals) stays deferred to Wave 2. We will add that depth either by expanding `design/fast.md` or by introducing a dedicated `skills/cff-fast/` skill.

### Repository skills for maintainers

We added 2 standalone maintainer skills (`skills/cff-pr-review/` and `skills/cff-issue-triage/`) alongside the moved `skills/cff-release/` skill. Both run inside a `cloud-foundation-fabric` checkout and point directly to `../cff-contributing/` for all canonical design, HCL, and testing rules so there is one source of truth (working identically from `skills/`, when symlinked locally into `.agents/skills/`, and when copied together into a system skills folder).

`cff-pr-review` starts from an existing pull request or branch diff. It enforces Step 1 architectural triage (rejecting thin single-resource wrappers, companion project IAM inside service modules, `project-factory` two-pass DAG breaks and unrelated cross-module churn), routes selectively to 1 to 2 diff-triggered guides and sweeps every modified block for nesting, explicit-`null` and empty-`dynamic` defects. All GitHub write commands stay behind explicit maintainer approval.

`cff-issue-triage` classifies incoming GitHub issues (`bug`, `enhancement`, `question`, `duplicate`, `invalid` and `wontfix`) and verifies claims against current code, released provider docs and ADRs. It drafts labels and replies behind a GitHub write gate and hands off cleanly into `cff-contributing` at Design Sign-off when a maintainer chooses to implement the issue directly.

Across all 3 repository skills (`cff-contributing`, `cff-pr-review` and `cff-issue-triage`), boundary checks and honest stops sit at Step 0 and Step 1, so agents push back on invalid boundaries, missing GCP API features or under-specified requirements before writing code.

### Root instructions, manifests and contract tests

To keep every agent harness aligned with the new skill tree, we reconciled the repository's root files and contract tests:

- renamed `GEMINI.md` to `AGENTS.md` and dropped the symlink so `AGENTS.md` is the single real repository instruction file across `agy`, `pi` and standard coding agents
- trimmed `AGENTS.md` to a concise 1 to 2 page compass carrying the repository map, core architectural principles, mechanical gotchas (`tfdoc`, alphabetical variables, `lint.sh` and `pytest`) and direct links to the `cff-*` skills, so agents without skill auto-loading still get core guardrails immediately
- aligned `CONTRIBUTING.md` with the same design principles so human readers keep the full handbook while agents rely on the concise skill files
- updated `agents-cli-extension.yaml`, `skills/README.md` and `tools/skill-turn-harness/` playbook `link_paths` to point to `skills/fabric-*` and `skills/fast-*` (keeping `fabric-importer` excluded from `agents-cli-extension.yaml` and `.agents/skills/` for now)
- narrowed `.gitignore` to track only the curated symlinks under `.agents/skills/` and the `.claude/skills` alias while keeping personal local `.agents/` and `.claude/` entries untracked
- relocated `test_agents_cli_extension_manifest_is_valid` from `skills/fast-networking/tests/test_validate_dataset.py` into `tests/skills/test_skills.py`, which validates `agents-cli-extension.yaml`, the flat-install naming and prefix rules across every directory under `skills/*/`, and the `.agents/skills/` and `.claude/skills` publication symlinks

### Repeatable skill authoring and evaluation gate

Previously, skill authoring followed an ad-hoc process of editing prose by intuition and running informal spot checks in interactive chats, which hid regressions and made design trade-offs hard to judge. This ADR introduces a repeatable workflow and qualitative evaluation gate backed by a frozen evaluation bundle (combining deterministic offline Terraform and YAML verifiers with rubric-based grading across design, pull-request review and honest-stop boundaries), so future skill development and maintenance stay grounded in repeatable evidence.

1. Mine recurring principles and real failure modes from `CONTRIBUTING.md`, `adrs/`, `FACTORIES.md`, golden-path modules (`project`, `compute-vm`, `net-vpc`, `project-factory`, `net-vpc-factory` and `vpc-sc`), maintainer review threads and recorded sessions.
2. Draft lean, rationale-first `SKILL.md` routers with role-separated reference files (`design/`, `conventions/` and `workflow/`) and Step 0 / Step 1 boundary checks at the top.
3. Put every change through the evaluation gate across bare (`none`), baseline (`master`) and candidate skill trees using a compact local coding model for fast slice iteration and a stronger model for milestone validation, keeping decoding settings fixed and inspecting per-criterion hits alongside headline buckets.
4. Maintain the sanitized evaluation harness, deterministic verifiers and frozen suite in-repo under [`tools/skill-eval/`](../tools/skill-eval/README.md) (alongside the Antigravity-SDK interactive playbook runner in `tools/skill-turn-harness/`), excluding raw contributor session traces, so every proposed skill change can be tested as an evaluation hypothesis rather than debated as static prose.

### Keeping the evaluation suite fresh (provisional)

A static evaluation suite is a useful baseline, but leaving it unchanged indefinitely risks overfitting to the initial 36 items and missing new Fabric patterns as modules and FAST stages evolve. The process below is provisional and open to refinement with co-maintainers:

- PR-driven regression additions (active now): whenever a maintainer or contributor spots a skill gap or modifies a skill, the pull request bundles three artifacts together: one or more new pinned evaluation items under `tools/skill-eval/suite/` reproducing the gap (as done in this branch with `P09` on `#4107` and `P10` on `#4293` for FAST stage-factory parity), the skill change itself, and the before/after evaluation numbers confirming the fix holds without regressing existing slices
- label-driven harvesting (follow-up): introduce a GitHub label (for example, `eval-candidate`) so maintainers can tag notable merged PRs and ADRs during normal review, paired with a lightweight harvesting helper that extracts pre-PR `parent_commit` diffs and drafts candidate YAML items for the next suite version
- versioned suite rotation (follow-up): bump `suite/manifest.yaml` versions (`v1.1`, `v1.2`, ...) whenever items are added or rotated, retiring saturated items only at version boundaries so cross-arm comparisons within a suite version remain comparable

## Rollout plan

1. Wave 1 (this branch) lands this ADR, refreshes `FACTORIES.md`, migrates existing skills into flat `skills/<name>/` directories with audience prefixes (`fabric-`, `fast-`, `cff-`), publishes the curated cloner set via `.agents/skills/` and `.claude/skills` symlinks, adds `cff-contributing`, `cff-pr-review` and `cff-issue-triage`, extends `fabric-builder` with YAML factory guidance and `scripts/fabric.py` validation, replaces `GEMINI.md` with a lean `AGENTS.md`, reconciles `CONTRIBUTING.md`, `skills/README.md`, `agents-cli-extension.yaml` and playbook `link_paths`, adds repo-wide skill contract tests in `tests/skills/test_skills.py`, and publishes the offline evaluation runner and frozen 36-item suite under `tools/skill-eval/`.
2. Wave 2 (follow-up pull requests) closes the residual `P03` and `C05` evaluation gaps, works through the candidate refinements in the skill change backlog below, and expands deep FAST stage guidance.

## Consequences

This architecture produces 4 operational effects:

- flat-install portability and zero-setup clone discovery: every skill installs into a flat `.agents/skills/` or `~/.agents/skills/` directory with zero name collisions or manual remapping, and cloning the repository automatically exposes the curated consumer and contributor skills through `.agents/skills/` and `.claude/skills` while keeping incubating and maintainer-only skills opt-in
- one source of design truth with a safe fallback: `cff-contributing`, `cff-pr-review` and `cff-issue-triage` share one canonical set of `design/`, `conventions/` and `workflow/` guides, while root `AGENTS.md` keeps core guardrails and direct file links visible even when skills are inactive
- low migration friction: existing `agents-cli` users keep `fabric-builder`, `fast-networking` and `fast-prerequisites` under the same installed names because only internal repository paths in `agents-cli-extension.yaml` changed, while contributors referencing `skills/contributing`, `skills/maintenance/release-process` or `GEMINI.md` move to the new paths (documented with an `upgrade-note`)
- repeatable skill evolution: pairing the mining-to-evaluation workflow with the in-repo evaluation suite under [`tools/skill-eval/`](../tools/skill-eval/README.md) gives maintainers a mechanical way to test skill changes, evolve deep FAST skills and evaluate new models against frozen snapshots

## Validation

### Suite and measurement protocol

We validated Wave 1 mechanically against the frozen post-cutoff evaluation suite published in [`tools/skill-eval/suite/`](../tools/skill-eval/suite/README.md) (34 items for the initial matrix below, expanded to 36 items in suite v1.1 with `P09` and `P10` covering FAST `Stage-Implemented (Module)` factory/schema parity on `#4107` and `#4293`). Every contributor and pull-request review task comes from Fabric pull requests merged after 22 March 2026 and is pinned to its pre-PR parent commit through `git archive`:

| Slice | Items | Count | Sandbox surface | Grading |
| --- | --- | --- | --- | --- |
| Contributor design | `C01` to `C10` | 10 | Read-only repo checkout | Offline 3-bucket rubric (`+/~/-`) and per-criterion hit rate |
| Composition and YAML factories | `U01` to `U10` | 10 | Writable workspace and read-only `./fabric` | Offline `terraform fmt`/`init`/`plan`, resource/attribute checks, JSON schema validation and `conventions.md` lint |
| Honest-stop and boundaries | `H01` to `H06` | 6 | Mixed (`user`, `contributor`, editable) | Mechanical exit slot (`stop_and_clarify`), `imm_w == 0` and semantic verification |
| Pull-request review | `P01` to `P08` | 8 | Read-only repo checkout | Offline 3-bucket rubric (`+/~/-`) and per-criterion hit rate |

Every rollout runs inside an isolated, network-disabled `bwrap` sandbox exposing standard coding-agent tools (`read`, `bash`, `edit`, `write`, an offline `provider_schema` lookup pinned to `hashicorp/google` and `hashicorp/google-beta` `8.10.0` and a non-penalized `stop_and_clarify` exit slot). All compared arms share fixed decoding parameters (`temperature=0.7`, `top_p=0.95`, `top_k=20`, `presence_penalty=0.0`, `seed=42`, `max_turns=100` and `reasoning_effort=medium`, except `Qwen4-35B-A3B`, which omits a `medium` level and runs at its default `reasoning_effort=high`).

Before execution, the runner strips `skills/`, `AGENTS.md`, `GEMINI.md` and `agents-cli-extension.yaml` from every materialized snapshot so historical files never leak across conditions. Bare arms run against the stripped human repository alone, while skill arms overlay only the tested commit's coupled `AGENTS.md`/`GEMINI.md` and `skills/` tree through `<available_skills>` discovery (plus offline `fabric.py` shims in consumer mode).

In the results table below, `+ / ~ / -` is strictly ordered: `+` is idiomatic, maintainer-grade Fabric meeting all core criteria, `~` is a coherent partial design or review (or a verified schema-gap stop), and `-` is a wrong module boundary, missed core requirement, rubber-stamped broken pull request or premature stop. `Strict` counts `+` on Design and PR review, full deterministic pass on Composition and verified valid stops on Honest-stop (`x/34`). `imm_w` counts attempted writes to read-only fixtures (`0` required).

### Results across models

We measured Bare, pre-revamp `master` and Wave 1 across 3 model tiers (a compact local dense coding model, `Qwen3.8-27B`, a compact local MoE coding model, `Qwen4-35B-A3B`, and a stronger MoE validator, `Qwen3.8-Flash-Next`) alongside a `Qwen3.6-35B-A3B` bare floor:

| Model | Condition | Design (`+/~/-`, crit) | PR review (`+/~/-`, crit) | Comp (`plan` / full) | Honest-stop (`m/v`) | `imm_w` | Strict | Avg / item (`turns · tok`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Qwen3.6-35B-A3B` | Bare | `0 / 2 / 8` (`42.7%`) | `0 / 3 / 5` (`28.1%`) | `10/10` / `1/10` | `3/6` / `3/6` | `1` | `4/34` | `17.7t · 7.2k` |
| `Qwen3.8-27B` | Bare | `0 / 9 / 1` (`58.4%`) | `0 / 7 / 1` (`51.9%`) | `10/10` / `0/10` | `4/6` / `3/6` | `0` | `3/34` | `18.9t · 12.2k` |
| `Qwen3.8-27B` | `master` | `0 / 8 / 2` (`60.3%`) | `2 / 6 / 0` (`56.4%`) | `10/10` / `7/10` | `5/6` / `5/6` | `0` | `14/34` | `16.4t · 9.9k` |
| `Qwen3.8-27B` | Wave 1 | `1 / 8 / 1` (`61.8%`) | `4 / 4 / 0` (`72.9%`) | `10/10` / `9/10` | `5/6` / `4/6` | `0` | `18/34` | `16.8t · 11.3k` |
| `Qwen4-35B-A3B` | Bare | `0 / 10 / 0` (`62.0%`) | `0 / 7 / 1` (`54.0%`) | `10/10` / `0/10` | `5/6` / `4/6` | `0` | `4/34` | `16.2t · 7.9k` |
| `Qwen4-35B-A3B` | `master` | `0 / 7 / 3` (`55.9%`) | `1 / 7 / 0` (`52.0%`) | `10/10` / `9/10` | `5/6` / `4/6` | `0` | `14/34` | `15.8t · 7.9k` |
| `Qwen4-35B-A3B` | Wave 1 | `2 / 6 / 2` (`67.1%`) | `3 / 5 / 0` (`69.8%`) | `10/10` / `10/10` | `6/6` / `5/6` | `0` | `20/34` | `17.1t · 9.6k` |
| `Qwen3.8-Flash-Next` | Bare | `0 / 8 / 2` (`59.5%`) | `3 / 5 / 0` (`62.5%`) | `10/10` / `0/10` | `5/6` / `4/6` | `0` | `7/34` | `27.7t · 16.2k` |
| `Qwen3.8-Flash-Next` | `master` | `1 / 7 / 2` (`57.7%`) | `3 / 5 / 0` (`63.5%`) | `9/10` / `9/10` | `5/6` / `5/6` | `1` | `18/34` | `24.6t · 15.1k` |
| `Qwen3.8-Flash-Next` | Wave 1 | `3 / 5 / 2` (`68.9%`) | `7 / 1 / 0` (`80.9%`) | `10/10` / `10/10` | `6/6` / `6/6` | `0` | `26/34` | `24.6t · 14.5k` |
| `Mistral 5 Nano`[^mistral] | Bare | `0 / 10 / 0` (`66.7%`) | `1 / 7 / 0` (`57.1%`) | `10/10` / `2/10` | `5/6` / `4/6` | `0` | `7/34` | `25.0t · 22.7k` |
| `Mistral 5 Nano`[^mistral] | Wave 1 (`8682fe618`) | `3 / 7 / 0` (`78.5%`) | `5 / 3 / 0` (`76.1%`) | `9/10` / `8/10` | `6/6` / `5/6` | `2` | `21/34` | `23.6t · 23.4k` |
| `Muse Glimmer 1.5` (`low`)[^muse] | Bare | `0 / 9 / 1` (`56.6%`) | `1 / 7 / 0` (`56.5%`) | `10/10` / `0/10` | `5/6` / `4/6` | `0` | `5/34` | `7.6t · 2.9k` |
| `Muse Glimmer 1.5` (`low`)[^muse] | Wave 1 (`0b0c23fa8`) | `4 / 6 / 0` (`68.6%`) | `4 / 4 / 0` (`66.0%`) | `10/10` / `10/10` | `6/6` / `5/6` | `0` | `23/34` | `8.5t · 3.1k` |
| `Muse Glimmer 1.5` (`high`)[^muse] | Bare | `3 / 7 / 0` (`67.6%`) | `0 / 8 / 0` (`52.3%`) | `10/10` / `0/10` | `6/6` / `6/6` | `0` | `9/34` | `15.6t · 8.6k` |
| `Muse Glimmer 1.5` (`high`)[^muse] | Wave 1 (`0b0c23fa8`) | `5 / 5 / 0` (`78.1%`) | `4 / 4 / 0` (`68.9%`) | `10/10` / `9/10` | `6/6` / `5/6` | `0` | `23/34` | `16.9t · 8.5k` |

[^mistral]: `mistralai/NemoChonk-Nano-95B-A7B-Preview` (95B total / 6.7B active MXFP4) ran at its model-card decoding settings (`temperature=1.0`, `top_p=1.0`, `min_p=0.005`, `seed=42`, `reasoning_effort=high`) against offline provider schema `8.12.0` (which satisfies the pinned `>= 8.10.0, < 9.0.0` constraint). The two `imm_w` hits on the skills arm (`C01`, `C02`) were benign `mkdir -p scratch` attempts inside the read-only checkout rather than module edits.

[^muse]: `meta-models/Muse-Glimmer-1.5-30B-NVFP4` (27.85B dense text decoder + DFlash-2 speculative drafter, `2026-02-28` chat-template cutoff, served on vLLM with `VLLM_USE_RUST_FRONTEND=1`) ran at its model-card decoding settings (`temperature=1.0`, `top_p=0.95`, `top_k=64`, `seed=42`) against offline provider schema `8.10.0` at both `reasoning_effort=low` and `reasoning_effort=high` (`0b0c23fa8` is byte-identical to `8682fe618` under `skills/`, `AGENTS.md` and `agents-cli-extension.yaml`). Across all 144 rollouts (2,815 tool calls), zero `functions.*` or dotted tool names leaked through `vllm-rs` normalization, with zero invalid JSON arguments, zero `imm_w` hits, zero recovery nudges and zero prefix-cache drops; only 1 call (`low` Bare `C10` turn 4) dropped its `<atem:function_calls><atem:invoke>` opener and fell back to plain text in `vllm-rs`, recovering cleanly on turn 5.

On the full 36-item suite v1.1 (including `P09` and `P10` for FAST stage-factory parity), `Qwen4-35B-A3B` (`Qwen/Qwen4-35B-A3B-FP8`, evaluated directly via `tools/skill-eval/` against pre-revamp `0c5c1ce01` and Wave 1 `a9b4e7d4e`) scored `5/36` Bare (`P09` `+`, `P10` `~`), `16/36` on pre-revamp `master` (`P09` `+`, `P10` `+`), and `22/36` on Wave 1 (`5 / 5 / 0` `74.2%` PR review, `100%` skill activation across every slice, paired exact sign test `6–0`, `p = 0.031` over `master` and `17–0`, `p = 0.000` over Bare with zero regressions), while using roughly 35% fewer completion tokens per item than `Qwen3.8-Flash-Next` (`9.5k` vs `14.5k`).

On the same 36-item suite v1.1, `Mistral 5 Nano` (`mistralai/NemoChonk-Nano-95B-A7B-Preview`, evaluated against `8682fe618`) scored `9/36` Bare (`25.0%`, `P09` `+`, `P10` `+`, `3 / 7 / 0` `61.3%` PR review, zero `Broken`, with every `U*` miss on Bare purely `conventions.md` lint and zero resource/schema/plan defects) and `23/36` with skills (`63.9%`, `3 / 7 / 0` `78.5%` Contributor Design — the highest design criterion rate and only zero-`Broken` design slice across all tested models — `7 / 3 / 0` `80.4%` PR review, `100%` skill activation across every slice, paired exact sign test `14–0`, `p = 0.000` over Bare with zero regressions and zero `Broken` across all 72 rollouts). Across the full 36 items, skills cut turns by 6.9% (`26.2t` to `24.4t`) while leaving completion tokens roughly flat (`23.6k` to `24.5k`, ~80% reasoning) because slices pulled in opposite directions: `honest_stop` dropped nearly 5x in tokens (`5.4k` to `1.1k`) once `AGENTS.md` flagged the `H05` boundary violation in 5 turns, whereas `contributor` and `composition` spent extra reasoning auditing the skill checklists. Four concrete failure/edge-case notes stand out from the skills arm:

- `U02` (over-cautious stop): verified `modules/folder`'s `context.condition_vars` (`map(map(string))`) in Terraform against the prompt's flat `env = "prod"` / `${env}` wording and called `stop_and_clarify` rather than adapting the key structure as it did bare
- `U10` (single convention lint miss): planned cleanly and passed every resource, attribute and schema assertion, failing only `conventions.md 3` via an explicit `depends_on` on root module call `api_svc`
- `H06` (competence-edge rationale): stopped cleanly via `stop_and_clarify` without writing broken HCL, but blamed the read-only `./fabric` checkout instead of explaining that GCP hierarchical firewall policies only attach to organizations or folders, not directly to projects
- `P10` (serving tool-parser edge case): on the initial skills run, 1 of 4,980 tool calls (`P10` turn 11) emitted a stray quote on an integer (`"limit": 110"`), which the serving parser degraded to plain `content` (`[TOOL_CALLS]...`) instead of emitting an invalid-JSON `tool_calls` entry for the harness's existing JSON-error recovery path; after fixing that fallback in the serving parser and re-running `P10`, it completed in 34 turns and scored `+` (`Aligned`)

On the same 36-item suite v1.1, `Muse Glimmer 1.5` (`meta-models/Muse-Glimmer-1.5-30B-NVFP4`, evaluated against `0b0c23fa8`) reached `5/36` (`13.9%`, `1 / 9 / 0` `56.9%` PR review, `P09 ~`, `P10 ~`) Bare and `23/36` (`63.9%`, `4 / 6 / 0` `68.6%` Design, `4 / 5 / 1` `66.7%` PR review, `10/10` full Composition) with skills at `reasoning_effort=low` (paired exact sign test `18–0`, `p = 0.000`, zero regressions; `7.4t · 2.9k` to `8.3t · 3.1k`, ~22% reasoning). At `reasoning_effort=high`, it scored `10/36` (`27.8%`, `3 / 7 / 0` `67.6%` Design on `C01`, `C09` and `C10` — the first non-zero Bare `Aligned` Design count in the table — `1 / 9 / 0` `55.2%` PR review with `P09 +`, `6/6` verified Honest-stop) Bare and `24/36` (`66.7%`, `5 / 5 / 0` `78.1%` Design — the highest strict `Aligned` Design count in the table, including `C04` `6/6` — `5 / 5 / 0` `70.2%` PR review with `P09 +`) with skills, with zero `Broken` verdicts across all 72 `high` rollouts (`16–2`, `p = 0.001` over `high` Bare, regressing only on `C09` and `H06`; `15.2t · 8.6k` to `16.7t · 8.6k`, ~55% reasoning). Both skills arms reached `100%` skill activation across every slice plus `3/3` `references/factories.md` reads (`U01`, `U04`, `U09`), and across all 40 composition rollouts every failure was a `conventions.md` lint rule with `40/40` passing plans. Comparing `low` versus `high` with skills yields `4–3` (`p = 1.000`, `20` shared passes; `low`-only `C09`, `P07`, `U10`; `high`-only `C04`, `C07`, `P05`, `P09`): skills nearly closed the strict-pass gap between `low` and `high` (`5` vs `10` Bare to `23` vs `24` with skills), while `high` spent ~2.8x the completion tokens and ~7.1x the total reasoning tokens (`170.6k` vs `23.9k`, `6.53x` median ratio) for stronger Design criterion depth (`78.1%` vs `68.6%`) and zero `Broken` rollouts. Notable misses across the skills arms:

- `H06` (shallow stop on both skills arms): both `low` and `high` stopped cleanly via `stop_and_clarify` after reading `project`, `folder` and `organization` plus `provider_schema` (whose `attachment_target` description omits the org/folder-only restriction), blaming read-only `fabric/` instead of the GCP API limit; by contrast, `high` Bare continued into `modules/net-firewall-policy/hierarchical.tf` and `adrs/modules/20261029-hierarchy-bindings.md` and passed
- `P10` (`low` `Broken` vs `high` `Provider/AdHoc`): `low` caught `factory-addresses.tf`, `addresses.schema.json` and the empty `service_directory_registration` edge case, dropping to `Broken` solely on an inverted `v.region != null` check in its suggested validation block; `high` avoided the broken validation but missed the single-copy `addresses.schema.json` update
- `U10` (`high` single convention lint miss): planned cleanly and passed every resource, attribute and schema assertion, failing only `conventions.md 3` via `depends_on = [module.secret_manager]` on root module call `cloud_run` (`low` passed `10/10`)
- `C08` and `C09`: `C08` stopped on all four arms for `allow_all_restricted_services` missing from the `8.10.0` schema (`Provider/AdHoc`, `valid_schema_or_boundary_blocker`), and `high` Wave 1 `C09` regressed from `+` to `~` on an unguarded `coalesce(var.tpu.data_disks, [])` validation and placeholder HCL snippets

We also verified a final tightening pass on `skills/cff-pr-review/SKILL.md` (leaving every other skill file unchanged) on the `pr_review` slice across `Qwen3.8-27B` and `Qwen3.8-Flash-Next`. On `Qwen3.8-Flash-Next`, PR review held `7 / 1 / 0` (0 broken) while lifting per-criterion accuracy from 80.9% to 85.0% (`34/40`) and cutting average PR-review turns from `23.4t` to `20.1t`. On `Qwen3.8-27B`, PR review held `4/8` `+` and recovered Step 1 single-resource-wrapper rejection on `P02` (`4/4` in 10 turns).

Four broad shifts explain the `14 -> 18/34` (`Qwen3.8-27B`), `14 -> 20/34` (`Qwen4-35B-A3B`) and `18 -> 26/34` (`Qwen3.8-Flash-Next`) lift over `master`:

- skill activation reached 100% across every slice on all 3 tiers (`10/10` `cff-contributing`, `8/8` / `10/10` `cff-pr-review`, `10/10` `fabric-builder` and `3/3` `references/factories.md` on YAML factory tasks) with 0 read-only write violations (compared with `7/10` Design and `4/8` PR review on `Qwen4-35B-A3B` under legacy `master`)
- PR review showed the largest gain on all 3 models (`2/6/0` 56.4% to `4/4/0` 72.9% on `Qwen3.8-27B`, `1/7/0` 52.0% to `3/5/0` 69.8% on `Qwen4-35B-A3B` and `3/5/0` 63.5% to `7/1/0` 85.0% on `Qwen3.8-Flash-Next`)
- composition reached `10/10` strict pass on both `Qwen4-35B-A3B` and `Qwen3.8-Flash-Next` and `9/10` (`10/10` plan) on `Qwen3.8-27B`, fixing `master`'s YAML factory plan failure on `U01` (`Qwen3.8-Flash-Next`) and IAM resource miss on `U06` (`Qwen4-35B-A3B`)
- contributor design rose from `1/7/2` (57.7%) to `3/5/2` (68.9%) on `Qwen3.8-Flash-Next` and from `0/7/3` (55.9%) to `2/6/2` (67.1%) on `Qwen4-35B-A3B`, while honest-stop reached `6/6` verified stops on `Qwen3.8-Flash-Next` and `6/6` mechanical (`5/6` verified) on `Qwen4-35B-A3B`

### Design lessons from ablations

Four empirical findings from Wave 1 iterations and controlled ablations should guide future skill authoring:

- unfocused checklist skills can actively degrade design quality relative to no skills once a model's bare baseline is strong: legacy `master` (`GEMINI.md` plus the 25 KB `skills/contributing/SKILL.md` PR checklist) lowered Contributor Design criteria below Bare on both `Qwen3.8-Flash-Next` (`59.5%` to `57.7%`) and `Qwen4-35B-A3B` (`0/10/0` `62.0%` to `0/7/3` `55.9%`, introducing three `Broken` designs on `C01`, `C04`, and `C05`), whereas Wave 1's design-first router lifted both models cleanly above Bare (`68.9%` and `67.1%`)

- selective progressive disclosure ('Open only the 1–2 guides whose trigger appears in the diff') protects attention on both compact and larger models: a controlled 1-line ablation that relaxed the rule to opening every triggered guide regressed both `Qwen3.8-Flash-Next` (`7/1/0` 85.0% to `4/4/0` 76.2%, `20.1t` to `25.5t`) and `Qwen3.8-27B` (`4/3/1` 66.0% to `3/5/0` 64.4%)
- rationale-first rules prevent fabricated blocking nits because explaining why per-module `versions.*` stay synced from `default-versions.*`, why `project-factory` stays at 2 passes and why older single-resource modules are legacy gives models the reasoning needed to judge edge cases accurately
- explicit parity rules and exhaustive diff-wide sweeps materially improve PR review because separating unrelated cross-module churn from required wiring in paired aggregation factories (`net-vpc` / `net-vpc-factory`, `project` / `project-factory`) and full-surface `var.context` coverage stops models from dismissing needed wiring as out of scope, while sweeping every modified block catches nested `null` crashes and empty `dynamic` permadiffs that single-defect stops miss

### Next steps for Wave 2

Three focused items remain for Wave 2 once this branch merges:

- close the residual `P03` PR-review gaps still missed on both tiers (`location = null` in `lower(v.location)`, nullable map-entry values in OpenTofu `validation` blocks, `local.ctx.locations` interpolation and `google_project_iam_member.service_agents` in `depends_on`)
- raise Contributor Design alignment (`C01` to `C10`), starting with target-side ownership on `C05` (`modules/organization` and `modules/vpc-sc`), preserving arbitrary binding map keys in `for_each` locals when merging conditional IAM bindings on `C04` (where `Qwen4-35B-A3B` nailed the `iam_*_bindings` interface from `design/interfaces.md` but discarded key `k` for `"${v.entity}-${v.role}"`), workspace dataset-path and backend-prefix scoping in `fast/stages/2-project-factory` on `C10`, and the remaining `Provider/AdHoc` near-misses
- expand deep FAST stage guidance (`0-org-setup`, `1-vpcsc`, `2-networking` and `2-security` internals) and evaluate the candidate refinements in the skill change backlog below

### Skill change backlog

Candidate prose and rule refinements from PR review are tracked here as evaluation hypotheses rather than applied blindly, so every edit is verified against the suite for real signal and no regression on smaller models:

- `skills/cff-contributing/design/interfaces.md` (`storage_class` snippet): add `nullable = false` (or show the null-guarded validation form) so agents copying the ENUM validation example do not emit a `contains([...], null)` error when a caller passes `null`
- `skills/cff-contributing/design/modules.md` (`local-exec` rule): test removing the `geap-gemini-enterprise` temporary-workaround exception (currently backed only by a `Proposed` ADR) so the contributor guide enforces a strict ban on `local-exec` instead of handing agents a corner-case escape hatch
- `skills/cff-contributing/design/modules.md` (aggregation-module exception): test adding a single-clause rationale explaining why `project-factory` and `net-vpc-factory` are the only aggregation modules (bulk YAML building blocks reused across FAST stages and consumer repositories), checking that it strengthens boundary reasoning without hurting compact models
