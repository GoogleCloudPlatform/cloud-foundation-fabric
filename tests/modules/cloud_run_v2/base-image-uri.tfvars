name       = "test-run-base-image"
project_id = "test-project"
region     = "us-central1"

containers = {
  app = {
    image          = "gcr.io/cloudrun/hello"
    base_image_uri = "us-central1-docker.pkg.dev/serverless-runtimes/google-24/runtimes/osonly24"
    resources = {
      cpu_idle = false
    }
  }
}
