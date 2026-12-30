# FAST Organization Setup

<!-- BEGIN TOC -->
- [Quickstart](#quickstart)
  - [Prerequisites](#prerequisites)
  - [Select/configure a factory dataset](#selectconfigure-a-factory-dataset)
  - [Configure defaults](#configure-defaults)
  - [Initial user permissions](#initial-user-permissions)
  - [First apply cycle](#first-apply-cycle)
    - [Default project](#default-project)
    - [Importing org policies](#importing-org-policies)
    - [Importing custom roles and essential contacts](#importing-custom-roles-and-essential-contacts)
    - [Importing existing organization level IAM bindings](#importing-existing-organization-level-iam-bindings)
    - [Local output files storage](#local-output-files-storage)
    - [Init and apply the stage](#init-and-apply-the-stage)
  - [Provider setup and final apply cycle](#provider-setup-and-final-apply-cycle)
- [Default factory datasets](#default-factory-datasets)
  - ["Classic FAST" dataset](#classic-fast-dataset)
  - ["Hardened" dataset](#hardened-dataset)
  - ["Minimal" dataset (TBD)](#minimal-dataset-tbd)
  - ["Tenants" dataset (TBD)](#tenants-dataset-tbd)
  - [Enabling Optional Features](#enabling-optional-features)
    - [SCC Custom SHA Modules](#scc-custom-sha-modules)
    - [SCC Mute Configurations](#scc-mute-configurations)
    - [Observability](#observability)
- [Detailed configuration](#detailed-configuration)
  - [Context interpolation](#context-interpolation)
  - [Factory data](#factory-data)
  - [Defaults configuration](#defaults-configuration)
  - [Billing account IAM and billing export](#billing-account-iam-and-billing-export)
    - [Context-based replacement in the billing account factory](#context-based-replacement-in-the-billing-account-factory)
  - [Organization configuration](#organization-configuration)
    - [Context-based replacement in organization factories](#context-based-replacement-in-organization-factories)
  - [Resource management hierarchy](#resource-management-hierarchy)
    - [Context-based replacement in the folders factory](#context-based-replacement-in-the-folders-factory)
  - [Project factory](#project-factory)
  - [CI/CD configuration](#cicd-configuration)
    - [Read-write and read-only impersonation](#read-write-and-read-only-impersonation)
    - [Customized IAM principal sets](#customized-iam-principal-sets)
    - [Okta](#okta)
- [Leveraging classic FAST Stages](#leveraging-classic-fast-stages)
  - [VPC Service Controls](#vpc-service-controls)
  - [Security](#security)
- [Files](#files)
- [Variables](#variables)
- [Outputs](#outputs)
<!-- END TOC -->

This stage implements a flexible approach to organization bootstrapping and resource management, that offers full customization via YAML factories.

It heavily relies on a new [project factory module](../../../modules/project-factory/) for folder and project configurations, and leverages a new approach to [context-based interpolation](../../../modules/project-factory/README.md#context-based-interpolation) that allows writing legible, portable YAML definitions.

The default set of YAML configuration files in the `datasets/classic` folder mirrors the traditional FAST layout, and implements full compatibility with existing FAST stages like VPC-SC, security, networking, etc.

The default configuration can be used as a starting point for radically different Landing Zone designs, or it can be trimmed down to the bare minimum required for a secure, organization-level configuration with a working project factory.

## Quickstart

The high-level flow for running this stage is:

- ensure all **pre-requisites** are in place, and identify at least one GCP organization admin principal (ideally a group)
- select the **factory data set** for the factories among those available (`datasets/classic`, `datasets/hardened`, etc.) or edit/create your own
- populate the **defaults file** with attributes matching your configuration (organization id, billing account, etc.)
- assign a set of **initial IAM roles** to the admin principal
- run a **first init/apply cycle** using user credentials
- copy the generated provider file, **migrate state**, then run a second init/apply cycle using service account impersonated credentials

### Prerequisites

This stage only requires minimal prerequisites:

- one organization
- credentials with admin access to the organization and one billing account

The organization ideally needs to be empty. If pre-existing resources are present some care needs to be put into preserving their existing IAM and org policies. Ideally, move legacy projects to a dedicated folder where the current org-level configuration can be replicated.

Billing admin permissions are ideally available on either an org-contained billing account or an external one. If those are unavailable, the YAML configuration files need to be updated to remove billing IAM bindings, and those need to be assigned via an external flow. Refer to the [billing section](#billing-account-iam-and-billing-export) for more details or non-standard configurations.

The admin principal is typically a group that includes the user running the first apply, but any kind of principal is supported. More principals (network admins, security admins, etc.) are present in some of the [default factories datasets](#default-factory-datasets), and others can be added if needed by editing the YAML configuration files.

When `auto_create_network` is `false` (the project-factory default), Terraform's `google_project` resource unconditionally enables `compute.googleapis.com` and tries to delete the `default` network during project creation—even if `constraints/compute.skipDefaultNetworkCreation` is already enforced—with only a single 15-second retry on `403`. If Compute Engine API activation takes longer than that on a fresh project, `google_project` fails and gets tainted (so a retry attempts destroy and recreate with a `409` conflict; recover with `gcloud projects undelete` and `terraform import`). If your organization already enforces `constraints/compute.skipDefaultNetworkCreation` before running this stage, set `projects.defaults.auto_create_network: true` in `defaults.yaml` to skip that Compute Engine API call and avoid the race.

### Select/configure a factory dataset

The `factories_config` variable configures the location for the dataset, and the individual factories within it. Its default values point to the classic FAST compatible fileset in the `datasets/classic` folder.

If this configuration matches requirements, no changes are necessary at this stage. To select a different setup create a `tfvars` file and set paths to the desired data folder, like shown in the example below. The different configurations produced by each fileset are described [later in this document](#default-factory-datasets).

This is how you would use a different dataset.

```bash
# create a file named 0-org-setup.auto.tfvars containing the following
# and replace paths by pointing them to the desired data folder
factories_config = {
  dataset = "datasets/hardened"
}
```

While changing the paths used by the inner factories, or disabling some of them by pointing to a non-existent path, is done via the `paths` attribute (which can of course be combined with `dataset`).

```bash
factories_config = {
  # optional
  # dataset = "datasets/hardened"
  # optional
  paths = {
    # absolute paths ignore the dataset base path
    billing_accounts = "/mydata/foo/billing-accounts"
    # relative paths are resolved against the dataset base path
    cicd_workflows   = "cicd.yaml"
    # and if the path does not exist this specific factory is skipped
    vpcs             = "/tmp/fake/vpcs"
  }
}
```

### Configure defaults

Configurations defaults are stored in the `defaults.yaml` file in the dataset selected above. Before starting, edit the following attributes in the file to match your configuration.

The standard datasets use the `gcp-organization-admins` alias to assign administrator roles. The alias is expanded via the `context.iam_principals` attribute in the default file, which should be set to a valid group. Also make sure that the user running the initial apply is a member. The same alias is used in `context.email_addresses` for the organization's essential contacts, and should be set to an address in the organization's domain to comply with the `essentialcontacts.allowedContactDomains` org policy.

```yaml
global:
  # gcloud beta billing accounts list
  billing_account: 123456-123456-123456
  organization:
    # gcloud organizations list
    domain: example.org
    id: 1234567890
    customer_id: ABC0123CDE
projects:
  defaults:
    # define a unique prefix with a maximum of 9 characters
    prefix: foo-1
    locations:
      bigquery: $locations:primary
      logging: $locations:primary
      storage: $locations:primary
context:
  email_addresses:
    # use an address in your organization's domain
    gcp-organization-admins: gcp-organization-admins@example.org
  iam_principals:
    # make sure the user running apply is a member of this group
    gcp-organization-admins: group:gcp-organization-admins@example.org
  locations:
    primary: europe-west1
```

A more detailed example containing a few other attributes that can be set in the file is in a [later section](#defaults-configuration) in this document.

### Initial user permissions

Like in classic FAST, the user running the first apply cycle needs specific permissions on the organization and billing account. Copy the following snippet, edit it to match your organization/billing account ids, then run each command.

To quickly self-grant the above roles, run the following code snippet as the initial Organization Admin. The best approach is to use the same group used for organization admins above.

```bash
export FAST_PRINCIPAL="group:gcp-organization-admins@example.org"

# find your organization and export its id in the FAST_ORG variable
gcloud organizations list
export FAST_ORG_ID=123456

# set needed roles (billing role only needed for organization-owned account)
export FAST_ROLES="\
  roles/billing.admin \
  roles/logging.admin \
  roles/iam.organizationRoleAdmin \
  roles/orgpolicy.policyAdmin \
  roles/resourcemanager.folderAdmin \
  roles/resourcemanager.organizationAdmin \
  roles/resourcemanager.projectCreator \
  roles/resourcemanager.tagAdmin \
  roles/owner"

for role in $FAST_ROLES; do
  gcloud organizations add-iam-policy-binding $FAST_ORG_ID \
    --member $FAST_PRINCIPAL --role $role --condition None
done
```

If you are using an externally managed billing account, make sure user has Billing Admin role assigned on the account.

### First apply cycle

#### Default project

If the user applying this stage is starting new on GCP without any pre-existing project configured as default in `gcloud`, org policy creation will fail as the platform will be unable to track API usage quota. In those cases, manually create a temporary project, then enable the services need to bootstrap, and configure the project as default in `gcloud`. Once the first apply has run successfully, the `gcloud` default should be reset to the `iac-0` project, and the temporary one can be deleted.

Create the project via the cloud console, which ensures a unique id is chosen and allows associating a billing account. **Make sure the project is linked to a billing account**, as some APIs (like Logging) require it to be enabled for quota tracking. Once the project has been created, copy its project id (not the name) and use it in the commands below.

```bash
gcloud config set project [project id]
gcloud services enable \
  bigquery.googleapis.com cloudbilling.googleapis.com cloudresourcemanager.googleapis.com \
  essentialcontacts.googleapis.com iam.googleapis.com logging.googleapis.com \
  orgpolicy.googleapis.com serviceusage.googleapis.com
```

#### Importing org policies

If your dataset includes org policies which are already set in the organization, the first apply will fail with a `409 Conflict` error. In this case, you must either comment them out in the relevant YAML files or configure this stage to import them. To figure out which policies are set, run `gcloud org-policies list --organization [your org id]`, then set the `org_policies_imports` variable in your tfvars file. The following is an example.

```bash
gcloud org-policies list --organization 1234567890
CONSTRAINT                                       LIST_POLICY  BOOLEAN_POLICY
iam.allowedPolicyMemberDomains                   SET          -
compute.disableSerialPortAccess                  -            SET
```

```tfvars
# create or edit the 0-org-setup.auto.tfvars file
# do NOT include the 'constraints/' prefix, use the names matching the YAML files
org_policies_imports = [
  "compute.restrictProtocolForwardingCreationForTypes",
  "essentialcontacts.allowedContactDomains",
  "iam.allowedPolicyMemberDomains",
  "iam.automaticIamGrantsForDefaultServiceAccounts",
  "iam.disableServiceAccountKeyCreation",
  "iam.disableServiceAccountKeyUpload",
  "storage.uniformBucketLevelAccess"
]
```

Once org policies have been imported, the variable definition can be removed from the tfvars file.

#### Importing custom roles and essential contacts

Brownfield organizations may also have pre-existing organization-level custom roles or essential contacts defined in your dataset. Use `custom_roles_imports` and `contacts_imports` in your tfvars file to import them on the first apply:

- `custom_roles_imports` maps each custom role key (the YAML filename without `.yaml`) to its GCP role ID (`name` in the YAML file, listed via `gcloud iam roles list --organization 1234567890`).
- `contacts_imports` maps each contact key from `organization/.config.yaml` (for example `$email_addresses:gcp-organization-admins`) to its server-assigned numeric contact ID (the last segment of `name` in `gcloud essential-contacts list --organization 1234567890`).

```tfvars
custom_roles_imports = {
  network_firewall_policies_admin = "networkFirewallPoliciesAdmin"
}

contacts_imports = {
  "$email_addresses:gcp-organization-admins" = "1234567890123456"
}
```

Once imported, both variable definitions can be removed from the tfvars file.

#### Importing existing organization level IAM bindings

For brownfield implementations you may need to import existing organization IAM policies. These snippets can help you add existing settings into the YAML file.

Scripts below require [yq](https://github.com/mikefarah/yq/) in at least version 4. It was tested using yq `v4.47.2`. Conditional bindings and `deleted:` principals are skipped: conditional bindings need to be added by hand via `iam_bindings` or `iam_by_principals_conditional`.

To create the `iam:` part of the `organization/.config.yaml` file, you can use the following snippet:

```shell
gcloud <resource> get-iam-policy <resource name> | yq '
.bindings | map(select(.condition == null) | {"key": .role, "value": .members | map(select(. != "deleted:*"))}) |
map(select(.value | length > 0)) | from_entries
'
```

To create the `iam_by_principals:` part of the factory YAML file, you can use the following snippet:

```shell
gcloud <resource> get-iam-policy <resource name> |  yq '
[.bindings | .[] | select(.condition == null) | .members[] as $member | { "member": $member, "role": .role}] |
map(select(.member != "deleted:*")) | group_by(.member) | sort_by(.[0].member) | .[] | { .[0].member: map(.role)}
'
```

#### Local output files storage

Like any other FAST stage, this stage creates output files that contain information about the resources it manages, or provide initial provider and backend configuration for the following stages.

These files are persisted on a dedicated outputs bucket (which serves as a shared source for CI/CD pipelines and preserves outputs if they are not checked into a repository), and the built-in datasets also persist them to a local path (`~/fast-config/fast-test-00`) by default. Local persistence is very useful during the initial deployment, as it allows rapid apply iteration cycles between stages, and provides an easy way to check or derive resource ids.

Update the `output_files.local_path` attribute in your `defaults.yaml` file to a filesystem path dedicated to this organization's output files (or comment out/remove `local_path` if you only want output files persisted on the GCS bucket). The following snippet provides an example.

```yaml
# defaults.yaml
output_files:
  local_path: ~/fast-config/fast-test-00
```

#### Init and apply the stage

Once everything has been configured go through the standard Terraform init/apply cycle.

```bash
terraform init
terraform apply
```

### Provider setup and final apply cycle

When the first apply cycle has completed successfully, you are ready to switch Terraform to use the new GCS backend and service account credentials.

The first step is to link the generated provider file, either copying it from the GCS bucket or linking it from the local path if it has been configured in the previous step.

The instructions also assume that you have moved the `0-org-setup.auto.tfvars` file (if you have one) to the GCS bucket or the local config files. This is good practice in order to have the tfvars file persisted, either via GCS or by committing it to a repository with the source code in a dedicated config folder. The file needs to be copied or moved by hand. Alternatively, the last copy/link command can be ignored.

If local output files are available adjust the path, run the script, then copy/paste the resulting commands.

```bash
# if local outputs file are available
../fast-links.sh ~/fast-config/fast-test-00
# File linking commands for FAST Organization Setup stage

# provider file
ln -s /home/user/fast-config/fast-test-00/providers/0-org-setup-providers.tf ./

# conventional location for this stage terraform.tfvars (manually managed)
ln -s /home/user/fast-config/fast-test-00/0-org-setup.auto.tfvars ./
```

If you disabled local output files use the GCS bucket to fetch output files. The bucket name can be derived from the `tfvars["org-setup"].automation.outputs_bucket` Terraform output. Adjust the path, run the script, then copy/paste the resulting commands.

```bash
../fast-links.sh gs://test0-prod-iac-core-0-iac-outputs
# File linking commands for FAST Organization Setup stage

# provider file
gcloud storage cp gs://test0-prod-iac-core-0-iac-outputs/providers/0-org-setup-providers.tf ./

# conventional location for this stage terraform.tfvars (manually managed)
gcloud storage cp gs://test0-prod-iac-core-0-iac-outputs/0-org-setup.auto.tfvars ./
```

If you had previously configured a temporary project in `gcloud`, switch it to the `iac-0` project so you can safely delete the temporary one. If you also have `GOOGLE_CLOUD_QUOTA_PROJECT` set in your environment (or an ADC `quota_project_id` pointing to a temporary or inaccessible project), unset it or point it to `iac-0` before migrating state; otherwise `terraform init -migrate-state` or `terraform apply` while impersonating `iac-org-rw` can fail with `403 Permission 'serviceusage.services.use' denied`.

```bash
gcloud config set project [iac-0 project id]
# if an ADC quota project is configured, update it as well
# gcloud auth application-default set-quota-project [iac-0 project id]
```

Once the provider file has been setup, migrate local state to the GCS backend and re-run apply.

```bash
terraform init -migrate-state
terraform apply
```

## Default factory datasets

A few example datasets are included with the stage, each implementing a different widely used organizational design. The datasets can be used as-is, potentially with slight changes to better suit specific use cases, or they can serve as a starting point to implement radically different approaches.

### "Classic FAST" dataset

This dataset implements a Classic FAST design that replicates legacy bootstrap and resource management stages. The resulting layout is easy to customize, and supports VPC SC, networking, security and potentially any FAST stage 3 directly as explained in a [later section](#leveraging-classic-fast-stages).

The organizational layout mirrors the consolidated FAST one, where shared infrastructure (stage 2 and 3) is partitioned via folders at the top, and further subdivided in environment-level folders for data or fleet management (Stage 3). An example "Teams" folder allows for the integration of an application-level project factory as a separate stage, which can then be used to define per-team subdivisions and create projects.

<p align="center">
  <img src="diagram-classic-fast.png" alt="Classic FAST organization-level diagram.">
</p>

### "Hardened" dataset

This dataset implements a hardened design focusing on strict security and compliance requirements. It expands on the "Classic FAST" layout by incorporating more advanced and granular preventive and detective controls from the start.

This dataset provides a stronger and centrally-managed security baseline, ensuring that projects and resources deployed adhere to stricter security and compliance from inception. It includes both **preventive controls** (organization policies and custom constraints) and **detective controls** (monitoring alerts and Security Command Center custom module detectors). For more details on the content of this hardened dataset and the various controls provisioned, refer to the [hardened dataset documentation](./datasets/hardened/README.md).

### "Minimal" dataset (TBD)

This dataset is meant as a minimalistic starting point for organizations where a security baseline and a project factory are all that's needed, at least initially. The design can then organically grow to support more functionality, converging to the Classic or other types of layouts.

### "Tenants" dataset (TBD)

This dataset implements a design where internal tenants are given control over parts of the organization, while still retaining a degree of central control over core policies and resources.

### Enabling Optional Features

The "Classic FAST" dataset is designed to be more lightweight than the "Hardened FAST" dataset regarding controls and policies.
But, it fully supports more advanced features like SCC Custom SHA modules and Observability factories if needed.
Note that the configuration described below is already implemented when using the "Hardened FAST" dataset.

#### SCC Custom SHA Modules

To configure and provision Security Command Center Custom SHA module detectors:

1. Create a folder `datasets/classic/organization/scc-sha-custom-modules`.
2. Place your custom SHA policies in this folder. Sample of existing custom SHA policies can be found in the [hardened dataset](./datasets/hardened/organization/scc-sha-custom-modules).
3. Add the `roles/securitycentermanagement.customModulesEditor` role to the `.config.yaml` file to ensure the service account has enough permissions to provision custom modules.

```yaml
# datasets/classic/organization/.config.yaml
iam_by_principals:
  $iam_principals:service_accounts/iac-0/iac-org-rw:
    - roles/securitycentermanagement.customModulesEditor
```

#### SCC Mute Configurations

To manage organization-level Security Command Center mute configurations from this stage (rather than centrally from `2-security`), create YAML files under `organization/scc-mute-configs/` (or inline `scc_mute_configs` in `organization/.config.yaml`) and grant `roles/securitycenter.muteConfigsEditor` to `$iam_principals:service_accounts/iac-0/iac-org-rw` (and `roles/securitycenter.muteConfigsViewer` to `iac-org-ro`). Do not manage the same mute configuration from both `0-org-setup` and `2-security`.

#### Observability

To configure and provision observability resources such as log-based metrics, notification channels, and monitoring alerts:

- For organization-wide audit log metrics and alerts in `log-0` (already configured via `observability:` in `datasets/classic/defaults.yaml`), place YAML definitions directly in `datasets/classic/observability/`. Sample alerts and log-based metrics can be found in the [hardened dataset](./datasets/hardened/observability).
- For project-specific metrics and alerts, place YAML definitions in a project subfolder and reference it via `factories_config.observability` in the project YAML file (see the commented sample in [`datasets/classic/observability/iac-0/impersonation.yaml`](./datasets/classic/observability/iac-0/impersonation.yaml)).

## Detailed configuration

The following sections explain how to configure and run this stage, and should be read in sequence when using it for the first time.

### Context interpolation

Module-level context interpolation is extensively supported in this stage. This allows intuitive, portable referencing of resources independent from the specific configuration.

This is a simple reference table of available interpolation namespaces, refer to the [project factory module](../../../modules/project-factory/README.md#context-based-interpolation) for more details on this feature.

- `$custom_roles:my_role`
- `$folder_ids:my_folder`
- `$iam_principals:my_principal`
- `$iam_principals:service_accounts/my_project/my_sa`
- `$iam_principals:service_agents/my_project/my_api`
- `$iam_principals:organization/logging/kms`
- `$kms_keys:my_key`
- `$kms_keys:autokeys/my_key`
- `$log_buckets:my_project/my_bucket`
- `$locations:my_location`
- `$notification_channels:my_channel`
- `$project_ids:my_project`
- `$service_account_ids:my_project/my_sa`
- `$service_account_ids:my_project/automation/my_sa`
- `$service_agents:compute`
- `$tag_values:my_value`
- `$vpc_host_projects:my_project`
- `$vpc_sc_perimeters:my_perimeter`
- `$workload_identity_pools:my_project/my_pool`
- `$workload_identity_providers:my_project/my_pool/my_provider`

### Factory data

The resources created by this stage are controlled by several factories, which point to YAML configuration files and folders. Data locations for each factory are controlled via the `var.factories_config` variable, and each factory path can be overridden individually.

The default paths point to the dataset in the `datasets/classic` folder which deploys a FAST-compliant configuration. These are the available factories in this stage, with file-level factories based on a single YAML file, and folder-level factories based on sets of YAML files contained within a filesystem folder:

- **defaults** (`[dataset]/defaults.yaml`) \
  file-level factory to define stage defaults (organization id, locations, prefix, etc.) and static context mappings
- **billing_accounts** (`[dataset]/billing-accounts`) \
  folder-level factory where each YAML file defines billing-account level IAM for one billing account; only used for externally managed accounts
- **organization** (`[dataset]/organization/.config.yaml`) \
  file-level factory to define organization IAM, service agents, and log sinks
  - **custom roles** (`[dataset]/organization/custom-roles`) \
    folder-level factory to define organization-level custom roles
  - **org policies** (`[dataset]/organization/org-policies`) \
    folder-level factory to define organization-level org policies
  - **tags** (`[dataset]/organization/tags`) \
    folder-level factory to define organization-level resource management tags
- **folders** (`[dataset]/folders`) \
  folder-level factory to define the resource management hierarchy and individual folder attributes (IAM, org policies, tag bindings, etc.); also supports defining folder-level IaC resources
- **projects** (`[dataset]/projects`) \
  folder-level factory to define projects and their attributes (project factory)
- **project_templates** (`[dataset]/templates`) \
  folder-level factory to define reusable project configuration templates referenced by projects via `project_template`
- **vpcs** (`[dataset]/vpcs`) \
  folder-level factory to define VPC networks and subnets (VPC factory)
- **observability** (`[dataset]/observability`) \
  folder-level factory to define log-based metrics, notification channels, and monitoring alerts on the project configured under `observability` in `defaults.yaml`
- **cicd_workflows** (`[dataset]/cicd.yaml`, disabled by default unless set in `factories_config.paths.cicd_workflows`) \
  file-level factory to define CI/CD configurations for this and subsequent stages

### Defaults configuration

The prerequisite configuration for this stage is done via a `defaults.yaml` file, which implements part or all of the [relevant JSON schema](./schemas/defaults.schema.json). The location of the file defaults to `[dataset]/defaults.yaml` but can be easily changed via the `factories_config.paths.defaults` variable.

This is a commented example of a defaults file, showing a minimal working configuration. Refer to the YAML schema for all available options.

```yaml
# global defaults used by org setup and persisted in the globals output file
global:
  # billing account also set as default in the internal project factory
  billing_account: 123456-123456-123456
  # organization attributes (id is required)
  organization:
    domain: example.org
    id: 1234567890
    customer_id: ABC0123CDE
# project defaults and overrides used by the internal project factory
projects:
  defaults:
    # setting a prefix either here or in overrides is required
    prefix: foo-1
    # default locations for project resources
    locations:
      bigquery: europe-west1
      logging: europe-west1
      storage: europe-west1
  overrides: {}
# FAST output files generated by this stage
output_files:
  # optional path for locally persisted output files
  local_path: ~/fast-config/foo-1
  # required storage bucket for output files (supports context interpolation)
  storage_bucket: $storage_buckets:iac-0/iac-outputs
  # FAST stage provider files (supports context interpolation)
  providers:
    0-org-setup:
      bucket: $storage_buckets:iac-0/iac-org-state
      service_account: $iam_principals:service_accounts/iac-0/iac-org-rw
    # [...]
# static values added to context interpolation tables and used in factories
context:
  email_addresses:
    gcp-organization-admins: gcp-organization-admins@example.org
  iam_principals:
    gcp-organization-admins: group:gcp-organization-admins@example.org
```

### Billing account IAM and billing export

FAST traditionally supports three different billing configurations:

- billing account in the same organization, where billing IAM is set via organization-level bindings
- external billing account, where billing IAM is set via account-level bindings
- no billing IAM, where FAST assumes bindings are managed by some externally defined process

This stage allows the same flexibility, and even makes it possible to mix and match approaches by making billing IAM explicit:

- if billing-account level IAM bindings are needed, they can be set via the billing account factory
- if organization-level IAM bindings are needed, they can be set via the organization factory
- if no billing IAM can be managed here, it's enough to disable the billing account factory by pointing it to an empty or non-existent filesystem folder

The default dataset assumes an externally managed billing account is used, and configures its IAM accordingly via the billing account factory. The example below shows some of the IAM bindings configured at the billing account level, and how context-based interpolation is used there.

Where billing exports need to be configured as part of a FAST installation, the default dataset includes a dedicated project and a BigQuery dataset that can be used as part of [manual process to set up exports](https://cloud.google.com/billing/docs/how-to/export-data-bigquery-setup#enable-bq-export).

<details>
<summary>Context-based replacement examples for the billing accounts factory</summary>

#### Context-based replacement in the billing account factory

Principal expansion leverages the `$iam_principals:` context, which is populated from the static mappings defined in defaults, and the service accounts generated via the internal project factory [described in a later section](#project-factory). Log sink definitions also support `$project_ids:` and `$storage_buckets` expansions.

```yaml
# example billing account factory file
# file: billing-accounts/default.yaml
id: $defaults:billing_account
iam_bindings_additive:
  billing_admin_org_admins:
    role: roles/billing.admin
    # statically defined principal (via defaults.yaml)
    member: $iam_principals:gcp-organization-admins
  billing_admin_org_sa:
    role: roles/billing.admin
    # internally managed principal (project factory service account)
    member: $iam_principals:service_accounts/iac-0/iac-org-rw
logging_sinks:
  test:
    description: Test sink
    destination: $project_ids:log-0
    type: project
```

</details>

### Organization configuration

The default dataset implements a classic FAST design, recreating the required custom roles, IAM bindings, org policies, tags, service agents, and log sinks via the factories described in a previous section.

Compared to classic FAST this approach makes org-level configuration explicit, allowing easy customization of IAM and all other attributes. Before running this stage, check that the data files match your expected design.

Context-based interpolation is heavily used in the organization configuration files to refer to external or project-level resources, so as to make the factory files portable. Some examples are provided below to better illustrate usage and facilitate editing organization-level data.

<details>
<summary>Context-based replacement examples for organization factories</summary>

#### Context-based replacement in organization factories

Principal expansion leverages the `$iam_principals:` context, which is populated from the static mappings defined in defaults, and the service accounts generated via the internal project factory [described in a later section](#project-factory).

```yaml
# example principal-level context interpolation
# file: datasets/classic/organization/.config.yaml
iam_by_principals:
  # statically defined principal (via defaults.yaml)
  $iam_principals:gcp-organization-admins:
    - roles/cloudasset.owner
    - roles/cloudsupport.admin
    - roles/compute.osAdminLogin
    # [...]
  # internally managed principal (project factory service account)
  $iam_principals:service_accounts/iac-0/iac-org-rw:
    - roles/accesscontextmanager.policyAdmin
    - roles/cloudasset.viewer
    - roles/essentialcontacts.admin
    # [...]
iam_by_principals_additive:
  $iam_principals:gcp-organization-admins:
    - roles/billing.admin
```

Log sinks can refer to project-level destination via different contexts.

```yaml
# example log sinks showing different destination contexts
# file: datasets/classic/organization/.config.yaml
logging:
  storage_location: $locations:primary
  sinks:
    # log bucket destination
    audit-logs:
      destination: $log_buckets:log-0/audit-logs
      filter: |
        log_id("cloudaudit.googleapis.com/activity") OR
        log_id("cloudaudit.googleapis.com/system_event") OR
        log_id("cloudaudit.googleapis.com/policy") OR
        log_id("cloudaudit.googleapis.com/access_transparency")
    # storage bucket destination
    iam:
      destination: $storage_buckets:log-0/iam-sink
      filter: |
        protoPayload.serviceName="iamcredentials.googleapis.com" OR
        protoPayload.serviceName="iam.googleapis.com" OR
        protoPayload.serviceName="sts.googleapis.com"
    # project destination
    vpc-sc:
      destination: $project_ids:log-0
      filter: |
        protoPayload.metadata.@type="type.googleapis.com/google.cloud.audit.VpcServiceControlAuditMetadata"
```

Context-based expansion is not limited to the organization's `.config.yaml` file, but is also available in the other factories, like in this example for the organization-level tag factory.

```yaml
# example usage of context interpolation in tag values IAM
# file: datasets/classic/organization/tags/environment.yaml
description: "Organization-level environments."
values:
  development:
    description: "Development."
    iam:
      "roles/resourcemanager.tagUser":
        - $iam_principals:service_accounts/iac-0/iac-networking-rw
        - $iam_principals:service_accounts/iac-0/iac-security-rw
        - $iam_principals:service_accounts/iac-0/iac-pf-rw
      "roles/resourcemanager.tagViewer":
        - $iam_principals:service_accounts/iac-0/iac-networking-ro
        - $iam_principals:service_accounts/iac-0/iac-security-ro
        - $iam_principals:service_accounts/iac-0/iac-pf-ro
  # [...]
```

An exception to the namespaced-based context replacements is in IAM conditions and organization policies, where Terraform limitations force use of native string templating, as in the example below.

```yaml
iam_bindings:
  pf_org_policy_admin:
    role: roles/orgpolicy.policyAdmin
    members:
      - $iam_principals:service_accounts/iac-0/iac-pf-rw
    condition:
      # $organization is set as a template variable object by the module
      expression: resource.matchTag('${organization.id}/context', 'project-factory')
      title: Project factory org policy admin
```

</details>

### Resource management hierarchy

The folder hierarchy is managed via a filesystem tree of YAML configuration files, and leverages the [project factory module](../../../modules/project-factory/README.md#folder-hierarchy) implementation, which supports up to 3 levels of folders (4 or more can be easily implemented in the module if needed). The module documentation provides additional information on this factory usage and formats.

The default dataset implements a classic FAST layout, with top-level folders for stage 2 and stage 3, and can be easily tweaked by adding or removing any needed folder.

```bash
datasets/classic/folders
├── networking
│   ├── .config.yaml
│   ├── dev
│   │   └── .config.yaml
│   └── prod
│       └── .config.yaml
├── security
│   └── .config.yaml
└── teams
    └── .config.yaml
```

Different layouts are very easy to implement by simply modeling the desired hierarchy in the filesystem, and configuring each folder via `.config.yaml` files.

The project factory also supports embedding folder-aware project definitions in folders, but that approach is best used with caution to prevent potential race conditions when moving or deleting folders and projects.

As with the factories described above, context replacements can be used in folder configurations. Some examples are provided below.

<details>
<summary>Context-based replacement examples for the folder factory</summary>

#### Context-based replacement in the folders factory

As with other examples before, the main use case is to infer IAM principals from either the static or internally defined context. One additional context which is often useful here is tag values, which allows defining a scope for organization-level conditional IAM bindings or org policies.

```yaml
# file: datasets/classic/folders/teams/.config.yaml
name: Teams
iam_by_principals:
  $iam_principals:service_accounts/iac-0/iac-pf-rw:
    - roles/owner
    - roles/resourcemanager.folderAdmin
    # [...]
tag_bindings:
  context: $tag_values:context/project-factory
```

</details>

### Project factory

The project factory is managed via a set of YAML configuration files, which like folders leverages the [project factory module](../../../modules/project-factory/README.md#folder-hierarchy) implementation. The module documentation provides additional information on this factory usage and formats.

The default dataset implements a classic FAST layout, with two top-level projects for log exports and IaC resources. Those projects can easily be changed, for example rooting them in a folder by specifying the folder id or context name in their `parent` attribute.

The provided project configurations also create several key resources for the stage like log buckets, storage buckets, and service accounts. Context-based expansions for projects are very similar to the ones defined for folders, you can refer to the above section for details.

### CI/CD configuration

CI/CD support is implemented via two different sets of configurations:

- [Workload Identity](https://docs.cloud.google.com/iam/docs/workload-identity-federation) providers are defined in project configurations
- CI/CD service accounts and templated workflow generation are defined in a dedicated configuration (`var.factories_config.paths.cicd_workflows`).

The default approach is to define a Workload Identity provider in the `iac-0` project, or in an additional project dedicated to this task. This is achieved by adding a `workload_identity_pools` block to the project configuration, like in the following example.

```yaml
# projects/core/iac-0.yaml

workload_identity_pools:
  default:
    display_name: Default pool for CI/CD.
    providers:
      github-default:
        display_name: GitHub (example org).
        attribute_condition: attribute.repository_owner=="example"
        identity_provider:
          oidc:
            template: github
      gitlab-default:
        display_name: Gitlab (example org).
        attribute_condition: attribute.namespace_path=="example"
        identity_provider:
          oidc:
            template: gitlab
```

The above configuration can be easily extended to support multiple pools and providers, and is not limited to OpenId Connect but can also leverage other provider types. Check the project module or project schema for the full interface.

In the `iac-0` project you can find a sample configuration for 0-org-setup stage service accounts dedicated for CI/CD operations:

```yaml
# projects/core/iac-0.yaml

service_accounts:
  # IaC service accounts for this stage
  iac-org-ro:
    display_name: IaC service account for org setup (read-only).
  iac-org-rw:
    display_name: IaC service account for org setup (read-write).
  # CI/CD service accounts for this stage
  iac-org-cicd-ro:
    display_name: IaC service account for org setup CI/CD (read-only).
    iam_sa_roles:
      $service_account_ids:iac-0/iac-org-ro:
        - roles/iam.workloadIdentityUser
        - roles/iam.serviceAccountTokenCreator
  iac-org-cicd-rw:
    display_name: IaC service account for org setup CI/CD (read-write).
    iam_sa_roles:
      $service_account_ids:iac-0/iac-org-rw:
        - roles/iam.workloadIdentityUser
        - roles/iam.serviceAccountTokenCreator
```

You need to extend this configuration to all other stages that you plan to use in your deployment and add permissions to IaC service account dedicated for specific stage.

Once one or more providers have been defined they can be referenced in the CI/CD configuration file (enabled by setting `factories_config.paths.cicd_workflows = "cicd.yaml"`). The following example defines a workflow configuration for this stage.

```yaml
# cicd.yaml

org-setup:
  provider_files:
    apply: 0-org-setup-providers.tf
    plan: 0-org-setup-ro-providers.tf
  repository:
    name: example/0-org-setup
    type: github
    apply_branches:
      - master
      - fast-dev
  service_accounts:
    apply: $iam_principals:service_accounts/iac-0/iac-org-cicd-rw
    plan: $iam_principals:service_accounts/iac-0/iac-org-cicd-ro
  tfvars_files:
    - 0-org-setup.auto.tfvars
  workload_identity:
    pool: $workload_identity_pools:iac-0/default
    provider: $workload_identity_providers:iac-0/default/github-default
    iam_principalsets:
      template: github
```

The configuration prepares a sample workflow file for the target repository, and configures IAM on the service accounts referenced in the configuration, so that repository tokens can impersonate them via the Workload Identity provider.

The above setup supports GitHub and Gitlab providers out of the box. Azure Devops is also supported via a separate, more complex configuration [defined in a dedicated project template](../../project-templates/devops-azure-wif/).

#### Read-write and read-only impersonation

The access pattern implemented above allows impersonation from any branch to the read-only (`-ro`) service account, and impersonation from explicitly mentioned branches to the read-write (`rw`) service account. This ensures that PR-related actions run with limited privileges, and higher level privileges are only used for merges after PR checks and approvals. If a more relaxed approach where any branch can access the read-write service account, simply omit the `repository.apply_branches` block.

#### Customized IAM principal sets

The format of the IAM principalsets used to grant impersonation permissions to the exchanged token can either leverage internally defined templates via the `workload_identity.iam_principalsets.template` attribute, or be explicitly defined so that fine-tuning is possible, or different sets of principals are allowed. The following example is the explicit format equivalent to the template used above.

```yaml
org-setup:
  # identical lines omitted
  workload_identity:
    pool: $workload_identity_pools:iac-0/default
    provider: $workload_identity_providers:iac-0/default/github-default
    iam_principalsets:
      apply: principalSet://iam.googleapis.com/%s/attribute.fast_sub/repo:%s:ref:refs/heads/%s
      plan: principalSet://iam.googleapis.com/%s/attribute.repository/%s
```

#### Okta

<details>
<summary>Configure Okta as Workload Identity provider</summary>

Okta is a special case. Unlike providers such as GitHub or GitLab, it is an identity provider that does not manage repositories, so workflow files are not generated through `cicd_workflows`. Instead, configure the Okta Workload Identity Pool provider, organization policy exception, and CI/CD service account IAM bindings directly in `datasets/classic/projects/core/iac-0.yaml`:

- Under `workload_identity_pools`, define the Okta OIDC provider:

```yaml
# datasets/classic/projects/core/iac-0.yaml
workload_identity_pools:
  default:
    display_name: Default pool for CI/CD.
    providers:
      okta:
        display_name: Okta.
        identity_provider:
          oidc:
            allowed_audiences:
              - <REPLACE_WITH_CUSTOM_AUDIENCE> # Modify this
            issuer_uri: https://<REPLACE_WITH_ORG_NAME>.okta.com/oauth2/<REPLACE_WITH_SERVER_NAME> # Modify this
            template: okta
```

- Under `org_policies`, add your Okta issuer URL to the list of allowed Workload Identity providers. Apply this change before adding the provider above: the policy is created after the project's Workload Identity providers and takes several minutes to become effective, so the two cannot go in the same apply.

```yaml
# datasets/classic/projects/core/iac-0.yaml
org_policies:
  iam.workloadIdentityPoolProviders:
    rules:
      - allow:
          values:
            - https://token.actions.githubusercontent.com
            - https://gitlab.com
            - https://app.terraform.io
            - https://<REPLACE_WITH_ORG_NAME>.okta.com/oauth2/<REPLACE_WITH_SERVER_NAME> # Modify this
```

- Under `service_accounts`, grant `roles/iam.workloadIdentityUser` on `iac-org-cicd-ro` and `iac-org-cicd-rw` so identities from the pool can impersonate them:

```yaml
# datasets/classic/projects/core/iac-0.yaml
service_accounts:
  iac-org-cicd-ro:
    display_name: IaC service account for org setup CI/CD (read-only).
    iam_sa_roles:
      $service_account_ids:iac-0/iac-org-ro:
        - roles/iam.workloadIdentityUser
        - roles/iam.serviceAccountTokenCreator
    iam:
      roles/iam.workloadIdentityUser:
        - principalSet://iam.googleapis.com/projects/<REPLACE_WITH_IAC_PROJECT_NUMBER>/locations/global/workloadIdentityPools/default/* # Modify this
  iac-org-cicd-rw:
    display_name: IaC service account for org setup CI/CD (read-write).
    iam_sa_roles:
      $service_account_ids:iac-0/iac-org-rw:
        - roles/iam.workloadIdentityUser
        - roles/iam.serviceAccountTokenCreator
    iam:
      roles/iam.workloadIdentityUser:
        - principalSet://iam.googleapis.com/projects/<REPLACE_WITH_IAC_PROJECT_NUMBER>/locations/global/workloadIdentityPools/default/* # Modify this
```

</details>

## Leveraging classic FAST Stages

Classic Fast stage 2 and 3 can be directly used after applying this if the [Classic FAST layout](#classic-fast-dataset) is used, or similar identities and permissions are implemented in a different design.

Specific changes or considerations needed for each stage are described below.

### VPC Service Controls

To use the predefined logging ingress policy in the VPC SC stage, define it like in the following example.

```yaml
from:
  access_levels:
    - "*"
  identities:
    - $identity_sets:logging_identities
to:
  operations:
    - service_name: "*"
  resources:
    - $project_numbers:log-0
```

### Security

Define values for the `var.environments` variable in a tfvars file.

<!-- TFDOC OPTS files:1 -->
<!-- BEGIN TFDOC -->
## Files

| name | description | modules | resources |
|---|---|---|---|
| [billing.tf](./billing.tf) | None | <code>billing-account</code> |  |
| [cicd-workflows-preconditions.tf](./cicd-workflows-preconditions.tf) | None |  | <code>terraform_data</code> |
| [cicd-workflows.tf](./cicd-workflows.tf) | None | <code>iam-service-account</code> | <code>google_storage_bucket_object</code> · <code>local_file</code> |
| [factory.tf](./factory.tf) | None | <code>net-vpc-factory</code> · <code>project-factory</code> |  |
| [identity-providers-defs.tf](./identity-providers-defs.tf) | None |  |  |
| [imports.tf](./imports.tf) | None |  |  |
| [main.tf](./main.tf) | Module-level locals and resources. |  | <code>terraform_data</code> |
| [observability.tf](./observability.tf) | None | <code>project</code> |  |
| [organization.tf](./organization.tf) | None | <code>organization</code> |  |
| [output-files.tf](./output-files.tf) | None |  | <code>google_storage_bucket_object</code> · <code>local_file</code> |
| [outputs.tf](./outputs.tf) | Module outputs. |  |  |
| [variables.tf](./variables.tf) | Module variables. |  |  |

## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [contacts_imports](variables.tf#L17) | Map of essential contacts to import, in contact key => numeric contact id format. These need to also be defined in data files. | <code>map&#40;string&#41;</code> |  | <code>&#123;&#125;</code> |
| [context](variables.tf#L24) | Context-specific interpolations. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [custom_roles_imports](variables.tf#L53) | Map of custom roles to import, in role key (YAML filename) => GCP role id format. These need to also be defined in data files. | <code>map&#40;string&#41;</code> |  | <code>&#123;&#125;</code> |
| [factories_config](variables.tf#L60) | Configuration for the resource factories or external data. | <code>object&#40;&#123;&#8230;&#125;&#41;</code> |  | <code>&#123;&#125;</code> |
| [org_policies_imports](variables.tf#L80) | List of org policies to import. These need to also be defined in data files. | <code>list&#40;string&#41;</code> |  | <code>&#91;&#93;</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [iam_principals](outputs.tf#L17) | IAM principals. |  |
| [projects](outputs.tf#L22) | Attributes for managed projects. |  |
| [subnet_ips](outputs.tf#L27) | Map of subnet address ranges keyed by VPC and subnet name. |  |
| [subnet_self_links](outputs.tf#L34) | Map of subnet self links keyed by VPC and subnet name. |  |
| [tfvars](outputs.tf#L41) | Stage tfvars. | ✓ |
| [vpc_self_links](outputs.tf#L47) | Map of VPC self links keyed by VPC name. |  |
<!-- END TFDOC -->
