project_reuse = {
  use_data_source = false
  attributes = {
    name   = "my-project"
    number = 12345
  }
}
services = [
  "compute.googleapis.com"
]
logging_data_access = {
  allServices = {
    ADMIN_READ = {
      exempted_members = [
        "$iam_principalsets:service_accounts/all",
        "$service_agents:compute"
      ]
    }
  }
}
pam_entitlements = {
  sa-access = {
    max_request_duration = "3600s"
    eligible_users = [
      "$iam_principalsets:service_accounts/all",
      "$service_agents:compute"
    ]
    manual_approvals = {
      require_approver_justification = false
      steps = [{
        approvers = [
          "$iam_principalsets:service_accounts/all",
          "$service_agents:compute"
        ]
      }]
    }
    privileged_access = [
      { role = "roles/viewer" }
    ]
  }
}
