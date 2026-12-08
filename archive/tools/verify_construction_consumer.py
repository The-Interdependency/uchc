# SPDX-License-Identifier: FSL-1.1-ALv2
"""Compare grammar and ordered-tree receipts from the pinned forge with the installed UCHC package."""
import importlib
import json
from pathlib import Path
import sys

import uchc_construction
from uchc_construction import ordered_tree, records


def compare(forge):
    # Only the read-only forge checkout may supply the consumer and historical reference.
    assert Path(uchc_construction.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    assert Path(ordered_tree.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    sys.path.insert(0, str(forge))
    scope = 'integration.uchc.grammar_inventory.'
    geometry = importlib.import_module(scope + 'geometry')
    legacy = importlib.import_module(scope + 'void')
    syntax = {'name': 'java', 'rules': {'unit': {'type': 'SEQ', 'members': [
        {'type': 'STRING', 'value': 'yield'}, {'type': 'STRING', 'value': ';'}]}}}
    pin = {'profile': 'construction-migration-witness'}
    historical = geometry.close_production('java', syntax, 'unit', pin)
    assert geometry.spelling_slots is legacy.spelling_slots
    sys.modules[scope + 'void'] = uchc_construction
    geometry = importlib.reload(geometry)
    assert geometry.spelling_slots is uchc_construction.spelling_slots
    candidate = geometry.close_production('java', syntax, 'unit', pin)
    assert candidate == historical
    assert geometry.recover_production(candidate) == ('java', 'unit', syntax['rules']['unit'], pin)

    sys.path.insert(0, str(forge / 'research/rust-gonol'))
    from rust_gonol import ordered_ir
    tree = ('packet', (True, 1, '1', '', (), 'ë', 'e\u0308'), (2, 2))
    profile = 'uchc.migration-witness/1'
    before = ordered_ir.close_tree(tree, profile)
    after = ordered_tree.close_tree(tree, profile)
    assert before == after
    assert ordered_ir.tree_bytes(ordered_ir.recover_tree(after, profile)) == ordered_tree.tree_bytes(tree)
    assert ordered_tree.tree_bytes(ordered_tree.recover_tree(before, profile)) == ordered_ir.tree_bytes(tree)
    old_records = importlib.import_module('integration.uchc.skill_resolver.geometry')
    record = {'dimensions': [True, 1, 1.0, None, {}], 'identity': {'name': 'Å'}}
    old_packet = old_records.encode_record(record)
    new_packet = records.encode_record(record)
    assert new_packet == old_packet
    def encode(item):
        return json.dumps(item, sort_keys=True, allow_nan=False)
    assert encode(records.decode_record(old_packet)) == encode(old_records.decode_record(new_packet)) == encode(record)
    roots = {'grammar_root': candidate['graph']['root'], 'tree_root': after['closed_receipt'],
             'record_root': new_packet['graph']['root']}
    assert roots == {
        'grammar_root': '10eb0fb654ccbea2997583ec5e6ad6c27a3f5a7d49f35caa61e2fde7d6d3f3b7',
        'tree_root': 'fae2bf1c6df11e8081a788546bb7466c6beafea059925dc07eb2176a47a62cea',
        'record_root': '6a89cb38c7fc7aec5e7f724ec16dfcde8044a5b302e4d7b5059a47f0b7238552',
    }
    print(json.dumps(roots))


if __name__ == '__main__':
    compare(Path(sys.argv[1]).resolve())
