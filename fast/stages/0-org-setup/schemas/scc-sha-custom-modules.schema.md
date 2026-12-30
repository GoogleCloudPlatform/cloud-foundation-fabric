# SCC Security Health Analytics Custom Modules

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- **`^[a-z][a-zA-Z0-9_]*$`**: *object*
  <br>*additional properties: false*
  - **description**: *string*
  - **enablement_state**: *string*
    <br>*default: ENABLED*, *enum: ['ENABLED', 'DISABLED']*
  - **location**: *string*
    <br>*default: global*
  - ⁺**predicate**: *object*
    <br>*additional properties: false*
    - ⁺**expression**: *string*
  - ⁺**recommendation**: *string*
  - ⁺**resource_selector**: *object*
    <br>*additional properties: false*
    - ⁺**resource_types**: *array*
      - items: *string*
  - ⁺**severity**: *string*

## Definitions
