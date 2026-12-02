# Fabric Skills

This directory contains skills for AI agents to leverage Cloud Foundation Fabric (CFF). These skills provide context, guidelines, and tools for agents to perform specific tasks related to CFF.

## Auto-Discovery and Manual Installation

Cloning this repository automatically exposes the stable user-facing skills (`fabric-builder`, `fast-networking`, and `fast-prerequisites`) and the contributor skill (`cff-contributing`) through per-skill symlinks in `.agents/skills/` (with `.claude/skills` aliased to `../.agents/skills` for Claude Code). Incubating skills (such as `fabric-importer`) and maintainer-only skills (`cff-issue-triage`, `cff-pr-review`, and `cff-release`) are intentionally not linked there so cloners do not pick up beta or maintainer workflows by default.

Because every skill lives directly under `skills/<name>/` with a matching `SKILL.md` frontmatter `name:`, you can install any skill or prefix group into a system skills folder (such as `~/.agents/skills/` or `~/.claude/skills/`) with a plain copy (or symlink maintainer skills into the checkout's gitignored `.agents/skills/`):

```bash
# Copy consumer skills
cp -r skills/fabric-* skills/fast-* ~/.agents/skills/

# Copy contributor and maintainer skills together (cff-pr-review and cff-issue-triage reference ../cff-contributing/)
cp -r skills/cff-* ~/.agents/skills/
```

## Installing with `agents-cli`

You can install the user-facing Fabric skills (`fabric-builder`, `fast-networking`, and `fast-prerequisites`) into your project's `.agents/skills/` directory (or globally into `~/.agents/skills/` with `--global`) using [`agents-cli`](https://google.github.io/agents-cli/guide/extensions/):

```bash
agents-cli extension add GoogleCloudPlatform/cloud-foundation-fabric
```

## Available Skills

Skills live flat under `skills/` and encode their audience in their directory and frontmatter `name:` prefix (`fabric-`, `fast-`, or `cff-`), so any skill can be copied or symlinked directly into a flat `.agents/skills/<name>` or `~/.agents/skills/<name>` directory without remapping.

### Fabric (`fabric-*`)

- **[fabric-builder](./fabric-builder)**: Generates idiomatic Cloud Foundation Fabric (CFF) Terraform configurations and schema-validated YAML factory datasets (`project-factory`, `net-vpc-factory`, `vpc-sc`, in-module `factories_config`, and FAST stage datasets). Includes `scripts/fabric.py` for live module, factory catalog, and JSON schema lookups plus YAML validation.
- **[fabric-importer](./fabric-importer)**: Reverse-engineers live GCP resources into Cloud Foundation Fabric Terraform modules with native import blocks, driven by an agreed import manifest and verified by automated completeness and plan-convergence gates. Use when migrating or importing existing GCP infrastructure into Cloud Foundation Fabric or Terraform.

### FAST (`fast-*`)

- **[fast-networking](./fast-networking)**: Designs, customizes, and validates FAST `2-networking` YAML datasets from user requirements, reference diagrams, or existing topologies. Use when a user asks to design a GCP landing zone network, choose or customize a `2-networking` dataset (Single Shared VPC, NCC, NVA NCC Router Appliance, NVA ILB sandwich, VPC Peering, HA VPN), convert a network diagram into FAST YAML, or validate a `2-networking` dataset.
- **[fast-prerequisites](./fast-prerequisites)**: Guides the user step-by-step through the prerequisites for the FAST `0-org-setup` stage, supporting both Standard GCP and Google Cloud Dedicated (GCD) environments. Use when a user asks to prepare or run prerequisites for `0-org-setup` or bootstrap the FAST landing zone.

### Contributor (`cff-*`)

- **[cff-contributing](./cff-contributing)**: Design-first contributor guide and PR workflow for Cloud Foundation Fabric. Use when implementing a Fabric GitHub issue, designing or modifying modules, YAML factories, schemas, or FAST boundaries, writing `tftest`/README tests, or preparing a Fabric pull request.

### Maintainer (`cff-*`)

- **[cff-issue-triage](./cff-issue-triage)**: Maintainer GitHub issue triage guide for Cloud Foundation Fabric. Use when triaging incoming Fabric issues or sweeping the backlog to classify bugs, enhancements, questions, duplicates, or out-of-scope proposals, verify claims against current code and released provider docs, recommend labels and disposition, and optionally hand off into `cff-contributing`.
- **[cff-pr-review](./cff-pr-review)**: Maintainer pull request review guide for Cloud Foundation Fabric. Use when reviewing a Fabric GitHub PR or local branch diff for architectural fit, canonical module and factory interfaces, HCL and OpenTofu correctness, test inventory accuracy, FAST blast radius, and repository hygiene.
- **[cff-release](./cff-release)**: Guide for cutting a new release of the Cloud Foundation Fabric (CFF) repository. Use this skill when asked to create, prepare, or draft a new release.
