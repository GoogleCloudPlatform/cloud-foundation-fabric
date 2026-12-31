context = {
  project_ids = {
    test = "foo-test-0"
  }
}
project_id     = "my-project"
id             = "dataset_0"
dataset_access = true
access = {
  owner = { role = "OWNER", type = "special_group" }
}
access_identities = {
  owner = "projectOwners"
}
authorized_datasets = [{
  project_id = "$project_ids:test"
  dataset_id = "datasets"
}]
authorized_routines = [{
  project_id = "$project_ids:test"
  dataset_id = "routines"
  routine_id = "routine_0"
}]
authorized_views = [{
  project_id = "$project_ids:test"
  dataset_id = "views"
  table_id   = "view_0"
}]
