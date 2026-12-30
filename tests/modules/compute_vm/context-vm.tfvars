attached_disks = {
  data-0 = {}
}
context = {
  addresses = {
    ext-test-0 = "35.10.10.10"
    int-test-0 = "10.0.0.10"
  }
  condition_vars = {
    ports = {
      ssh = "22"
    }
  }
  custom_roles = {
    myrole_one = "organizations/366118655033/roles/myRoleOne"
  }
  iam_principals = {
    mygroup = "group:test-group@example.com"
    mysa    = "serviceAccount:test-sa@example.iam.gserviceaccount.com"
  }
  kms_keys = {
    test = "projects/foo-prod-sec-core/locations/global/keyRings/prod-global-default/cryptoKeys/compute"
  }
  locations = {
    ew8a = "europe-west8-a"
  }
  networks = {
    test = "projects/foo-dev-net-spoke-0/global/networks/dev-spoke-0"
  }
  project_ids = {
    test = "foo-test-0"
  }
  subnets = {
    test = "projects/foo-dev-net-spoke-0/regions/europe-west1/subnetworks/gce"
  }
  tag_values = {
    "test/one" = "tagValues/1234567890"
  }
  tag_vars = {
    projects = {
      "test-00" = {
        test = "foo-test-0/dynamic_test"
      }
    }
  }
}
encryption = {
  encrypt_boot      = true
  kms_key_self_link = "$kms_keys:test"
}
iam = {
  "$custom_roles:myrole_one" = [
    "$iam_principals:mygroup"
  ]
}
iap_tunnel_iam = {
  "$custom_roles:myrole_one" = [
    "$iam_principals:mygroup"
  ]
}
iap_tunnel_iam_bindings = {
  tunnel-conditional = {
    role    = "$custom_roles:myrole_one"
    members = ["$iam_principals:mygroup"]
    condition = {
      title      = "ssh-only"
      expression = "destination.port == $${ports.ssh}"
    }
  }
}
iap_tunnel_iam_bindings_additive = {
  tunnel-additive = {
    role   = "$custom_roles:myrole_one"
    member = "$iam_principals:mygroup"
    condition = {
      title      = "ssh-only-additive"
      expression = "destination.port == $${ports.ssh}"
    }
  }
}
name = "test"
network_interfaces = [{
  network    = "$networks:test"
  subnetwork = "$subnets:test"
  nat        = true
  addresses = {
    external = "$addresses:ext-test-0"
    internal = "$addresses:int-test-0"
  }
}]
project_id = "$project_ids:test"
scratch_disks = {
  count = 1
  size  = 3000
}
service_account = {
  email = "$iam_principals:mysa"
}
tag_bindings = {
  bar = "tagValues/1234567891"
  baz = "$tag_values:test/one"
  foo = "$${projects[\"test-00\"].test}/cc-123"
}
zone = "$locations:ew8a"
