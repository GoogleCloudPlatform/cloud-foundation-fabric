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

# Pinned GitHub Actions runner image (update deliberately via immutable builds).
# Note: Cloud Run enforces Linux no_new_privileges, so sudo is unavailable at
# runtime. Install all workflow CLI tools here before switching to USER runner.
FROM ghcr.io/actions/actions-runner:2.338.2

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    jq \
    && rm -rf /var/lib/apt/lists/*

COPY start.sh /home/runner/start.sh
RUN chmod 755 /home/runner/start.sh && chown runner:runner /home/runner/start.sh

USER runner
WORKDIR /home/runner

ENTRYPOINT ["/home/runner/start.sh"]
