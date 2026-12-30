# Project and Folder Factory

This module implements end-to-end creation processes for a folder hierarchy,   projects and billing budgets via YAML data configurations.

It supports

- filesystem-driven folder hierarchy exposing the full configuration options available in the [folder module](../folder/)
- multiple project creation and management exposing the full configuration options available in the [project module](../project/), including KMS key grants and VPC-SC perimeter membership
- optional per-project [service accounts and buckets management](#service-accounts-and-buckets) including basic IAM grants
- optional [billing budgets](#billing-budgets) factory and budget/project associations
- cross-referencing of hierarchy folders in projects
- optional per-project IaC configuration
- global defaults or overrides for most project configurations
- extensive support of [context-based interpolation](#context-based-interpolation)

The factory is implemented as a thin data translation layer over the underlying modules, so that no "magic" or hidden side effects are implemented in code, and debugging or integration of new features are simple.

The code is meant to be executed by a high level service account with powerful permissions:

- folder admin permissions for the hierarchy
- project creation on the nodes (folder or org) where projects will be defined
- Shared VPC connection if service project attachment is desired
- VPC Service Controls perimeter management if project inclusion is desired
- billing cost manager permissions to manage budgets and monitoring permissions if notifications should also be managed here

## Contents

<!-- BEGIN TOC -->
- [Folder hierarchy](#folder-hierarchy)
- [Projects](#projects)
  - [Factory-wide project defaults, merges, optionals](#factory-wide-project-defaults-merges-optionals)
  - [Projects defined via the `projects` variable](#projects-defined-via-the-projects-variable)
  - [Project templates](#project-templates)
    - [Context expansion for template-derived resources](#context-expansion-for-template-derived-resources)
  - [Organization policies and tag bindings](#organization-policies-and-tag-bindings)
  - [Service accounts and buckets](#service-accounts-and-buckets)
  - [Automation resources](#automation-resources)
    - [Prefix handling](#prefix-handling)
    - [Complete automation example](#complete-automation-example)
- [Billing budgets](#billing-budgets)
- [Context-based interpolation](#context-based-interpolation)
  - [Folder context ids](#folder-context-ids)
  - [Project context ids](#project-context-ids)
  - [Service account context ids](#service-account-context-ids)
  - [Log bucket context ids](#log-bucket-context-ids)
  - [Other context ids](#other-context-ids)
  - [IAM condition variables](#iam-condition-variables)
- [Service agent grants outside the project](#service-agent-grants-outside-the-project)
- [Model Armor floor settings and templates](#model-armor-floor-settings-and-templates)
- [Security Command Center](#security-command-center)
- [Snapshot settings](#snapshot-settings)
- [Example](#example)
- [Files](#files)
- [Variables](#variables)
- [Outputs](#outputs)
- [Tests](#tests)
<!-- END TOC -->

## Folder hierarchy

The hierarchy supports up to four levels of folders, which are defined via filesystem directories each including a `.config.yaml` files detailing their attributes.

The filesystem tree containing folder definitions is configured via the `factories_config.folders` variable, which sets the the path containing the YAML definitions for folders. It's also possible to configure the hierarchy via the `folders` variable, which is internally merged in with the factory definitions.

Parent ids for top-level folders can either be set explicitly (e.g. `folders/12345678`), or via [context interpolation](#context-based-interpolation) by referring to keys in the `context.folder_ids` variable. The special `default` key in the substitutions folder variable is used if present and no folder id/key has been specified in the YAML.

Filesystem directories can also contain project definitions in the same YAML format described below. This approach must be used with caution and is best adopted for stable scenarios, as problems in the filesystem hierarchy definitions might result in the project files not being read and the resources being deleted by Terraform.

Refer to the [example](#example) below for actual examples of the YAML definitions.

## Projects

The project factory is configured via the `factories_config.projects` variable, and project files are also additionally read from the folder tree described in the previous section. It's best to limit project definition via the hierarchy tree to a minimum to avoid cross-dependencies between folders and projects, which could complicate their lifecycle.

Projects can also be configured via the `projects` variable, which is internally merged in with the factory definitions as described [below](#projects-defined-via-the-projects-variable).

The YAML format mirrors the project module, refer to the [example](#example) below for actual examples of the YAML definitions.

### Factory-wide project defaults, merges, optionals

In addition to the YAML-based project configurations, the factory accepts three additional sets of inputs via Terraform variables:

- the `data_defaults` variable allows defining defaults for specific project attributes, which are only used if the attributes are not passed in via YAML
- the `data_overrides` variable works similarly to defaults, but the values specified here take precedence over those in YAML files
- the `data_merges` variable allows specifying additional values for map or set based variables, which are merged with the data coming from YAML

Some examples on where to use each of the three sets are [provided below](#example).

### Projects defined via the `projects` variable

Projects passed in via the `projects` variable go through the same defaults, overrides and merges as YAML-defined projects. If the same key is used in both, the YAML definition wins. Project templates and exclusions only apply to YAML-defined projects.

Attributes left unset (`null`) in the variable get their value from `data_defaults`. To create a project without the default prefix, set `prefix` to an empty string in the variable, or to `null` in YAML.

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  data_defaults = {
    billing_account = "012345-67890A-ABCDEF"
    labels          = { environment = "test" }
    locations       = { storage = "eu" }
    parent          = "folders/1234567890"
    prefix          = "foo"
  }
  data_merges = {
    services = ["logging.googleapis.com"]
  }
  factories_config = {
    basepath = "data"
  }
  projects = {
    hcl-app-0 = {
      cloud_armor_tier = "CA_STANDARD"
      deletion_policy  = "PREVENT"
      services         = ["compute.googleapis.com"]
      tags = {
        environment = {
          values = { test = {} }
        }
      }
    }
  }
}
# tftest inventory=projects-variable.yaml
```

### Project templates

Project templates are project definitions that can be "inherited" and extended in YAML-based project configurations. Templates are YAML files which use the same schema as a project, but which don't directly trigger project creation by themselves.

When referenced in a project configuration file, a template attributes are used as the initial project definition, over which the project's own attributes are merged. The merge is shallow, so any attribute which is defined in the project configuration will take precedence and completely override the template's own definition.

For example, declaring `iam` or `org_policies` in the template and then doing the same in the project file will result in those two attributes in the template being ignored.

The set of available templates is defined via a dedicated path in the `factories_config` file, and then a template can be referenced from a project definition via the `project_template` YAML attribute.

#### Context expansion for template-derived resources

Using a template makes it hard or impossible to reference project-level resources that contain the project key in the context id, as for example `$iam_principals:service_accounts/my-project/rw`. In those cases, alternate context ids are provided of the form `$iam_principals:service_accounts/_self_/rw`. Those are only available within the scope of the project itself and are currently supported for service accounts and service agents in the `$iam_principals` and `$service_account_ids` context namespaces, as well as `${projects._self_}` (or `${projects["_self_"]}`) in project-level `condition_vars`.

### Organization policies and tag bindings

Project-level organization policies and tag bindings are created after the project's own resources (services, Workload Identity pools and providers, and the other resources of the first module call), because they need the expanded context. The same is true of organization policies and tag bindings set on folders managed by the factory.

An exception that must be in place for one of those resources to be created, for example an allowed issuer in `iam.workloadIdentityPoolProviders` for the project's own providers, or the tag binding that a conditional policy matches on, cannot be introduced in the same change as the resources that need it. Organization policies can also take several minutes to become effective, so a single apply would not work even if they were created first: apply the exception first, at folder or project level, and add the resources that need it in a later change.

### Service accounts and buckets

Service accounts and GCS buckets can be managed as part of each project's YAML configuration. This allows creation of default service accounts used for GCE instances, in firewall rules, or for application-level credentials without resorting to a separate Terraform configuration.

Each service account is represented by one key and a set of optional key/value pairs in the `service_accounts` top-level YAML map, which exposes most of the variables available in the `iam-service-account` module. Most of the service accounts attributes are optional.

```yaml
service_accounts:
  be-0: {}
  fe-1:
    display_name: GCE frontend service account.
    iam_self_roles:
      - roles/storage.objectViewer
    iam_project_roles:
      $project_ids:my-host-project:
        - roles/compute.networkUser
    iam_sa_roles:
      $iam_principals:service_accounts/my-project/be-0:
        - roles/iam.serviceAccountUser
  terraform-rw: {}
```

Each bucket is represented by one key and a set of optional key/value pairs in the `buckets` top-level YAML map, which exposes most of the variables available in the `gcs` module. Bucket location, storage class and a few other attributes can be defaulted/enforced via project factory level variables.

```yaml
buckets:
  state:
    location: europe-west8
    iam:
      roles/storage.admin:
        - $iam_principals:service_accounts/my-project/terraform-rw
```

### Automation resources

Other than creating automation resources within the project via the `service_accounts` and `buckets` attributes, this module also supports management of automation resources created in a separate controlling project.

This allows granting broad roles on the project while ensuring that the automation resources used for Terraform are under a separate span of control. It also allows grouping together in a single file all resources specific to the same task, making template distribution easier.

Automation resources are defined via the `automation` attribute in project configurations, which supports:

- a mandatory `project` attribute to define the external controlling project, either explicitly or via context interpolation (e.g. `$project_ids:iac-core-0`)
- an optional `service_accounts` list where each element defines a service account in the controlling project
- an optional `bucket` which defines a bucket and/org managed folders in the controlling project; bucket names cannot use interpolation so where bucket creation is not needed, they need to be explicit

Automation service accounts inherit their controlling project as their default quota and API-enablement project; enable the APIs they call there, or use a dedicated controlling project.

#### Prefix handling

To easily distinguish automation resources in the controlling project, service account and bucket names use a prefix that embeds the "local" project name to the default prefix. Due to the difference in maximum length and name uniqueness, service accounts and buckets treat the prefix differently.

For service accounts the global prefix is ignored, and the "local" project name is used as a prefix. For example, a project defined in a `prod-app-example-0.yaml` file where the prefix is `foo` will have the `rw` automation service account resulting in the `prod-app-example-0-rw` name.

For GCS buckets the global prefix is kept to ensure name uniqueness, and the "local" project name is appended. For example, a project defined in a `prod-app-example-0.yaml` file where the prefix is `foo` will have the `tf-state` automation bucket resulting in the `foo-prod-app-example-0-tf-state` name.

This behaviour changes when bucket creation is set to `false`, which is the pattern used when GCS managed folders are used for each project automation. In these cases the prefix for the bucket is not suffixed with the local project name, to make it possible to refer to the pre-existing bucket.

The difference in the two behaviours is shown in the snippets below.

```yaml
# file/project name: prod-example-app-0
# prefix via factory defaults: foo

automation:
  project: $project_ids:iac-core-0
  bucket:
    name: tf-state

# bucket is created, name is foo-prod-example-app-0-tf-state
```

```yaml
# file/project name: prod-example-app-0
# prefix via factory defaults: foo
# pre-existing bucket: foo-prod-iac-core-0-shared-tf-state

automation:
  project: $project_ids:iac-core-0
  bucket:
    name: prod-iac-core-0-shared-tf-state
    create: false
    managed_folders:
      prod-example-app-0: {}

# managed folder prod-example-app-0 is created
# in bucket foo-prod-iac-core-0-shared-tf-state
```

#### Complete automation example

```yaml
# file name: prod-app-example-0
# prefix via factory defaults: foo
# project id: foo-prod-app-example-0
billing_account: 012345-67890A-BCDEF0
parent: folders/12345678
services:
  - compute.googleapis.com
  - stackdriver.googleapis.com
iam:
  roles/owner:
    - $iam_principals:service_accounts/iac-core-0/rw
  roles/viewer:
    - $iam_principals:service_accounts/iac-core-0/ro
automation:
  project: $project_ids:iac-core-0
  service_accounts:
    # sa name: prod-app-example-0-rw
    rw:
      description: Read/write automation sa for app example 0.
    # sa name: prod-app-example-0-ro
    ro:
      description: Read-only automation sa for app example 0.
  bucket:
    # bucket name: foo-prod-app-example-0-tf-state
    iam:
      roles/storage.objectCreator:
        - $iam_principals:service_accounts/iac-core-0/rw
      roles/storage.objectViewer:
        - $iam_principals:service_accounts/iac-core-0/rw
        - $iam_principals:service_accounts/iac-core-0/ro
        - group:devops@example.org
```

## Billing budgets

The billing budgets factory integrates the `[`billing-account`](../billing-account/) module functionality, and adds support for easy referencing budgets in project files.

To enable support for billing budgets, set the billing account id, optional notification channels, and the data folder for budgets in the `factories_config.budgets` variable, then create billing budgets using YAML definitions following the format described in the `billing-account` module.

Once budgets are defined, they can be referenced in a project file using their file name:

```yaml
billing_account: 012345-67890A-BCDEF0
labels:
 app: app-1
 team: foo
parent: folders/12345678
services:
  - container.googleapis.com
  - storage.googleapis.com
billing_budgets:
  - test-100
```

A simple billing budget example is show in the [example](#example) below.

## Context-based interpolation

Interpolation allow referring to resources which are either created at runtime, or externally managed via short aliases.

This feature has two main benefits:

- being able to refer to resource ids which cannot be known before creation, for example project automation service accounts in IAM bindings
- making YAML configuration files more easily readable and portable, by using mnemonic keys which are not specific to an organization or project

One example of both types of contexts is in this project snippet. The automation service account is used in IAM bindings via its key, while the parent folder is set by referring to its path in the hierarchy factory.

```yaml
# file name: my-project
parent: $folder_ids:teams/team-a
iam:
  "roles/owner":
    - $iam_principals:service_accounts/my-project/rw
automation:
  project: $project_ids:ta-app0-0
  service_accounts:
    rw:
      description: Read/write automation sa for team a app 0.
  buckets:
    state:
      iam:
        roles/storage.objectCreator:
          - $iam_principals:service_accounts/my-project/rw
```

Interpolations leverage contexts from two separate sources: resources managed by the project factory (folders, service accounts, etc.), and user-defined resource ids passed in via the `context` variable.

Context replacements use the `$` prefix and are accessible via namespaces that match the attributes in the context variable.

Context variables are accessed by keys that match the YAML file name for resources declared in individual files (projects, folders, custom roles, etc.), or the key in the YAML map where the resource is declared for other resources (service accounts, buckets, etc.).

Assuming keys of the form `my_folder`, `my_project`, `my_sa`, etc. this is an example of referencing the actual IDs via interpolation in YAML files.

- `$custom_roles:my_role`
- `$folder_ids:my_folder`
- `$iam_principals:my_principal`
- `$iam_principals:service_accounts/my_project/my_sa`
- `$iam_principals:service_agents/_self_/my_api` *only resolves for agents whose API is enabled in the project*
- `$iam_principals:service_agents/my_project/my_api` *only resolves for agents whose API is enabled in the target project*
- `$iam_principalsets:service_accounts/all`
- `$kms_keys:my_key`
- `$log_buckets:my_project/my_bucket`
- `$locations:my_location`
- `$notification_channels:my_channel`
- `$project_ids:my_project`
- `$service_account_ids:my_project/my_sa`
- `$service_account_ids:my_project/automation/my_sa`
- `$service_agents:compute`
- `$storage_buckets:my_project/my_bucket`
- `$tag_keys:my_key` *static context*
- `$tag_keys:my_project/my_key` *project-level tag keys*
- `$tag_values:my_key/my_value` *static context*
- `$tag_values:my_project/my_key/my_value` *project-level tag values*
- `$vpc_host_projects:my_project`
- `$vpc_sc_perimeters:my_perimeter`

Internally created resources are mapped to context namespaces, and use specific prefixes to express the relationship with their container folder/project where necessary, as shown in the following examples.

### Folder context ids

Folders ids use the `$folder_ids` namespace, with ids derived from the full filesystem path to express the hierarchy.

As an example, the id of the folder defined in `folders/networking/prod/.config.yaml` file will be accessible via `$folder_ids:networking/prod`.

### Project context ids

Project ids use the `$project_ids:` namespace, keyed by the YAML filename stem (dirname is stripped) for projects defined under both `var.factories_config.paths.projects` and `var.factories_config.paths.folders`. Project filenames must therefore be unique across both trees.

As an example, the id of the project defined in `projects/team-0/app-0-0.yaml` is accessible via `$project_ids:app-0-0`, and the id of the project defined in `folders/shared/iac-core-0.yaml` is accessible via `$project_ids:iac-core-0`.

### Service account context ids

Service accounts use the `$iam_principals:` namespace, with ids that allow referring to their parent project. As an example, the `rw` service account defined in the `projects/team-0/app-0-0.yaml` file will be accessible via `$iam_principals:service_accounts/app-0-0/rw`.

```yaml
iam_by_principals:
  $iam_principals:service_accounts/app-0-0/rw:
    - roles/viewer
```

Service accounts defined in the `automation` block will have an `automation` prefix prepended to their context id.

```yaml
automation:
  project: $project_ids:prod-iac-core-0
  bucket:
    name: tf-state
  service_accounts:
    ro: {}
    rw:
      iam_sa_roles:
        $service_account_ids:dev-app0-be-0/automation/ro:
          - roles.iam.serviceAccountTokenCreator
```

The only exception is when setting IAM binding for a service account on a different service account via the `iam_sa_roles` attribute, which interpolates using the `$service_account_ids` namespace. As an example, granting a role to the `rw` service account above on the `ro` service account in the same project will use `$service_account_ids:app-0-0/ro`.

```yaml
service_accounts:
  ro: {}
  rw:
    iam_sa_roles:
      $service_account_ids:app-0-0/ro:
        - roles/iam.serviceAccountTokenCreator
```

### Log bucket context ids

Log buckets use the `$log_buckets:` namespace, with ids that allow referring to their parent project. As an example, the `audit-logs` log bucket defined in the `projects/team-0/log-0.yaml` file will be accessible via `$log_buckets:log-0/audit-logs`.

```yaml
# sink defined at the organization level
logging_sinks:
  audit-logs:
    destination: $log_buckets:log-0/audit-logs
```

### Other context ids

Other context ids simply match whatever was passed in via the `var.contexts` variable. The following is a short example.

```hcl
context = {
  custom_roles = {
    myrole = "organizations/1234567890/roles/myRoleOne"
  }
  folder_ids = {
    "test/prod" = "folders/1234567890"
  }
  iam_principals = {
    mysa = "serviceAccount:test@test-project.iam.gserviceaccount.com"
  }
  project_ids = {
    vpc-host = "test-vpc-host"
  }
  tag_values = {
    "test/one" = "tagValues/1234567890"
  }
  vpc_sc_perimeters = {
    default = "accessPolicies/888933661165/servicePerimeters/default"
  }
}
# tftest: skip
```

```yaml
parent: $folder_ids/test/prod
iam:
  $custom_roles:myrole:
    - $iam_principals:mygroup
shared_vpc_service_config:
  host_project: $project_ids:vpc-host
tag_bindings:
  foo: $tag_values:test/one
vpc_sc:
  perimeter_name: $vpc_sc_perimeters:default
```

### IAM condition variables

Conditions in folder- and project-level IAM, PAM entitlements, and organization policies (including `allow.values`, `deny.values`, `condition.*`, and `parameters`) are rendered via `templatestring`, using the variables passed in `context.condition_vars` merged with these factory-managed maps:

- `folder_ids`: folder ids keyed by folder path, e.g. `${folder_ids["teams/team-a"]}`
- `projects`: project ids keyed by project file name, e.g. `${projects["app-0-0"]}`. Within project-level conditions, the reserved `_self_` key resolves to the current project id (`${projects._self_}` or `${projects["_self_"]}`), which is useful in project templates
- `tag_keys`: tag key ids from `context.tag_keys` and project-level tag keys keyed by `project/key`, e.g. `${tag_keys["app-0-0/environment"]}`
- `tag_values`: tag value ids from `context.tag_values` and project-level tag values keyed by `project/key/value`, e.g. `${tag_values["app-0-0/environment/dev"]}`

```yaml
iam_bindings:
  dev-only:
    role: roles/viewer
    members:
      - $iam_principals:mygroup
    condition:
      title: dev-only
      expression: >-
        resource.matchTagId(
          '${tag_keys["app-0-0/environment"]}',
          '${tag_values["app-0-0/environment/dev"]}'
        )
```

## Service agent grants outside the project

The `service_agents_project_bindings` and `service_agents_folder_bindings` project attributes grant a project's own service agents roles on projects and folders the project does not own. Their `service` attribute takes a service agent name or alias, while target and role are resolved through context.

Where both the granting project and the target are managed by the same factory, using `iam_by_principals` in combination with the `$service_agents` context is the preferred way of accomplishing the same, as it defines IAM grants in the context of the resource they apply to instead of the other way round.

Reach for the service agent grants attributes when the target lives outside the factory, for example a folder or a project owned by a preceding stage. Service agents are defined here and are not known on the resource side, so granting from this end avoids shuffling static values around between stages, in the form of fully qualified service agent emails.

## Model Armor floor settings and templates

Folders and projects support the `model_armor_floor_setting` attribute, which is passed through to the `model_armor_floor_setting` variable of the [folder](../folder/) and [project](../project/) modules. Integrated services (`ai_platform`, `google_mcp_server`) are only supported on projects, so they are only accepted in project files. A folder floor setting also applies to the projects under it.

The floor setting is a singleton: removing the attribute does not reset it in GCP. The identity running the factory needs the Model Armor floor settings admin role (`roles/modelarmor.floorSettingsAdmin`) on the folder or project.

Projects also support the `model_armor_templates` attribute, which is passed through to the `model_armor_templates` variable of the [project](../project/) module. The identity running the factory needs the Model Armor admin role (`roles/modelarmor.admin`) on the project to manage templates. Template ids are returned by the `model_armor_templates` output, keyed by `<project>/<template>`.

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  data_defaults = {
    billing_account = "012345-67890A-ABCDEF"
    locations = {
      storage = "eu"
    }
    prefix = "foo"
  }
  factories_config = {
    basepath = "data"
  }
}
# tftest files=ma-0,ma-1 inventory=model-armor.yaml
```

```yaml
parent: folders/1234567890
name: AI workloads
model_armor_floor_setting:
  filters:
    malicious_uris: true
    pi_and_jailbreak:
      confidence_level: MEDIUM_AND_ABOVE
    rai:
      DANGEROUS: MEDIUM_AND_ABOVE
      HARASSMENT: HIGH
    sdp:
      basic: true
# tftest-file id=ma-0 path=data/folders/ai/.config.yaml schema=folder.schema.json
```

```yaml
parent: $folder_ids:ai
services:
  - modelarmor.googleapis.com
model_armor_floor_setting:
  multi_language_detection: true
  filters:
    pi_and_jailbreak:
      confidence_level: HIGH
  integrated_services:
    ai_platform:
      mode: inspect_and_block
      cloud_logging: true
model_armor_templates:
  default:
    location: europe-west4
    filters:
      malicious_uris: true
      pi_and_jailbreak: {}
    metadata:
      data_residency_compliant: true
      enforcement_type: INSPECT_AND_BLOCK
# tftest-file id=ma-1 path=data/projects/ai-app-0.yaml schema=project.schema.json
```

## Security Command Center

Folders and projects support both inline `scc_mute_configs` and `scc_sha_custom_modules` maps as well as their corresponding `factories_config` paths, passed through to the [folder](../folder/) and [project](../project/) modules. Both support regional `location` values (resolved via `context.locations`, defaulting to `global`) and `templatestring` interpolation via `context.condition_vars`. Mute configurations run in Pass 2 so expanded `condition_vars` (such as `projects` and `folder_ids`) are available in `filter`.

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  context = {
    condition_vars = {
      organization = {
        id = "1234567890"
      }
    }
    locations = {
      scc = "eu"
    }
  }
  data_defaults = {
    billing_account = "012345-67890A-ABCDEF"
    locations = {
      storage = "eu"
    }
    prefix = "foo"
  }
  factories_config = {
    basepath = "data"
  }
}
# tftest files=scc-0,scc-1,scc-2,scc-3 inventory=scc.yaml
```

```yaml
parent: folders/1234567890
name: Security workloads
factories_config:
  scc_mute_configs: factories/scc-mute-configs
  scc_sha_custom_modules: factories/scc-sha-custom-modules
scc_mute_configs:
  mute-folder-inline:
    description: Mute folder findings inline
    filter: resource.parent="organizations/${organization.id}"
    location: $locations:scc
scc_sha_custom_modules:
  folderInlineModule:
    description: Folder inline SHA custom module
    location: $locations:scc
    predicate:
      expression: resource.name.startsWith("organizations/${organization.id}")
    recommendation: Fix folder finding
    resource_selector:
      resource_types:
        - cloudkms.googleapis.com/CryptoKey
    severity: MEDIUM
# tftest-file id=scc-0 path=data/folders/sec/.config.yaml schema=folder.schema.json
```

```yaml
parent: $folder_ids:sec
factories_config:
  scc_mute_configs: factories/scc-mute-configs
  scc_sha_custom_modules: factories/scc-sha-custom-modules
scc_mute_configs:
  mute-project-inline:
    description: Mute project findings inline
    filter: resource.project_display_name="${projects["sec-app-0"]}"
    location: $locations:scc
scc_sha_custom_modules:
  projectInlineModule:
    description: Project inline SHA custom module
    location: $locations:scc
    predicate:
      expression: resource.name.startsWith("organizations/${organization.id}")
    recommendation: Fix project finding
    resource_selector:
      resource_types:
        - cloudkms.googleapis.com/CryptoKey
    severity: HIGH
# tftest-file id=scc-1 path=data/projects/sec-app-0.yaml schema=project.schema.json
```

```yaml
mute-factory:
  description: Mute findings from factory
  filter: severity="LOW"
  location: $locations:scc
  type: STATIC
# tftest-file id=scc-2 path=data/factories/scc-mute-configs/mute-factory.yaml
```

```yaml
factoryCustomModule:
  description: Factory SHA custom module
  location: $locations:scc
  predicate:
    expression: resource.rotationPeriod > duration("2592000s")
  recommendation: Set key rotation period
  resource_selector:
    resource_types:
      - cloudkms.googleapis.com/CryptoKey
  severity: MEDIUM
# tftest-file id=scc-3 path=data/factories/scc-sha-custom-modules/factoryCustomModule.yaml
```

## Snapshot settings

Projects can set the default compute snapshot storage location via `snapshot_settings`, either in YAML files or through the `projects` variable. Omitting `location` defaults `policy` to `LOCAL_REGION`, while setting `location` selects `SPECIFIC_LOCATIONS` and accepts `$locations:` context references. The project must have the Compute Engine API enabled, and removing `snapshot_settings` only removes the resource from state and does not reset snapshot settings in GCP.

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  context = {
    locations = {
      default = "europe-west8"
    }
  }
  data_defaults = {
    billing_account = "012345-67890A-ABCDEF"
    locations = {
      storage = "eu"
    }
    parent = "folders/1234567890"
    prefix = "foo"
  }
  factories_config = {
    basepath = "data"
  }
  projects = {
    snap-2 = {
      services = ["compute.googleapis.com"]
      snapshot_settings = {
        policy = "NEAREST_MULTI_REGION"
      }
    }
  }
}
# tftest files=snap-0,snap-1 inventory=snapshot-settings.yaml
```

```yaml
services:
  - compute.googleapis.com
snapshot_settings:
  location: $locations:default
# tftest-file id=snap-0 path=data/projects/snap-0.yaml schema=project.schema.json
```

```yaml
services:
  - compute.googleapis.com
snapshot_settings: {}
# tftest-file id=snap-1 path=data/projects/snap-1.yaml schema=project.schema.json
```

## Example

This show a module invocation using all optional features:

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  context = {
    folder_ids = {
      default = "folders/5678901234"
      teams   = "folders/5678901234"
    }
    kms_keys = {
      compute-prod-ew1 = "projects/kms-central-prj/locations/europe-west1/keyRings/my-keyring/cryptoKeys/ew1-compute"
    }
    iam_principals = {
      gcp-devops = "group:gcp-devops@example.org"
    }
    project_ids = {
      feeds-project = "my-cai-feeds-project"
    }
    pubsub_topics = {
      feeds-topic = "projects/my-cai-feeds-project/topics/feed"
    }
    security_policies = {
      teams-baseline = "locations/global/securityPolicies/1234567890"
    }
    storage_buckets = {
      log-bucket           = "log-bucket"
      gcs-audit-log-bucket = "gcs-logging-bucket"
    }
    log_buckets = {
      audit-log-bucket = "projects/my-gcp-project-123456/locations/global/buckets/logging-bucket"
    }
    tag_values = {
      "context/gke"                = "tagValues/654321"
      "org-policies/drs-allow-all" = "tagValues/123456"
    }
    vpc_host_projects = {
      dev-spoke-0 = "test-pf-dev-net-spoke-0"
    }
  }
  # use a default billing account if none is specified via yaml
  data_defaults = {
    billing_account = var.billing_account_id
    locations = {
      bigquery = "EU"
      storage  = "EU"
    }
  }
  # make sure the environment label and stackdriver service are always added
  data_merges = {
    labels = {
      environment = "test"
    }
    services = [
      "stackdriver.googleapis.com"
    ]
  }
  # always use this contacts and prefix, regardless of what is in the yaml file
  data_overrides = {
    contacts = {
      "admin@example.org" = ["ALL"]
    }
    prefix = "test-pf"
  }
  # location where the yaml files are read from
  factories_config = {
    basepath = "data"
    budgets = {
      billing_account = var.billing_account_id
    }
    exclusions = {
      projects = ["staging/"]
    }
  }
  notification_channels = {
    billing-default = {
      project_id = "foo-billing-audit"
      type       = "email"
      labels = {
        email_address = "gcp-billing-admins@example.org"
      }
    }
  }
}
# tftest files=t0,0,1,2,2.1,2.2,2.3,2.4,3,4,5,6,7,8,9,10,99 inventory=example.yaml
```

A project template for GKE projects:

```yaml
services:
  - compute.googleapis.com
  - container.googleapis.com
  - storage.googleapis.com
service_encryption_key_ids:
  storage.googleapis.com:
    - projects/kms-central-prj/locations/europe-west3/keyRings/my-keyring/cryptoKeys/europe3-gce
  compute.googleapis.com:
    - $kms_keys:compute-prod-ew1
tag_bindings:
  context: $tag_values:context/gke
# tftest-file id=t0 path=data/project-templates/container/base.yaml schema=project.schema.json
```

A simple hierarchy of folders:

```yaml
name: Team A
# implicit parent definition via 'default' key
iam:
  roles/viewer:
    - group:team-a-admins@example.org
    - $iam_principals:gcp-devops
data_access_logs:
  storage.googleapis.com:
    DATA_READ:
      exempted_members:
        - $iam_principals:gcp-devops
# tftest-file id=0 path=data/folders/team-a/.config.yaml schema=folder.schema.json
```

```yaml
name: Team B
# explicit parent definition via key
parent: $folder_ids:teams
# hierarchical firewall and Cloud Armor policies managed elsewhere
firewall_policy:
  name: teams-baseline
  policy: folders/1234567890/firewallPolicies/teams-baseline
cloud_armor_policy:
  policy_id: $security_policies:teams-baseline
  excluded_projects:
    - projects/1234567890
# tftest-file id=1 path=data/folders/team-b/.config.yaml schema=folder.schema.json
```

```yaml
name: Team C
# explicit parent definition via folder id
parent: folders/5678901234
# tftest-file id=2 path=data/folders/team-c/.config.yaml schema=folder.schema.json
```

```yaml
name: Apps
# tftest-file id=2.1 path=data/folders/team-c/apps/.config.yaml schema=folder.schema.json
```

```yaml
name: Test
# tftest-file id=2.2 path=data/folders/team-c/apps/test/.config.yaml schema=folder.schema.json
```

```yaml
name: App X
asset_feeds:
  compute-instances:
    billing_project: $project_ids:feeds-project
    feed_output_config:
      pubsub_destination:
        topic: $pubsub_topics:feeds-topic
    content_type: RESOURCE
    asset_types:
      - compute.googleapis.com/Instance
# tftest-file id=2.3 path=data/folders/team-c/apps/test/app-x/.config.yaml schema=folder.schema.json
```

To setup logging for a given folder:
```yaml
name: Team D
logging:
  storage_location: europe-west1
  sinks:
    audit_gcs_logs:
      destination: $storage_buckets:gcs-audit-log-bucket # Using a GCS storage bucket
      type: storage
      filter: |
        log_id("cloudaudit.googleapis.com/activity") OR
        log_id("cloudaudit.googleapis.com/system_event") OR
        log_id("cloudaudit.googleapis.com/policy") OR
        log_id("cloudaudit.googleapis.com/access_transparency")
    audit_log_bucket_logs:
      destination: $log_buckets:audit-log-bucket # Using a logging bucket
      type: logging
      filter: |
        log_id("cloudaudit.googleapis.com/activity") OR
        log_id("cloudaudit.googleapis.com/system_event") OR
        log_id("cloudaudit.googleapis.com/policy") OR
        log_id("cloudaudit.googleapis.com/access_transparency")
# tftest-file id=2.4 path=data/folders/team-d/.config.yaml schema=folder.schema.json
```

```yaml
name: App 0
factories_config:
  org_policies: ./data/factories/org-policies
pam_entitlements:
  app-0-admins:
    max_request_duration: 3600s
    manual_approvals:
      require_approver_justification: true
      steps:
        - approvers:
          - group:app-0-admins@example.org
    eligible_users:
      - group:app-a-ops@example.org
    privileged_access:
      - role: roles/writer

# tftest-file id=3 path=data/folders/team-a/app-0/.config.yaml schema=folder.schema.json
```

```yaml
name: App 0
tag_bindings:
  drs-allow-all: $tag_values:org-policies/drs-allow-all
# tftest-file id=4 path=data/folders/team-b/app-0/.config.yaml schema=folder.schema.json
```

One project defined within the folder hierarchy, using a lower level factory for org policies:

```yaml
billing_account: 012345-67890A-BCDEF0
factories_config:
  org_policies: factories/org-policies
services:
  - container.googleapis.com
  - storage.googleapis.com
org_policies:
  gcp.restrictCmekCryptoKeyProjects:
    rules:
      - allow:
          values:
            - under:${folder_ids.team-a}
workload_identity_pools:
  test-0:
    display_name: Test pool.
    providers:
      github-test:
        display_name: GitHub test provider.
        attribute_condition: attribute.repository_owner=="my_org"
        identity_provider:
          oidc:
            template: github

# tftest-file id=5 path=data/folders/teams-iac-0.yaml schema=project.schema.json
```

A project definition ignored via `factories_config.exclusions.projects`.

```yaml
billing_account: 012345-67890A-BCDEF0
services:
  - container.googleapis.com
  - storage.googleapis.com
# tftest-file id=99 path=data/projects/staging/unused-0.yaml schema=project.schema.json
```

More traditional project definitions via the project factory data:

```yaml
# inherit template attributes
project_template: container/base
# define project attributes (potentially overriding template)
billing_account: 012345-67890A-BCDEF0
labels:
 app: app-0
 team: team-a
parent: $folder_ids:team-a/app-0
cloud_armor_policy:
  policy_id: $security_policies:teams-baseline
cloud_armor_tier: CA_ENTERPRISE_PAYGO
dns_threat_detector:
  enabled: true
iam_by_principals:
  $iam_principals:service_accounts/dev-ta-app0-be/app-0-be:
    - roles/storage.objectViewer
  # alternate context lookup, mainly for project template use
  $iam_principals:service_accounts/_self_/app-0-fe:
    - roles/storage.objectViewer
iam:
  roles/cloudkms.cryptoKeyEncrypterDecrypter:
    - $service_agents:storage
service_accounts:
  app-0-be:
    display_name: "Backend instances."
    # assign roles on different projects
    iam_project_roles:
      $project_ids:dev-spoke-0:
        - roles/compute.networkUser
    # assign roles on this project projects
    iam_self_roles:
      - roles/logging.logWriter
      - roles/monitoring.metricWriter
    tag_bindings:
      context: $tag_values:context/project-factory
    # assign roles on this service account
    iam:
      roles/iam.serviceAccountUser:
        - $iam_principals:service_accounts/_self_/app-0-fe
        - $iam_principals:service_agents/_self_/compute
        - $iam_principals:service_agents/dev-tb-app0-0/storage
    iam_bindings_additive:
      test:
        role: roles/iam.serviceAccountUser
        member: group:team-a-admins@example.org
    iam_sa_roles:
      $service_account_ids:_self_/app-0-fe:
        - roles/iam.serviceAccountUser
  app-0-fe:
    display_name: "Frontend instances."
    iam_project_roles:
      $project_ids:dev-spoke-0:
        - roles/compute.networkUser
      # roles on this project can also be set here, and are merged with
      # iam_self_roles
      $project_ids:dev-ta-app0-be:
        - roles/cloudtrace.agent
        - roles/logging.logWriter
    iam_self_roles:
      - roles/logging.logWriter
      - roles/monitoring.metricWriter
shared_vpc_service_config:
  host_project: $project_ids:dev-spoke-0
  network_users:
    - $iam_principals:gcp-devops
  service_agent_iam:
    "roles/container.hostServiceAgentUser":
      - $service_agents:container-engine
    "roles/compute.networkUser":
      - $service_agents:container-engine
billing_budgets:
  - $billing_budgets:test-100
buckets:
  app-0-bucket-a:
    location: europe-west8
    iam:
      roles/storage.objectViewer:
        - $iam_principals:service_agents/_self_/compute
      roles/storage.legacyObjectReader:
        - $iam_principals:service_agents/dev-tb-app0-0/storage
    tag_bindings:
      context: $tag_values:context/gke
  app-0-bucket-b:
    location: europe-west8
    logging_config:
      log_bucket: $storage_buckets:log-bucket
      log_object_prefix: log-prefix
pam_entitlements:
  project-admins:
    max_request_duration: 3600s
    manual_approvals:
      require_approver_justification: true
      steps:
        - approvers:
          - group:team-a-admins@example
    eligible_users:
      - group:team-a-ops@example.org
    privileged_access:
      - role: roles/compute.admin
      - role: roles/bigquery.admin
services:
  - compute.googleapis.com
  - container.googleapis.com
  - pubsub.googleapis.com
  - storage.googleapis.com
datasets:
  test_0:
    friendly_name: Test Dataset
    iam:
      roles/bigquery.dataViewer:
        - $iam_principals:gcp-devops
pubsub_topics:
  app-0-topic-a:
    iam:
      roles/pubsub.subscriber:
        - group:team-a-admins@example.org
      roles/pubsub.viewer:
        - $iam_principals:service_agents/_self_/pubsub
  app-0-topic-b:
    subscriptions:
      app-0-topic-b-sub: {}
kms:
  keyrings:
    my-keyring:
      location: europe-west1
      keys:
        my-key: {}
      tag_bindings:
        context: $tag_values:context/project-factory
tags:
  my-tag-key-1:
    values:
      my-value-1:
        description: My value 1
      my-value-2:
        description: My value 3
        iam:
          roles/resourcemanager.tagUser:
            - user:user@example.com
# tftest-file id=6 path=data/projects/dev-ta-app0-be.yaml schema=project.schema.json
```

This project defines a controlling project via the `automation` attributes:

```yaml
parent: $folder_ids:team-b/app-0
services:
- run.googleapis.com
- storage.googleapis.com
iam:
  "roles/owner":
    - $iam_principals:service_accounts/dev-tb-app0-0/automation/rw
  "roles/viewer":
    - $iam_principals:service_accounts/dev-tb-app0-0/automation/ro
factories_config:
  data_catalog_taxonomy: data/taxonomies/sample.yaml
shared_vpc_host_config:
  enabled: true
service_accounts:
  vm-default:
    display_name: "VM default service account."
    iam_self_roles:
      - roles/logging.logWriter
      - roles/monitoring.metricWriter
    iam:
      roles/iam.serviceAccountTokenCreator:
        - $iam_principals:service_accounts/dev-tb-app0-0/automation/rw
    iam_project_bindings:
      cond-0:
        project_id: $project_ids:dev-tb-app0-0
        role: roles/storage.objectViewer
        condition:
          expression: resource.name.startsWith('projects/test')
          title: conditional-access
data_access_logs:
  storage.googleapis.com:
    DATA_READ:
      exempted_members:
        - $iam_principals:gcp-devops
service_agents_project_bindings:
  run-object-viewer:
    service: run
    project: $project_ids:dev-ta-app0-be
    role: roles/storage.objectViewer
automation:
  project: $project_ids:teams-iac-0
  # prefix used for automation resources can be explicitly set if needed
  # prefix: test-pf-dev-tb-0-0
  service_accounts:
    rw:
      description: Team B app 0 read/write automation sa.
      iam_sa_roles:
        $service_account_ids:dev-tb-app0-0/automation/ro:
          - roles/iam.serviceAccountTokenCreator
    ro:
      description: Team B app 0 read-only automation sa.
  bucket:
    iam:
      roles/storage.objectCreator:
        - $iam_principals:service_accounts/dev-tb-app0-0/automation/rw
      roles/storage.objectViewer:
        - $iam_principals:gcp-devops
        - group:team-b-admins@example.org
        - $iam_principals:service_accounts/dev-tb-app0-0/automation/rw
        - $iam_principals:service_accounts/dev-tb-app0-0/automation/ro
    logging_config:
      log_bucket: $storage_buckets:log-bucket
      log_object_prefix: log-prefix

# tftest-file id=7 path=data/projects/dev-tb-app0-0.yaml schema=project.schema.json
```

A billing budget:

```yaml
# billing budget test-100
display_name: 100 dollars in current spend
amount:
  units: 100
filter:
  period:
    calendar: MONTH
  resource_ancestors:
  - folders/1234567890
threshold_rules:
- percent: 0.5
- percent: 0.75
update_rules:
  default:
    disable_default_iam_recipients: true
    monitoring_notification_channels:
    - $notification_channels:billing-default
# tftest-file id=8 path=data/budgets/test-100.yaml schema=budget.schema.json
```

Granting permissions to service accounts defined in other project through interpolation:

```yaml
billing_account: 012345-67890A-BCDEF0
labels:
  app: app-0
  team: team-b
parent: $folder_ids:team-b/app-0
services:
  - container.googleapis.com
  - storage.googleapis.com
custom_roles:
  custom_role_0:
    permissions:
      - compute.instances.get
      - compute.instances.list
    title: "Custom role 0"
    description: "Custom role 0 description."
iam:
  "roles/run.admin":
    - $iam_principals:service_accounts/dev-ta-app0-be/app-0-be
  "roles/run.developer":
    - $iam_principals:service_accounts/dev-tb-app0-1/app-0-be
  "$custom_roles:custom_role_0":
    - group:team-b-admins@example.org
service_accounts:
  app-0-be:
    display_name: "Backend instances."
    iam_self_roles:
      - roles/logging.logWriter
      - roles/monitoring.metricWriter
# tftest-file id=9 path=data/projects/dev-tb-app0-1.yaml schema=project.schema.json
```

Lower-level factory example.

```yaml
compute.disableSerialPortAccess:
  rules:
  - enforce: false
# tftest-file id=10 path=data/factories/org-policies/compute.yaml
```

<!-- TFDOC OPTS files:1 -->
<!-- BEGIN TFDOC -->
## Files

| name | description | modules | resources |
|---|---|---|---|
| [aspect-types.tf](./aspect-types.tf) | Aspect types resources. | <code>dataplex-aspect-types</code> |  |
| [automation.tf](./automation.tf) | None | <code>gcs</code> · <code>iam-service-account</code> |  |
| [budgets.tf](./budgets.tf) | Billing budget factory locals. | <code>billing-account</code> |  |
| [folders.tf](./folders.tf) | Folder hierarchy factory resources. | <code>folder</code> |  |
| [main.tf](./main.tf) | Projects and billing budgets factory resources. |  | <code>terraform_data</code> |
| [outputs.tf](./outputs.tf) | Module outputs. |  |  |
| [projects-bigquery.tf](./projects-bigquery.tf) | None | <code>bigquery-dataset</code> |  |
| [projects-buckets.tf](./projects-buckets.tf) | None | <code>gcs</code> |  |
| [projects-defaults.tf](./projects-defaults.tf) | None |  |  |
| [projects-dns-armor.tf](./projects-dns-armor.tf) | None |  | <code>google_network_security_dns_threat_detector</code> |
| [projects-kms.tf](./projects-kms.tf) | None | <code>kms</code> |  |
| [projects-log-buckets.tf](./projects-log-buckets.tf) | None | <code>logging-bucket</code> |  |
| [projects-pubsub.tf](./projects-pubsub.tf) | None | <code>pubsub</code> |  |
| [projects-service-accounts.tf](./projects-service-accounts.tf) | None | <code>iam-service-account</code> |  |
| [projects.tf](./projects.tf) | None | <code>project</code> | <code>terraform_data</code> |
| [taxonomies.tf](./taxonomies.tf) | Taxonomy resources. | <code>data-catalog-policy-tag</code> |  |
| [variables-billing.tf](./variables-billing.tf) | None |  |  |
| [variables-folders.tf](./variables-folders.tf) | None |  |  |
| [variables-projects.tf](./variables-projects.tf) | None |  |  |
| [variables.tf](./variables.tf) | Module variables. |  |  |

## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [factories_config](variables.tf#L203) | Path to folder with YAML resource description data files. Exclusions match the start of file paths, relative to their containing folder. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> | ✓ |  |
| [context](variables.tf#L17) | Context-specific interpolations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [data_defaults](variables.tf#L48) | Optional default values used when corresponding project or folder data from files are missing. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [data_merges](variables.tf#L132) | Optional values that will be merged with corresponding data from files. Combines with `data_defaults`, file data, and `data_overrides`. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [data_overrides](variables.tf#L151) | Optional values that override corresponding data from files. Takes precedence over file data and `data_defaults`. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [folders](variables-folders.tf#L17) | Folders data merged with factory data. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [notification_channels](variables-billing.tf#L17) | Notification channels used by budget alerts. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |
| [projects](variables-projects.tf#L17) | Projects data merged with factory data. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [bigquery_datasets](outputs.tf#L125) | BigQuery dataset ids. |  |
| [custom_roles](outputs.tf#L132) | Custom role ids. |  |
| [folder_ids](outputs.tf#L139) | Folder ids. |  |
| [iam_principals](outputs.tf#L144) | IAM principals mappings. |  |
| [kms_keys](outputs.tf#L149) | KMS key ids. |  |
| [log_buckets](outputs.tf#L154) | Log bucket ids. |  |
| [model_armor_templates](outputs.tf#L161) | Model Armor template ids. |  |
| [project_ids](outputs.tf#L168) | Project ids. |  |
| [project_numbers](outputs.tf#L173) | Project numbers. |  |
| [projects](outputs.tf#L178) | Project attributes. |  |
| [pubsub_topics](outputs.tf#L183) | PubSub topic ids. |  |
| [service_account_emails](outputs.tf#L190) | Service account emails. |  |
| [service_account_iam_emails](outputs.tf#L197) | Service account IAM-format emails. |  |
| [service_account_ids](outputs.tf#L204) | Service account IDs. |  |
| [service_accounts](outputs.tf#L211) | Service account emails. |  |
| [service_agents](outputs.tf#L216) | Service agent emails. |  |
| [storage_buckets](outputs.tf#L227) | Bucket names. |  |
<!-- END TFDOC -->
## Tests

These tests validate fixes to the project factory.

```hcl
module "project-factory" {
  source = "./fabric/modules/project-factory"
  context = {
    condition_vars = {
      organization = {
        id = 1234567890
      }
    }
    iam_principals = {
      tag-test = "user:user1@example.com"
    }
    tag_keys = {
      "context" = "tagKeys/1234567890"
    }
    tag_values = {
      "context/project-factory" = "tagValues/1234567890"
    }
  }
  data_defaults = {
    billing_account = "012345-67890A-ABCDEF"
    locations = {
      storage = "eu"
    }
    prefix = "foo"
  }
  data_merges = {
    labels = {
      owner = "foo"
    }
    services = [
      "compute.googleapis.com"
    ]
  }
  factories_config = {
    basepath = "data"
  }
  folders = {
    folder-hcl = {
      parent = "folders/1234567890"
      name   = "Folder HCL"
      automation = {
        project = "test-0"
        prefix  = "auto-pfx"
        bucket  = {}
        service_accounts = {
          hcl-sa = {}
        }
      }
    }
  }
}

output "test_1_automation" {
  value = module.project-factory.projects["test-1"].automation
}
# tftest files=folder-0,test-0,test-1,test-2,test-3,test-4 inventory=test-1.yaml
```

```yaml
parent: folders/1234567890
name: Folder 0
automation:
  project: $project_ids:test-0
  bucket: null
  service_accounts:
    folder-sa:
      iam_folder_roles:
        $folder_ids:folder-0:
          - roles/resourcemanager.projectCreator
      iam_project_roles:
        $project_ids:test-0:
          - roles/viewer
      iam_sa_roles:
        $service_account_ids:folder-hcl/automation/hcl-sa:
          - roles/iam.serviceAccountTokenCreator
org_policies:
  compute.disableSerialPortAccess:
    rules:
      - enforce: true
        condition:
          title: org-${organization.id}
          expression: >-
            resource.matchTagId('${tag_keys["context"]}', '${tag_values["context/project-factory"]}')
  compute.trustedImageProjects:
    rules:
      - allow:
          values:
            - 'projects/${projects["test-0"]}'
# tftest-file id=folder-0 path=data/folders/folder-0/.config.yaml schema=folder.schema.json
```

```yaml
parent: folders/1234567890
# prefix from defaults (foo)
services:
  - iam.googleapis.com
  - contactcenteraiplatform.googleapis.com
  - container.googleapis.com
iam_bindings_additive:
  test_context:
    role: roles/viewer
    member: user:user1@example.com
    condition:
      title: Test context
      expression: resource.matchTag('${organization.id}/context', 'project-factory')
  test_self_project:
    role: roles/storage.objectViewer
    member: user:user1@example.com
    condition:
      title: Test self project
      expression: resource.name.startsWith('projects/_/buckets/${projects._self_}-')
tags:
  context:
    description: Test org-level tag value shadowing.
    values:
      project-factory:
        description: Test value.
        iam:
          roles/resourcemanager.tagUser:
            - $iam_principals:tag-test
            - $iam_principals:service_accounts/test-1/tag-test
service_accounts:
  tag-test:
    tag_bindings:
      project-level: $tag_values:test-0/context/project-factory
automation:
  project: test-0
  service_accounts:
    auto-tag-test:
      tag_bindings:
        project-level: $tag_values:test-0/context/project-factory
# test forwarding of the full gcs bucket attribute surface
buckets:
  attrs-test:
    autoclass: false
    default_event_based_hold: true
    enable_hierarchical_namespace: false
    public_access_prevention: enforced
    requester_pays: true
    # rpo is only accepted on dual-region buckets
    location: EU
    custom_placement_config:
      - europe-west1
      - europe-west4
    rpo: DEFAULT
    cors:
      origin:
        - https://example.com
      method:
        - GET
      response_header:
        - Content-Type
      max_age_seconds: 3600
    ip_filter:
      allow_all_service_agent_access: true
      public_network_sources:
        - 192.0.2.0/24
    notification_config:
      enabled: true
      payload_format: JSON_API_V1
      sa_email: service-1234567890@gs-project-accounts.iam.gserviceaccount.com
      topic_name: attrs-test-notifications
    website:
      main_page_suffix: index.html
      not_found_page: 404.html
# test forwarding of the full logging-bucket attribute surface
log_buckets:
  audit-logs:
    description: Test log bucket description.
    locked: false
    retention: 365
    tag_bindings:
      project-level: $tag_values:test-0/context/project-factory
    views:
      audit-view:
        description: Test log view.
        filter: 'LOG_ID("cloudaudit.googleapis.com/activity")'
        iam:
          roles/logging.viewAccessor:
            - $iam_principals:tag-test
org_policies:
  compute.disableSerialPortAccess:
    rules:
      - enforce: true
        condition:
          description: Org ${organization.id} condition
          expression: >-
            resource.matchTag('${organization.id}/context', 'project-factory')
          location: org-${organization.id}
          title: org-${organization.id}
  essentialcontacts.managed.allowedContactDomains:
    rules:
      - enforce: true
        parameters: '{"allowedDomains": ["@${organization.id}.example.com"]}'
# tftest-file id=test-0 path=data/projects/test-0.yaml
```

```yaml
parent: folders/1234567890
descriptive_name: "Test Project 1"
# null prefix
prefix: null
services:
  - iam.googleapis.com
  - contactcenteraiplatform.googleapis.com
service_accounts:
  tag-test: {}
tag_bindings:
  org-level: $tag_values:context/project-factory
  project-level: $tag_values:test-0/context/project-factory
automation:
  project: test-0
  bucket:
    prefix: bkt-pfx
  service_accounts:
    custom-sa:
      prefix: custom-pfx
# tftest-file id=test-1 path=data/projects/test-1.yaml schema=project.schema.json
```

```yaml
parent: folders/1234567890
# explicit prefix
prefix: bar
services:
  - iam.googleapis.com
  - storage.googleapis.com
automation:
  project: test-0
  bucket: null
  service_accounts:
    no-bkt-sa: {}
buckets:
  custom-pfx-bkt:
    prefix: bkt-override
service_accounts:
  # service account IAM is applied in a second pass, so bindings declared via
  # iam_bindings/iam_bindings_additive alone also need to trigger it
  bindings-only:
    iam_bindings:
      token-creator:
        role: roles/iam.serviceAccountTokenCreator
        members:
          - user:user1@example.com
  bindings-additive-only:
    iam_bindings_additive:
      key-admin:
        role: roles/iam.serviceAccountKeyAdmin
        member: user:user1@example.com
      # cross-service account reference, only resolvable in the second pass
      token-creator:
        role: roles/iam.serviceAccountTokenCreator
        member: $iam_principals:service_accounts/_self_/bindings-only
# tftest-file id=test-2 path=data/projects/test-2.yaml schema=project.schema.json
```

```yaml
parent: folders/1234567890
# partial universe object, omitted attributes use defaults
universe:
  prefix: tpc
  unavailable_services:
    - container.googleapis.com
# tftest-file id=test-3 path=data/projects/test-3.yaml schema=project.schema.json
```

```yaml
parent: folders/1234567890
# partial project reuse attributes, services_enabled uses default
project_reuse:
  use_data_source: false
  attributes:
    name: foo-test-4
    number: 1234567890
# tftest-file id=test-4 path=data/projects/test-4.yaml schema=project.schema.json
```
