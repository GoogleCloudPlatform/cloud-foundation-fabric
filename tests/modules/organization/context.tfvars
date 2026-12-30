context = {
  access_levels = {
    test = "accessPolicies/1234567890/accessLevels/test"
  }
  bigquery_datasets = {
    test = "projects/test-prod-audit-logs-0/datasets/logs"
  }
  kms_keys = {
    test = "projects/test-kms-0/locations/europe-west8/keyRings/test/cryptoKeys/test"
  }
  condition_vars = {
    organization = {
      id = 1234567890
    }
  }
  custom_roles = {
    myrole_one = "organizations/366118655033/roles/myRoleOne"
    myrole_two = "organizations/366118655033/roles/myRoleTwo"
  }
  email_addresses = {
    default = "foo@example.com"
  }
  folder_ids = {
    test = "folders/1234567890"
  }
  iam_principals = {
    mygroup = "group:test-group@example.com"
    mysa    = "serviceAccount:test@test-project.iam.gserviceaccount.com"
    myuser  = "user:test-user@example.com"
  }
  locations = {
    default = "europe-west8"
  }
  log_buckets = {
    test = "projects/test-prod-audit-logs-0/locations/europe-west8/buckets/audit-logs"
  }
  project_ids = {
    test = "test-prod-audit-logs-0"
  }
  project_numbers = {
    test = "1234567890"
  }
  pubsub_topics = {
    test = "projects/test-prod-audit-logs-0/topics/audit-logs"
  }
  security_policies = {
    test = "locations/global/securityPolicies/1234567890"
  }
  storage_buckets = {
    test = "test-prod-logs-audit-0"
  }
  tag_keys = {
    test = "tagKeys/1234567890"
  }
  tag_values = {
    "test/one" = "tagValues/1234567890"
  }
  tag_vars = {
    organization = {
      env = "1234567890/environment"
    }
  }
}
asset_feeds = {
  test = {
    billing_project = "test-project"
    feed_output_config = {
      pubsub_destination = {
        topic = "$pubsub_topics:test"
      }
    }
  }
}
cloud_armor_policy = {
  policy_id         = "$security_policies:test"
  excluded_folders  = ["$folder_ids:test", "folders/2222222222"]
  excluded_projects = ["$project_numbers:test", "projects/3333333333"]
}
contacts = {
  "$email_addresses:default" = ["ALL"]
}
iam = {
  "$custom_roles:myrole_one" = [
    "$iam_principals:myuser"
  ]
  "roles/viewer" = [
    "$iam_principals:mysa",
    "$iam_principalsets:service_accounts/all"
  ]
}
iam_by_principals = {
  "$iam_principals:mygroup" = [
    "roles/owner",
    "$custom_roles:myrole_one"
  ]
}
iam_by_principals_conditional = {
  "$iam_principals:myuser" = {
    roles = [
      "roles/storage.admin",
      "$custom_roles:myrole_one",
      "$custom_roles:myrole_two"
    ]
    condition = {
      title       = "expires_after_2020_12_31"
      description = "Expiring at midnight of 2020-12-31"
      expression  = "request.time < timestamp(\"2021-01-01T00:00:00Z\")"
    }
  }
}
iam_bindings = {
  myrole_two = {
    role = "$custom_roles:myrole_two"
    members = [
      "$iam_principals:mysa"
    ]
    condition = {
      title      = "Test"
      expression = "resource.matchTag('$${organization.id}/environment', 'development')"
    }
  }
}
iam_bindings_additive = {
  myrole_two = {
    role   = "$custom_roles:myrole_two"
    member = "$iam_principals:myuser"
  }
}
logging_data_access = {
  allServices = {
    ADMIN_READ = {
      exempted_members = ["$iam_principals:mygroup"]
    }
    DATA_READ = {}
  }
}
logging_sinks = {
  test-bq = {
    destination = "$bigquery_datasets:test"
    filter      = "log_id('cloudaudit.googleapis.com/activity')"
    type        = "bigquery"
  }
  test-logging = {
    destination = "$log_buckets:test"
    filter      = "log_id('cloudaudit.googleapis.com/activity')"
    type        = "logging"
  }
  test-project = {
    destination = "$project_ids:test"
    filter      = "log_id('cloudaudit.googleapis.com/activity')"
    type        = "project"
  }
  test-pubsub = {
    description = ""
    destination = "$pubsub_topics:test"
    filter      = "log_id('cloudaudit.googleapis.com/activity')"
    type        = "pubsub"
  }
  test-storage = {
    destination = "$storage_buckets:test"
    filter      = "log_id('cloudaudit.googleapis.com/activity')"
    type        = "storage"
  }
}
logging_settings = {
  kms_key_name     = "$kms_keys:test"
  storage_location = "$locations:default"
}
pam_entitlements = {
  net-admins = {
    max_request_duration = "3600s"
    manual_approvals = {
      require_approver_justification = true
      steps = [{
        approvers                 = ["$iam_principals:mygroup"]
        approver_email_recipients = ["$email_addresses:default"]
      }]
    }
    additional_notification_targets = {
      admin_email_recipients     = ["$email_addresses:default"]
      requester_email_recipients = ["$email_addresses:default"]
    }
    eligible_users = ["$iam_principals:mygroup"]
    privileged_access = [
      { role = "roles/compute.networkAdmin" },
      { role = "roles/compute.admin" },
      { role = "$custom_roles:myrole_two" }
    ]
  }
}
tag_bindings = {
  foo = "$tag_values:test/one"
}
tags = {
  test = {
    id = "$tag_keys:test"
    iam = {
      "roles/tagAdmin"           = ["$iam_principals:mygroup"]
      "$custom_roles:myrole_one" = ["$iam_principals:mygroup"]
    }
    iam_bindings = {
      tag_user = {
        role    = "roles/tagUser"
        members = ["$iam_principals:myuser"]
      }
      tag_user_ctx = {
        role    = "$custom_roles:myrole_two"
        members = ["$iam_principals:myuser"]
        condition = {
          title      = "Test"
          expression = "resource.matchTag('$${organization.id}/environment', 'development')"
        }
      }
    }
    iam_bindings_additive = {
      tag_viewer = {
        role   = "roles/tagViewer"
        member = "$iam_principals:mysa"
      }
      tag_viewer_ctx = {
        role   = "$custom_roles:myrole_two"
        member = "$iam_principals:mysa"
        condition = {
          title      = "Test"
          expression = "resource.matchTag('$${organization.id}/environment', 'development')"
        }
      }
    }
    values = {
      one = {
        id = "$tag_values:test/one"
        iam = {
          "roles/tagAdmin"           = ["$iam_principals:mygroup"]
          "$custom_roles:myrole_one" = ["$iam_principals:mygroup"]
        }
        iam_bindings = {
          tag_user = {
            role    = "roles/tagUser"
            members = ["$iam_principals:myuser"]
          }
          tag_user_ctx = {
            role    = "$custom_roles:myrole_two"
            members = ["$iam_principals:myuser"]
            condition = {
              title      = "Test"
              expression = "resource.matchTag('$${organization.id}/environment', 'development')"
            }
          }
        }
        iam_bindings_additive = {
          tag_viewer = {
            role   = "roles/tagViewer"
            member = "$iam_principals:mysa"
          }
          tag_viewer_ctx = {
            role   = "$custom_roles:myrole_two"
            member = "$iam_principals:mysa"
            condition = {
              title      = "Test"
              expression = "resource.matchTag('$${organization.id}/environment', 'development')"
            }
          }
        }
      }
    }
  }
}

