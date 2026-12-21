# Self-Hosted GitHub Actions Runners on Cloud Run (Internal JIT Broker + CREMA 2.0)

This FAST project template deploys hardened, ephemeral, scale-to-zero self-hosted GitHub Actions runners on Google Cloud Run Worker Pools with:

- **Zero GitHub App private key exposure in runner containers**: An internal-only Go **JIT Broker** Cloud Run Service (`distroless/static:nonroot`) is the only runtime component besides CREMA that reads the GitHub App private key. It signs short-lived RS256 JWTs, enforces `GITHUB_ORG`, `RUNNER_GROUP_ID`, and `RUNNER_LABELS` server-side, and issues single-use `encoded_jit_config` tokens strictly to authenticated `worker-pool-sa` callers (`roles/run.invoker`).
- **Internal-only mode end-to-end**: Both CREMA 2.0 and the JIT Broker enforce `INGRESS_TRAFFIC_INTERNAL_ONLY` with Cloud Run IAM authentication, the Worker Pool has no public ingress endpoint, and all three components route egress through Direct VPC Egress (`ALL_TRAFFIC` by default, using Private Google Access + Cloud NAT).
- **CREMA 2.0 autoscaling**: Scales the Worker Pool from `0 -> N -> 0` using `crema-v1/autoscaler:2.0` (`osonly24` base runtime) with least-privilege IAM (worker-pool-scoped `roles/run.developer`, project read-only `roles/run.viewer`, and `worker-pool-sa`-scoped `roles/iam.serviceAccountUser`).
- **Immutable builds via dedicated builder identity**: A dedicated `runner-image-builder-sa` builds both images with immutable tags (`:latest` is rejected by Terraform and Cloud Build).

## Architecture

```mermaid
graph TD
    subgraph GitHub["GitHub Organization"]
        OrgActions["GitHub Actions Workflows"]
        OrgQueue["Queued Jobs"]
        GitHubAPI["GitHub REST API"]
    end

    subgraph GCP["DevOps Runners GCP Project (FAST 2-project-factory)"]
        subgraph Security["Security, Secrets & Artifacts"]
            SM["Secret Manager: GitHub App Private Key (.pem)"]
            PM["Parameter Manager: crema-config.yaml"]
            AR["Artifact Registry (Immutable Tags)"]
            Builder["Cloud Build (runner-image-builder-sa)"]
        end

        subgraph Autoscaling["Autoscaling Plane (Internal-Only)"]
            CREMA["CREMA 2.0 Autoscaler (Cloud Run Service, osonly24, INTERNAL_ONLY)"]
        end

        subgraph Broker["JIT Credential Broker (Internal-Only)"]
            JITBroker["JIT Broker (Go distroless, INTERNAL_ONLY, IAM Auth)"]
        end

        subgraph Compute["Execution Plane (No Public Ingress, Zero Secret Access)"]
            WorkerPool["Cloud Run Worker Pool (github-runners)"]
            Instance1["Runner Container 1 (USER runner, Ephemeral JIT)"]
            InstanceN["Runner Container N (USER runner, Ephemeral JIT)"]
        end

        subgraph Network["VPC Egress (Direct VPC Egress: ALL_TRAFFIC)"]
            VPC["VPC Subnet (Private Google Access + Cloud NAT)"]
        end
    end

    %% Build Flow
    Builder -->|"Pushes sha-tagged images"| AR

    %% Scaling Flow
    OrgQueue -.->|"1. Polls queue depth via VPC + Cloud NAT"| CREMA
    SM -.->|"App Key (.pem)"| CREMA
    PM -.->|"crema-config"| CREMA
    CREMA -->|"2. Updates manual_instance_count (0 -> N -> 0)"| WorkerPool

    %% Runner JIT & Execution Flow
    WorkerPool -->|"Spawns instances"| Instance1
    WorkerPool -->|"Spawns instances"| InstanceN
    Instance1 -->|"3. OIDC token via Direct VPC + PGA"| VPC
    VPC -->|"POST /jit-config (roles/run.invoker)"| JITBroker
    SM -.->|"Mounts App Key (.pem) ONLY here"| JITBroker
    JITBroker -->|"4. Signs RS256 JWT -> generate-jitconfig"| GitHubAPI
    JITBroker -.->|"5. Returns single-use encoded_jit_config"| Instance1
    Instance1 -->|"6. ./run.sh --jitconfig (runs 1 job and exits)"| OrgActions
```

