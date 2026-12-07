_fast_debug = {
  skip_datasources = true
}
automation = {
  outputs_bucket = "test"
}
host_project_ids = {
  "prod-landing" = "f00-prod-net-landing-0"
}
locations = {
  pri = "primary"
}
project_id = "prod-landing"
swp_configs = {
  shared = {
    network_id    = "prod-landing"
    subnetwork_id = "net"
  }
}
subnet_self_links = {
  prod-landing : {
    "europe-west8/net" = "projects/f00-prod-net-landing-0/regions/europe-west8/subnetworks/net"
  }
}
vpc_self_links = {
  prod-landing = "https://www.googleapis.com/compute/v1/projects/123456789/networks/prod-landing-0"
}
