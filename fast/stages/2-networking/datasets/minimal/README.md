# Minimal single Shared VPC

This dataset provisions a single Shared VPC in one host project directly under the `Networking` folder. It is designed as a starting point for greenfield deployments (such as [genai-factory](https://github.com/GoogleCloudPlatform/genai-factory)) that do not yet need the complexity of a multi-VPC deployment. It is explicitly structured to be extended in the future as requirements grow, for example with extra subnets, regions, hybrid connectivity or additional VPCs.

## What this dataset creates

- one Shared VPC host project: `net-0` (`prod-net-0`) under `$folder_ids:networking` with `compute.googleapis.com`, `dns.googleapis.com`, `logging.googleapis.com`, `monitoring.googleapis.com`, `networkconnectivity.googleapis.com`, `networksecurity.googleapis.com` and `networkservices.googleapis.com` enabled
- one VPC network: `main` (`main-0`) with Private Google Access routes (`199.36.153.8/30` and `199.36.153.4/30`) and a `0.0.0.0/0` route to `default-internet-gateway`
- one primary subnet: `main-default` (`10.0.0.0/24` in `europe-west1`) for workloads, Private Service Connect endpoints and network attachments (widen if multiple Cloud Run Direct VPC egress services share it)
- one regional managed proxy-only subnet: `main-proxy` (`10.20.0.0/24` in `europe-west1`) for internal application and proxy load balancers and Secure Web Proxy
- one baseline VPC firewall rule: `ingress-default-main-deny` at priority `65535` to log unmatched ingress
- one Cloud DNS response policy: `googleapis`, bound to `main-0`, mapping `accounts.google.com.` to `private.googleapis.com.` and bypassing `*.rep.googleapis.com.` so exact private zones answer regional API lookups
- one regional Private Service Connect endpoint: `aiplatform-eu` for `aiplatform.eu.rep.googleapis.com` with `global_access: true` (so callers in extra regions can reach the VPC-wide private DNS zone without replacing the endpoint later), backed by a private DNS zone in [`dns/zones/net-0/pvt-aiplatform-eu-rep.yaml`](./dns/zones/net-0/pvt-aiplatform-eu-rep.yaml)

## Optional commented blocks

The dataset ships ready-to-uncomment templates for common greenfield extensions without provisioning them on day one:

- Cloud NAT (`nat_config`) in [`vpcs/main/.config.yaml`](./vpcs/main/.config.yaml) for private workloads or agents egressing to non-Google public internet endpoints
- HA VPN to on-premises in [`vpcs/main/vpns/onprem.yaml`](./vpcs/main/vpns/onprem.yaml) paired with `routers.hybrid-connectivity-router` (including commented `custom_advertise` ranges for `35.199.192.0/19`, `199.36.153.8/30`, `199.36.153.4/30` and `10.0.250.1/32`) in [`vpcs/main/.config.yaml`](./vpcs/main/.config.yaml). Remove `factories_config.vpns: "none"` in `.config.yaml` when enabling it, because `factory-vpns.tf` does not skip `null` YAML documents
- DNS forwarding to on-premises in [`dns/zones/net-0/fwd-onprem.yaml`](./dns/zones/net-0/fwd-onprem.yaml) and `dns_policy` (`inbound: true`, `logging: true`) in [`vpcs/main/.config.yaml`](./vpcs/main/.config.yaml)
- regional Model Armor PSC endpoint (`modelarmor-ew1`, with `global_access: true`) in [`vpcs/main/psc-endpoints.yaml`](./vpcs/main/psc-endpoints.yaml) and [`dns/zones/net-0/pvt-modelarmor-ew1-rep.yaml`](./dns/zones/net-0/pvt-modelarmor-ew1-rep.yaml)
- global `all-apis` PSC endpoint (`pscallapis` at `10.0.250.1`) in [`vpcs/main/psc-endpoints.yaml`](./vpcs/main/psc-endpoints.yaml)
- IAP SSH (`35.235.240.0/20`) and Google Cloud health check ingress rules in [`vpcs/main/firewall-rules/default-ingress.yaml`](./vpcs/main/firewall-rules/default-ingress.yaml)
- VPC Service Controls cooperative configuration in [`defaults.yaml`](./defaults.yaml)

## Private zones for regional Google APIs

Cloud DNS evaluates response policies before private zones, and Cloud DNS peering does not export response policies. Keeping a `*.rep.googleapis.com.` bypass rule in `googleapis` and placing exact `A` records in private zones under `dns/zones/net-0/` lets both VPC workloads and DNS-peered Vertex AI or Agent Gateway tenants resolve the regional endpoint.

Using one Shared VPC also avoids non-transitive DNS peering between a hub and a spoke.

## Usage

Point `2-networking` at this dataset in `2-networking.auto.tfvars` and follow the workflow in the [stage README](../../README.md):

```hcl
factories_config = {
  dataset = "datasets/minimal"
}
# tftest skip
```
