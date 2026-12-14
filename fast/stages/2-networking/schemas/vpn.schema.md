# VPN Configuration

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- ⁺**name**: *string*
- **random_secret_byte_length**: *integer*
  <br>*default: 16*
- **region**: *string*
- **stack_type**: *string*
  <br>*enum: ['IPV4_ONLY', 'IPV4_IPV6']*
- **peer_gateways**: *reference([peer_gateways](#refs-peer_gateways))*
- **router_config**: *reference([router_config](#refs-router_config))*
- **tunnels**: *reference([tunnels](#refs-tunnels))*
- **ncc_spoke_config**: *reference([ncc_spoke_config](#refs-ncc_spoke_config))*

## Definitions

- **peer_gateways**<a name="refs-peer_gateways"></a>: *object*
  - **`^[a-z0-9-]+$`**: *reference([peer_gateway](#refs-peer_gateway))*
- **peer_gateway**<a name="refs-peer_gateway"></a>: *object*
  - *oneof*
    - *object*
      - ⁺**external**: *object*
        - **redundancy_type**: *string*
        - **interfaces**: *array*
          - items: *string*
    - *object*
      - ⁺**gcp**: *string*
- **route_policies**<a name="refs-route_policies"></a>: *object*
  <br>*additional properties: false*
  - **`^[a-z]([-a-z0-9]{0,52}[a-z0-9])?$`**: *object*
    <br>*additional properties: false*
    - ⁺**type**: *string*
      <br>*enum: ['IMPORT', 'EXPORT']*
    - ⁺**terms**: *array*
      - items: *reference([route_policy_term](#refs-route_policy_term))*
- **route_policy_term**<a name="refs-route_policy_term"></a>: *object*
  <br>*additional properties: false*
  - ⁺**actions**: *array*
    - items: *object*
      <br>*additional properties: false*
      - ⁺**expression**: *string*
      - **title**: *string*
      - **description**: *string*
      - **location**: *string*
  - ⁺**match**: *object*
    <br>*additional properties: false*
    - ⁺**expression**: *string*
    - **title**: *string*
    - **description**: *string*
    - **location**: *string*
  - ⁺**priority**: *number*
- **router_config**<a name="refs-router_config"></a>: *object*
  - **asn**: *number*
  - **create**: *boolean*
  - **name**: *string*
  - **route_policies**: *reference([route_policies](#refs-route_policies))*
- **tunnels**<a name="refs-tunnels"></a>: *object*
  - **`^[a-z0-9-]+$`**: *reference([tunnel](#refs-tunnel))*
- **tunnel**<a name="refs-tunnel"></a>: *object*
  - **bgp_peer**: *object*
    - **address**: *string*
    - **asn**: *number*
    - **import_policies**: *array*
      - items: *string*
    - **export_policies**: *array*
      - items: *string*
  - **bgp_session_range**: *string*
  - **peer_external_gateway_interface**: *number*
  - **shared_secret**: *object*
    <br>*additional properties: false*
    - **value**: *string*
    - **path**: *string*
    - **wo_version**: *number*
  - **vpn_gateway_interface**: *number*
- **ncc_spoke_config**<a name="refs-ncc_spoke_config"></a>: *object*
  - **hub**: *string*
  - **description**: *string*
  - **labels**: *object*
    <br>*additional properties: false*
    - **`^[a-z][a-z0-9_-]{0,62}$`**: *string*
      <br>*pattern: ^[a-z0-9_-]{0,63}$*
  - **exclude_export_ranges**: *array*
    - items: *string*
  - **include_export_ranges**: *array*
    - items: *string*
  - **group**: *string*
  - **site_to_site_data_transfer**: *boolean*
