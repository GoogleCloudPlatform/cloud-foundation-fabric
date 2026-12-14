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

module "folder-networking" {
  source = "../fabric/modules/folder"
  parent = "organizations/123456789012"
  name   = "Networking"

  iam_bindings_additive = {
    project-iam-viewer = {
      role   = "organizations/123456789012/roles/projectIamViewer"
      member = "serviceAccount:iac-pf-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    sp-net-admin = {
      role   = "organizations/123456789012/roles/serviceProjectNetworkAdmin"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    cond-dp-iam-admin = {
      role   = "roles/resourcemanager.projectIamAdmin"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
      condition = {
        title      = "Data platform delegated IAM grant."
        expression = "api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly([\n  'organizations/123456789012/roles/serviceProjectNetworkAdmin'\n])\n"
      }
    }
  }
}

module "folder-playground" {
  source = "../fabric/modules/folder"
  parent = "organizations/123456789012"
  name   = "Playground"

  iam_bindings_additive = {
    sp-net-admin = {
      role   = "organizations/123456789012/roles/serviceProjectNetworkAdmin"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    browser = {
      role   = "roles/browser"
      member = "serviceAccount:test-sa-0@acme-app-simple.iam.gserviceaccount.com"
    }
  }
}

module "folder-autokey-test" {
  source = "../fabric/modules/folder"
  parent = module.folder-playground.id
  name   = "Autokey Test"

  iam_bindings_additive = {
    folder-admin = {
      role   = "roles/resourcemanager.folderAdmin"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
    folder-editor = {
      role   = "roles/resourcemanager.folderEditor"
      member = "serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
    }
  }
}

import {
  to = module.folder-networking.google_folder.folder[0]
  id = "folders/100000000001"
}

import {
  to = module.folder-networking.google_folder_iam_member.bindings["project-iam-viewer"]
  id = "folders/100000000001 organizations/123456789012/roles/projectIamViewer serviceAccount:iac-pf-ro@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.folder-networking.google_folder_iam_member.bindings["sp-net-admin"]
  id = "folders/100000000001 organizations/123456789012/roles/serviceProjectNetworkAdmin serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.folder-networking.google_folder_iam_member.bindings["cond-dp-iam-admin"]
  id = "folders/100000000001 roles/resourcemanager.projectIamAdmin serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com Data platform delegated IAM grant."
}

import {
  to = module.folder-playground.google_folder.folder[0]
  id = "folders/100000000002"
}

import {
  to = module.folder-playground.google_folder_iam_member.bindings["sp-net-admin"]
  id = "folders/100000000002 organizations/123456789012/roles/serviceProjectNetworkAdmin serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.folder-playground.google_folder_iam_member.bindings["browser"]
  id = "folders/100000000002 roles/browser serviceAccount:test-sa-0@acme-app-simple.iam.gserviceaccount.com"
}

import {
  to = module.folder-autokey-test.google_folder.folder[0]
  id = "folders/100000000003"
}

import {
  to = module.folder-autokey-test.google_folder_iam_member.bindings["folder-admin"]
  id = "folders/100000000003 roles/resourcemanager.folderAdmin serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
}

import {
  to = module.folder-autokey-test.google_folder_iam_member.bindings["folder-editor"]
  id = "folders/100000000003 roles/resourcemanager.folderEditor serviceAccount:iac-pf-rw@acme-prod-iac-org-0.iam.gserviceaccount.com"
}
