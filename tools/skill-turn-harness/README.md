# Multi-Turn Process Skill Test Harness

## Overview

`tools/skill-turn-harness/` tests interactive multi-turn workflow skills (such as `fast-prerequisites` and the discovery phases of `fast-networking`) across scripted steps, simulated-user ("persona") dialogues, or hybrid fallback runs. For process skills, the focus is script fidelity: following the step sequence in order, respecting turn boundaries and user choices, and avoiding hallucinated commands or skipped steps.

The harness shares the execution sandbox, OpenAI loop, and offline judge conventions of [tools/skill-eval/](../skill-eval/README.md) across three modules:

- **Agent under test (`backends.py`)**: supports both the Antigravity Python SDK (`--agent-backend agy-sdk`) and any OpenAI-compatible server (`--agent-backend openai`, reusing `tools/skill-eval/lib/agent_loop.py` and `WorkspaceSandbox` with offline Terraform mirror binds). Tool execution defaults to offline mode (`bwrap --unshare-net` on `openai`; workspace-scoped file tools only with `run_command` and `ask_question` disabled via `CapabilitiesConfig` on `agy-sdk`) unless a playbook explicitly opts into `network: live`.
- **Simulated user (`persona.py`)**: backend-agnostic (`--persona-backend openai` or `genai`) persona driver (plus scripted step-gate checks when `steps:` are present). It plays the user's knowledge "pond" without grading compliance inline.
- **Offline grader (`grader.py`)**: post-run 3-bucket `agy` JSON-schema judge (`Aligned` / `Partial/AdHoc` / `Broken`) sharing `tools/skill-eval/lib/judge.py`. It evaluates the completed trajectory, normalized tool calls, and deterministic check results, and can run inline or standalone against saved `runs/*.json` files to emit `process-judgments.json` compatible with `tools/skill-eval/pair.py`.

## Contents

