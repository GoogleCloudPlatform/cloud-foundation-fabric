name            = "test-service-ext-scaling"
project_id      = "test-project"
region          = "europe-west8"
managed_scaling = false

containers = {
  app = {
    image = "gcr.io/cloudrun/hello"
  }
}

service_config = {
  service_scaling = {
    manual_instance_count = 2
    mode                  = "MANUAL"
  }
}