iam_deny_policies = {
  test-policy = {
    display_name = "Test Deny Policy"
    rules = [
      {
        description          = "Test Rule"
        denied_principals    = ["$iam_principals:myuser"]
        denied_permissions   = ["compute.googleapis.com/instances.create"]
        exception_principals = ["$iam_principals:mygroup", "$iam_principals:mysa"]
        denial_condition = {
          title      = "Test Condition"
          expression = "resource.matchTag('$${organization.id}/environment', 'development')"
        }
      }
    ]
  }
}

access_policy = "1234567890"

access_levels = {
  my_level = {
    conditions = [{
      ip_subnetworks = ["10.0.0.0/24"]
      members        = ["user:test-user@example.com"]
    }]
  }
}

context_aware_access_bindings = {
  my_binding = {
    group_key = "$email_addresses:default"
    access_levels = [
      "$access_levels:test",
      "$access_levels:my_level",
      "$access_levels:factory_level"
    ]
  }
}

factories_config = {
  access_levels = "factory-caa/access_levels"
}

org_policies = {
  "iam.disableServiceAccountKeyUpload" = {
    rules = [{
      condition = {
        description = "Org $${organization.id} condition"
        expression  = "resource.matchTag('$${organization.id}/environment', 'development')"
        location    = "org-$${organization.id}"
        title       = "org-$${organization.id}"
      }
      enforce = true
    }]
  }
  "essentialcontacts.managed.allowedContactDomains" = {
    rules = [{
      enforce    = true
      parameters = "{\"allowedDomains\": [\"@$${organization.id}.example.com\"]}"
    }]
  }
  "compute.trustedImageProjects" = {
    rules = [{
      allow = {
        values = ["under:organizations/$${organization.id}"]
      }
    }]
  }
  "dry_run:compute.trustedImageProjects" = {
    rules = [{
      condition = {
        expression = "resource.matchTag('$${organization.id}/environment', 'development')"
        title      = "dry-run-$${organization.id}"
      }
      deny = {
        values = ["under:organizations/$${organization.id}"]
      }
    }]
  }
}
boundary_configs = {
  tag_key = "$${organization.env}"
  boundaries = {
    prod-agents = {
      display_name = "Production Agents"
      tag_value    = "prod"
    }
  }
}
capability_configs = {
  prod-agent-registry = {
    display_name       = "Prod Agent Registry"
    boundaries         = ["prod-agents"]
    management_project = "$project_numbers:test"
  }
}
scc_mute_configs = {
  mute-org-test = {
    description = "Mute test findings"
    filter      = "resource.parent=\"organizations/$${organization.id}\""
    location    = "$locations:default"
  }
}
scc_sha_custom_modules = {
  testCustomModule = {
    description    = "Test custom module"
    location       = "$locations:default"
    recommendation = "Fix test finding"
    severity       = "MEDIUM"
    predicate = {
      expression = "resource.name.startsWith(\"organizations/$${organization.id}\")"
    }
    resource_selector = {
      resource_types = ["cloudkms.googleapis.com/CryptoKey"]
    }
  }
}
