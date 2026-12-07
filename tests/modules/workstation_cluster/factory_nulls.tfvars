project_id = "dev-test-0"
id         = "test-0"
location   = "europe-west8"
network_config = {
  network    = "projects/foo-dev-net-spoke-0/global/networks/dev-spoke-0"
  subnetwork = "projects/foo-dev-net-spoke-0/regions/europe-west8/subnetworks/default"
}
factories_config = {
  workstation_configs = "data/workstation-configs"
}
