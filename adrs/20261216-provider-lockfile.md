# Commit a provider lockfile for testing

**authors:** [Julio](https://github.com/juliocc), Gemini (Neon) \
**date:** 16 December 2026

## Status

Approved

## Contents

- [Context](#context)
- [Decision](#decision)
  - [Commit separate test harness lockfiles for Terraform and OpenTofu](#commit-separate-test-harness-lockfiles-for-terraform-and-opentofu)
  - [Remove custom version pinning and upgrade flags](#remove-custom-version-pinning-and-upgrade-flags)
  - [Generate lockfiles from tools/versions.py](#generate-lockfiles-from-toolsversionspy)
- [Maintainer workflow](#maintainer-workflow)
- [Rollout plan](#rollout-plan)
- [Consequences](#consequences)

## Context

Cloud Foundation Fabric pins provider versions during CI tests with a `sed` rewrite. That approach predates Terraform dependency lockfiles (`.terraform.lock.hcl`). It has worked reliably in CI, but it creates local-to-CI version drift and leaves gaps in reproducibility and supply-chain verification.

Today, provider resolution works like this:

- `versions.tf` and `versions.tofu` declare a range for `hashicorp/google` and `hashicorp/google-beta` tagged with a `# tftest` comment, such as `version = ">= 8.12.0, < 9.0.0" # tftest`
- `tools/lockfile/default-versions_override.tf` declares non-Google providers (`integrations/github`, `gitlabhq/gitlab`, `mongodb/mongodbatlas`, `magodo/restful`) with pessimistic or exact constraints, and `tools/lockfile/main.tf` pulls utility providers (`archive`, `local`, `null`, `random`, `time`, `tls`) with no version constraints
- CI (`setup-tf-providers` in `.github/workflows/tests.yml`) runs `sed` to rewrite `>= ... # tftest` to `= ...`, then runs `terraform init -upgrade=true` and `tofu init -upgrade=true` to generate `tools/lockfile/.terraform.lock.hcl` on every run
- downstream CI jobs (`.github/actions/fabric-tests/action.yml`) run the same `sed` rewrite across every `versions.tf` and `versions.tofu` in the repository
- `tests/fixtures.py` copies `tools/lockfile/.terraform.lock.hcl` into each temporary test directory and calls `tf.setup(..., upgrade=True)`

This setup has 3 main drawbacks:

- local runs of `pytest` and `tools/generate_plan_summary.py` execute `tf.setup(..., upgrade=True)` against unpinned `versions.tf` files, so local test inventories drift from CI whenever a newer `hashicorp/google` minor version is released
- only `google` and `google-beta` are pinned in CI, while all other providers in `tools/lockfile/` float to the latest matching version on every run
- neither CI nor local tests verify provider binary checksums against a reviewed baseline, because the lockfile is regenerated from scratch on every run

## Decision

We will commit provider lockfiles under `tools/lockfile/` and enforce them during CI and local test runs.

### Commit separate test harness lockfiles for Terraform and OpenTofu

We commit lockfiles only under `tools/lockfile/`. Reusable modules remain lockfile-free, following Terraform guidance for shared modules.

OpenTofu uses `registry.opentofu.org/...` provider addresses and independently packaged binaries, whereas Terraform uses `registry.terraform.io/...`. Under `-lockfile=readonly`, `tofu init` rejects a lockfile containing `registry.terraform.io` entries and hashes. We therefore commit 2 separate lockfiles under `tools/lockfile/`:

- `tools/lockfile/terraform.lock.hcl` for Terraform
- `tools/lockfile/tofu.lock.hcl` for OpenTofu

`tests/fixtures.py` copies the matching file into each temporary test directory as `.terraform.lock.hcl` based on the `TERRAFORM` environment variable (`terraform` or `tofu`).

Committing these lockfiles pins exact versions and cryptographic hashes (`h1:` and `zh:`) for every provider used by the test suite, including the non-Google and utility providers declared in `tools/lockfile/default-versions_override.tf` and `tools/lockfile/main.tf`. Provider constraints in `.tf` and `.tofu` files stay unchanged so module consumers keep normal version ranges.

### Remove custom version pinning and upgrade flags

We replace the `sed` pinning workaround with native lockfile enforcement:

- remove the `sed` rewrite steps from `.github/workflows/tests.yml` and `.github/actions/fabric-tests/action.yml`
- remove the `# tftest` comments from `FABRIC_VERSIONS_TEMPLATE` in `tools/versions.py`, `default-versions.*`, and generated `versions.tf` and `versions.tofu` files in a dedicated follow-up pull request
- change `setup-tf-providers` in `.github/workflows/tests.yml` from `init -upgrade=true` to `init -lockfile=readonly` using the committed lockfile for each flavour
- change `tests/fixtures.py` from `tf.setup(..., upgrade=True)` to `tf.setup(..., upgrade=False)` and verify after `tf.setup()` that every provider in the test lockfile matches the committed lockfile
- mark `modules/net-vpn-ha/recipe-vpn-aws-gcp` as `# tftest skip` so CI does not download the ~600 MB `hashicorp/aws` provider on every run

`tests/fixtures.py` uses `upgrade=False` rather than `lockfile="readonly"` because each test copies the superset lockfile from `tools/lockfile/` into a single module directory. Under `-lockfile=readonly`, Terraform and OpenTofu fail when pruning unused providers from that copy. With `upgrade=False`, `init` still honors the locked versions, verifies checksums, and prunes unused providers; the post-`tf.setup()` check ensures no unlisted or mismatched provider slips in.

With `upgrade=False` and committed lockfiles in the repository, local runs of `pytest` and `tools/generate_plan_summary.py` automatically use the exact same provider versions as CI without any manual pinning workarounds.

### Generate lockfiles from tools/versions.py

We extend `tools/versions.py` to manage `tools/lockfile/terraform.lock.hcl` and `tools/lockfile/tofu.lock.hcl` so provider bumps stay in one place.

Specifically, `tools/versions.py` will:

- add a `--update-lockfile` flag to regenerate `tools/lockfile/terraform.lock.hcl` and `tools/lockfile/tofu.lock.hcl` on demand
- also regenerate both lockfiles cleanly whenever `--provider-min-version` is passed, while leaving them untouched on release-only runs (`--fabric-release`)
- run `providers lock` in a temporary copy of `tools/lockfile/` with `google` and `google-beta` pinned to `= {provider_min_version}`, so `tools/lockfile/versions.tf` and `tools/lockfile/versions.tofu` are never edited in place
- include hashes for the supported CI and developer platforms (`-platform=linux_amd64`, `-platform=darwin_arm64`, `-platform=darwin_amd64`, `-platform=linux_arm64`), because `init -lockfile=readonly` needs each platform's `h1:` hash when loading unpacked providers from `TF_PLUGIN_CACHE_DIR`

The temporary `= {provider_min_version}` pin is needed because `tools/lockfile/versions.tf` keeps a range constraint (`>= 8.12.0, < 9.0.0`) like every other `versions.tf` in the repository. Without that temporary pin, `terraform providers lock` would resolve and lock the newest `8.x` minor release rather than the declared minimum version (`8.12.0`), changing what Fabric tests against.

`tools/lockfile/default-versions_override.tf` stays separate from `tools/lockfile/versions.tf` so `tools/versions.py` can continue overwriting all `versions.tf` files from `FABRIC_VERSIONS_TEMPLATE` without clobbering non-Google providers.

## Maintainer workflow

To bump the minimum Google provider version:

1. Run `uv run tools/versions.py --provider-min-version <version> --write-defaults`.
2. Review the updated `versions.tf`, `versions.tofu`, `default-versions.*`, `tools/lockfile/terraform.lock.hcl`, and `tools/lockfile/tofu.lock.hcl` in `git diff`.
3. Open a pull request with the updated files and verify CI passes for both Terraform and OpenTofu.

To refresh secondary providers (`github`, `gitlab`, `mongodbatlas`, `archive`, `random`, and so on) without changing the Google provider version:

1. Run `uv run tools/versions.py --update-lockfile`.
2. Review the version and hash changes in `tools/lockfile/terraform.lock.hcl` and `tools/lockfile/tofu.lock.hcl`.
3. Open a pull request and verify CI passes.

To cut a release without changing provider versions, run `uv run tools/versions.py --fabric-release <version> --write-defaults` as before. The lockfiles are not modified.

## Rollout plan

1. Implement the `tools/versions.py`, `tests/fixtures.py`, `.github/workflows/tests.yml`, and `.github/actions/fabric-tests/action.yml` changes, mark `modules/net-vpn-ha/recipe-vpn-aws-gcp` as `# tftest skip`, commit `tools/lockfile/terraform.lock.hcl` and `tools/lockfile/tofu.lock.hcl`, and verify all CI jobs pass.
2. In a separate follow-up pull request, remove `# tftest` comments from `FABRIC_VERSIONS_TEMPLATE`, `default-versions.*`, and all `versions.tf` and `versions.tofu` files together so `tools/versions.py` parsing stays consistent.

## Consequences

Benefits:

- eliminates local-to-CI provider drift in `pytest` and `tools/generate_plan_summary.py`, which has been the main friction point with the current setup
- replaces bespoke `sed` version pinning and `# tftest` comments with standard Terraform and OpenTofu lockfiles
- adds cryptographic hash verification for all providers used in tests, including non-Google and unconstrained providers
- freezes exact versions of all test providers between intentional, reviewed updates

Trade-offs:

- provider-bump pull requests include diffs in `tools/lockfile/terraform.lock.hcl` and `tools/lockfile/tofu.lock.hcl`
- adding a new provider to any test requires adding it to `tools/lockfile/` and regenerating the lockfiles before CI passes (whereas today unlisted providers are downloaded on demand)
- maintainers updating lockfiles via `tools/versions.py` need both `terraform` and `tofu` available (or can run separate flags if only updating one)
