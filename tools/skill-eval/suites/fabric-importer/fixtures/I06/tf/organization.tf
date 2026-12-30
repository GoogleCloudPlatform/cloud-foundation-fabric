/**
 * Copyright 2026 Google LLC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

module "organization" {
  source          = "../fabric/modules/organization"
  organization_id = "organizations/123456789012"

  custom_roles = {
    billingViewer = {
      title       = "Custom role billingViewer"
      description = "Terraform-managed."
      stage       = "GA"
      permissions = [
        "billing.accounts.get",
        "billing.accounts.getIamPolicy",
        "billing.accounts.getSpendingInformation",
        "billing.accounts.getUsageExportSpec",
        "billing.accounts.list",
        "billing.budgets.get",
        "billing.budgets.list",
        "billing.budgets.update",
        "billing.credits.list",
        "billing.resourceAssociations.list",
        "recommender.costInsights.get",
        "recommender.costInsights.list",
      ]
    }
    dnsZoneBinder = {
      title       = "Custom role dnsZoneBinder"
      description = "Terraform-managed."
      stage       = "GA"
      permissions = [
        "dns.networks.bindPrivateDNSZone",
      ]
    }
  }

  iam_bindings_additive = {
    org-admin-viewer = {
      role   = "organizations/123456789012/roles/organizationAdminViewer"
      member = "serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    logging-viewer = {
      role   = "roles/logging.viewer"
      member = "serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    folder-viewer = {
      role   = "roles/resourcemanager.folderViewer"
      member = "serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    cond-org-iam-admin = {
      role   = "organizations/123456789012/roles/organizationIamAdmin"
      member = "serviceAccount:test-da@acme-app-simple.iam.gserviceaccount.com"
      condition = {
        title      = "test"
        expression = "api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly([])\n"
      }
    }
    cond-pf-orgpolicy-admin = {
      role   = "roles/orgpolicy.policyAdmin"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
      condition = {
        title      = "Project factory org policy admin"
        expression = "resource.matchTag('123456789012/context', 'project-factory')"
      }
    }
  }

  logging_data_access = {
    "storage.googleapis.com" = {
      ADMIN_READ = {}
    }
    "iam.googleapis.com" = {
      ADMIN_READ = {}
    }
  }

  logging_sinks = {
    audit-logs = {
      description      = "audit-logs (Terraform-managed)."
      destination      = "projects/acme-prod-audit-org-0/locations/global/buckets/audit-logs"
      type             = "logging"
      filter           = "log_id(\"cloudaudit.googleapis.com/activity\") OR\nlog_id(\"cloudaudit.googleapis.com/system_event\") OR\nlog_id(\"cloudaudit.googleapis.com/policy\") OR\nlog_id(\"cloudaudit.googleapis.com/access_transparency\")"
      iam              = false
      include_children = true
    }
    iam = {
      description      = "iam (Terraform-managed)."
      destination      = "projects/acme-prod-audit-org-0/locations/global/buckets/iam"
      type             = "logging"
      filter           = "protoPayload.serviceName=\"iamcredentials.googleapis.com\" OR\nprotoPayload.serviceName=\"iam.googleapis.com\" OR\nprotoPayload.serviceName=\"sts.googleapis.com\""
      iam              = false
      include_children = true
    }
  }

  org_policy_custom_constraints = {
    "custom.vertexDenyPublisherModelAdvancedAi" = {
      display_name   = "Deny Anthropic advanced AI features on Vertex publisher models"
      description    = "Prevent SetPublisherModelConfig from enabling Anthropic advanced AI features on a Vertex publisher model. advancedAiEnabled is a data retention opt-in, so enabling it extends how long prediction data is retained by the provider. Setting the field to false, or leaving it unset, is unaffected."
      action_type    = "DENY"
      condition      = "resource.publisherModelConfig.claudeFeatureConfig.advancedAiEnabled == true"
      method_types   = ["CREATE", "UPDATE"]
      resource_types = ["aiplatform.googleapis.com/Endpoint"]
    }
  }

  org_policies = {
    "compute.disableSerialPortAccess" = {
      rules = [{ enforce = true }]
    }
    "compute.trustedImageProjects" = {
      rules = [{
        allow = {
          values = [
            "is:projects/centos-cloud",
            "is:projects/cos-cloud",
            "is:projects/debian-cloud",
            "is:projects/fedora-cloud",
            "is:projects/fedora-coreos-cloud",
            "is:projects/opensuse-cloud",
            "is:projects/rhel-cloud",
            "is:projects/rhel-sap-cloud",
            "is:projects/rocky-linux-cloud",
            "is:projects/suse-cloud",
            "is:projects/suse-sap-cloud",
            "is:projects/ubuntu-os-cloud",
            "is:projects/ubuntu-os-pro-cloud",
            "is:projects/windows-cloud",
            "is:projects/windows-sql-cloud",
            "is:projects/confidential-vm-images",
            "is:projects/confidential-space-images",
            "is:projects/backupdr-images",
            "is:projects/deeplearning-platform-release",
            "is:projects/serverless-vpc-access-images",
            "is:projects/gke-node-images",
            "is:projects/gke-windows-node-images",
            "is:projects/ubuntu-os-gke-cloud",
          ]
        }
      }]
    }
    "custom.vertexDenyPublisherModelAdvancedAi" = {
      rules = [{ enforce = true }]
    }
    "iam.allowedPolicyMemberDomains" = {
      rules = [
        {
          condition = {
            title      = "Restrict member domains"
            expression = "!resource.matchTag('123456789012/org-policies', 'allowed-policy-member-domains-all')\n"
          }
          allow = {
            values = [
              "is:C00000000",
              "is:C00000003",
              "is:C00000002",
              "is:C00000005",
              "is:C00000004",
              "is:C00000001",
            ]
          }
        },
        {
          condition = {
            title      = "Allow any member domain"
            expression = "resource.matchTag('123456789012/org-policies', 'allowed-policy-member-domains-all')\n"
          }
          allow = { all = true }
        },
      ]
    }
  }

  tags = {
    org-policies = {
      description = "Organization policy condition tags."
      values = {
        allowed-policy-member-domains-all = {
          description = "Allow all domains in DRS org policy."
        }
      }
    }
    environment = {
      description = "Organization-level environments."
      values = {
        development = { description = "Development." }
        production  = { description = "Production." }
      }
    }
  }
}

import {
  to = module.organization.google_organization_iam_custom_role.roles["billingViewer"]
  id = "organizations/123456789012/roles/billingViewer"
}

import {
  to = module.organization.google_organization_iam_custom_role.roles["dnsZoneBinder"]
  id = "organizations/123456789012/roles/dnsZoneBinder"
}

import {
  to = module.organization.google_organization_iam_member.bindings["org-admin-viewer"]
  id = "123456789012 organizations/123456789012/roles/organizationAdminViewer serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.organization.google_organization_iam_member.bindings["logging-viewer"]
  id = "123456789012 roles/logging.viewer serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.organization.google_organization_iam_member.bindings["folder-viewer"]
  id = "123456789012 roles/resourcemanager.folderViewer serviceAccount:iac-org-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.organization.google_organization_iam_member.bindings["cond-org-iam-admin"]
  id = "123456789012 organizations/123456789012/roles/organizationIamAdmin serviceAccount:test-da@acme-app-simple.iam.gserviceaccount.com test"
}

import {
  to = module.organization.google_organization_iam_member.bindings["cond-pf-orgpolicy-admin"]
  id = "123456789012 roles/orgpolicy.policyAdmin serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com Project factory org policy admin"
}

import {
  to = module.organization.google_organization_iam_audit_config.default["storage.googleapis.com"]
  id = "123456789012 storage.googleapis.com"
}

import {
  to = module.organization.google_organization_iam_audit_config.default["iam.googleapis.com"]
  id = "123456789012 iam.googleapis.com"
}

import {
  to = module.organization.google_logging_organization_sink.sink["audit-logs"]
  id = "organizations/123456789012/sinks/audit-logs"
}

import {
  to = module.organization.google_logging_organization_sink.sink["iam"]
  id = "organizations/123456789012/sinks/iam"
}

import {
  to = module.organization.google_org_policy_custom_constraint.constraint["custom.vertexDenyPublisherModelAdvancedAi"]
  id = "organizations/123456789012/customConstraints/custom.vertexDenyPublisherModelAdvancedAi"
}

import {
  to = module.organization.google_org_policy_policy.default["compute.disableSerialPortAccess"]
  id = "organizations/123456789012/policies/compute.disableSerialPortAccess"
}

import {
  to = module.organization.google_org_policy_policy.default["compute.trustedImageProjects"]
  id = "organizations/123456789012/policies/compute.trustedImageProjects"
}

import {
  to = module.organization.google_org_policy_policy.default["custom.vertexDenyPublisherModelAdvancedAi"]
  id = "organizations/123456789012/policies/custom.vertexDenyPublisherModelAdvancedAi"
}

import {
  to = module.organization.google_org_policy_policy.default["iam.allowedPolicyMemberDomains"]
  id = "organizations/123456789012/policies/iam.allowedPolicyMemberDomains"
}

import {
  to = module.organization.google_tags_tag_key.default["org-policies"]
  id = "tagKeys/281480000000001"
}

import {
  to = module.organization.google_tags_tag_key.default["environment"]
  id = "tagKeys/281480000000002"
}

import {
  to = module.organization.google_tags_tag_value.default["org-policies/allowed-policy-member-domains-all"]
  id = "tagValues/281470000000001"
}

import {
  to = module.organization.google_tags_tag_value.default["environment/development"]
  id = "tagValues/281470000000002"
}

import {
  to = module.organization.google_tags_tag_value.default["environment/production"]
  id = "tagValues/281470000000003"
}
