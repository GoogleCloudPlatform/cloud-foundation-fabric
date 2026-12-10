#!/usr/bin/env python3
# /// script
# dependencies = [
#   "click",
# ]
# ///

# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import click
import collections
import logging
import json

from pathlib import Path

DOC = '\n\n'.join(
    ('# {title}', '<!-- markdownlint-disable MD036 -->', '## Properties',
     '{properties}', '## Definitions', '{definitions}'))

Array = collections.namedtuple('Array', 'name items default', defaults=[None])
Boolean = collections.namedtuple('Boolean', 'name default')
Integer = collections.namedtuple('Integer', 'name default enum')
AnyOf = collections.namedtuple('AnyOf', 'name default pattern types')
AllOf = collections.namedtuple('AllOf', 'name properties required',
                               defaults=[None])
Null = collections.namedtuple('Null', 'name')
OneOf = collections.namedtuple('OneOf', 'name properties')
OneOfRequired = collections.namedtuple('OneOfRequired', 'groups')
Number = collections.namedtuple('Number', 'name default enum')
Object = collections.namedtuple(
    'Object', 'name required additional pattern properties defs one_of',
    defaults=[None])
Reference = collections.namedtuple('Reference', 'name to')
String = collections.namedtuple('String', 'name default enum pattern')


def _is_forbidden(node):
  'Returns True if a property schema forbids the property.'
  return node is False or (isinstance(node, dict) and
                           set(node.keys()) == {'not'})


def _fmt_req_group(group):
  'Formats a list of required property names.'
  if len(group) == 1:
    return f'`{group[0]}`'
  return '(' + ', '.join(f'`{k}`' for k in group) + ')'


def _parse_one_of(nodes, name=None):
  'Parses structural branches of a oneOf list, or required-only constraints.'
  branches = []
  for p in nodes:
    if not isinstance(p, dict):
      continue
    if 'type' in p or '$ref' in p:
      branches.append(parse_node(p))
    elif 'oneOf' in p:
      el = _parse_one_of(p['oneOf'], p.get('title'))
      if isinstance(el, OneOf):
        branches.append(el)
    elif ('properties' in p or 'patternProperties' in p or
          isinstance(p.get('additionalProperties'), dict)):
      el = parse_node(p)
      if (el.properties or el.pattern or el.additional or
          isinstance(el.one_of, OneOf)):
        branches.append(el)
  if branches:
    return OneOf(name, branches)
  req_groups = [
      p['required'] for p in nodes if isinstance(p, dict) and p.get('required')
  ]
  return OneOfRequired(req_groups) if req_groups else None


def _parse_all_of(nodes, name=None):
  'Parses structural branches and required constraints of an allOf list.'
  branches = []
  required = []
  for p in nodes:
    if not isinstance(p, dict):
      continue
    if 'required' in p:
      for r in p['required']:
        if r not in required:
          required.append(r)
    if 'type' in p or '$ref' in p:
      branches.append(parse_node(p))
    elif 'oneOf' in p:
      el = _parse_one_of(p['oneOf'], p.get('title'))
      if isinstance(el, OneOf):
        branches.append(el)
    elif ('properties' in p or 'patternProperties' in p or
          isinstance(p.get('additionalProperties'), dict)):
      el = parse_node(p)
      if (el.properties or el.pattern or el.additional or
          isinstance(el.one_of, OneOf)):
        branches.append(el)
  if not branches and not required:
    return None
  return AllOf(name, branches, required)


def parse_node(node, name=None):
  'Parses a node recursively.'
  logging.debug(f'parse {name} type {node.get("type")}')
  name = name or node.get('title')
  el_type = node.get('type')
  if (el_type is None and '$ref' not in node and
      ('properties' in node or 'patternProperties' in node or
       isinstance(node.get('additionalProperties'), dict))):
    el_type = 'object'
  default = node.get('default')
  enum = node.get('enum')
  pattern = node.get('pattern')
  if isinstance(el_type, list):
    logging.debug(f'return any of for {el_type}')
    return AnyOf(name, default, pattern, el_type)
  match el_type:
    case 'array':
      items = node.get('items')
      items = parse_node(items, 'items') if items else None
      el = Array(name, items, default)
    case 'boolean':
      el = Boolean(name, default)
    case 'object':
      logging.debug('  start object parsing')
      additional = node.get('additionalProperties')
      if isinstance(additional, dict):
        if 'type' in additional or '$ref' in additional:
          logging.debug('    additional as typed dict')
          additional = parse_node(additional)
        elif 'oneOf' in additional:
          additional = _parse_one_of(additional['oneOf'])
        elif 'allOf' in additional:
          additional = _parse_all_of(additional['allOf'])
      one_of = _parse_one_of(node['oneOf']) if 'oneOf' in node else None
      el = Object(name, node.get('required', []), additional, [], [], [],
                  one_of)
      properties = node.get('properties')
      if properties:
        for k, v in properties.items():
          if not _is_forbidden(v):
            el.properties.append(parse_node(v, k))
      pattern = node.get('patternProperties')
      if pattern:
        for k, v in pattern.items():
          el.pattern.append(parse_node(v, k))
      defs = node.get('$defs')
      if defs:
        for k, v in defs.items():
          el.defs.append(parse_node(v, k))
      logging.debug('  end object parsing')
    case 'integer':
      el = Integer(name, default, enum)
    case 'null':
      el = Null(name)
    case 'number':
      el = Number(name, default, enum)
    case 'string':
      el = String(name, default, enum, pattern)
    case _:
      ref = node.get('$ref')
      if ref:
        el = Reference(name, ref.split('/')[-1])
      elif 'oneOf' in node:
        el = _parse_one_of(node['oneOf'], name)
        if not isinstance(el, OneOf):
          raise ValueError(f'{name} {el_type}')
      elif 'allOf' in node:
        el = _parse_all_of(node['allOf'], name)
        if not el:
          raise ValueError(f'{name} {el_type}')
      else:
        raise ValueError(f'{name} {el_type}')
  # logging.debug(f'return {el}')
  return el


