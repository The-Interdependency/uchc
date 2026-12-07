# SPDX-License-Identifier: MPL-2.0
"""Wire compatibility with the Stack record constructor before extraction."""
from hashlib import sha256
import json
import os
import unittest

from uchc_construction.records import decode_record, encode_record


class RecordConstructionTests(unittest.TestCase):
    def setUp(self):
        self.options = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}

    def test_replays_original_wire_bytes(self):
        record = {
            "ç": [None, True, False, 0, -7, 1.0, -0.0, "", {}, [], ["same", "same"]],
            "c\u0327": {"": "\x00😀", "s": "o", "a": "p"},
        }
        packet = encode_record(record, **self.options)
        wire = json.dumps(packet, sort_keys=True, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode()
        self.assertEqual(sha256(wire).hexdigest(),
                         "d151aec5e7b6de93cbf8f9a12962137d3cb64e7f3c09ed0034a55c7703f0c28b")
        self.assertEqual(json.dumps(decode_record(json.loads(wire), **self.options), sort_keys=True),
                         json.dumps(record, sort_keys=True))
        self.assertEqual(packet, encode_record(dict(reversed(record.items())), **self.options))

    def test_rejects_out_of_profile_values(self):
        for value in (float("inf"), float("nan"), ("x",), {1: "non-string key"}):
            with self.subTest(value=value), self.assertRaises((ValueError, TypeError)):
                encode_record({"field": value}, **self.options)
