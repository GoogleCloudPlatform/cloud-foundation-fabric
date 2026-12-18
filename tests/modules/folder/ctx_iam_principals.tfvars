folder_create = false
id            = "folders/1234567890"
iam_bindings_additive = {
  sa-all = {
    member = "$iam_principalsets:service_accounts/all"
    role   = "roles/viewer"
  }
}
iam_by_principals_additive = {
  "$iam_principalsets:service_accounts/all" = [
    "roles/browser"
  ]
}
