name        = "my-gateway"
project_id  = "my-project-id"
region      = "europe-west1"
access_path = "AGENT_TO_ANYWHERE"

context = {
  condition_vars = {
    rule = {
      expr = "destination.unregistered.method == 'GET' || destination.unregistered.method == 'HEAD'"
    }
  }
}

access_policies = {
  egress = {
    rules = {
      single-host = {
        description        = "single-host"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["ocr.example.com"]
      }
      single-host-dedup-case = {
        description        = "single-host-dedup-case"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["Ocr.Example.COM", "ocr.example.com"]
      }
      single-host-empty-condition = {
        description        = "single-host-empty-condition"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["ocr.example.com"]
        condition          = ""
      }
      multi-host-dedup = {
        description        = "multi-host-dedup"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["b.example.com", "A.Example.com", "b.example.com", "c.example.com"]
      }
      multi-host-mtls-rep = {
        description = "multi-host-mtls-rep"
        principals  = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = [
          "firestore.mtls.googleapis.com",
          "cloudresourcemanager.mtls.googleapis.com",
          "aiplatform.eu.rep.googleapis.com",
        ]
      }
      unregistered-with-and = {
        description        = "unregistered-with-and"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["ocr.example.com"]
        condition          = "destination.unregistered.path.startsWith('/v2') && destination.unregistered.method == 'POST'"
      }
      unregistered-with-or = {
        description        = "unregistered-with-or"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["ocr.example.com"]
        condition          = "destination.unregistered.method == 'GET' || destination.unregistered.method == 'POST'"
      }
      unregistered-with-templated-or = {
        description        = "unregistered-with-templated-or"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = ["ocr.example.com"]
        condition          = "$${rule.expr}"
      }
      registry-with-or = {
        description = "registry-with-or"
        principals  = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        registry    = true
        condition   = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
      }
      mcp-with-or = {
        description   = "mcp-with-or"
        principals    = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        mcp_server_id = "weather"
        condition     = "destination.agent_registry.mcp_server.tool.name == 'a' || destination.agent_registry.mcp_server.tool.name == 'b'"
      }
      null-hosts-with-raw-or = {
        description        = "null-hosts-with-raw-or"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = null
        condition          = "destination.unregistered.host.endsWith('.example.com') || destination.unregistered.host == 'partner.example.org'"
      }
      null-hosts-with-agent = {
        description        = "null-hosts-with-agent"
        principals         = ["serviceAccount:sa@my-project-id.iam.gserviceaccount.com"]
        unregistered_hosts = null
        agent_id           = "partner-agent"
      }
    }
  }
}
