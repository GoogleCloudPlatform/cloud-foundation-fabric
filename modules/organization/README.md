# Organization Module

This module allows managing several organization properties:

- IAM bindings, both authoritative and additive
- custom IAM roles
- audit logging configuration for services
- organization policies
- organization policy custom constraints
- Security Command Center custom modules

To manage organization policies, the `orgpolicy.googleapis.com` service should be enabled in the quota project.

## TOC

<!-- BEGIN TOC -->
- [TOC](#toc)
- [Example](#example)
- [IAM](#iam)
  - [Conditional IAM by Principals](#conditional-iam-by-principals)
- [Service Agents](#service-agents)
- [Organization Policies](#organization-policies)
  - [Organization Policy Factory](#organization-policy-factory)
  - [Organization Policy Custom Constraints](#organization-policy-custom-constraints)
  - [Organization Policy Custom Constraints Factory](#organization-policy-custom-constraints-factory)
- [Privileged Access Manager (PAM) Entitlements](#privileged-access-manager-pam-entitlements)
  - [Privileged Access Manager (PAM) Entitlements Factory](#privileged-access-manager-pam-entitlements-factory)
- [Hierarchical Firewall Policy Attachments](#hierarchical-firewall-policy-attachments)
- [Hierarchical Cloud Armor Policy Attachments](#hierarchical-cloud-armor-policy-attachments)
- [Log Sinks](#log-sinks)
  - [Externally Managing IAM for Log Sinks](#externally-managing-iam-for-log-sinks)
- [Data Access Logs](#data-access-logs)
- [Custom Roles](#custom-roles)
  - [Custom Roles Factory](#custom-roles-factory)
- [Custom Security Health Analytics Modules](#custom-security-health-analytics-modules)
  - [Custom Security Health Analytics Modules Factory](#custom-security-health-analytics-modules-factory)
- [Security Command Center Mute Configs](#security-command-center-mute-configs)
  - [Security Command Center Mute Configs Factory](#security-command-center-mute-configs-factory)
- [Cloud Asset Search](#cloud-asset-search)
- [Cloud Asset Inventory Feeds](#cloud-asset-inventory-feeds)
- [Tags](#tags)
  - [Tags Factory](#tags-factory)
- [Workforce Identity](#workforce-identity)
- [Secret values](#secret-values)
- [IAM Deny Policies](#iam-deny-policies)
- [Context-Aware Access](#context-aware-access)
- [Model Armor Floor Settings](#model-armor-floor-settings)
- [Management Boundaries and Capability Configurations](#management-boundaries-and-capability-configurations)
- [Files](#files)
- [Variables](#variables)
- [Outputs](#outputs)
<!-- END TOC -->

## Example

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  iam_by_principals = {
    "group:${var.group_email}" = ["roles/owner"]
  }
  iam = {
    "roles/resourcemanager.projectCreator" = ["group:${var.group_email}"]
  }
  iam_bindings_additive = {
    am1-storage-admin = {
      member = "group:${var.group_email}"
      role   = "roles/storage.admin"
    }
  }
  tags = {
    allowexternal = {
      description = "Allow external identities."
      values = {
        true = {}, false = {}
      }
    }
  }
  org_policies = {
    "compute.disableGuestAttributesAccess" = {
      rules = [{ enforce = true }]
    }
    "compute.skipDefaultNetworkCreation" = {
      rules = [{ enforce = true }]
    }
    "iam.disableServiceAccountKeyCreation" = {
      rules = [{ enforce = true }]
    }
    "iam.disableServiceAccountKeyUpload" = {
      rules = [
        {
          condition = {
            expression  = "resource.matchTagId('tagKeys/1234', 'tagValues/1234')"
            title       = "condition"
            description = "test condition"
            location    = "somewhere"
          }
          enforce = true
        },
        {
          enforce = false
        }
      ]
    }
    "iam.allowedPolicyMemberDomains" = {
      rules = [
        {
          allow = { all = true }
          condition = {
            expression  = "resource.matchTag('1234567890/allowexternal', 'true')"
            title       = "Allow external identities"
            description = "Allow external identities when resource has the `allowexternal` tag set to true."
          }
        },
        {
          allow = { values = ["C0xxxxxxx", "C0yyyyyyy"] }
          condition = {
            expression  = "!resource.matchTag('1234567890/allowexternal', 'true')"
            title       = ""
            description = "For any resource without allowexternal=true, only allow identities from restricted domains."
          }
        }
      ]
    }
    "compute.trustedImageProjects" = {
      rules = [{
        allow = {
          values = ["projects/my-project"]
        }
      }]
    }
    "compute.vmExternalIpAccess" = {
      rules = [{ deny = { all = true } }]
    }
  }
}
# tftest modules=1 resources=13 inventory=basic.yaml e2e serial
```

## IAM

IAM is managed via several variables that implement different features and levels of control:

- `iam` and `iam_by_principals` configure authoritative bindings that manage individual roles exclusively, and are internally merged
- `iam_bindings` configure authoritative bindings with optional support for conditions, and are not internally merged with the previous two variables
- `iam_bindings_additive` configure additive bindings via individual role/member pairs with optional support for conditions
- `iam_by_principals_additive` configure additive bindings via individual principal/role pairs with optional support for conditions, and is internally merged with the previous variable

The authoritative and additive approaches can be used together, provided different roles are managed by each. Some care must also be taken with the `iam_by_principals` variable to ensure that variable keys are static values, so that Terraform is able to compute the dependency graph.

IAM also supports variable interpolation for both roles and principals, via the respective attributes in the `var.context` variable. Refer to the [project module](../project/README.md#iam) for examples of the IAM interface.

### Conditional IAM by Principals

The `iam_by_principals_conditional` variable allows defining IAM bindings keyed by principal, where each principal shares a common condition for multiple roles. This is useful for granting access with specific conditions (e.g., time-based or resource-based) to users or groups across different roles.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  iam_by_principals_conditional = {
    "user:one@example.com" = {
      roles = ["roles/owner", "roles/viewer"]
      condition = {
        title       = "expires_after_2024_12_31"
        description = "Expiring at midnight of 2024-12-31"
        expression  = "request.time < timestamp(\"2025-01-01T00:00:00Z\")"
      }
    }
  }
}
# tftest modules=1 resources=2 inventory=iam-bpc.yaml
```

## Service Agents

The module allows managing service agents at the organization level. Service agent creation is triggered by adding them to the `service_agents_config.services` variable.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  service_agents_config = {
    services = [
      "osconfig.googleapis.com",
      "privilegedaccessmanager.googleapis.com",
      "progressiverollout.googleapis.com"
    ]
  }
}
# tftest inventory=agents.yaml
```

## Organization Policies

### Organization Policy Factory

See the [organization policy factory in the project module](../project/README.md#organization-policy-factory).

### Organization Policy Custom Constraints

Refer to the [Creating and managing custom constraints](https://cloud.google.com/resource-manager/docs/organization-policy/creating-managing-custom-constraints) documentation for details on usage.
To manage organization policy custom constraints, the `orgpolicy.googleapis.com` service should be enabled in the quota project.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  org_policy_custom_constraints = {
    "custom.gkeEnableAutoUpgrade" = {
      resource_types = ["container.googleapis.com/NodePool"]
      method_types   = ["CREATE"]
      condition      = "resource.management.autoUpgrade == true"
      action_type    = "ALLOW"
      display_name   = "Enable node auto-upgrade"
      description    = "All node pools must have node auto-upgrade enabled."
    }
  }
  # not necessarily to enforce on the org level, policy may be applied on folder/project levels
  org_policies = {
    "custom.gkeEnableAutoUpgrade" = {
      rules = [{ enforce = true }]
    }
  }
}
# tftest modules=1 resources=2 inventory=custom-constraints.yaml
```

You can use the `id` or `custom_constraint_ids` outputs to prevent race conditions between the creation of a custom constraint and an organization policy using that constraint. Both of these outputs depend on the actual constraint, which would make any resource referring to them to wait for the creation of the constraint.

### Organization Policy Custom Constraints Factory

Org policy custom constraints can be loaded from a directory containing YAML files where each file defines one or more custom constraints. The structure of the YAML files is exactly the same as the `org_policy_custom_constraints` variable.

The example below deploys a few org policy custom constraints split between two YAML files.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  factories_config = {
    org_policy_custom_constraints = "configs/custom-constraints"
  }
  org_policies = {
    "custom.gkeEnableAutoUpgrade" = {
      rules = [{ enforce = true }]
    }
  }
}
# tftest modules=1 resources=3 files=gke inventory=custom-constraints.yaml
```

```yaml
custom.gkeEnableLogging:
  resource_types:
  - container.googleapis.com/Cluster
  method_types:
  - CREATE
  - UPDATE
  condition: resource.loggingService == "none"
  action_type: DENY
  display_name: Do not disable Cloud Logging
custom.gkeEnableAutoUpgrade:
  resource_types:
  - container.googleapis.com/NodePool
  method_types:
  - CREATE
  condition: resource.management.autoUpgrade == true
  action_type: ALLOW
  display_name: Enable node auto-upgrade
  description: All node pools must have node auto-upgrade enabled.

# tftest-file id=gke path=configs/custom-constraints/gke.yaml
```

```yaml
custom.dataprocNoMoreThan10Workers:
  resource_types:
  - dataproc.googleapis.com/Cluster
  method_types:
  - CREATE
  - UPDATE
  condition: resource.config.workerConfig.numInstances + resource.config.secondaryWorkerConfig.numInstances > 10
  action_type: DENY
  display_name: Total number of worker instances cannot be larger than 10
  description: Cluster cannot have more than 10 workers, including primary and secondary workers.

# tftest-file id=dataproc path=configs/custom-constraints/dataproc.yaml
```

## Privileged Access Manager (PAM) Entitlements

[Privileged Access Manager](https://docs.cloud.google.com/iam/docs/pam-overview) entitlements can be defined via the `pam_entitlements` variable.

Note that using PAM entitlements requires specific roles to be granted to the users and groups that will be using them. For more information, see the [official documentation](https://cloud.google.com/iam/docs/pam-permissions-and-setup#before-you-begin).

Additionally, the Privileged Access Manager Service Agent must be created and granted the `roles/privilegedaccessmanager.organizationServiceAgent` role. The service agent can be created automatically by adding `privilegedaccessmanager.googleapis.com` to the `services` list in the `service_agents_config` variable.

The following example shows how to create the service agent and grant the required role:

```hcl
module "organization" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  service_agents_config = {
    services = ["privilegedaccessmanager.googleapis.com"]
  }
  iam = {
    "roles/privilegedaccessmanager.organizationServiceAgent" = [
      module.organization.service_agents.pam.iam_email
    ]
  }
}
# tftest modules=1 resources=2
```

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  pam_entitlements = {
    net-admins = {
      max_request_duration = "3600s"
      manual_approvals = {
        require_approver_justification = true
        steps = [{
          approvers = ["group:gcp-organization-admins@example.com"]
        }]
      }
      eligible_users = ["group:gcp-network-admins@example.com"]
      privileged_access = [
        { role = "roles/compute.networkAdmin" },
        { role = "roles/compute.admin" }
      ]
    }
  }
}
# tftest modules=1 resources=1
```

### Privileged Access Manager (PAM) Entitlements Factory

PAM entitlements can be loaded from a directory containing YAML files where each file defines one or more entitlements. The structure of the YAML files is exactly the same as the `pam_entitlements` variable.

Note that entitlements defined via `pam_entitlements` take precedence over those in the factory. In other words, if you specify the same entitlement in a YAML file and in the `pam_entitlements` variable, the latter will take priority.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  factories_config = {
    pam_entitlements = "configs/pam-entitlements/"
  }
}
# tftest modules=1 resources=1 files=pam
```

```yaml
# yaml-language-server: $schema=../schemas/pam-entitlements.schema.json

net-admins:
  max_request_duration: 3600s
  eligible_users:
    - group:gcp-network-admins@example.com
  privileged_access:
    - role: roles/compute.networkAdmin
    - role: roles/compute.admin
  manual_approvals:
    require_approver_justification: true
    steps:
      - approvers:
          - group:gcp-organization-admins@example.com
# tftest-file id=pam path=configs/pam-entitlements/entitlements.yaml schema=pam-entitlements.schema.json
```

## Hierarchical Firewall Policy Attachments

Hierarchical firewall policies can be managed via the [`net-firewall-policy`](../net-firewall-policy/) module, including support for factories. Once a policy is available, attaching it to the organization can be done either in the firewall policy module itself, or here; manage each association from one side only. GCP only supports hierarchical firewall policy attachments on organizations and folders, not directly on projects (use [`net-firewall-policy`](../net-firewall-policy/) or `firewall_policy_associations` on [`net-vpc`](../net-vpc/) for per-VPC network firewall policies):

```hcl
module "firewall-policy" {
  source    = "./fabric/modules/net-firewall-policy"
  name      = "test-1"
  parent_id = var.organization_id
  # attachment via the firewall policy module
  # attachments = {
  #   org = var.organization_id
  # }
}

module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  # attachment via the organization module
  firewall_policy = {
    name   = "test-1"
    policy = module.firewall-policy.id
  }
}
# tftest modules=2 resources=2 e2e serial
```

## Hierarchical Cloud Armor Policy Attachments

Hierarchical Cloud Armor policies can be managed via the [`net-cloud-armor`](../net-cloud-armor/) module. Once a policy is available, attaching it to the organization can be done either in the Cloud Armor policy module itself, or here. Manage each association from one side only.

Organization-level associations can exclude both folders and projects. Projects that inherit a hierarchical Cloud Armor policy are automatically enrolled in Cloud Armor Enterprise, so define exclusions before attaching the policy.

```hcl
module "cloud-armor" {
  source              = "./fabric/modules/net-cloud-armor"
  name                = "org-baseline"
  parent_id           = { organization_id = var.organization_id }
  default_rule_config = null
  rules = {
    deny-blocked = {
      priority = 100
      action   = "deny(403)"
      match = {
        src_ip_ranges = ["192.0.2.0/24"]
      }
    }
  }
  # attachment via the Cloud Armor policy module
  # attachments = {
  #   org = { id = var.organization_id }
  # }
}

module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  # attachment via the organization module
  cloud_armor_policy = {
    name              = "org-baseline"
    policy_id         = module.cloud-armor.id
    excluded_folders  = [var.folder_id]
    excluded_projects = ["projects/${var.project_number}"]
  }
}
# tftest modules=2 resources=3 inventory=cloud-armor-policy.yaml
```

## Log Sinks

The following example shows how to define organization-level log sinks, which support interpolation in the destination argument.

```hcl
module "gcs" {
  source        = "./fabric/modules/gcs"
  project_id    = var.project_id
  prefix        = var.prefix
  name          = "gcs_sink"
  location      = "EU"
  force_destroy = true
}

module "dataset" {
  source     = "./fabric/modules/bigquery-dataset"
  project_id = var.project_id
  id         = "bq_sink"
}

module "pubsub" {
  source     = "./fabric/modules/pubsub"
  project_id = var.project_id
  name       = "pubsub_sink"
}

module "bucket" {
  source = "./fabric/modules/logging-bucket"
  parent = var.project_id
  name   = "${var.prefix}-bucket"
}

module "destination-project" {
  source          = "./fabric/modules/project"
  name            = "dest-prj"
  billing_account = var.billing_account_id
  parent          = var.folder_id
  prefix          = var.prefix
  services = [
    "logging.googleapis.com"
  ]
}

module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  context = {
    storage_buckets = {
      my_bucket = "test-prod-log-audit-0"
    }
  }
  logging_sinks = {
    audit = {
      destination = "$storage_buckets:my_bucket"
      filter      = "log_id('cloudaudit.googleapis.com/activity')"
      type        = "storage"
    }
    warnings = {
      destination = module.gcs.id
      filter      = "severity=WARNING"
      type        = "storage"
    }
    info = {
      bq_partitioned_table = true
      destination          = module.dataset.id
      filter               = "severity=INFO"
      type                 = "bigquery"
    }
    notice = {
      destination = module.pubsub.id
      filter      = "severity=NOTICE"
      type        = "pubsub"
    }
    debug = {
      destination = module.bucket.id
      filter      = "severity=DEBUG"
      exclusions = {
        no-compute = "logName:compute"
      }
      type = "logging"
    }
    alert = {
      destination = module.destination-project.id
      filter      = "severity=ALERT"
      type        = "project"
    }
  }
  logging_exclusions = {
    no-gce-instances = "resource.type=gce_instance"
  }
}
# tftest inventory=logging.yaml
```

### Externally Managing IAM for Log Sinks

By default the module creates one conditional IAM binding per sink for `roles/logging.bucketWriter` on the destination project. GCP enforces a hard limit of [20 conditional bindings per role and principal](https://cloud.google.com/iam/docs/conditions-overview#limitations) on a single resource. If you route many sinks to the same destination project, you will hit this limit.

Set `iam = false` on the affected sinks and manage the IAM binding externally, consolidating multiple destinations into fewer bindings using an OR'd CEL condition expression (max 12 logical operators per condition).

```hcl
module "log-bucket-0" {
  source = "./fabric/modules/logging-bucket"
  parent = var.project_id
  name   = "audit-0"
}

module "log-bucket-1" {
  source = "./fabric/modules/logging-bucket"
  parent = var.project_id
  name   = "audit-1"
}

module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  logging_sinks = {
    audit-0 = {
      destination = module.log-bucket-0.id
      filter      = "severity=NOTICE"
      type        = "logging"
      iam         = false
    }
    audit-1 = {
      destination = module.log-bucket-1.id
      filter      = "severity=WARNING"
      type        = "logging"
      iam         = false
    }
  }
}

resource "google_project_iam_member" "log-bucket-writer" {
  project = var.project_id
  role    = "roles/logging.bucketWriter"
  member  = module.org.sink_writer_identities["audit-0"]
  condition {
    title       = "log_bucket_writer"
    description = "Grants bucketWriter for audit-0, audit-1."
    expression = join(" || ", [
      "resource.name.endsWith('${module.log-bucket-0.id}')",
      "resource.name.endsWith('${module.log-bucket-1.id}')",
      # add up to 11 more
    ])
  }
  lifecycle {
    create_before_destroy = true
  }
}
# tftest inventory=logging-iam-external.yaml
```

When you exceed 13 sinks per binding, use Terraform's `chunklist()` with `for_each` to generate multiple `google_project_iam_member` resources automatically.

For production-scale deployments or strict per-sink isolation, consider using [user-managed service accounts for log routing](https://cloud.google.com/logging/docs/routing/user-managed-service-accounts) instead of the default shared writer identity. This removes the conditional binding limit entirely and provides per-sink auditability.

## Data Access Logs

Activation of data access logs can be controlled via the `logging_data_access` variable.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  logging_data_access = {
    allServices = {
      ADMIN_READ = {
        exempted_members = ["group:${var.group_email}"]
      }
    }
    "storage.googleapis.com" = {
      DATA_READ  = {}
      DATA_WRITE = {}
    }
  }
}
# tftest modules=1 resources=2 inventory=logging-data-access.yaml e2e serial
```

## Custom Roles

Custom roles can be defined via the `custom_roles` variable, and referenced via the `custom_role_id` output (this also provides explicit dependency on the custom role):

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  custom_roles = {
    "myRole${replace(var.prefix, "/[^a-zA-Z0-9_\\.]/", "")}" = {
      title       = "My custom role"
      description = "Allows listing compute instances."
      permissions = [
        "compute.instances.list",
      ]
    }
  }
  iam = {
    (module.org.custom_role_id["myRole${replace(var.prefix, "/[^a-zA-Z0-9_\\.]/", "")}"]) = ["group:${var.group_email}"]
  }
}
# tftest modules=1 resources=2 inventory=roles.yaml e2e serial
```

### Custom Roles Factory

Custom roles can also be specified via a factory in a similar way to organization policies and policy constraints. Each file is mapped to a custom role, where

- the role name defaults to the file name but can be overridden via a `name` attribute in the yaml
- role permissions are defined in an `includedPermissions` map
- role title, description and launch stage can optionally be set via the `title`, `description` and `stage` attributes

Custom roles defined via the variable are merged with those coming from the factory, and override them in case of duplicate names.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  factories_config = {
    custom_roles = "data/custom_roles"
  }
}
# tftest modules=1 resources=2 files=custom-role-1,custom-role-2 inventory=custom-roles.yaml
```

```yaml
# tftest-file id=custom-role-1 path=data/custom_roles/test_1.yaml

includedPermissions:
 - compute.globalOperations.get
```

```yaml
# tftest-file id=custom-role-2 path=data/custom_roles/test_2.yaml

name: projectViewer
title: Project viewer
description: Allows viewing project resources.
stage: GA
includedPermissions:
  - resourcemanager.projects.get
  - resourcemanager.projects.getIamPolicy
  - resourcemanager.projects.list
```

## Custom Security Health Analytics Modules

[Security Health Analytics custom modules](https://cloud.google.com/security-command-center/docs/custom-modules-sha-create) can be defined via the `scc_sha_custom_modules` variable:

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  scc_sha_custom_modules = {
    cloudkmKeyRotationPeriod = {
      description    = "The rotation period of the identified cryptokey resource exceeds 30 days."
      recommendation = "Set the rotation period to at most 30 days."
      severity       = "MEDIUM"
      predicate = {
        expression = "resource.rotationPeriod > duration(\"2592000s\")"
      }
      resource_selector = {
        resource_types = ["cloudkms.googleapis.com/CryptoKey"]
      }
    }
  }
}
# tftest modules=1 resources=1 inventory=custom-modules-sha.yaml
```

### Custom Security Health Analytics Modules Factory

Custom modules can also be specified via a factory. Each file is mapped to a custom module, where the module name defaults to the file name.

Custom modules defined via the variable are merged with those coming from the factory, and override them in case of duplicate names.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  factories_config = {
    scc_sha_custom_modules = "data/scc_sha_custom_modules"
  }
}
# tftest modules=1 resources=1 files=custom-module-sha-1 inventory=custom-modules-sha.yaml
```

```yaml
# tftest-file id=custom-module-sha-1 path=data/scc_sha_custom_modules/cloudkmKeyRotationPeriod.yaml schema=scc-sha-custom-modules.schema.json
cloudkmKeyRotationPeriod:
  description: "The rotation period of the identified cryptokey resource exceeds 30 days."
  recommendation: "Set the rotation period to at most 30 days."
  severity: "MEDIUM"
  predicate:
    expression: "resource.rotationPeriod > duration(\"2592000s\")"
  resource_selector:
    resource_types:
    - "cloudkms.googleapis.com/CryptoKey"
```

## Security Command Center Mute Configs

[Security Command Center Mute Configs](https://cloud.google.com/security-command-center/docs/how-to-mute-findings) can be defined via the `scc_mute_configs` variable:

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  scc_mute_configs = {
    mute-high-severity = {
      description = "Mute high severity findings"
      filter      = "severity=\"HIGH\""
      type        = "DYNAMIC"
    }
  }
}
# tftest modules=1 resources=1 inventory=scc-mute-configs.yaml
```

### Security Command Center Mute Configs Factory

Mute configs can also be specified via a factory. Each file is mapped to a mute config, where the config ID defaults to the file name.

Mute configs defined via the variable are merged with those coming from the factory, and override them in case of duplicate names.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  factories_config = {
    scc_mute_configs = "data/scc_mute_configs"
  }
}
# tftest modules=1 resources=1 files=mute-config-1 inventory=scc-mute-configs.yaml
```

```yaml
# tftest-file id=mute-config-1 path=data/scc_mute_configs/mute-high-severity.yaml schema=scc-mute-config.schema.json
mute-high-severity:
  description: "Mute high severity findings"
  filter: "severity=\"HIGH\""
  type: "DYNAMIC"
```

## Cloud Asset Search

The Cloud Asset Search feature allows you to search for resources within the organization using the Cloud Asset Inventory API. This is useful for discovering and auditing resources based on asset types and query filters.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  asset_search = {
    org-policies = {
      asset_types = ["orgpolicy.googleapis.com/Policy"]
    }
  }
}

output "org_policies" {
  value = module.org.asset_search_results["org-policies"]
}
# tftest skip
```

## Cloud Asset Inventory Feeds

Cloud Asset Inventory feeds allow you to monitor asset changes in real-time by publishing notifications to a Pub/Sub topic. Feeds configured at the organization level will monitor all resources within the organization.

```hcl
module "pubsub" {
  source     = "./fabric/modules/pubsub"
  project_id = var.project_id
  name       = "org-asset-feed"
}

module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  asset_feeds = {
    security-monitoring = {
      billing_project = var.project_id
      feed_output_config = {
        pubsub_destination = {
          topic = module.pubsub.id
        }
      }
      content_type = "IAM_POLICY"
    }
  }
}
# tftest inventory=feeds.yaml
```

## Tags

Refer to the [Creating and managing tags](https://cloud.google.com/resource-manager/docs/tags/tags-creating-and-managing) documentation for details on usage.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  tags = {
    cost_center = {
      description          = "Cost center code."
      allowed_values_regex = "^cc-[0-9]{3}$"
    }
    environment = {
      description = "Environment specification."
      iam = {
        "roles/resourcemanager.tagAdmin" = ["group:${var.group_email}"]
      }
      iam_bindings = {
        viewer = {
          role    = "roles/resourcemanager.tagViewer"
          members = ["group:gcp-support@example.org"]
        }
      }
      iam_bindings_additive = {
        user_app1 = {
          role   = "roles/resourcemanager.tagUser"
          member = "group:app1-team@example.org"
        }
      }
      values = {
        dev = {
          iam_bindings_additive = {
            user_app2 = {
              role   = "roles/resourcemanager.tagUser"
              member = "group:app2-team@example.org"
            }
            delegate_user_app2 = {
              role   = "roles/resourcemanager.tagAdmin"
              member = "group:app2-team@example.org"
              condition = {
                expression  = "api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly([\"roles/resourcemanager.tagUser\"])"
                title       = "only_taguser_delegation"
                description = "Allow the IaC data service account to grant the tagUser role to any principal on projects it manages."
              }
            }
          }
        }
        prod = {
          description = "Environment: production."
          iam = {
            "roles/resourcemanager.tagViewer" = ["group:app1-team@example.org"]
          }
          iam_bindings = {
            admin = {
              role    = "roles/resourcemanager.tagAdmin"
              members = ["group:gcp-support@example.org"]
              condition = {
                title      = "gcp_support"
                expression = <<-END
                  request.time.getHours("Europe/Berlin") <= 9 &&
                  request.time.getHours("Europe/Berlin") >= 17
                END
              }
            }
          }
        }
      }
    }
  }
  tag_bindings = {
    env-prod = module.org.tag_values["environment/prod"].id
  }
}
# tftest modules=1 resources=12 inventory=tags.yaml
```

You can also define network tags, through a dedicated variable *network_tags*:

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  network_tags = {
    net-environment = {
      description = "This is a network tag."
      network     = "${var.project_id}/${var.vpc.name}"
      iam = {
        "roles/resourcemanager.tagAdmin" = ["group:${var.group_email}"]
      }
      values = {
        dev = {}
        prod = {
          description = "Environment: production."
          iam = {
            "roles/resourcemanager.tagUser" = ["group:${var.group_email}"]
          }
        }
      }
    }
  }
}
# tftest modules=1 resources=5 inventory=network-tags.yaml e2e serial
```

### Tags Factory

Tags can also be specified via a factory in a similar way to organization policies and policy constraints. Each file is mapped to tag key, where

- the key name defaults to the file name but can be overridden via a `name` attribute in the yaml
- The structure of the YAML file allows defining the `description`, `iam` bindings, and a map of `values` for the tag key, including their own descriptions and IAM.
- Tags defined via the `tags` and `network_tags` variables are merged with those from the factory, and will override factory definitions in case of duplicate names.

The example below deploys a `cost-center` tag key and its values from a YAML file. Context expansion supports interpolation via the `context.tag_keys` and `context.tag_values` variables, as shown below.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  context = {
    condition_vars = {
      conditions = {
        expiry = "2027-06-01T00:00:00Z"
      }
    }
    custom_roles = {
      tag_user = "organizations/1122334455/roles/customTagUser"
    }
    iam_principals = {
      marketing_users = "group:marketing@example.com"
    }
    tag_keys = {
      environment = "tagKeys/1234567890"
    }
    tag_values = {
      "environment/production" = "tagValues/1234567890"
    }
  }
  factories_config = {
    tags = "data/tags"
  }
}
# tftest modules=1 resources=10 files=0,1 inventory=tags-factory.yaml
```

```yaml
# tftest-file id=0 path=data/tags/cost-center.yaml

description: "Tag for internal cost allocation."
iam:
  "roles/resourcemanager.tagViewer":
    - "group:finance-team@example.com"
iam_bindings:
  finance-admins:
    role: roles/resourcemanager.tagAdmin
    members:
      - "group:finance-admins@example.com"
    condition:
      title: expires_after_2026_12_31
      expression: request.time < timestamp("2027-01-01T00:00:00Z")
values:
  engineering:
    description: "Engineering department."
    iam_bindings_additive:
      eng-user:
        role: roles/resourcemanager.tagUser
        member: "group:engineering@example.com"
  marketing:
    description: "Marketing department."
    iam_bindings:
      marketing-users:
        role: $custom_roles:tag_user
        members:
          - $iam_principals:marketing_users
        condition:
          title: expires_after_cutoff
          expression: request.time < timestamp("${conditions.expiry}")
```

```yaml
# tftest-file id=1 path=data/tags/environment.yaml

id: $tag_keys:environment
iam:
  "roles/resourcemanager.tagViewer":
    - "group:gcp-devops@example.com"
values:
  development:
    description: "Development."
  production:
    id: $tag_values:environment/production
    iam:
      "roles/resourcemanager.tagUser":
        - "group:gcp-devops@example.com"

```

## Workforce Identity

A Workforce Identity pool and providers can be created via the `workforce_identity_config` variable.

Auto-population of provider attributes is supported via the `attribute_mapping_template` provider attribute. Currently only `azuread` and `okta` are supported.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  workforce_identity_pools = {
    "test-pool" = {
      display_name = "Test Pool"
      description  = "Workforce pool for testing."
      providers = {
        saml-basic = {
          attribute_mapping_template = "azuread"
          identity_provider = {
            saml = {
              idp_metadata_xml = "<?xml version=\"1.0\" encoding=\"utf-8\"?>..."
            }
          }
        }
        saml-full = {
          attribute_mapping = {
            "google.subject" = "assertion.sub"
          }
          identity_provider = {
            saml = {
              idp_metadata_xml = "<?xml version=\"1.0\" encoding=\"utf-8\"?>..."
            }
          }
          oauth2_client_config = {
            extra_attributes = {
              issuer_uri = "https://login.microsoftonline.com/abcdef/v2.0"
              client_id  = "client-id"
              client_secret = {
                value = "client-secret"
              }
              attributes_type = "AZURE_AD_GROUPS_ID"
              query_filter    = "mail:gcp"
            }
          }
        }
        oidc-full = {
          scim_usage = "ENABLED_FOR_GROUPS"
          attribute_mapping = {
            "google.subject" = "assertion.sub"
          }
          identity_provider = {
            oidc = {
              issuer_uri = "https://sts.windows.net/abcd01234/"
              client_id  = "https://analysis.windows.net/powerbi/connector/GoogleBigQuery"
              client_secret = {
                value      = "client-secret"
                wo_version = 1
              }
              web_sso_config = {
                response_type             = "CODE"
                assertion_claims_behavior = "MERGE_USER_INFO_OVER_ID_TOKEN_CLAIMS"
              }
            }
          }
          oauth2_client_config = {
            extra_attributes = {
              issuer_uri = "https://login.microsoftonline.com/abcd01234/v2.0"
              client_id  = "client-id"
              client_secret = {
                value = "client-secret"
              }
              attributes_type = "AZURE_AD_GROUPS_MAIL"
            }
          }
          scim_tenant = {
            id           = "my-scim-tenant"
            display_name = "My SCIM Tenant"
            claim_mapping = {
              "google.subject" = "user.externalId"
              "google.group"   = "group.externalId"
            }
          }
        }
      }
    }
  }
}
# tftest inventory=wfif.yaml
```

For SAML providers, IdP metadata XML can also be loaded from a file via `idp_metadata_xml_path` (read through `file(pathexpand(...))`, relative to the root module) instead of passing `idp_metadata_xml` inline.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  workforce_identity_pools = {
    "test-pool" = {
      display_name = "Test Pool"
      providers = {
        saml-file = {
          scim_usage = "ENABLED_FOR_USERS_GROUPS"
          attribute_mapping = {
            "google.subject" = "assertion.subject"
          }
          identity_provider = {
            saml = {
              idp_metadata_xml_path = "assets/saml-metadata.xml"
            }
          }
          scim_tenant = {
            id = "my-scim-tenant"
            claim_mapping = {
              "google.subject" = "user.emails[0].value.lowerAscii()"
              "google.group"   = "group.externalId"
            }
          }
        }
      }
    }
  }
}
# tftest inventory=wfif-saml-path.yaml
```

## Secret values

`client_secret` is an object that follows the [shape used for secrets across modules](../../adrs/modules/20261029-write-only-secrets.md):

- `value` is the secret itself
- `path` is the path to a file containing the secret, read via `file(pathexpand(path))` and relative to the root module; the file must exist at every plan
- `wo_version` switches to the provider's write-only attribute, so that the secret is never stored in state; bump the number whenever the secret changes and needs to be sent again

Only one of `value` and `path` can be set. Without `wo_version` the secret is stored in state, and that form should only be used when this is acceptable. With `wo_version` set, both `value` and `path` can be null once the secret has been applied, since the provider leaves the existing write-only value untouched until the version changes: this allows passing `value = try(file("secret.txt"), null)` and removing the file after the first apply.

## IAM Deny Policies

[IAM Deny policies](https://cloud.google.com/iam/docs/deny-overview) allow you to set centralized guardrails that prevent principals from using specific permissions, regardless of the roles they have been granted.

You can define Deny policies using the `iam_deny_policies` variable. Each policy requires you to specify the principals and permissions to deny, and optionally allows you to define exception principals, exception permissions, and conditions.

Note that IAM Deny policies require a specific prefix for principal definitions (e.g., `principalSet://goog/public:all` or `principalSet://goog/group/group-email@example.com`), and permissions must be prefixed with the service fully qualified domain name (e.g., `iam.googleapis.com/serviceAccountKeys.create`). The module automatically leverages context interpolation for principal formatting if they are defined in your `var.context.iam_principals` mapping.

```hcl
module "organization" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id

  iam_deny_policies = {
    "prevent-sa-token-creation" = {
      display_name = "Prevent SA token creation"
      rules = [
        {
          description        = "Deny service account token creation to all except the central admin group."
          denied_principals  = ["principalSet://goog/public:all"]
          denied_permissions = ["iam.serviceAccounts.getAccessToken"]
          exception_principals = [
            "principalSet://goog/group/gcp-admins@example.com"
          ]
        }
      ]
    }
    "conditional-key-deny" = {
      display_name = "Conditional SA Key Deny"
      rules = [
        {
          description        = "Deny key creation outside of authorized IPs using a condition."
          denied_principals  = ["principalSet://goog/public:all"]
          denied_permissions = ["iam.serviceAccountKeys.create"]
          denial_condition = {
            title       = "ip-restriction"
            description = "Restrict access to specific IP ranges"
            expression  = "!inIpRange(request.auth.access_levels, 'accessPolicies/123456789/accessLevels/trusted_ips')"
          }
        }
      ]
    }
  }
}
# tftest modules=1 resources=2 inventory=iam-deny-policies.yaml
```

## Context-Aware Access

[Context-Aware Access](https://cloud.google.com/access-context-manager/docs/securing-console-and-apis) allows you to secure access to the Google Cloud Console and Google Cloud APIs by enforcing granular access controls based on user identity and request context (such as IP address range or device posture).

The following example demonstrates how to create an Access Level for trusted IP ranges and bind it to a Google Workspace or Cloud Identity group using `context_aware_access_bindings`:

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  access_policy   = "1234567890"
  access_levels = {
    trusted_ips = {
      title = "Trusted Corporate IPs"
      conditions = [{
        ip_subnetworks = ["203.0.113.0/24", "198.51.100.0/24"]
      }]
    }
  }
  context_aware_access_bindings = {
    developers_binding = {
      group_key     = "gcp-developers@example.com"
      access_levels = ["$access_levels:trusted_ips"]
    }
  }
}
# tftest modules=1 resources=2 inventory=context-aware-access.yaml
```

## Model Armor Floor Settings

A [Model Armor floor setting](https://docs.cloud.google.com/model-armor/configure-floor-settings) defines the minimum filters that Model Armor templates in the organization must apply. It is managed via the `model_armor_floor_setting` variable. The `modelarmor.googleapis.com` service needs to be enabled in the quota project.

Inline screening of Vertex AI and Google Cloud MCP server traffic (`integrated_services`) is only supported by the API on projects, so setting it here fails at plan time; use the `project` module instead. Enforcement is enabled by default when the variable is set, and multi-language detection is disabled by default.

The floor setting is a singleton that always exists: removing the variable only removes the resource from the Terraform state, and does not reset the floor setting in GCP.

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  model_armor_floor_setting = {
    filters = {
      malicious_uris = true
      pi_and_jailbreak = {
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai = {
        DANGEROUS         = "MEDIUM_AND_ABOVE"
        HARASSMENT        = "MEDIUM_AND_ABOVE"
        HATE_SPEECH       = "MEDIUM_AND_ABOVE"
        SEXUALLY_EXPLICIT = "MEDIUM_AND_ABOVE"
      }
      sdp = {
        basic = true
      }
    }
  }
}
# tftest modules=1 resources=1 inventory=model-armor-floor-setting.yaml
```

## Management Boundaries and Capability Configurations

Resource Manager [management boundaries and capability configurations](https://docs.cloud.google.com/resource-manager/docs/manage-capability-configs) group member projects under the organization into a central management project for cross-project services such as [Agent Registry](https://docs.cloud.google.com/agent-registry/setup#configure-boundary).

Use `boundary_configs` to manage the organization's singleton `BoundaryConfig` (via `tag_key` in namespaced `{org_id}/{short_name}` format, supporting `templatestring` via `context.tag_vars`) and one or more `Boundary` resources. Omit `tag_key` and `tag_value` to create a single organization-wide unfiltered boundary covering all descendant projects.

Use `capability_configs` to associate boundaries (referenced by key from `boundary_configs.boundaries` or by full resource name) with enabled capabilities (defaulting to `["AGENT_MANAGEMENT"]`) and an optional `management_project` (`projects/{number}` or `$project_numbers:` context reference; omitted to let Google Cloud auto-provision a managed project).

```hcl
module "org" {
  source          = "./fabric/modules/organization"
  organization_id = var.organization_id
  context = {
    project_numbers = {
      agent-mgmt-prod = "1234567890"
    }
  }
  boundary_configs = {
    tag_key = "123456789012/environment"
    boundaries = {
      prod-agents = {
        display_name = "Production Agents"
        tag_value    = "prod"
      }
      dev-agents = {
        display_name = "Development Agents"
        tag_value    = "dev"
      }
    }
  }
  capability_configs = {
    prod-agent-registry = {
      display_name       = "Prod Agent Registry"
      boundaries         = ["prod-agents"]
      management_project = "$project_numbers:agent-mgmt-prod"
    }
    dev-agent-registry = {
      display_name = "Dev Agent Registry"
      boundaries   = ["dev-agents"]
    }
  }
}
# tftest modules=1 resources=5 inventory=boundaries.yaml
```

<!-- TFDOC OPTS files:1 -->
<!-- BEGIN TFDOC -->
## Files

| name | description | resources |
|---|---|---|
| [assets.tf](./assets.tf) | None | <code>google_cloud_asset_organization_feed</code> |
| [boundaries.tf](./boundaries.tf) | Resource Manager boundaries and boundary configuration. | <code>google_resource_manager_boundary</code> · <code>google_resource_manager_boundary_config</code> |
| [capabilities.tf](./capabilities.tf) | Resource Manager capability configurations. | <code>google_resource_manager_capability_config</code> |
| [context_aware_access.tf](./context_aware_access.tf) | Context-Aware Access resources and factory. | <code>google_access_context_manager_access_level</code> · <code>google_access_context_manager_gcp_user_access_binding</code> |
| [deny-policies.tf](./deny-policies.tf) | IAM Deny policies. | <code>google_iam_deny_policy</code> |
| [iam.tf](./iam.tf) | IAM bindings. | <code>google_organization_iam_binding</code> · <code>google_organization_iam_custom_role</code> · <code>google_organization_iam_member</code> |
| [identity-providers.tf](./identity-providers.tf) | Workforce Identity Federation provider definitions. | <code>google_iam_workforce_pool</code> · <code>google_iam_workforce_pool_provider</code> · <code>google_iam_workforce_pool_provider_scim_tenant</code> |
| [logging.tf](./logging.tf) | Log sinks and data access logs. | <code>google_bigquery_dataset_iam_member</code> · <code>google_logging_organization_exclusion</code> · <code>google_logging_organization_settings</code> · <code>google_logging_organization_sink</code> · <code>google_organization_iam_audit_config</code> · <code>google_project_iam_member</code> · <code>google_pubsub_topic_iam_member</code> · <code>google_storage_bucket_iam_member</code> |
| [main.tf](./main.tf) | Module-level locals and resources. | <code>google_compute_firewall_policy_association</code> · <code>google_compute_organization_security_policy_association</code> · <code>google_essential_contacts_contact</code> |
| [model-armor.tf](./model-armor.tf) | Model Armor floor setting. | <code>google_model_armor_floorsetting</code> |
| [org-policy-custom-constraints.tf](./org-policy-custom-constraints.tf) | None | <code>google_org_policy_custom_constraint</code> |
| [organization-policies.tf](./organization-policies.tf) | Organization-level organization policies. | <code>google_org_policy_policy</code> |
| [outputs.tf](./outputs.tf) | Module outputs. |  |
| [pam.tf](./pam.tf) | None | <code>google_privileged_access_manager_entitlement</code> |
| [scc-mute-configs.tf](./scc-mute-configs.tf) | Organization-level SCC mute configurations. | <code>google_scc_v2_organization_mute_config</code> |
| [scc-sha-custom-modules.tf](./scc-sha-custom-modules.tf) | Organization-level Custom modules with Security Health Analytics. | <code>google_scc_management_organization_security_health_analytics_custom_module</code> |
| [service-agents.tf](./service-agents.tf) | Service agents supporting resources. | <code>google_organization_service_identity</code> |
| [tags.tf](./tags.tf) | Manages GCP Secure Tags, keys, values, and IAM. | <code>google_tags_tag_binding</code> · <code>google_tags_tag_key</code> · <code>google_tags_tag_key_iam_binding</code> · <code>google_tags_tag_key_iam_member</code> · <code>google_tags_tag_value</code> · <code>google_tags_tag_value_iam_binding</code> · <code>google_tags_tag_value_iam_member</code> |
| [variables-boundaries.tf](./variables-boundaries.tf) | None |  |
| [variables-capabilities.tf](./variables-capabilities.tf) | None |  |
| [variables-iam.tf](./variables-iam.tf) | None |  |
| [variables-identity-providers.tf](./variables-identity-providers.tf) | None |  |
| [variables-logging.tf](./variables-logging.tf) | None |  |
| [variables-model-armor.tf](./variables-model-armor.tf) | None |  |
| [variables-pam.tf](./variables-pam.tf) | None |  |
| [variables-scc.tf](./variables-scc.tf) | None |  |
| [variables-tags.tf](./variables-tags.tf) | None |  |
| [variables.tf](./variables.tf) | Module variables. |  |
| [versions.tf](./versions.tf) | Version pins. |  |

## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [organization_id](variables.tf#L331) | Organization id in organizations/nnnnnn format. | <code>string</code> | ✓ |  |
| [access_levels](variables.tf#L18) | Access level definitions. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [access_policy](variables.tf#L118) | Access Policy name or ID, required if creating access levels. | <code>string</code> |  | <code>null</code> |
| [asset_feeds](variables.tf#L124) | Cloud Asset Inventory feeds. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [asset_search](variables.tf#L157) | Cloud Asset Inventory search configurations. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [boundary_configs](variables-boundaries.tf#L17) | Resource Manager management boundary configuration and boundaries. When `tag_key` is set (namespaced `{parent_id}/{short_name}` format, supporting `templatestring` via `context.tag_vars`), a singleton `BoundaryConfig` is configured and each boundary must specify `tag_value`. When `tag_key` is omitted, at most one unfiltered boundary can be created. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [capability_configs](variables-capabilities.tf#L17) | Resource Manager capability configurations keyed by capability config id. `boundaries` is only supported on organizations and folders (accepts keys from `boundary_configs.boundaries` or full resource names). `management_project` accepts `projects/{number}` or `$project_numbers:` context references; on projects it defaults to the project itself. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [cloud_armor_policy](variables.tf#L167) | Hierarchical Cloud Armor policy to associate to the organization, excluded folders and projects use the `folders/nnn` and `projects/nnn` (project number) formats, or `$folder_ids:` and `$project_numbers:` context references. The association name defaults to `organization-<id>`. The policy id accepts `$security_policies:` context references. Manage each association either here or via the `attachments` variable of the `net-cloud-armor` module, not both. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>null</code> |
| [contacts](variables.tf#L178) | List of essential contacts for this resource. Must be in the form EMAIL -> [NOTIFICATION_TYPES]. Valid notification types are ALL, SUSPENSION, SECURITY, TECHNICAL, BILLING, LEGAL, PRODUCT_UPDATES. | <code>map&#40;list&#40;string&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [context](variables.tf#L196) | Context-specific interpolations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [context_aware_access_bindings](variables.tf#L225) | GCP User Access Bindings for securing Console and APIs. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [custom_roles](variables.tf#L243) | Map of role name => role attributes to create in this organization. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [factories_config](variables.tf#L264) | Paths to data files and folders that enable factory functionality. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [firewall_policy](variables.tf#L280) | Hierarchical firewall policy to associate to the organization (organizations and folders only; manage here or in `net-firewall-policy`). | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>null</code> |
| [iam](variables-iam.tf#L17) | Authoritative IAM bindings in {ROLE => [MEMBERS]} format. | <code>map&#40;list&#40;string&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_bindings](variables-iam.tf#L24) | Authoritative IAM bindings in {KEY => {role = ROLE, members = [], condition = {}}}. Keys are arbitrary. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_bindings_additive](variables-iam.tf#L39) | Individual additive IAM bindings. Keys are arbitrary. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_by_principals](variables-iam.tf#L61) | Authoritative IAM binding in {PRINCIPAL => [ROLES]} format. Principals need to be statically defined to avoid errors. Merged internally with the `iam` variable. | <code>map&#40;list&#40;string&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_by_principals_additive](variables-iam.tf#L54) | Additive IAM binding in {PRINCIPAL => [ROLES]} format. Principals need to be statically defined to avoid errors. Merged internally with the `iam_bindings_additive` variable. | <code>map&#40;list&#40;string&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_by_principals_conditional](variables-iam.tf#L68) | Authoritative IAM binding in {PRINCIPAL => {roles = [roles], condition = {cond}}} format. Principals need to be statically defined to avoid errors. Condition is required. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [iam_deny_policies](variables-iam.tf#L98) | IAM Deny policies to be applied to the organization. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [logging_data_access](variables-logging.tf#L17) | Control activation of data access logs. The special 'allServices' key denotes configuration for all services. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [logging_exclusions](variables-logging.tf#L28) | Logging exclusions for this organization in the form {NAME -> FILTER}. | <code>map&#40;string&#41;</code> |  | <code>&#123;&#125;</code> |
| [logging_settings](variables-logging.tf#L35) | Default settings for logging resources. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>null</code> |
| [logging_sinks](variables-logging.tf#L45) | Logging sinks to create for the organization. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [model_armor_floor_setting](variables-model-armor.tf#L17) | Model Armor floor setting for this resource. Integrated services are only supported on projects. Removing it does not reset the floor setting in GCP. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>null</code> |
| [network_tags](variables-tags.tf#L17) | Network tags by key name. If `id` is provided, key creation is skipped. The `iam` attribute behaves like the similarly named one at module level. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [org_policies](variables.tf#L289) | Organization policies applied to this organization keyed by policy name. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [org_policy_custom_constraints](variables.tf#L317) | Organization policy custom constraints keyed by constraint name. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [pam_entitlements](variables-pam.tf#L17) | Privileged Access Manager entitlements for this resource, keyed by entitlement ID. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [scc_mute_configs](variables-scc.tf#L17) | SCC mute configurations keyed by name. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [scc_sha_custom_modules](variables-scc.tf#L29) | SCC custom modules keyed by module name. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [service_agents_config](variables.tf#L340) | Service agents configuration. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [tag_bindings](variables-tags.tf#L89) | Tag bindings for this organization, in key => tag value id format. | <code>map&#40;string&#41;</code> |  | <code>&#123;&#125;</code> |
| [tags](variables-tags.tf#L96) | Tags by key name. If `id` is provided, key or value creation is skipped. The `iam` attribute behaves like the similarly named one at module level. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [tags_config](variables-tags.tf#L171) | Fine-grained control on tag resource and IAM creation. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [workforce_identity_pools](variables-identity-providers.tf#L17) | Workforce Identity Federation pools and providers. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [access_levels](outputs.tf#L17) | Access level resources. |  |
| [asset_search_results](outputs.tf#L22) | Cloud Asset Inventory search results. |  |
| [boundaries](outputs.tf#L29) | Resource Manager boundary resources. |  |
| [capability_configs](outputs.tf#L39) | Resource Manager capability config resources. |  |
| [context_aware_access_bindings](outputs.tf#L49) | GCP User Access Bindings for securing Console and APIs. |  |
| [custom_constraint_ids](outputs.tf#L57) | Map of CUSTOM_CONSTRAINTS => ID in the organization. |  |
| [custom_role_id](outputs.tf#L62) | Map of custom role IDs created in the organization. |  |
| [custom_roles](outputs.tf#L67) | Map of custom roles resources created in the organization. |  |
| [id](outputs.tf#L72) | Fully qualified organization id. |  |
| [logging_identities](outputs.tf#L90) | Principals used for logging sinks. |  |
| [logging_sinks](outputs.tf#L102) | Logging sink resources. |  |
| [network_tag_keys](outputs.tf#L110) | Tag key resources. |  |
| [network_tag_values](outputs.tf#L119) | Tag value resources. |  |
| [organization_id](outputs.tf#L129) | Organization id dependent on module resources. |  |
| [organization_policies_ids](outputs.tf#L146) | Map of ORGANIZATION_POLICIES => ID in the organization. |  |
| [scc_custom_sha_modules_ids](outputs.tf#L151) | Map of SCC CUSTOM SHA MODULES => ID in the organization. |  |
| [scc_mute_configs](outputs.tf#L156) | SCC mute configurations. |  |
| [scim_tenants](outputs.tf#L161) | Workforce Identity provider SCIM tenants. |  |
| [service_agents](outputs.tf#L175) | Identities of all organization-level service agents. |  |
| [sink_writer_identities](outputs.tf#L183) | Writer identities created for each sink. |  |
| [tag_keys](outputs.tf#L191) | Tag key resources. |  |
| [tag_values](outputs.tf#L200) | Tag value resources. |  |
| [workforce_identity_pool_ids](outputs.tf#L208) | Workforce identity pool ids. |  |
| [workforce_identity_provider_names](outputs.tf#L215) | Workforce Identity provider names. |  |
| [workforce_identity_providers](outputs.tf#L222) | Workforce Identity provider attributes. |  |
<!-- END TFDOC -->
