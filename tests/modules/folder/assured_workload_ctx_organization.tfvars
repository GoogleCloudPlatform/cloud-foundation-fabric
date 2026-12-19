parent = "$folder_ids:default"
name   = "Test Assured Workloads"
context = {
  folder_ids = {
    default = "organizations/1234567890"
    test    = "folders/1234567890"
  }
}
assured_workload_config = {
  compliance_regime = "EU_REGIONS_AND_SUPPORT"
  display_name      = "test-aw"
  location          = "europe-west1"
  organization      = "1234567890"
}
