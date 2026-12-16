# SPDX-License-Identifier: FSL-1.1-ALv2
"""Compare recovered values with the pinned grammar and ordered-tree consumer."""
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
    after = ordered_tree.close_tree(tree, profile)
    assert ordered_tree.tree_bytes(ordered_tree.recover_tree(after, profile)) == ordered_ir.tree_bytes(tree)
    record = {'dimensions': [True, 1, 1.0, None, {}], 'identity': {'name': 'Å'}}
    new_packet = records.encode_record(record)
    def encode(item):
        return json.dumps(item, sort_keys=True, allow_nan=False)
    assert encode(records.decode_record(new_packet)) == encode(record)
    print("Recovered the grammar production, ordered tree and JSON value.")


if __name__ == '__main__':
    compare(Path(sys.argv[1]).resolve())
