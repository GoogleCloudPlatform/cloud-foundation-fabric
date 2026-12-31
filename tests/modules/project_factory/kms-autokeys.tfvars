# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

data_defaults = {
  billing_account = "012345-67890A-ABCDEF"
  locations = {
    storage = "us"
  }
  parent = "folders/1234567890"
  prefix = "test-pf"
}
factories_config = {
  basepath = "./kms-autokeys"
}