def render_node(el, level=0, required=False, f_name=lambda f: f'**{f}**',
                skip_name=False):
  'Renders a node.'
  buffer = []
  defs_buffer = []
  indent = ''
  t = el.__class__.__name__.lower()
  r = '⁺' if required else ''
  if level > 0:
    indent = '  ' * (level - 1)
    if skip_name:
      buffer.append(f'{indent}- {r}*{t}*')
    else:
      buffer.append(f'{indent}- {r}{f_name(el.name)}: *{t}*')
  match t:
    case 'object':
      if isinstance(el.additional, bool):
        val = 'true' if el.additional else 'false'
        if level == 0:
          buffer.append(f'*additional properties: {val}*\n')
        else:
          buffer.append(f'{indent}  <br>*additional properties: {val}*')
      elif el.additional:
        add = el.additional
        req_suffix = ''
        if isinstance(add, AllOf):
          if add.required:
            req = ', '.join(f'`{k}`' for k in add.required)
            req_suffix = f', *required: {req}*'
          if len(add.properties) == 1:
            add = add.properties[0]
        if isinstance(add, Reference):
          label = f'reference([{add.to}](#refs-{add.to}))'
        else:
          label = add.__class__.__name__.lower()
        if level == 0:
          buffer.append(f'*additional properties: {label}*{req_suffix}\n')
        else:
          buffer.append(
              f'{indent}  <br>*additional properties: {label}*{req_suffix}')
        if isinstance(add, (OneOf, AllOf)):
          for p in add.properties:
            buffer.append(render_node(p, level + 1, skip_name=True))
        elif isinstance(add,
                        Object) and (add.properties or add.pattern or
                                     add.additional is not None or add.one_of):
          buffer.append(render_node(add, level + 1, skip_name=True))
        elif isinstance(add, Array) and add.items:
          buffer.append(render_node(add.items, level + 1, f_name=str))
      if isinstance(el.one_of, OneOfRequired):
        req = ' | '.join(_fmt_req_group(g) for g in el.one_of.groups)
        if level == 0:
          buffer.append(f'*one of required: {req}*\n')
        else:
          buffer.append(f'{indent}  <br>*one of required: {req}*')
      if el.properties:
        for p in el.properties:
          buffer.append(render_node(p, level + 1, p.name in el.required))
      if el.pattern:
        for p in el.pattern:
          buffer.append(render_node(p, level + 1,
                                    f_name=lambda n: f'**`{n}`**'))
      if isinstance(el.one_of, OneOf):
        buffer.append(render_node(el.one_of, level + 1, skip_name=True))
      if level == 0 and el.defs:
        for p in el.defs:
          defs_buffer.append(
              render_node(p, 1,
                          f_name=lambda n: f'**{n}**<a name="refs-{n}"></a>'))
    case 'array':
      if el.items:
        buffer.append(render_node(el.items, level + 1, f_name=str))
    case 'reference':
      if skip_name:
        buffer[-1] = f'{indent}- *reference([{el.to}](#refs-{el.to}))*'
      else:
        buffer[-1] = (
            f'{indent}- {f_name(el.name)}: *reference([{el.to}](#refs-{el.to}))*'
        )
    case 'allof':
      if el.required:
        req = ', '.join(f'`{k}`' for k in el.required)
        buffer.append(f'{indent}  <br>*required: {req}*')
      for p in el.properties:
        buffer.append(render_node(p, level + 1, skip_name=True))
    case 'oneof':
      for p in el.properties:
        buffer.append(render_node(p, level + 1, skip_name=True))
    case 'anyof':
      if skip_name:
        buffer[-1] = f'{indent}- {r}*({"|".join(el.types)})*'
      else:
        buffer[-1] = f'{indent}- {r}{f_name(el.name)}: *({"|".join(el.types)})*'
      if el.pattern:
        buffer.append(f'{indent}  <br>*pattern: `{el.pattern}`*')
    case 'integer' | 'number' | 'string':
      details = []
      if el.default:
        details.append(f'*default: {el.default}*')
      if el.enum:
        details.append(f'*enum: {el.enum}*')
      if getattr(el, 'pattern', None):
        details.append(f'*pattern: {el.pattern}*')
      if details:
        buffer.append(f'{indent}  <br>{", ".join(details)}')
  if level == 0:
    return '\n'.join(buffer), '\n'.join(defs_buffer)
  return '\n'.join(buffer)


@click.command()
@click.argument('paths', type=str, nargs=-1)
def main(paths=None):
  'Main entry point. Wires together parsing and rendering functions.'
  paths = paths or ['.']
  for p in paths:
    logging.debug(f'path {p}')
    p = Path(p)
    schemas = [p] if p.is_file() else list(p.glob('**/*.schema.json'))
    for f in schemas:
      logging.info(f'schema {f}')
      try:
        schema = json.load(f.open())
      except json.JSONDecodeError as e:
        raise SystemExit(f'error decoding file {f}: {e.args[0]}')
      tree = parse_node(schema)
      props, defs = render_node(tree)
      doc = DOC.format(title=schema.get('title'), properties=props,
                       definitions=defs or '').strip()
      f_doc = f.with_suffix('.md')
      f_doc.write_text(f'{doc}\n')
      logging.info(f'doc {f}')


if __name__ == '__main__':
  logging.basicConfig(level=logging.INFO)
  main()
