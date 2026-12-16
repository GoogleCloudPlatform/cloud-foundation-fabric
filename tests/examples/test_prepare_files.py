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

import types

import pytest

from .test_plan import prepare_files
from .utils import File


def _make_example(files=None, fixtures=None):
  return types.SimpleNamespace(files=files or {}, fixtures=fixtures or {})


def test_prepare_files_valid(tmp_path):
  fixture_hcl = 'resource "null_resource" "x" {}\n'
  example = _make_example(
      files={'cfg': File('data/config.yaml', 'key: value\n')},
      fixtures={'extra': fixture_hcl},
  )
  prepare_files(example, tmp_path, 'cfg', 'extra,fixtures/gcs.tf')

  assert (tmp_path / 'data' / 'config.yaml').read_text() == 'key: value\n'
  assert (tmp_path / 'extra.tf').read_text() == fixture_hcl
  assert (tmp_path / 'gcs.tf').is_symlink()


@pytest.mark.parametrize('invalid_path', [
    '/tmp/out.txt',
    '../out.txt',
    'sub/../../out.txt',
    '.',
])
def test_prepare_files_rejects_invalid_paths(tmp_path, invalid_path):
  example = _make_example(files={'invalid': File(invalid_path, 'x')})
  with pytest.raises(ValueError):
    prepare_files(example, tmp_path, 'invalid', None)


def test_prepare_files_rejects_symlink_outside_dir(tmp_path):
  outside = tmp_path.parent / f'{tmp_path.name}-outside'
  outside.mkdir()
  (tmp_path / 'fabric').symlink_to(outside)

  example = _make_example(files={'invalid': File('fabric/sample.txt', 'x')})
  with pytest.raises(ValueError):
    prepare_files(example, tmp_path, 'invalid', None)
  assert not (outside / 'sample.txt').exists()


@pytest.mark.parametrize('invalid_fixture', [
    '../sample',
    '/tmp/sample',
    'fixtures/../pytest.ini',
    'fixtures//tmp/sample.tf',
])
def test_prepare_files_rejects_invalid_fixtures(tmp_path, invalid_fixture):
  example = _make_example(fixtures={invalid_fixture: 'x'})
  with pytest.raises(ValueError):
    prepare_files(example, tmp_path, None, invalid_fixture)


def test_generate_plan_summary_prepare_files_rejects_invalid_paths(tmp_path):
  pytest.importorskip('click')
  from tools import generate_plan_summary

  outside = tmp_path.parent / f'{tmp_path.name}-outside-gen'
  outside.mkdir()
  (tmp_path / 'fabric').symlink_to(outside)

  files = {
      'abs': File('/tmp/out.txt', 'x'),
      'rel': File('../out.txt', 'x'),
      'sym': File('fabric/sample.txt', 'x'),
  }
  for key in files:
    with pytest.raises(ValueError):
      generate_plan_summary.prepare_files(tmp_path, files, {}, key, None)

  with pytest.raises(ValueError):
    generate_plan_summary.prepare_files(tmp_path, {}, {}, None,
                                        'fixtures/../pytest.ini')
  assert not (outside / 'sample.txt').exists()
