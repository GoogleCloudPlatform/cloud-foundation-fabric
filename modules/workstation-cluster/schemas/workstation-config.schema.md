# Workstation Config

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- **annotations**: *object*
  <br>*additional properties: false*
  - **`^[a-z0-9-]+$`**: *string*
- **container**: *object*
  <br>*additional properties: false*
  - **args**: *array*
    - items: *string*
  - **command**: *array*
    - items: *string*
  - **env**: *object*
    <br>*additional properties: string*
  - **image**: *string*
  - **run_as_user**: *string*
  - **working_dir**: *string*
- **display_name**: *string*
- **enable_audit_agent**: *boolean*
- **encryption_key**: *object*
  <br>*additional properties: false*
  - ⁺**kms_key**: *string*
  - ⁺**kms_key_service_account**: *string*
- **gce_instance**: *object*
  <br>*additional properties: false*
  - **machine_type**: *string*
  - **service_account**: *string*
  - **service_account_scopes**: *array*
    - items: *string*
  - **pool_size**: *number*
  - **boot_disk_size_gb**: *number*
  - **tags**: *array*
    - items: *string*
  - **disable_public_ip_addresses**: *boolean*
  - **enable_nested_virtualization**: *boolean*
  - **shielded_instance_config**: *object*
    <br>*additional properties: false*
    - **enable_secure_boot**: *boolean*
    - **enable_vtpm**: *boolean*
    - **enable_integrity_monitoring**: *boolean*
  - **enable_confidential_compute**: *boolean*
  - **accelerators**: *object*
    <br>*additional properties: number*
  - **boost_configs**: *object*
    <br>*additional properties: object*
    - *object*
      - **machine_type**: *string*
      - **boot_disk_size_gb**: *number*
      - **enable_nested_virtualization**: *boolean*
      - **pool_size**: *number*
      - **accelerators**: *object*
        <br>*additional properties: number*
- **iam**: *reference([iam](#refs-iam))*
- **iam_bindings**: *reference([iam_bindings](#refs-iam_bindings))*
- **iam_bindings_additive**: *reference([iam_bindings_additive](#refs-iam_bindings_additive))*
- **labels**: *object*
  <br>*additional properties: false*
  - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
    <br>*pattern: ^[a-z0-9_-]{0,63}$*
- **max_workstations**: *number*
- **persistent_directories**: *array*
  - items: *object*
    <br>*additional properties: false*
    - **mount_path**: *string*
    - **gce_pd**: *object*
      <br>*additional properties: false*
      - **size_gb**: *number*
      - **fs_type**: *string*
      - **disk_type**: *string*
      - **source_snapshot**: *string*
      - **reclaim_policy**: *string*
- **replica_zones**: *array*
  - items: *string*
- **timeouts**: *object*
  <br>*additional properties: false*
  - **idle**: *number*
  - **running**: *number*
- **workstations**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - **annotations**: *object*
      <br>*additional properties: string*
    - **display_name**: *string*
    - **env**: *object*
      <br>*additional properties: string*
    - **iam**: *reference([iam](#refs-iam))*
    - **iam_bindings**: *reference([iam_bindings](#refs-iam_bindings))*
    - **iam_bindings_additive**: *reference([iam_bindings_additive](#refs-iam_bindings_additive))*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*

## Definitions

- **iam**<a name="refs-iam"></a>: *object*
  <br>*additional properties: false*
  - **`^(?:roles/|\$custom_roles:|organizations/[0-9]+/roles/|([a-z0-9.]+:)?projects/[a-z0-9-]+/roles/)`**: *array*
    - items: *string*
      <br>*pattern: ^(?:domain:|group:|serviceAccount:|user:|principal:|principalSet:|\$iam_principals:[a-zA-Z0-9_./-]+)*
- **iam_bindings**<a name="refs-iam_bindings"></a>: *object*
  <br>*additional properties: false*
  - **`^[a-z0-9_-]+$`**: *object*
    <br>*additional properties: false*
    - ⁺**members**: *array*
      - items: *string*
        <br>*pattern: ^(?:domain:|group:|serviceAccount:|user:|principal:|principalSet:|\$iam_principals:[a-zA-Z0-9_./-]+)*
    - ⁺**role**: *string*
      <br>*pattern: ^(?:roles/|\$custom_roles:|organizations/[0-9]+/roles/|([a-z0-9.]+:)?projects/[a-z0-9-]+/roles/)*
    - **condition**: *object*
      <br>*additional properties: false*
      - ⁺**expression**: *string*
      - ⁺**title**: *string*
      - **description**: *string*
- **iam_bindings_additive**<a name="refs-iam_bindings_additive"></a>: *object*
  <br>*additional properties: false*
  - **`^[a-z0-9_-]+$`**: *object*
    <br>*additional properties: false*
    - ⁺**member**: *string*
      <br>*pattern: ^(?:domain:|group:|serviceAccount:|user:|principal:|principalSet:|\$iam_principals:[a-zA-Z0-9_./-]+)*
    - ⁺**role**: *string*
      <br>*pattern: ^(?:roles/|\$custom_roles:|organizations/[0-9]+/roles/|([a-z0-9.]+:)?projects/[a-z0-9-]+/roles/)*
    - **condition**: *object*
      <br>*additional properties: false*
      - ⁺**expression**: *string*
      - ⁺**title**: *string*
      - **description**: *string*
