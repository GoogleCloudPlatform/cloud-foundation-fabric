project_id                = "foo-test-0"
network                   = "projects/foo-dev-net-spoke-0/global/networks/dev-spoke-0"
region                    = "europe-west8"
name                      = "vpngw-a"
random_secret_byte_length = 8
interconnect_attachments = {
  a = "attach-01"
  b = "attach-02"
}
peer_gateway_config = {
  create = false
  id     = "projects/foo-test-0/global/externalVpnGateways/peer-gw"
}
router_config = {
  create = false
  name   = "encrypted-interconnect-overlay-router"
}
tunnels = {
  remote-0 = {
    bgp_peer = {
      address = "169.254.1.2"
      asn     = 64514
    }
    bgp_session_range     = "169.254.1.1/30"
    vpn_gateway_interface = 0
  }
}