## Least-Privilege IAM Matrix

All runtime and build identities are separated and scoped to the narrowest resource boundary (no project-wide `roles/run.admin`, no project-wide `roles/iam.serviceAccountUser`, no default Compute Engine SA for Cloud Build, and zero Secret Manager access on runner containers):

| Service Account | Role | Scope | Purpose |
| :--- | :--- | :--- | :--- |
| `crema-autoscaler-sa` | `roles/run.developer` | Worker Pool only | Update `manual_instance_count` on the runner pool |
| `crema-autoscaler-sa` | `roles/run.viewer` | Project (read-only) | Poll Cloud Run LROs (`run.operations.get`) in CREMA 2.0 |
| `crema-autoscaler-sa` | `roles/iam.serviceAccountUser` | `worker-pool-sa` only | Act-as check when scaling Worker Pool revisions |
| `crema-autoscaler-sa` | `roles/secretmanager.secretAccessor` | GitHub App key secret only | Authenticate KEDA GitHub runner scaler polling |
| `crema-autoscaler-sa` | `roles/parametermanager.parameterViewer` | Project | Read `crema-config` from Parameter Manager |
| `crema-autoscaler-sa` | `roles/logging.logWriter`, `roles/monitoring.metricWriter` | Project | Emit CREMA structured logs and autoscaler metrics |
| `jit-broker-sa` | `roles/secretmanager.secretAccessor` | GitHub App key secret only | Mount `.pem` key to sign short-lived RS256 JWTs |
| `jit-broker-sa` | `roles/logging.logWriter` | Project | Emit structured broker audit logs |
| `worker-pool-sa` | `roles/run.invoker` | `jit-broker` service only | Request single-use `encoded_jit_config` over internal VPC |
| `worker-pool-sa` | `roles/logging.logWriter` | Project | Stream ephemeral runner logs to Cloud Logging |
| `runner-image-builder-sa` | `roles/artifactregistry.writer` | Runner AR repository only | Push immutable `jit-broker` and runner images |
| `runner-image-builder-sa` | `roles/storage.objectUser`, `roles/storage.bucketViewer`, `roles/logging.logWriter` | Project | Read Cloud Build source tarball and write build logs |
| `automation/rw` | `roles/iam.serviceAccountUser` | Dedicated 4 SAs only | Deploy Cloud Run / Cloud Build workloads without impersonating default SAs |

## Prerequisites

1. **FAST Project Setup**: Use [`project.yaml`](./project.yaml) in FAST Stage 2 (`2-project-factory`) to provision the project, enable required APIs, attach to your Shared VPC host project (`shared_vpc_service_config`), and create the 4 least-privilege service accounts (`crema-autoscaler-sa`, `jit-broker-sa`, `runner-image-builder-sa`, `worker-pool-sa`).
2. **VPC Networking**: Provide a VPC network and subnet via `var.network_config` (typically from FAST `2-networking` via `$networks:` / `$subnets:`). When `egress = "ALL_TRAFFIC"` (default), the subnet must have **Private Google Access** enabled (for internal `*.run.app` routing to `jit-broker`) and **Cloud NAT** configured (for outbound `api.github.com` / `github.com` access).
3. **GitHub App**: Create and install a GitHub App on your target organization with:
   - **Organization permissions**: `Self-hosted runners` (**Read and write**)
   - **Repository permissions**: `Actions` (**Read-only**), `Metadata` (**Read-only**)
   - **Webhook**: Disabled
   - Download its `.pem` private key.

