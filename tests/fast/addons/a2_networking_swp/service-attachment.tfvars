_fast_debug = {
  skip_datasources = true
}
automation = {
  outputs_bucket = "test"
}
host_project_ids = {
  prod-landing = "my-project-id"
}
locations = {
  pri = "primary"
}
project_id = "prod-landing"
regions = {
  primary = "europe-west8"
}
subnet_psc_self_links = {
  null-landing = null
  other-landing = {
    "europe-west8/extra"   = "projects/my-project-id/regions/europe-west8/subnetworks/extra"
    "europe-west8/psc-nat" = "projects/my-project-id/regions/europe-west8/subnetworks/other-psc-nat"
  }
  prod-landing = {
    "europe-west8/null-nat" = null
    "europe-west8/psc-nat"  = "projects/my-project-id/regions/europe-west8/subnetworks/psc-nat"
  }
}
subnet_self_links = {
  null-landing = null
  prod-landing = {
    "europe-west8/net"     = "projects/my-project-id/regions/europe-west8/subnetworks/net"
    "europe-west8/psc-nat" = "projects/my-project-id/regions/europe-west8/subnetworks/wrong-regular-psc-nat"
  }
}
swp_configs = {
  passthrough = {
    network_id    = "null-landing"
    subnetwork_id = "projects/my-project-id/regions/europe-west8/subnetworks/net"
    service_attachment = {
      nat_subnets = [
        "projects/my-project-id/regions/europe-west8/subnetworks/ext-nat"
      ]
    }
  }
  shared = {
    network_id    = "prod-landing"
    subnetwork_id = "net"
    service_attachment = {
      nat_subnets = [
        "europe-west8/psc-nat",
        "europe-west8/null-nat",
        "projects/my-project-id/regions/europe-west8/subnetworks/ext-nat"
      ]
    }
  }
}
vpc_self_links = {
  null-landing = "https://www.googleapis.com/compute/v1/projects/123456789012/networks/null-landing-0"
  prod-landing = "https://www.googleapis.com/compute/v1/projects/123456789012/networks/prod-landing-0"
}
