# Cloud VPN Route-based Module

This module makes it easy to deploy a [Classic VPN](https://docs.cloud.google.com/network-connectivity/docs/vpn/concepts/overview#classic-vpn) with static routing.

<!-- BEGIN TOC -->
- [Examples](#examples)
  - [Classic VPN with single tunnel](#classic-vpn-with-single-tunnel)
  - [Classic VPN with single tunnel and custom ciphers](#classic-vpn-with-single-tunnel-and-custom-ciphers)
  - [Classic VPN with generated secret](#classic-vpn-with-generated-secret)
- [Secret values](#secret-values)
  - [Creating a pre-shared key](#creating-a-pre-shared-key)
  - [Upgrading existing tunnels safely](#upgrading-existing-tunnels-safely)
  - [Migrating generated secrets from older releases](#migrating-generated-secrets-from-older-releases)
- [Variables](#variables)
- [Outputs](#outputs)
<!-- END TOC -->

## Examples

### Classic VPN with single tunnel

```hcl
module "addresses" {
  source     = "./fabric/modules/net-address"
  project_id = var.project_id
  external_addresses = {
    vpn = { region = "europe-west1" }
  }
}

module "vpn" {
  source                 = "./fabric/modules/net-vpn-static"
  project_id             = var.project_id
  region                 = var.region
  network                = var.vpc.self_link
  name                   = "remote"
  gateway_address_create = false
  gateway_address        = module.addresses.external_addresses["vpn"].address
  remote_ranges          = ["10.10.0.0/24"]
  tunnels = {
    remote-0 = {
      peer_ip = "1.1.1.1"
      shared_secret = {
        value      = "mysecret"
        wo_version = 1
      }
      traffic_selectors = { local = ["0.0.0.0/0"], remote = ["0.0.0.0/0"] }
    }
  }
}
# tftest modules=2 resources=8 inventory=vpn-single-tunnel.yaml
```

### Classic VPN with single tunnel and custom ciphers

```hcl
module "addresses" {
  source     = "./fabric/modules/net-address"
  project_id = var.project_id
  external_addresses = {
    vpn = { region = "europe-west1" }
  }
}

module "vpn" {
  source                 = "./fabric/modules/net-vpn-static"
  project_id             = var.project_id
  region                 = var.region
  network                = var.vpc.self_link
  name                   = "remote"
  gateway_address_create = false
  gateway_address        = module.addresses.external_addresses["vpn"].address
  remote_ranges          = ["10.10.0.0/24"]
  tunnels = {
    remote-0 = {
      cipher_suite = {
        phase1 = {
          dh         = ["Group-14"]
          encryption = ["AES-CBC-256"]
          integrity  = ["HMAC-SHA2-256-128"]
          prf        = ["PRF-HMAC-SHA2-256"]
        }
        phase2 = {
          encryption = ["AES-CBC-128"]
          integrity  = ["HMAC-SHA2-256-128"]
          pfs        = ["Group-14"]
        }
      }
      peer_ip           = "1.1.1.1"
      shared_secret     = { value = "mysecret" }
      traffic_selectors = { local = ["0.0.0.0/0"], remote = ["0.0.0.0/0"] }
    }
  }
}
# tftest modules=2 resources=8 inventory=vpn-single-tunnel-custom-ciphers.yaml
```

### Classic VPN with generated secret

```hcl
module "vpn" {
  source                    = "./fabric/modules/net-vpn-static"
  project_id                = var.project_id
  region                    = var.region
  network                   = var.vpc.self_link
  name                      = "remote"
  random_secret_byte_length = 8
  remote_ranges             = ["10.10.0.0/24"]
  tunnels = {
    remote-0 = {
      peer_ip           = "1.1.1.1"
      traffic_selectors = { local = ["0.0.0.0/0"], remote = ["0.0.0.0/0"] }
    }
  }
}
# tftest modules=1 resources=8 inventory=vpn-generated-secret.yaml
```

## Secret values

`tunnels.*.shared_secret` is an object that follows the [shape used for secrets across modules](../../adrs/modules/20261029-write-only-secrets.md):

- `value` is the secret itself
- `path` is the path to a file containing the secret, read via `file(pathexpand(path))` and relative to the root module; the file must exist at every plan
- `wo_version` switches to the provider's write-only attribute, so that the secret is never stored in state; bump the number whenever the secret changes and needs to be sent again

Only one of `value` and `path` can be set, and the secret value or file must remain present at every plan (`google_compute_vpn_tunnel` enforces `ExactlyOneOf` and `RequiredWith` on raw configuration). Without `wo_version` the secret is stored in state, and that form should only be used when this is acceptable or when upgrading an existing plain-secret tunnel in place.

When `shared_secret` is omitted (`null`), the module falls back to its internally generated `random_secret` (stored in state).

### Creating a pre-shared key

Cloud VPN accepts pre-shared keys of 1 to 128 printable ASCII characters and recommends a 24-byte random value encoded in Base64 (32 characters):

```bash
# print a 32-character secret for inline/variable use
openssl rand -base64 24

# write a secret file for shared_secret.path without a trailing newline
openssl rand -base64 24 | tr -d '\n' > vpn-psk.txt
```

Strip the trailing newline (`tr -d '\n'`) when writing secret files referenced via `path`: `file(pathexpand(path))` reads the file verbatim, so a trailing `\n` becomes part of the Google Cloud tunnel secret and will mismatch a peer router configured with the single-line string.

### Upgrading existing tunnels safely

Both `shared_secret` and `shared_secret_wo_version` on `google_compute_vpn_tunnel` are immutable (`ForceNew`). When upgrading an existing deployment from a string secret (`shared_secret = "..."`), migrate to `shared_secret = { value = "..." }` (or `{ path = "..." }`) and leave `wo_version` unset to converge with zero tunnel downtime. Adding or changing `wo_version` on an already-deployed tunnel destroys and recreates the live IPsec tunnel; use `wo_version` on new tunnels or during a planned maintenance window.

### Migrating generated secrets from older releases

Deployments created before `v59.2.0` that omitted `shared_secret` relied on an 8-byte generated secret (`random_id.secret`). Because `v59.2.0` increased the default `byte_length` to 16 bytes, upgrading without changes forces replacement of `random_id.secret` and every tunnel using the generated secret.

1. **Unblock the upgrade with zero downtime:** set `random_secret_byte_length = 8` on the module call and run `terraform plan` to confirm neither `random_id.secret` nor `google_compute_vpn_tunnel` is replaced.
2. **Decouple existing tunnels from `random_id` with zero downtime (optional):** read the current generated secret from the module's `random_secret` output (or the `b64_url` attribute of `random_id.secret` in state) and pass that exact value in `tunnels.<name>.shared_secret = { value = "..." }` (or `{ path = "..." }`) with `wo_version` unset. Run `terraform plan` to confirm zero tunnel changes; once every tunnel sets `shared_secret` explicitly, you can drop `random_secret_byte_length = 8` (only `random_id.secret` is replaced, not the tunnels).
3. **Rotate to a stronger secret (planned maintenance):** rotating an existing tunnel to a 16-byte generated secret (by removing `random_secret_byte_length = 8` while `shared_secret` is omitted) or to a new explicit or write-only secret replaces `google_compute_vpn_tunnel` (`ForceNew`) and requires updating the matching pre-shared key on the peer router. Schedule this during a maintenance window, or rotate one tunnel at a time when redundant tunnels are configured.
<!-- BEGIN TFDOC -->
## Variables

| name | description | type | required | default |
|---|---|:---:|:---:|:---:|
| [name](variables.tf#L29) | VPN gateway name, and prefix used for dependent resources. | <code>string</code> | ✓ |  |
| [network](variables.tf#L34) | VPC used for the gateway and routes. | <code>string</code> | ✓ |  |
| [project_id](variables.tf#L39) | Project where resources will be created. | <code>string</code> | ✓ |  |
| [region](variables.tf#L59) | Region used for resources. | <code>string</code> | ✓ |  |
| [gateway_address](variables.tf#L17) | Optional address assigned to the VPN gateway. Ignored unless gateway_address_create is set to false. | <code>string</code> |  | <code>null</code> |
| [gateway_address_create](variables.tf#L23) | Create external address assigned to the VPN gateway. Needs to be explicitly set to false to use address in gateway_address variable. | <code>bool</code> |  | <code>true</code> |
| [random_secret_byte_length](variables.tf#L44) | Byte length of the generated random shared secret. | <code>number</code> |  | <code>16</code> |
| [remote_ranges](variables.tf#L64) | Remote IP CIDR ranges. | <code>list&#40;string&#41;</code> |  | <code>&#91;&#93;</code> |
| [route_priority](variables.tf#L71) | Route priority, defaults to 1000. | <code>number</code> |  | <code>1000</code> |
| [tunnels](variables.tf#L77) | VPN tunnel configurations. | <code>map&#40;object&#40;&#123;&#8230;&#125;&#41;&#41;</code> |  | <code>&#123;&#125;</code> |

## Outputs

| name | description | sensitive |
|---|---|:---:|
| [address](outputs.tf#L17) | VPN gateway address. |  |
| [gateway](outputs.tf#L22) | VPN gateway resource. |  |
| [id](outputs.tf#L27) | Fully qualified VPN gateway id. |  |
| [name](outputs.tf#L32) | VPN gateway name. |  |
| [random_secret](outputs.tf#L37) | Generated secret. | ✓ |
| [self_link](outputs.tf#L43) | VPN gateway self link. |  |
| [tunnel_names](outputs.tf#L48) | VPN tunnel names. |  |
| [tunnel_self_links](outputs.tf#L56) | VPN tunnel self links. |  |
| [tunnels](outputs.tf#L64) | VPN tunnel resources. |  |
<!-- END TFDOC -->
