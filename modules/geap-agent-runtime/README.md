# GEAP Agent Runtime Module

The module deploys Gemini Enterprise Agent Platform (GEAP) - Agent Runtime and related dependencies.

- It supports both source based deployments (aka in-line deployment) and serialized object deployment (aka pickle deployment).
- For serialized object deployment, the module creates a GCS bucket to store the pickled object and related dependencies.
- It supports Customer Managed Encryption Keys (CMEK) to encrypt both the reasoning engine and the GCS bucket.
- It provides support for both managed and unmanaged (Terraform doesn't track updates to code) deployments.
- It provides support for VPC-SC (via PSC-I).
- It provides support for custom and default service accounts.
- It provides support for environment variables and secrets from Secret Manager.
- It supports both Python-based and container-based deployments.

## TOC

<!-- BEGIN TOC -->
- [TOC](#toc)
- [Minimal deployment](#minimal-deployment)
- [Serialized Object Deployment](#serialized-object-deployment)
- [Unmanaged deployments](#unmanaged-deployments)
- [Identities](#identities)
- [Private networking: setup PSC-I](#private-networking-setup-psc-i)
- [Attach to Agent Gateways](#attach-to-agent-gateways)
- [Specify an encryption key](#specify-an-encryption-key)
- [Define environment variables and use secrets](#define-environment-variables-and-use-secrets)
- [Container-based deployment](#container-based-deployment)
- [Memory Bank](#memory-bank)
- [Getting values from context](#getting-values-from-context)
- [Disable deletion protection](#disable-deletion-protection)
- [Variables](#variables)
- [Outputs](#outputs)
<!-- END TOC -->

## Minimal deployment

This example shows how to deploy a GEAP Agent Runtime with minimal configuration, using source code from a local path.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }
}
# tftest inventory=minimal.yaml
```

You can change the name of the tar.gz package, of the requirement file, the name of the Python file and the name of the agent function by using the `deployment_config.source_files_config` variable.

You can also provide custom build arguments for the container image by using the `deployment_config.source_files_config.image_spec` variable.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
      python_spec = null
      image_spec = {
        build_args = {
          "ENV" = "production"
        }
      }
    }
  }
}
# tftest inventory=image-spec.yaml
```

## Serialized Object Deployment

You can also manually serialize your agent by using the [cloudpickle library](https://github.com/cloudpipe/cloudpickle) and pass the `pickle.pkl`, `dependencies.tar.gz` and `requirements.txt` files to the module.

The module does not grant `roles/storage.objectViewer` by default. If the agent identity needs read access to the staging bucket or external GCS buckets, grant `roles/storage.objectViewer` directly on the target bucket (for example using the `bucket` and `identity` outputs) or add it explicitly via `service_account_config.roles`.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    package_config = {
      pickle_path       = "assets/src/pickle.pkl"
      dependencies_path = "assets/src/dependencies.tar.gz"
      requirements_path = "assets/src/requirements.txt"
    }
  }
}
# tftest inventory=minimal-pickle.yaml
```

If the files are already in a GCS bucket, you can pass the GCS URIs to the module.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    package_config = {
      are_paths_local   = false
      pickle_path       = "gs://my-bucket/pickle.pkl"
      dependencies_path = "gs://my-bucket/dependencies.tar.gz"
      requirements_path = "gs://my-bucket/requirements.txt"
    }
  }
}
# tftest inventory=pickle-gcs.yaml
```

## Unmanaged deployments

If you want to use the module just to bootstrap the infrastructure and then manage code and runtime deployments yourself (ignoring drift on `description`, `class_methods`, `deployment_spec.env`, and code source/package/container attributes), you can set the `managed` variable to `false`.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region
  managed    = false

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }
}
# tftest inventory=unmanaged.yaml
```

## Identities

By default, the module creates agents with unique **agent identities** and grants `roles/aiplatform.user` on the project. Additional roles (such as `roles/storage.objectViewer` on staging or data buckets) are left to the caller to bind at the appropriate scope or configure via `service_account_config.roles`.

If you want, you can choose instead to use a custom service account, by changing the `identity_type` to `SERVICE_ACCOUNT`.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
    identity_type   = "SERVICE_ACCOUNT"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }
}
# tftest inventory=sa-create.yaml
```

Using a custom service account.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
    identity_type   = "SERVICE_ACCOUNT"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }

  service_account_config = {
    create = false
    email  = "my-agent@project-id.iam.gserviceaccount.com"
  }
}
# tftest inventory=sa-external.yaml
```

## Private networking: setup PSC-I

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }

  networking_config = {
    network_attachment_id = "projects/project-id/regions/europe-west8/networkAttachments/my-nat"
    dns_peering_configs = {
      "googleapis.com." = {
        target_network_name = "my-network"
      }
    }
  }
}
# tftest inventory=psc-i.yaml
```

## Attach to Agent Gateways

The runtime can be governed by an [Agent Gateway](../geap-agent-gateway/README.md) for inbound traffic (ingress), for outbound traffic (egress), or both. Each value is the resource name of an existing gateway, which in real usage comes from the `id` output of the `geap-agent-gateway` module.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }

  networking_config = {
    agent_gateways = {
      egress  = "projects/project-id/locations/europe-west8/agentGateways/my-egress-gw"
      ingress = "projects/project-id/locations/europe-west8/agentGateways/my-ingress-gw"
    }
  }
}
# tftest inventory=agent-gateways.yaml
```

## Specify an encryption key

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }

  encryption_key = "projects/project-id/locations/europe-west8/keyRings/my-keyring/cryptoKeys/my-key"
}
# tftest inventory=encryption.yaml
```

When using serialized object deployment, the same `encryption_key` is also applied to the staging GCS bucket.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    package_config = {
      pickle_path       = "assets/src/pickle.pkl"
      dependencies_path = "assets/src/dependencies.tar.gz"
      requirements_path = "assets/src/requirements.txt"
    }
  }

  encryption_key = "projects/project-id/locations/europe-west8/keyRings/my-keyring/cryptoKeys/my-key"
}
# tftest inventory=encryption-pickle.yaml
```

## Define environment variables and use secrets

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
    environment_variables = {
      FOO = "bar"
    }
    secret_environment_variables = {
      MY_SECRET = {
        secret_id = "projects/project-id/secrets/my-secret"
      }
    }
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }
}
# tftest inventory=environment.yaml
```

## Container-based deployment

You can deploy your agent as a custom Docker image.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    environment_variables = {
      FOO = "bar"
    }
  }

  deployment_config = {
    container_config = {
      image_uri = "us-central1-docker.pkg.dev/my-project/my-repo/my-image:latest"
    }
  }
}
# tftest inventory=container.yaml
```

## Memory Bank

You can optionally configure a Memory Bank to provide long-term persistent memory for your agent.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = var.project_id
  region     = var.region

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }

  memory_bank_config = {
    disable_memory_revisions = false
    generation_config = {
      model = "projects/my-project/locations/us-central1/publishers/google/models/gemini-2.0-flash-001"
    }
    similarity_search_config = {
      embedding_model = "projects/my-project/locations/us-central1/publishers/google/models/text-embedding-005"
    }
    ttl_config = {
      default_ttl = "2592000s" # 30 days
    }
  }
}
#tftest inventory=memory-bank.yaml
```

## Getting values from context

The module allows you to dynamically reference context values for resources created outside this module, through the `context` variable. This includes the definition of agent_gateways, custom roles, iam_principals, locations, networks, psc_network_attachments, kms_keys, models and project ids.

```hcl
module "agent_runtime" {
  source     = "./fabric/modules/geap-agent-runtime"
  name       = "my-agent"
  project_id = "$project_ids:main-project"
  region     = "$locations:primary"
  agent_runtime_config = {
    agent_framework = "google-adk"
  }
  deployment_config = {
    source_files_config = {
      source_path = "assets/src/source.tar.gz"
    }
  }
  networking_config = {
    agent_gateways = {
      egress  = "$agent_gateways:shared-egress"
      ingress = "$agent_gateways:shared-ingress"
    }
    network_attachment_id = "$psc_network_attachments:primary"
    dns_peering_configs = {
      "example.com" = {
        target_network_name = "$networks:vpc-1"
      }
      "my-company.local" = {
        target_network_name = "$networks:vpc-2"
        target_project_id   = "$project_ids:dns-project"
      }
    }
  }
  service_account_config = {
    create = false
    email  = "$iam_principals:my-custom-sa"
  }
  context = {
    agent_gateways = {
      shared-egress  = "projects/test-project-1/locations/europe-west1/agentGateways/egress-gw"
      shared-ingress = "projects/test-project-1/locations/europe-west1/agentGateways/ingress-gw"
    }
    iam_principals = {
      my-custom-sa = "my-sa@$test-project-1.iam.gserviceaccount.com"
    }
    locations = {
      primary = "europe-west1"
    }
    networks = {
      vpc-1 = "my-vpc-1"
      vpc-2 = "my-vpc-2"
    }
    project_ids = {
      main-project = "test-project-1"
      dns-project  = "company-dns-project"
    }
    psc_network_attachments = {
      primary = "projects/test-project-1/regions/europe-west1/networkAttachments/core-service"
    }
  }
}
# tftest inventory=context.yaml
```

## Disable deletion protection

By default you can't neither delete your agent if it has session or your GCS bucket if it has files inside. For testing, you can anyway force the deletion of these resources:

```hcl
module "agent_runtime" {
  source                     = "./fabric/modules/geap-agent-runtime"
  name                       = "my-agent"
  project_id                 = var.project_id
  region                     = var.region
  enable_deletion_protection = false

  agent_runtime_config = {
    agent_framework = "google-adk"
  }

  deployment_config = {
    package_config = {
      pickle_path       = "assets/src/pickle.pkl"
      dependencies_path = "assets/src/dependencies.tar.gz"
      requirements_path = "assets/src/requirements.txt"
    }
  }
}
# tftest inventory=deletion-protection.yaml
```
<!-- BEGIN TFDOC -->
## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [name](variables.tf#L179) | The name of the agent. | <code>string</code> | ✓ |  |
| [project_id](variables.tf#L204) | The id of the project where to deploy the agent. | <code>string</code> | ✓ |  |
| [region](variables.tf#L210) | The region where to deploy the agent. | <code>string</code> | ✓ |  |
| [agent_runtime_config](variables.tf#L17) | The agent configuration. Supported values for agent_framework: 'google-adk', 'langchain', 'langgraph', 'ag2', 'llama-index', 'custom'. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [bucket_config](variables.tf#L50) | The GCS bucket configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [context](variables.tf#L61) | Context-specific interpolations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [deployment_config](variables.tf#L78) | The deployment configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [description](variables.tf#L129) | The GEAP Agent Runtime description. | <code>string</code> |  | <code>&#34;Terraform managed.&#34;</code> |
| [enable_deletion_protection](variables.tf#L136) | Whether deletion protection should be enabled. | <code>bool</code> |  | <code>true</code> |
| [encryption_key](variables.tf#L143) | The full resource name of the Cloud KMS CryptoKey. | <code>string</code> |  | <code>null</code> |
| [managed](variables.tf#L149) | Whether the Terraform module should control the code updates. | <code>bool</code> |  | <code>true</code> |
| [memory_bank_config](variables.tf#L156) | Configuration for the memory bank. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>null</code> |
| [networking_config](variables.tf#L185) | Networking configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [service_account_config](variables-serviceaccount.tf#L18) | Service account configurations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [agent](outputs.tf#L17) | The GEAP Agent Runtime object. |  |
| [bucket](outputs.tf#L22) | The staging GCS bucket resource, when auto-created. |  |
| [id](outputs.tf#L27) | Fully qualified GEAP Agent Runtime id. |  |
| [identity](outputs.tf#L32) | The agent identity. |  |
<!-- END TFDOC -->
