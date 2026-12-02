automation = {
  outputs_bucket = "fast2-prod-iac-core-outputs"
}
prefix = "test"
billing_account = {
  id = "000000-111111-222222"
}
factories_config = {
  dataset = "data-fast-inputs"
}
folder_ids = {
  teams = "folders/1234567890"
}
organization = {
  domain      = "fast.example.com"
  id          = 123456789012
  customer_id = "C00000000"
}
storage_buckets = {
  "iac-0/iac-outputs"     = "test-iac-0-outputs"
  "iac-0/iac-stage-state" = "test-iac-0-stage-state"
  "log-0/audit"           = "test-log-0-audit"
}
vpc_self_links = {
  prod-spoke-0 = "https://www.googleapis.com/compute/v1/projects/test-net-prod/global/networks/prod-spoke-0"
}
