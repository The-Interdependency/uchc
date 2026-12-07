# ratios: loc_comments=65:2 imports_exports=7:6 calls_definitions=38:6
"""Verify installed UCHC against a pre-extraction Stack receipt and false readings."""
from copy import deepcopy
from hashlib import sha256
import json
import os

import pytest

import uchc_halving as halving
from uchc_construction.ordered_tree import close_tree, recover_tree, tree_bytes


PROFILE = "witness:ordered/tree"
TREE = ("node", (), (True, 1, "1", False, 0, "ë", "e\u0308", "", "ë"), (2**64 - 1,))
# Stack 1a5f433f ordered_ir, UCHC 1033b382, UCNS 1edfa593, Python 3.12.
HISTORICAL_WIRE_SHA256 = "a4b107ac902a62adc50be66fd756006d253d9ff33d392de7a45384797faceec8"
OPTIONS = {"ucns_source_root": os.environ.get("UCHC_HALVING_UCNS_ROOT")}


def test_extraction_preserves_exact_receipt_and_typed_occurrences():
    receipt = close_tree(TREE, PROFILE, **OPTIONS)
    wire = json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    assert sha256(wire.encode("ascii")).hexdigest() == HISTORICAL_WIRE_SHA256
    rebuilt = recover_tree(json.loads(wire), PROFILE, **OPTIONS)
    assert tree_bytes(rebuilt) == tree_bytes(TREE)
    assert type(rebuilt[2][0]) is bool and type(rebuilt[2][1]) is int


@pytest.mark.parametrize("value", [None, 1.0, -1, 2**64, [], {}, "\ud800"])
def test_unsupported_interiors_are_refused(value):
    with pytest.raises(ValueError):
        close_tree(("node", value), PROFILE, **OPTIONS)
    with pytest.raises(ValueError):
        tree_bytes(("node", value))


def test_scalar_kind_sibling_order_and_profile_have_distinct_receipts():
    values = ((True, 1), (1, True), (1, 1), (True, True), ())
    receipts = [close_tree(value, PROFILE, **OPTIONS) for value in values]
    assert len({receipt["closed_receipt"] for receipt in receipts}) == len(values)
    assert len({receipt["tree_sha256"] for receipt in receipts}) == len(values)
    with pytest.raises(ValueError):
        recover_tree(receipts[0], "other-profile", **OPTIONS)
    rebound = dict(receipts[0], profile="other-profile")
    with pytest.raises(ValueError):
        recover_tree(rebound, "other-profile", **OPTIONS)


def test_refuse_missing_fields_and_damaged_tree_or_node():
    receipt = close_tree(("x", "x"), PROFILE, **OPTIONS)
    for key in receipt:
        damaged = receipt.copy()
        del damaged[key]
        with pytest.raises(ValueError):
            recover_tree(damaged, PROFILE, **OPTIONS)
    for key in ("tree_sha256", "closed_receipt"):
        with pytest.raises(ValueError):
            recover_tree(dict(receipt, **{key: "0" * 64}), PROFILE, **OPTIONS)
    damaged = deepcopy(receipt)
    damaged["closed"]["graph"]["nodes"][0]["construction"]["source"] = "rebound"
    with pytest.raises(ValueError):
        recover_tree(damaged, PROFILE, **OPTIONS)


@pytest.mark.parametrize("spelling", ["null", "1.0", "-1", " true", '"\\u0061"'])
def test_valid_geometry_cannot_smuggle_unsupported_or_noncanonical_scalars(spelling):
    frame = halving.construct_text(spelling, source=PROFILE, **OPTIONS)
    packet = {"profile": PROFILE, "closed_receipt": frame.receipt,
              "tree_sha256": sha256(spelling.encode("ascii")).hexdigest(),
              "closed": halving.closed_record(frame, **OPTIONS)}
    with pytest.raises(ValueError):
        recover_tree(packet, PROFILE, **OPTIONS)


def test_valid_native_sequence_cannot_reuse_another_occurrence():
    marker = halving.construct_text("tuple", source=f"{PROFILE}/kind", **OPTIONS)
    first = halving.construct_text("1", source=f"{PROFILE}/0", **OPTIONS)
    frame = halving.construct_sequence((marker, first, first), source=PROFILE, **OPTIONS)
    packet = {"profile": PROFILE, "closed_receipt": frame.receipt,
              "tree_sha256": sha256(tree_bytes((1, 1))).hexdigest(),
              "closed": halving.closed_record(frame, **OPTIONS)}
    with pytest.raises(ValueError, match="source address"):
        recover_tree(packet, PROFILE, **OPTIONS)
# ratios: loc_comments=65:2 imports_exports=7:6 calls_definitions=38:6
