/**
 * Copyright 2025 Google LLC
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

import {
  for_each = local.organization_id != null ? var.contacts_imports : {}
  id       = "organizations/${local.organization_id}/contacts/${each.value}"
  to       = module.organization[0].google_essential_contacts_contact.contact[each.key]
}

import {
  for_each = local.organization_id != null ? var.custom_roles_imports : {}
  id       = "organizations/${local.organization_id}/roles/${each.value}"
  to       = module.organization[0].google_organization_iam_custom_role.roles[each.key]
}

import {
  for_each = toset(local.organization_id != null ? var.org_policies_imports : [])
  id       = "organizations/${local.organization_id}/policies/${each.key}"
  to       = module.organization-iam[0].google_org_policy_policy.default[each.key]
}
