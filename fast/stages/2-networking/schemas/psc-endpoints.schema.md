# PSC Endpoints

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- **global_apis**: *object*
  <br>*additional properties: reference([global_api](#refs-global_api))*, *required: `name`*
  - **`^[a-z][a-z0-9]{0,19}$`**: *reference([global_api](#refs-global_api))*
- **published_services**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**region**: *string*
    - ⁺**subnetwork**: *string*
    - ⁺**target**: *string*
    - **address**: *string*
    - **address_create**: *boolean*
    - **deletion_policy**: *string*
      <br>*enum: ['ABANDON', 'DELETE', 'PREVENT']*
    - **description**: *string*
    - **global_access**: *boolean*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*
    - **name**: *string*
    - **no_automate_dns_zone**: *boolean*
    - **recreate_closed_psc**: *boolean*
    - **service_directory_namespace**: *string*
- **regional_apis**: *object*
  <br>*additional properties: object*
  - *object*
    <br>*additional properties: false*
    - ⁺**network**: *string*
    - ⁺**region**: *string*
    - ⁺**subnetwork**: *string*
    - ⁺**target**: *string*
      <br>*pattern: \.rep\.googleapis\.com$*
    - **address**: *string*
    - **address_create**: *boolean*
    - **deletion_policy**: *string*
      <br>*enum: ['ABANDON', 'DELETE', 'PREVENT']*
    - **description**: *string*
    - **global_access**: *boolean*
    - **labels**: *object*
      <br>*additional properties: false*
      - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
        <br>*pattern: ^[a-z0-9_-]{0,63}$*
    - **name**: *string*

## Definitions

- **global_api**<a name="refs-global_api"></a>: *object*
  <br>*additional properties: false*
  - ⁺**address**: *string*
  - ⁺**network**: *string*
  - ⁺**target**: *string*
    <br>*enum: ['all-apis', 'vpc-sc']*
  - **address_create**: *boolean*
  - **deletion_policy**: *string*
    <br>*enum: ['ABANDON', 'DELETE', 'PREVENT']*
  - **description**: *string*
  - **labels**: *object*
    <br>*additional properties: false*
    - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
      <br>*pattern: ^[a-z0-9_-]{0,63}$*
  - **name**: *string*
    <br>*pattern: ^[a-z][a-z0-9]{0,19}$*
  - **no_automate_dns_zone**: *boolean*
  - **service_directory_registration**: *object*
    <br>*additional properties: false*
    - **namespace**: *string*
    - **region**: *string*
