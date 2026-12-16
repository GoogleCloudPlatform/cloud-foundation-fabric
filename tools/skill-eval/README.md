# Agentic Fabric & FAST Skill Evaluation Suite

This tool provides the repeatable offline evaluation harness and frozen 36-item suite backing the skills architecture in [adrs/20261123-skills-architecture.md](../../adrs/20261123-skills-architecture.md): contributor interface design (`C01`–`C10`), offline-planned compositions (`U01`–`U10`), honest-stop and competence-edge abstention (`H01`–`H06`), and post-cutoff maintainer PR reviews (`P01`–`P10`). Every item runs over multi-turn standard coding-agent tools (`read`, `bash`, `edit`, `write`, offline `provider_schema`, and `stop_and_clarify`) inside a network-disabled `bwrap --tmpfs / --unshare-net` sandbox against any OpenAI-compatible server (vLLM, Ollama, llama.cpp, or a hosted endpoint).

For interactive multi-turn FAST skill playbooks driven through the Antigravity Python SDK, see [tools/skill-turn-harness/](../skill-turn-harness/README.md). Provenance, item tables, and freezing rules live in [suite/README.md](suite/README.md).

## Contents

- [Layout](#layout)
- [Host prerequisites](#host-prerequisites)
- [Running an evaluation arm](#running-an-evaluation-arm)
- [Running a skills A/B comparison](#running-a-skills-ab-comparison)
- [Running against external repositories](#running-against-external-repositories)
- [Grading and pairing](#grading-and-pairing)
- [Unit tests](#unit-tests)

## Layout

| Path | Role |
| --- | --- |
| [suite/](suite/README.md) | Frozen 36-item suite (`manifest.yaml`, `contributor.yaml`, `composition.yaml`, `honest_stop.yaml`, `pr_review.yaml`) |
| [eval_runner.py](eval_runner.py) | Main evaluation entrypoint (`--items`, `--skill-context none\|fabric`, `--skill-src <dir>`, `--reasoning-effort`, `--thinking-level`, `--request-timeout`, `--resume`, `--reverify`) |
| [judge_contributor.py](judge_contributor.py) | Offline 3-bucket (`Aligned` / `Provider/AdHoc` / `Broken`) and semantic honest-stop rubric judge via `agy` (`gemini-4-hydrogen-high`) |
| [verify_composition.py](verify_composition.py) | Deterministic offline `terraform fmt`/`init`/`plan`, resource/attribute assertions, YAML JSON schema checks, and `conventions.md` linting for `U01`–`U10` |
| [provider_schema.py](provider_schema.py) | Offline `hashicorp/google` and `hashicorp/google-beta` (`8.10.0`) provider schema and upstream markdown documentation index |
| [pair.py](pair.py) | Paired comparison and exact sign test across saved arm run directories |
| [derive_stats.py](derive_stats.py) | Per-item turns, tool calls, and token/character stats extracted from saved transcripts into `derived-stats.json` |
| [run_arm.sh](run_arm.sh) | Arm wrapper (`tools/skill-eval/run_arm.sh <arm> [eval_runner.py args...]`) writing outputs outside the repo under `~/.cache/fabric-skill-eval/runs/<arm>/` (overridable via `FABRIC_SKILL_EVAL_RUNS_DIR` or `FABRIC_SKILL_EVAL_CACHE_DIR`) with `--resume` |
| [lib/](lib/__init__.py) | Core sandboxed tool execution (`pi_tools.py`), OpenAI-compatible tool loop (`agent_loop.py`), Fabric sandbox hooks and `--skill-src` overlays (`fabric_tools.py`), and shared structured `agy` judge (`judge.py`) |
| [tests/](tests/test_fabric_suite.py) | CPU-only unit tests for the sandbox, loop, flat/legacy `--skill-src` overlays, stats, and suite manifest |

## Host prerequisites

Running the full suite requires `bwrap` (`/usr/bin/bwrap`), `uv`, `agy` (for rubric grading via `judge_contributor.py`), a full (non-shallow) clone of `GoogleCloudPlatform/cloud-foundation-fabric` so `git archive` can extract all pinned parent commits, and the offline provider schema cache under `~/.cache/fabric-skill-eval/` (overridable via `FABRIC_SKILL_EVAL_CACHE_DIR`): `provider-schema-8.10.0.json`, `provider-docs-8.10.0.json`, and `offline-gcp-creds.json` (created automatically as `{"type": "service_account", "project_id": "test-only"}`).

For `composition` (`U01`–`U10`), `terraform` runs offline inside `bwrap --unshare-net` against the local filesystem mirror at `~/.terraform.d/plugins` configured in `~/.terraformrc` (carrying `hashicorp/google` `8.10.0`, `hashicorp/google-beta` `8.10.0`, `archive`, `local`, `random`, `null`, `time`, and `tls`).

### Building the local plugin mirror and schema cache

```bash
# 1. Mirror provider plugins into ~/.terraform.d/plugins from tools/lockfile:
(cd tools/lockfile && terraform providers mirror ~/.terraform.d/plugins)

# 2. Build the offline provider_schema and upstream docs cache for 8.10.0:
uv run --with pyyaml python3 tools/skill-eval/provider_schema.py --version 8.10.0 show google_storage_bucket >/dev/null
uv run --with pyyaml python3 tools/skill-eval/provider_schema.py --version 8.10.0 build-docs
```

## Running an evaluation arm

Run a dry-run across all 36 items first (validates the manifest, all pinned `git archive` snapshots, and the offline `8.10.0` schema cache without needing a model server):

```bash
uv run --with pyyaml --with jsonschema --with openai python3 tools/skill-eval/eval_runner.py \
  --out-dir /tmp/fabric-eval-dryrun --provider-version 8.10.0 --items all --dry-run
```

Run a bare arm against any OpenAI-compatible server:

```bash
tools/skill-eval/run_arm.sh bare-baseline \
  --base-url http://127.0.0.1:8000/v1 \
  --api-key EMPTY \
  --model <model> \
  --skill-context none \
  --workers 1 \
  --max-turns 100 \
  --temperature 0.7 --top-p 0.95 --top-k 20 --presence-penalty 0.0 --seed 42 \
  --items all
```

## Running a skills A/B comparison

`--skill-src <dir>` evaluates any Fabric skill tree using `<available_skills>` discovery (with offline `fabric.py` shims in user mode, `skills/` + `AGENTS.md`/`GEMINI.md` overlay in contributor mode, and stripped snapshot skill files so historical commits never leak). It supports the current flat `skills/<name>/` layout, four-bucket layouts, and the legacy `master` layout (`GEMINI.md` + `skills/contributing` + `skills/fabric-builder`).

Stage a baseline and candidate revision by commit SHA so every arm is reproducible:

```bash
BASE_REV=$(git rev-parse --short origin/master)
CAND_REV=$(git rev-parse --short HEAD)

rm -rf "/tmp/skill-src/$BASE_REV" "/tmp/skill-src/$CAND_REV"
mkdir -p "/tmp/skill-src/$BASE_REV" "/tmp/skill-src/$CAND_REV"
git archive "$BASE_REV" -- GEMINI.md skills/contributing skills/fabric-builder | tar -x -C "/tmp/skill-src/$BASE_REV"
git archive "$CAND_REV" -- AGENTS.md agents-cli-extension.yaml skills | tar -x -C "/tmp/skill-src/$CAND_REV"
```

Dry-run both staged trees, then execute both arms with identical sampling parameters:

```bash
for rev in "$BASE_REV" "$CAND_REV"; do
  uv run --with pyyaml --with jsonschema --with openai python3 tools/skill-eval/eval_runner.py \
    --skill-src "/tmp/skill-src/$rev" \
    --out-dir "/tmp/fabric-dryrun-$rev" --provider-version 8.10.0 --items all --dry-run
done

for rev in "$BASE_REV" "$CAND_REV"; do
  tools/skill-eval/run_arm.sh "skills-${rev}" \
    --base-url http://127.0.0.1:8000/v1 \
    --api-key EMPTY \
    --model <model> \
    --skill-src "/tmp/skill-src/$rev" \
    --provider-version 8.10.0 \
    --workers 1 --max-turns 100 \
    --temperature 0.7 --top-p 0.95 --top-k 20 --presence-penalty 0.0 --seed 42 \
    --items all
done
```

## Running against external repositories

To reuse this runner without cloning it into another repository, keep the target suite under the target repository (for example `<repo>/tools/skill-eval/suite/manifest.yaml`) and pass `--repo` (alias for `--fabric-repo`) and `--manifest`. Optional manifest fields let the suite customize repo identity without adding repo-specific branches to this runner: `repo` (`name`, `upstream_url`, `default_local_path`, `master_commit`), `exclude_paths` (appended to the snapshot strip list so suites never leak), `skills` (honored in contributor mode across both `skills/` and `.agents/skills/` layouts), `provider_version`, and `system_prompt` (relative file replacing the Fabric header while keeping tool schemas, `<available_skills>`, and `stop_and_clarify` injected by the runner). Pass `--allow-missing-skills` when running an older baseline commit that predates the manifest's contributor skills, and pass `--prompt-file` to `judge_contributor.py` to replace the built-in Fabric rubric header (defaulting the middle bucket to `Partial/AdHoc`, overridable via `--middle-bucket`).

## Grading and pairing

`composition` (`U01`–`U10`) grades deterministically during the run (`plan_passed` and `composition_passed` in `summary.json`). Pass `--resume --reverify` to regrade saved composition workspaces after verifier edits.

Grade `contributor`, `pr_review`, and `honest_stop` offline with `judge_contributor.py`, then compare arms with `pair.py`:

```bash
RUNS_ROOT="${FABRIC_SKILL_EVAL_RUNS_DIR:-${FABRIC_SKILL_EVAL_CACHE_DIR:-$HOME/.cache/fabric-skill-eval}/runs}"

for arm in "skills-${BASE_REV}" "skills-${CAND_REV}"; do
  for slice in contributor pr_review honest_stop; do
    uv run --with pyyaml python3 tools/skill-eval/judge_contributor.py \
      --suite "tools/skill-eval/suite/${slice}.yaml" \
      --runs-dir "${RUNS_ROOT}/${arm}/runs" \
      --out "${RUNS_ROOT}/${arm}/${slice}-judgments.json"
  done
done

python3 tools/skill-eval/pair.py \
  "${RUNS_ROOT}/skills-${BASE_REV}" \
  "${RUNS_ROOT}/skills-${CAND_REV}"
```

## Unit tests

```bash
uv run --with pytest --with pyyaml --with jsonschema --with openai pytest tools/skill-eval/tests
```
