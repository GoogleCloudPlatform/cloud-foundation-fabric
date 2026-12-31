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

set -euo pipefail

if [[ -z "${JIT_BROKER_URL:-}" ]]; then
  echo "ERROR: JIT_BROKER_URL must be set." >&2
  exit 1
fi

BROKER_BASE="${JIT_BROKER_URL%/}"
METADATA_URL="http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity?audience=${BROKER_BASE}"

echo "==> Requesting OIDC identity token for internal JIT broker..."
ID_TOKEN=$(curl -fsS -H "Metadata-Flavor: Google" "${METADATA_URL}")

echo "==> Fetching single-use ephemeral JIT config from ${BROKER_BASE}/jit-config..."
RESPONSE=$(curl -fsS -X POST \
  -H "Authorization: Bearer ${ID_TOKEN}" \
  -H "Content-Type: application/json" \
  "${BROKER_BASE}/jit-config")
unset ID_TOKEN

RUNNER_NAME=$(printf '%s' "${RESPONSE}" | jq -r '.runner_name // empty')
ENCODED_JIT_CONFIG=$(printf '%s' "${RESPONSE}" | jq -r '.encoded_jit_config // empty')
unset RESPONSE

if [[ -z "${ENCODED_JIT_CONFIG}" ]]; then
  echo "ERROR: JIT broker did not return encoded_jit_config." >&2
  exit 1
fi

RUNNER_PID=""
cleanup() {
  if [[ -n "${RUNNER_PID}" ]] && kill -0 "${RUNNER_PID}" 2>/dev/null; then
    echo "==> Forwarding termination signal to runner (${RUNNER_NAME})..."
    kill -TERM "${RUNNER_PID}" 2>/dev/null || true
    wait "${RUNNER_PID}" || true
  fi
}
trap cleanup SIGTERM SIGINT

echo "==> Starting ephemeral GitHub Actions runner: ${RUNNER_NAME}"
./run.sh --jitconfig "${ENCODED_JIT_CONFIG}" &
RUNNER_PID=$!
unset ENCODED_JIT_CONFIG

wait "${RUNNER_PID}"
