# Addresses

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- **external**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**region**: *string*
    - **description**: *string*
    - **ipv6**: *object*
      <br>*additional properties: false*
      - ⁺**endpoint_type**: *string*
        <br>*enum: ['NETLB', 'VM']*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*
    - **name**: *string*
    - **subnetwork**: *string*
    - **tier**: *string*
      <br>*enum: ['PREMIUM', 'STANDARD']*
- **global**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - **description**: *string*
    - **ipv6**: *object*
      <br>*additional properties: true*
    - **name**: *string*
- **internal**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**region**: *string*
    - ⁺**subnetwork**: *string*
    - **address**: *string*
    - **description**: *string*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*
    - **name**: *string*
    - **purpose**: *string*
    - **tier**: *string*
- **psa**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**address**: *string*
    - ⁺**network**: *string*
    - ⁺**prefix_length**: *number*
    - **description**: *string*
    - **name**: *string*
- **psc**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**address**: *string*
    - ⁺**network**: *string*
    - **description**: *string*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*
    - **name**: *string*
- **network_attachments**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**subnet_self_link**: *string*
    - **automatic_connection**: *boolean*
    - **description**: *string*
    - **producer_accept_lists**: *array*
      - items: *string*
    - **producer_reject_lists**: *array*
      - items: *string*

## Definitions