## Two-Step Bootstrap Workflow

Because Cloud Run requires container images and secret versions to exist before creating revisions, deploy in two clean Terraform passes (no `-target` required):

```mermaid
flowchart TD
    P1["Pass 1: Bootstrap Terraform Apply (images = null) -> Creates Artifact Registry and Secret container"]
    P2["Upload GitHub App .pem Private Key to Secret Manager"]
    P3["Build & Push Immutable sha-tagged Images via Cloud Build (runner-image-builder-sa)"]
    P4["Pass 2: Full Terraform Apply -> Deploys JIT Broker, Worker Pool, Parameter Manager, and CREMA 2.0"]

    P1 --> P2 --> P3 --> P4
```

1. **Pass 1 (Bootstrap)**: Apply with `jit_broker_config.image = null` and `runner_config.image = null`. This creates the Artifact Registry repository (`immutable_tags = true`) and the Secret Manager secret container.
2. **Populate Secret & Build Immutable Images**:
   ```bash
   # Add the GitHub App private key version
   gcloud secrets versions add <prefix>-github-app-private-key \
     --project=<project_id> --data-file=/path/to/app-private-key.pem

   # Build and push both jit-broker and github-actions-runner with immutable tags
   PROJECT_ID=<project_id> REGION=<region> TAG=sha-$(git rev-parse --short HEAD) \
     ./scripts/build_and_push.sh
   ```
3. **Pass 2 (Full Deployment)**: Set `jit_broker_config.image` and `runner_config.image` to the pushed immutable image URIs and run `terraform apply`.

## Container Security Notes (`no_new_privileges`)

Cloud Run enforces the Linux `no_new_privileges` kernel flag. The runner container runs as non-root `USER runner` without `sudo`. Any CLI tools required by your GitHub Actions workflows (such as Terraform, `gcloud`, `kubectl`, or `gh`) must be installed in [`docker/Dockerfile`](./docker/Dockerfile) before the `USER runner` directive rather than via `sudo apt-get` inside workflow steps.

## Examples

### Pass 1: Bootstrap (Artifact Registry and Secret Manager only)

```hcl
module "runners" {
  source     = "./fabric/fast/project-templates/devops-github-runners"
  project_id = "my-devops-runners-0"
  region     = "us-central1"
  prefix     = "prod"
  github_config = {
    app_id              = "123456"
    app_installation_id = "78901234"
    organization        = "example-org"
  }
  network_config = {
    network = "projects/my-net-host-0/global/networks/prod-spoke-0"
    subnet  = "projects/my-net-host-0/regions/us-central1/subnetworks/runners"
  }
  service_accounts = {
    builder    = "runner-image-builder-sa@my-devops-runners-0.iam.gserviceaccount.com"
    crema      = "crema-autoscaler-sa@my-devops-runners-0.iam.gserviceaccount.com"
    jit_broker = "jit-broker-sa@my-devops-runners-0.iam.gserviceaccount.com"
    worker     = "worker-pool-sa@my-devops-runners-0.iam.gserviceaccount.com"
  }
}
# tftest modules=3 resources=4 inventory=bootstrap.yaml
```

### Pass 2: Full Deployment with Context Interpolation

