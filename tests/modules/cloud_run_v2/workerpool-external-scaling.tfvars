name            = "test-workerpool-ext-scaling"
project_id      = "test-project"
region          = "europe-west8"
type            = "WORKERPOOL"
managed_scaling = false

containers = {
  worker = {
    image = "gcr.io/cloudrun/hello"
  }
}

workerpool_config = {
  scaling = {
    manual_instance_count = 0
    mode                  = "MANUAL"
  }
}
