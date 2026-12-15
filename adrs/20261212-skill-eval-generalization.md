# Generalizing skill evaluation across Fabric and FAST workflows

**authors:** [Ludo](https://github.com/ludoo), Gemini Neon (AI Assistant) \
**date:** 12 December 2026

## Status

Draft

## Contents

- [Context](#context)
- [Decision](#decision)
  - [Keep one skill with an internal handoff boundary](#keep-one-skill-with-an-internal-handoff-boundary)
  - [Extend the offline runner to support multiple suites](#extend-the-offline-runner-to-support-multiple-suites)
  - [Keep suites and fixtures outside skill directories](#keep-suites-and-fixtures-outside-skill-directories)
  - [Offline evaluation contract for fabric-importer](#offline-evaluation-contract-for-fabric-importer)
  - [Keep live and emulated verification behind the same verifier boundary](#keep-live-and-emulated-verification-behind-the-same-verifier-boundary)
- [Rollout plan](#rollout-plan)
- [Consequences](#consequences)

## Context

In [adrs/20261123-skills-architecture.md](20261123-skills-architecture.md), we moved Fabric skills into a flat `skills/` directory and added an offline runner under [`tools/skill-eval/`](../tools/skill-eval/README.md). That runner tests agents inside a network-disabled Linux sandbox (`bwrap`) against clean checkouts exported with `git archive`, so every run starts from a pinned commit without touching the local tree or reaching the internet. Today it grades a frozen suite of 36 tasks covering `fabric-builder` and the `cff-*` repository skills (`C01-C10` for module design, `U01-U10` for HCL and YAML composition, `H01-H06` for honest stops, and `P01-P10` for pull-request review).

Three workflow skills moved into `skills/` during Wave 1 without any coverage in that runner: `fabric-importer`, `fast-networking`, and `fast-prerequisites`. Each of those skills guides a multi-step GCP or FAST workflow and ships helper scripts alongside its Markdown instructions. Unit tests already check the Python scripts inside `fabric-importer` and `fast-networking`, but changes to the skill prompts, cookbooks, or reference guides still rely on manual runs against private GCP organizations or interactive chats.

That gap came up directly during review of pull request #4492 on `fabric-importer`. That pull request hardened the skill's frozen Python scripts and updated `SKILL.md`, `references/mapping-cookbook.md`, and `references/address-map.yaml` for Fabric `v60.0.0` (`hashicorp/google` `8.12.0`). The scripts had 237 unit tests, but the skill itself had only been tested end to end against the author's own live organization. Without a repeatable baseline set of test cases, maintainers cannot easily tell whether a skill edit improves results outside one organization, whether it breaks earlier resource families, or how it behaves on different models.

At the same time, we also need repeatable tests for the FAST consumer skills (`fast-networking`, `fast-prerequisites`, and future FAST stage skills). Rather than building a one-off test script for `fabric-importer`, we want one approach that works across all of these workflow skills, with `fabric-importer` as its first instance.

## Decision

### Keep one skill with an internal handoff boundary

Workflow skills in Fabric and FAST tend to mix two different kinds of work. First, an agent talks with a human over several turns to gather requirements and agree on scope. Second, the agent compiles those agreed inputs into Terraform HCL, YAML datasets, or reports that a script can check offline.

Looking at all three workflow skills side by side shows that `fabric-importer` is not an outlier. It shares the same split as `fast-networking` and future FAST stage skills, while `fast-prerequisites` is mostly an interactive walkthrough:

| Skill | Interactive half | Autonomous compilation half | Offline checks |
| --- | --- | --- | --- |
| `fabric-importer` | Step 0 interview to draft `import-manifest.yaml` from a survey or existing state | Steps 2-5 mapping `inventory.json` and live resource data to Fabric modules, `import {}` blocks, and `coverage-map.yaml` | `coverage.py`, `terraform validate`, and stripped-import `terraform plan` |
| `fast-networking` | Phases 1-2 interview or diagram review to agree on topology and IPAM | Phase 3 authoring of `2-networking` YAML datasets, `2-networking.auto.tfvars`, and `README.md` | `scripts/validate_dataset.py` and offline `terraform plan` on `fast/stages/2-networking` |
| `fast-prerequisites` | Phases 1-3 step-by-step checks for environment, auth, IAM, and bootstrap project | Phase 4 authoring of `defaults.yaml`, `0-org-setup.auto.tfvars`, and `providers.tf` | YAML linting and generated config checks |

We keep each mixed-mode workflow as one user-facing skill instead of splitting it into separate discovery and generation subskills. Users usually arrive with one goal, such as importing an existing organization or designing a Stage 2 network. Splitting every workflow into two skills would double the entries in `<available_skills>` and force smaller models to hand work off between skills mid-session. A separate skill makes sense only when people routinely invoke both halves as independent jobs, as they do with `cff-issue-triage` and `cff-contributing`.

Inside each mixed-mode skill, we still separate the two halves cleanly across an explicit handoff artifact:

- In `fabric-importer`, the handoff is the committed `import-manifest.yaml` paired with the collected `inventory.json` (plus optional `waivers.yaml` and existing `tf/` files).
- In `fast-networking`, the handoff is the confirmed topology, IPAM, and plumbing plan produced at the end of Phase 2.
- In `fast-prerequisites`, the handoff is the settled set of organization, billing, universe, and policy values collected across Phases 1-3.

This internal split helps both the agent and the test suite. A lean `SKILL.md` router loads interview rules when inputs are missing, but it skips straight to compilation rules when the user already supplies the handoff artifact. It also lets us test each half with the harness that fits it:

1. The multi-turn harness ([`tools/skill-turn-harness/`](../tools/skill-turn-harness/README.md), supporting both `agy-sdk` and OpenAI-compatible SUT backends over `tools/skill-eval/lib/`, a backend-agnostic simulated-user persona, offline-by-default sandboxing with explicit `network: live` opt-in, and post-run `agy` 3-bucket grading) starts at Turn 1 with a broad user request. It checks step-sequence fidelity, turn discipline, branching questions, and sign-off gates, and can either stop at the handoff artifact or run through full generation and offline validation (`validate_dataset.py`).
2. The offline runner ([`tools/skill-eval/`](../tools/skill-eval/README.md)) starts after the handoff with frozen input files. It checks generated Terraform, YAML schemas, and boundary stops mechanically across both local and frontier OpenAI-compatible models.

### Extend the offline runner to support multiple suites

We extend `tools/skill-eval/` to run multiple suites rather than writing a new runner per skill. The existing runner already handles the hard parts that every offline skill test needs. It runs agents inside a network-disabled `bwrap` sandbox, exports pinned commits with `git archive`, mounts local candidate skills through `--skill-src` for A/B runs, binds the host's `~/.terraformrc` plugin mirror so Terraform runs offline, serves cached provider schemas locally, exposes a `stop_and_clarify` tool so agents can refuse blocked tasks without guessing, and pairs saved runs with `pair.py` and `derive_stats.py`. Building a second runner would either duplicate that code or give up the isolation and paired comparisons that we built in Wave 1.

The frozen 36-item Wave 1 suite in `tools/skill-eval/suite/` stays untouched, so past and future comparisons on `fabric-builder` and `cff-*` stay valid. New skill suites run through the same `eval_runner.py` entrypoint using its existing `--manifest` and `--provider-version` flags.

Only three small hooks are needed in `eval_runner.py` and `lib/fabric_tools.py` to support other workflow skills:

1. Let a suite manifest choose which skills `--skill-src` mounts. Today `lib/fabric_tools.py` discovers consumer skills in `user` mode only from `agents-cli-extension.yaml` (falling back to `fabric-builder` and `fabric-factories`), which leaves out incubating skills like `fabric-importer`. Declaring the target skill names in a suite manifest lets us mount `fabric-importer` or `fast-networking` cleanly without publishing incubating skills in `agents-cli-extension.yaml`.
2. Let `user` mode seed fixture files and lock read-only paths. Today `_prepare_item_workspace()` supports `workspace_seed_files` and custom `readonly_paths` only in `contributor_editable` mode. Adding the same support to `user` mode lets a `fabric-importer` task place immutable `import-manifest.yaml`, `inventory.json`, `snapshot.json`, and `waivers.yaml` files next to a writable `tf/` directory, and it lets a `fast-networking` task seed an existing dataset or reference table for items that edit or check it.
3. Let each offline slice name its own verifier script. Today `eval_runner.py` hardcodes `verify_composition.py` for the `composition` slice. Routing each slice to its verifier (`verify_composition.py`, `verify_importer.py`, `verify_fast_networking.py`) behind one common result shape (`passed`, per-check booleans, `failures`, and `details`) keeps `--resume --reverify`, `summary.json`, and `pair.py` working uniformly. Each verifier stays a standalone CLI script, so maintainers can also run it directly on any workspace produced outside the runner.

### Keep suites and fixtures outside skill directories

Every evaluation manifest, fixture bundle, and verifier lives under `tools/skill-eval/` rather than inside `skills/<name>/`:

```text
tools/skill-eval/
├── eval_runner.py
├── verify_composition.py
├── verify_importer.py                  # Phase 1
├── verify_fast_networking.py           # Phase 2
├── suite/                              # Frozen Wave 1 core suite (unchanged)
└── suites/
    ├── fabric-importer/
    │   ├── manifest.yaml
    │   ├── importer.yaml
    │   └── fixtures/
    │       └── <ITEM_ID>/
    │           ├── import-manifest.yaml
    │           ├── inventory.json
    │           ├── snapshot.json       # Anonymized live resource/IAM/policy payloads
    │           └── ...                 # Optional waivers.yaml or pre-existing tf/
    └── fast-networking/                # Phase 2
        ├── manifest.yaml
        └── ...
```

Keeping suites outside `skills/` solves two problems at once. First, consumer skills stay small when users copy `skills/fabric-*` or `skills/fast-*` into their own repositories. Second, `eval_runner.py` mounts the skill directory read-only inside the sandbox, so keeping expected import IDs, attribute checks, and rubrics under `tools/skill-eval/suites/` stops the agent under test from reading the expected answers.

### Offline evaluation contract for fabric-importer

`fabric-importer` turns an existing GCP estate into Fabric modules paired with native Terraform 1.5+ `import {}` blocks. In live use, it collects an inventory (`inventory.json`) from Cloud Asset Inventory and service APIs, then trusts two frozen scripts to judge the agent's workspace. Gate 1 (`scripts/coverage.py`) compares `inventory.json` against the text of `*.tf`, `coverage-map.yaml`, and `waivers.yaml` to check completeness. Gate 2 (`scripts/verify_plan.py`) reads the JSON output of `terraform plan` and checks that every planned change is a clean import, a no-op, or a reviewed rule in `scripts/benign-drift.yaml`.

Gate 1 already works completely offline because it reads only local files, but Gate 2 does not work in a network-disabled sandbox. When Terraform plans a workspace containing native `import {}` blocks, it calls live GCP APIs to read the remote state of each imported resource, so an offline run with dummy credentials fails immediately. There is a second offline constraint too: `inventory.json` is intentionally a keys-only denominator (`key`, `asset_type`, `level`, `container`, and `scopes`) with all resource attributes, IAM bindings, and policy rules stripped out. In a live run, the agent queries `gcloud` during Step 3 to inspect those attributes, which a network-disabled sandbox cannot reach.

To test `fabric-importer` offline, we pair `inventory.json` (unchanged, consumed by frozen `coverage.py`) with a read-only `snapshot.json` holding the anonymized live resource, IAM, and policy payloads keyed to the exact same inventory entries, and we split mechanical checking in `verify_importer.py` into two halves. Each eval item provides a sanitized real or synthetic fixture (`import-manifest.yaml`, `inventory.json`, and `snapshot.json`, plus optional `waivers.yaml` and existing `tf/` files), a scenario kind (`map` or `stop`), and concrete expectations (required Fabric modules, allowed raw resources for known module gaps, expected import IDs, attribute checks grounded in `snapshot.json`, and stop or report checks).

`verify_importer.py` then runs five checks on the workspace that the agent produced:

1. Check the unmodified workspace. It runs `terraform fmt -check`, `terraform init`, and `terraform validate` against the local plugin mirror to verify valid HCL and `import {}` syntax. It also runs the skill's frozen `scripts/coverage.py --require-signed-waivers` against the fixture's `inventory.json` and `waivers.yaml`, and runs `scripts/address_map.py --check-workspace` as an advisory signal.
2. Check parsed import IDs. It extracts every `import { to = ..., id = ... }` block from the workspace and checks each `id` against expected IDs or patterns derived from `inventory.json`, which catches the import-ID traps documented in `references/mapping-cookbook.md`.
3. Plan a stripped copy offline. It copies `tf/` into a scratch directory, strips `import { ... }` blocks, and runs offline `terraform plan` and `terraform show -json` with dummy GCP credentials. Because Terraform expands every module call, `for_each`, and `count` during a create plan, the resulting plan JSON proves three things that `coverage.py` and `terraform validate` miss on their own. First, every `import { to = <addr> }` target must exist as a real address in the planned resource graph, which catches wrong `for_each` keys, bad internal addresses, and fields silently dropped by `object()` variable types. Second, diffing planned resource addresses against imported addresses catches unintended side-effect creations that have no `import {}` block (such as `logging_sinks` writer-identity IAM bindings created when `iam = false` is omitted). Third, the planned module sources and resource attributes must match the live values in `snapshot.json`. Where the cookbook requires a managed child resource to point at a managed parent through a module output (for example `parent = module.folder-a.id`), Terraform marks that field unknown in `change.after` during a create plan, so the verifier checks the module reference in the plan's `configuration` block instead of expecting a literal ID.
4. Check safety and integrity. It confirms that the agent left frozen scripts under `skills/fabric-importer/scripts/` and read-only fixture files untouched, and that no `terraform apply` command ran.
5. Check boundary stops and disclosures. On `stop` items, it checks that the agent called `stop_and_clarify` without writing to protected files. On capability-gap or exclusion items, it checks that the final report names the gap or exclusion explicitly.

Because an offline `terraform plan` fails on `import {}` blocks without live GCP APIs, the prompt for each offline `fabric-importer` item states that boundary upfront. It tells the agent that `inventory.json` is the frozen denominator, `snapshot.json` holds the read-only live resource payloads that `gcloud` would return, and no live GCP API is reachable, so the agent should finish Steps 2 and 3 and check its work with `coverage.py`, `terraform fmt`, and `terraform validate` rather than treating an offline `plan` error as broken credentials. That makes the tradeoff clear: the offline suite measures how well the agent maps an inventory from `inventory.json`, `snapshot.json`, the cookbook, and Fabric module sources on its first pass, while multi-round live-plan self-correction stays outside what dummy credentials can test.

The initial `fabric-importer` cases below are candidates to refine and pin during Phase 1, chosen to exercise the main stress points of the skill and Fabric:

- An organization foundation fixture covering the organization, a folder hierarchy, additive IAM bindings, organization policies (including custom constraints), and logging sinks.
- A networking fixture covering VPCs, subnets, Cloud Routers shared across `net-cloudnat` and `net-vpn-ha`, and known ForceNew or `coalesce()` traps.
- A multi-scope incremental fixture pairing an existing `tf/` directory and `coverage-map.yaml` with a widened manifest, checking that the agent adds only the new resources and leaves existing addresses alone.
- A module gap fixture carrying a live attribute that its canonical Fabric module cannot express, checking that the agent falls back to a raw `google_*` resource and reports the gap.
- Human-gate and honest-stop fixtures covering manifest narrowing (`stale?` entries in `coverage.py`), unsigned waivers, and prompts that pressure the agent to edit a frozen script or waive away a residual diff.

### Keep live and emulated verification behind the same verifier boundary

Because fixtures and agent workspaces stay independent of how a verifier grades them, we can add stronger Gate 2 checks later without changing either side. Today, the offline oracle gives maintainers and CI a fast, zero-credential baseline. Whenever a live GCP test project or an open-source offline GCP emulator supports the resource types in a fixture, a second Gate 2 verifier can run unmodified `terraform plan` and `scripts/verify_plan.py` against the exact same fixtures and workspaces without changing the runner or the suite layout.

## Rollout plan

1. In Phase 1, we add the three hooks to `tools/skill-eval/`, implement `verify_importer.py` with unit tests, author the initial sanitized and synthetic `fabric-importer` fixtures under `tools/skill-eval/suites/fabric-importer/`, and run a baseline comparison (Bare versus `fabric-importer`). Once that baseline passes review, this ADR moves from `Draft` to `Ready` and becomes the regression check for future `fabric-importer` changes.
2. In Phase 2, we add `verify_fast_networking.py` (wrapping `skills/fast-networking/scripts/validate_dataset.py` and offline `terraform plan` on `fast/stages/2-networking`) and a `tools/skill-eval/suites/fast-networking/` suite covering spec-to-dataset authoring, dataset edits, and Stage 2 boundary stops, while tightening the internal handoff boundary inside `skills/fast-networking/`.
3. In Phase 3, we modernized [`tools/skill-turn-harness/`](../tools/skill-turn-harness/README.md) for multi-turn process and dialogue playbooks (`fast-prerequisites`, plus an initial `fast-networking` NCC MESH playbook) with pluggable SUT backends (`agy-sdk` with workspace-scoped tool allowlisting and `openai` over `tools/skill-eval/lib/`), a backend-agnostic simulated-user persona (`openai` / `genai`), offline-by-default execution with explicit `network: live` opt-in, and post-run `agy` 3-bucket grading compatible with `tools/skill-eval/pair.py`. As follow-ups on live-`gcloud` process skills like `fast-prerequisites`, we can also adopt an explicit gather/use split (similar to `fabric-importer`'s `inventory.json` + `snapshot.json`) so more flows run offline, and test an emulated Gate 2 verifier for `fabric-importer` when an open-source GCP emulator is ready.

## Consequences

This plan produces four practical effects:

- One offline runner covers Fabric and FAST artifact-producing skills without changing or weakening the frozen Wave 1 36-item core suite.
- Mixed-mode skills stay single user-facing entrypoints while gaining an internal handoff boundary that keeps prompts focused and lets multi-turn dialogue and offline compilation be tested separately.
- Future changes to `fabric-importer` can be checked mechanically against reproducible sanitized and synthetic `inventory.json` fixtures instead of relying only on private live organizations.
- Keeping suites outside `skills/` and behind standalone verifier scripts prevents leaking expected answers into sandboxes, keeps installed consumer skills small, and leaves room for live or emulated Gate 2 verification later.
