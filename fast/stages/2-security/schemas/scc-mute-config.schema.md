# SCC Mute Configurations

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- **`^[a-z]([a-z0-9-]*[a-z0-9])?$`**: *object*
  <br>*additional properties: false*
  - **description**: *string*
  - ⁺**filter**: *string*
  - **location**: *string*
    <br>*default: global*
  - **mute_config_id**: *string*
    <br>*pattern: ^(?:[a-z]|[a-z][a-z0-9-]{0,61}[a-z0-9])$*
  - ⁺**parent**: *string*
    <br>*pattern: ^(?:organizations/[0-9]+|folders/[0-9]+|projects/[a-z][a-z0-9-]{4,28}[a-z0-9]|\$folder_ids:[a-z0-9_/-]+|\$project_ids:[a-z0-9_/-]+)$*
  - **type**: *string*
    <br>*default: DYNAMIC*, *enum: ['DYNAMIC', 'STATIC']*

## Definitions