```hcl
module "runners" {
  source     = "./fabric/fast/project-templates/devops-github-runners"
  project_id = "$project_ids:devops-runners"
  region     = "$locations:primary"
  prefix     = "prod"
  context = {
    iam_principals = {
      builder    = "serviceAccount:runner-image-builder-sa@my-devops-runners-0.iam.gserviceaccount.com"
      crema      = "serviceAccount:crema-autoscaler-sa@my-devops-runners-0.iam.gserviceaccount.com"
      jit_broker = "serviceAccount:jit-broker-sa@my-devops-runners-0.iam.gserviceaccount.com"
      worker     = "serviceAccount:worker-pool-sa@my-devops-runners-0.iam.gserviceaccount.com"
    }
    locations = {
      primary = "us-central1"
    }
    networks = {
      spoke = "projects/my-net-host-0/global/networks/prod-spoke-0"
    }
    project_ids = {
      devops-runners = "my-devops-runners-0"
    }
    subnets = {
      runners = "projects/my-net-host-0/regions/us-central1/subnetworks/runners"
    }
  }
  github_config = {
    app_id              = "123456"
    app_installation_id = "78901234"
    organization        = "example-org"
  }
  network_config = {
    network = "$networks:spoke"
    subnet  = "$subnets:runners"
  }
  jit_broker_config = {
    image = "us-central1-docker.pkg.dev/my-devops-runners-0/prod-github-runners/jit-broker:sha-abc1234"
  }
  runner_config = {
    image = "us-central1-docker.pkg.dev/my-devops-runners-0/prod-github-runners/github-actions-runner:sha-abc1234"
  }
  service_accounts = {
    builder    = "$iam_principals:builder"
    crema      = "$iam_principals:crema"
    jit_broker = "$iam_principals:jit_broker"
    worker     = "$iam_principals:worker"
  }
}
# tftest modules=4 resources=11 inventory=default.yaml
```
<!-- BEGIN TFDOC -->
## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [github_config](variables.tf#L53) | GitHub organization and GitHub App configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> | ✓ |  |
| [network_config](variables.tf#L92) | VPC and subnet for Direct VPC Egress (internal-only mode). | <code>object&#40;&#123;&#8230;&#125;&#41;</code> | ✓ |  |
| [project_id](variables.tf#L121) | Project id where runner infrastructure will be deployed. | <code>string</code> | ✓ |  |
| [service_accounts](variables.tf#L167) | Service account emails or $iam_principals references. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> | ✓ |  |
| [context](variables.tf#L17) | Context-specific interpolations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [crema_config](variables.tf#L31) | CREMA 2.0 autoscaler configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [deletion_protection](variables.tf#L46) | Deletion protection for Cloud Run services and worker pool. | <code>bool</code> |  | <code>true</code> |
| [jit_broker_config](variables.tf#L64) | Internal-only JIT Broker Cloud Run service configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [labels](variables.tf#L85) | Labels applied to created resources. | <code>map&#40;string&#41;</code> |  | <code>&#123;&#125;</code> |
| [prefix](variables.tf#L109) | Optional prefix applied to all resource names. | <code>string</code> |  | <code>null</code> |
| [region](variables.tf#L127) | GCP region for Cloud Run and Artifact Registry resources. | <code>string</code> |  | <code>&#34;us-central1&#34;</code> |
| [repository_name](variables.tf#L134) | Artifact Registry Docker repository base name. | <code>string</code> |  | <code>&#34;github-runners&#34;</code> |
| [runner_config](variables.tf#L141) | Self-hosted GitHub Actions runner worker pool configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [secret_replica_locations](variables.tf#L161) | Optional Secret Manager replica regions (null = global). | <code>list&#40;string&#41;</code> |  | <code>null</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [artifact_registry_repository](outputs.tf#L17) | Artifact Registry repository URI for runner images. |  |
| [crema_service_name](outputs.tf#L22) | CREMA 2.0 autoscaler Cloud Run service name. |  |
| [crema_service_uri](outputs.tf#L27) | CREMA 2.0 autoscaler Cloud Run service URI. |  |
| [github_app_private_key_secret_id](outputs.tf#L32) | Secret Manager secret id storing the GitHub App private key. |  |
| [jit_broker_service_name](outputs.tf#L37) | Internal-only JIT Broker Cloud Run service name. |  |
| [jit_broker_service_uri](outputs.tf#L42) | Internal-only JIT Broker Cloud Run service URI. |  |
| [worker_pool_name](outputs.tf#L47) | Cloud Run Worker Pool name for self-hosted GitHub runners. |  |
<!-- END TFDOC -->
