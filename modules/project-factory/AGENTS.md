# Project Factory Module — Agent Instructions

Before changing any `local`, `output`, `context` block, `for_each`, `depends_on`, or module call in `modules/project-factory`, read [DEPENDENCIES.md](DEPENDENCIES.md).

This module uses an explicitly designed, six-layer dependency matrix (`folder-1..4` -> `projects` -> `service-accounts` / `automation-service-accounts` / `kms` -> `projects-iam` -> encrypted sub-resources -> `folder-1..4-iam`) so cross-references between folders, projects, IAM, KMS, and logging sinks stay acyclic under Terraform's single-node `local` and `variable` graph semantics. Do not repoint `local.project_ids`, `local.folder_ids`, or `output "project_ids"` to Pass 2 (`projects-iam` or `folder-*-iam`) to fix downstream ordering issues; follow the caller-side convention in [DEPENDENCIES.md](DEPENDENCIES.md#caller-side-ordering-convention) instead.

When adding a new sub-resource, output, or cross-pass reference here, verify which layer it belongs in, check whether it pulls `local.outputs_projects` or a Pass 1 context local into a later layer, and update [DEPENDENCIES.md](DEPENDENCIES.md) in the same change.
