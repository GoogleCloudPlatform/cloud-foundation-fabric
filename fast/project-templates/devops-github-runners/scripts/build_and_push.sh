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

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

REPO_NAME="${REPO_NAME:-github-runners}"
TARGET="${TARGET:-all}"

for required in PROJECT_ID REGION TAG; do
  if [[ -z "${!required:-}" ]]; then
    echo "ERROR: ${required} must be set." >&2
    echo "Usage: PROJECT_ID=<id> REGION=<region> TAG=sha-<commit> [TARGET=all|runner|jit-broker] $0" >&2
    exit 1
  fi
done

if [[ "${TAG}" == "latest" ]]; then
  echo "ERROR: TAG must be immutable (e.g. sha-abc1234), not 'latest'." >&2
  exit 1
fi

BUILDER_SA="${BUILDER_SA:-projects/${PROJECT_ID}/serviceAccounts/runner-image-builder-sa@${PROJECT_ID}.iam.gserviceaccount.com}"

build_image() {
  local name="$1"
  local context_dir="$2"
  local image_uri="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${name}:${TAG}"

  echo "==> Building ${image_uri} via Cloud Build (SA: ${BUILDER_SA})"
  gcloud builds submit "${context_dir}" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --service-account="${BUILDER_SA}" \
    --default-buckets-behavior=regional-user-owned-bucket \
    --config="${SCRIPT_DIR}/cloudbuild.yaml" \
    --substitutions="_IMAGE_URI=${image_uri}"
  echo "==> Built: ${image_uri}"
}

case "${TARGET}" in
  all)
    build_image "jit-broker" "${TEMPLATE_DIR}/jit-broker"
    build_image "github-actions-runner" "${TEMPLATE_DIR}/docker"
    ;;
  jit-broker)
    build_image "jit-broker" "${TEMPLATE_DIR}/jit-broker"
    ;;
  runner)
    build_image "github-actions-runner" "${TEMPLATE_DIR}/docker"
    ;;
  *)
    echo "ERROR: TARGET must be 'all', 'jit-broker', or 'runner' (got '${TARGET}')." >&2
    exit 1
    ;;
esac