- [Prerequisites](#prerequisites)
- [Running playbooks](#running-playbooks)
- [Command line options](#command-line-options)
- [Outputs and pairing](#outputs-and-pairing)
- [Writing playbooks](#writing-playbooks)
- [Running unit tests](#running-unit-tests)

## Prerequisites

Run the harness directly with `uv` (no virtualenv required for the OpenAI backend):

```bash
uv run --with openai --with pyyaml --with click --with jsonschema \
  python3 tools/skill-turn-harness/harness.py \
  tools/skill-turn-harness/playbooks/fast/prerequisites/gcd-custom-manual-autonomous.yaml \
  --agent-backend openai \
  --base-url http://127.0.0.1:8000/v1 \
  --agent-model <model> \
  --persona-backend openai \
  --out-dir /tmp/turn-harness-run
```

For `--agent-backend agy-sdk` or `--persona-backend genai`, install `google-antigravity`, `google-genai`, and `pydantic` (see [requirements.txt](requirements.txt)) and provide `GEMINI_API_KEY` in the environment, via `--env-file`, or in `~/.gemini/key.env`. Inline or standalone grading (`grader.py`) uses the `agy` CLI (`--no-grade` skips grading during rollouts).

## Running playbooks

Pass either a single playbook YAML file or a directory of playbooks:

```bash
# Run all offline playbooks in a directory against a local OpenAI-compatible server
uv run --with openai --with pyyaml --with click --with jsonschema \
  python3 tools/skill-turn-harness/harness.py \
  tools/skill-turn-harness/playbooks/fast/prerequisites \
  --offline-only \
  --agent-backend openai \
  --base-url http://127.0.0.1:8000/v1 \
  --agent-model <model> \
  --persona-backend openai \
  --skill-src skills/fast-prerequisites \
  --out-dir ~/.cache/fabric-skill-eval/runs/prereqs-v1

# Run a single playbook with the Antigravity Python SDK
python3 tools/skill-turn-harness/harness.py \
  tools/skill-turn-harness/playbooks/fast/prerequisites/gcd-custom-manual-autonomous.yaml \
  --agent-backend agy-sdk \
  --persona-backend genai \
  --skill-src skills/fast-prerequisites
```

To decouple rollout collection from grading (or re-grade saved rollouts after rubric updates), pass `--no-grade` during the run and invoke `grader.py` offline:

```bash
uv run --with pyyaml python3 tools/skill-turn-harness/grader.py \
  --runs-dir ~/.cache/fabric-skill-eval/runs/prereqs-v1/runs \
  --out ~/.cache/fabric-skill-eval/runs/prereqs-v1/process-judgments.json
```

## Command line options

- `playbook` (required): path to a playbook YAML file or a directory searched recursively for `*.yaml` / `*.yml` playbooks.
- `--out-dir` / `--log-dir <path>`: output directory for `runs/<item_id>.json`, `summary.json`, `process-judgments.json`, and Markdown transcripts (defaults to `logs`).
- `--skill-src <path>`: local unpacked skill directory (or `skills/` root) to mount for the agent under test. Overrides any `skills` directory copied via `tmpdir.link_paths`.
- `--agent-backend <agy-sdk|openai>`: SUT backend (defaults to `openai` when `--base-url` is provided, otherwise `agy-sdk`).
- `--agent-model <model>`: model name for the SUT (overrides playbook `agent_model`).
- `--base-url <url>` / `--api-key <key>`: OpenAI-compatible endpoint settings for `--agent-backend openai` (plus `--temperature`, `--top-p`, `--top-k`, `--presence-penalty`, `--seed`, `--max-tokens`, `--max-tool-turns`, `--max-turns`, `--reasoning-effort`, `--thinking-level`, `--request-timeout`, and `--verifier-timeout`). On `--agent-backend agy-sdk`, `--thinking-level` (or a `-low`/`-medium`/`-high` suffix on `--agent-model`) maps to `GenerationConfig(thinking_level=...)` over the base Gemini model ID.
- `--persona-backend <genai|openai>`: simulated-user backend (defaults to `openai` when `--persona-base-url` is set or when `--base-url` is set without `GEMINI_API_KEY`, otherwise `genai`).
- `--persona-model` / `--evaluator-model <model>`, `--persona-base-url <url>`, `--persona-api-key <key>`: model and endpoint overrides for the simulated user.
- `--grade` / `--no-grade`: enable (default) or defer offline `agy` 3-bucket grading (`--judge-cli <path-or-name>`, `--judge-model <model-id-or-display-name>` for environments where the judge CLI lives at a custom path or expects a display name instead of a slug).
- `--verifier-timeout <seconds>`: timeout for `verify_commands` (defaults to `max(300, playbook.timeout)`).
- `--offline-only`: skip playbooks marked `network: live`.
- `--env-file <path>`: `.env` file providing playbook `${VAR}` substitutions.
- `--keep-workspace`: preserve the temporary workspace directory after the run.
- `--debug`: enable verbose logging.

> [!WARNING]
> Playbook `${VAR}` substitutions are written to rollout JSONs and Markdown logs under `--out-dir`. Keep output directories outside git-tracked paths when testing with sensitive values.

## Outputs and pairing

Each run writes:

- `<out-dir>/runs/<item_id>.json`: full structured rollout (turns, tool calls, token and latency telemetry, deterministic check results, rubric, raw messages, and optional judgment).
- `<out-dir>/summary.json`: aggregate pass/fail/ungraded/skipped counts across all executed playbooks.
- `<out-dir>/process-judgments.json`: offline `agy` 3-bucket judgments when grading runs.
- `<out-dir>/<slug>-<timestamp>_log.md`: human-readable Markdown interaction transcript.

The CLI exits `0` when all executed playbooks pass (or are left ungraded with passing deterministic checks) and `1` if any playbook fails. Two saved run directories (for example, two skill revisions or two models) can be compared directly with [tools/skill-eval/pair.py](../skill-eval/pair.py):

```bash
python3 tools/skill-eval/pair.py \
  ~/.cache/fabric-skill-eval/runs/prereqs-v1 \
  ~/.cache/fabric-skill-eval/runs/prereqs-v2
```

## Writing playbooks

Playbooks follow [playbooks/playbook.schema.json](playbooks/playbook.schema.json) and support three modes inferred from `steps` and `persona`:

- **Scripted (`steps` only)**: feeds fixed `user_input` turns and gates each turn against `expected_outcome`.
- **Autonomous (`persona` only)**: drives the conversation from `persona.initial_user_input` using the persona knowledge base until completion or `max_turns`, then runs deterministic checks and offline `agy` grading.
- **Hybrid (`steps` + `persona`)**: runs scripted steps first and falls back to the persona if a scripted step fails.

Key playbook fields:

- `skill`: skill directory name under `skills/` mounted automatically when `--skill-src` is omitted.
- `network`: `offline` (default; runs OpenAI tools inside `bwrap --unshare-net`) or `live` (explicit opt-in for playbooks executing real `gcloud` commands).
- `tmpdir.link_paths`: repository directories/files copied into an isolated temporary workspace (automatically excluding `.git`, `.terraform`, caches, `tools/skill-eval`, and `tools/skill-turn-harness`).
- `persona.success_criteria`: supports `flow_contains`, `files_exist`, `files_contain`, `verify_commands` (shell commands that must exit `0`), `tool_calls_contain` (canonical groups `shell`, `write`, `read`, `list`, `search`, plus legacy backend names like `run_shell_command` and `edit_file` normalized automatically across backends), and `llm_checks`.
- `rubric`: optional `checkable_criteria`, `shallow_tells`, and `broken_tells` fed to the offline `agy` judge (falling back to `llm_checks` and process-fidelity defaults when omitted).

## Running unit tests

```bash
uv run --with pytest --with pyyaml --with jsonschema --with openai --with click \
  pytest tools/skill-turn-harness/test/test_harness.py -v
```
