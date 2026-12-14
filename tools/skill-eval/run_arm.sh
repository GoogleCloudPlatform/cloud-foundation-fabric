#!/usr/bin/env bash
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Uniform arm wrapper for tools/skill-eval/.
# Writes arm artifacts under ${FABRIC_SKILL_EVAL_RUNS_DIR:-${FABRIC_SKILL_EVAL_CACHE_DIR:-$HOME/.cache/fabric-skill-eval}/runs}/<arm>/
# and logs GPU clocks, free -g, and a 30s thermal CSV there when available.
#
# usage:
#   tools/skill-eval/run_arm.sh <arm-label> [eval_runner.py args...]
# example:
#   tools/skill-eval/run_arm.sh candidate-arm \
#     --base-url http://127.0.0.1:8000/v1 --model <model> \
#     --temperature 0.7 --top-p 0.95 --top-k 20 --seed 42 --items all
set -u
if [ $# -lt 1 ]; then
  echo "usage: $0 <arm-label> [eval_runner.py args...]" >&2
  exit 2
fi
EVALS_ROOT="$(cd "$(dirname "$0")" && pwd)"
ARM="$1"
shift 1

RUNNER_PY="$EVALS_ROOT/eval_runner.py"
MANIFEST="$EVALS_ROOT/suite/manifest.yaml"
if [ ! -f "$RUNNER_PY" ]; then
  echo "eval runner not found: $RUNNER_PY" >&2
  exit 2
fi

RUNS_ROOT="${FABRIC_SKILL_EVAL_RUNS_DIR:-${FABRIC_SKILL_EVAL_CACHE_DIR:-$HOME/.cache/fabric-skill-eval}/runs}"
OUT="$RUNS_ROOT/$ARM"
mkdir -p "$OUT"
THERM="$OUT/thermal-$(date +%Y%m%d-%H%M).csv"
echo "time,gpu_temp_c,power_w,sm_mhz,gpu_util,throttle,acpi_max_c,nvme_c" > "$THERM"
(
  while true; do
    g=$(nvidia-smi --query-gpu=temperature.gpu,power.draw,clocks.sm,utilization.gpu,clocks_throttle_reasons.active --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
    a=$(for t in /sys/class/thermal/thermal_zone*/temp; do cat "$t"; done 2>/dev/null | sort -n | tail -1)
    n=$(sensors 2>/dev/null | awk '/^nvme/{f=1} f&&/Composite/{print $2; exit}' | tr -d '+°C')
    echo "$(date +%FT%T),${g:-,,,,},${a:+$((a/1000))},${n:-}" >> "$THERM"
    sleep 30
  done
) &
TPID=$!
trap 'kill "$TPID" 2>/dev/null' EXIT

clocks=$(nvidia-smi --query-gpu=clocks.sm --format=csv,noheader 2>/dev/null || echo "n/a")
echo "=== start $(date +%FT%T); arm=$ARM; out=$OUT; clocks $clocks; free: $(free -g | sed -n 2p)"
uv run --no-project --with pyyaml --with jsonschema --with openai python3 "$RUNNER_PY" \
  --manifest "$MANIFEST" \
  --resume \
  --out-dir "$OUT" \
  "$@"
rc=$?
echo "=== done $(date +%T) (rc=$rc); free: $(free -g | sed -n 2p)"
exit "$rc"
