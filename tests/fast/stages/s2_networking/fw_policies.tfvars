automation = {
  outputs_bucket = "test"
}
billing_account = {
  id = "000000-111111-222222"
}
factories_config = {
  dataset = "data-testfw"
}
folder_ids = {
  "networking" = "folders/12345678"
}
organization = {
  domain      = "fast.example.com"
  id          = 123456789012
  customer_id = "C00000000"
}
prefix = "fast"
security_profile_groups = {
  ngfw-0 = "//networksecurity.googleapis.com/organizations/123456789012/locations/global/securityProfileGroups/ngfw-0"
}
service_accounts = {
  "iac-0/iac-pf-rw" = "iac-pf-rw@test.iam.gserviceaccount.com"
}
storage_buckets = {
  "iac-0/iac-outputs" = "test"
}
context = {
  cidr_ranges = {
    rfc1918-172 = "172.16.0.0/12"
  }
  locations = {
    region1 = "europe-west1"
  }
}
