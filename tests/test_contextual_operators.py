# SPDX-License-Identifier: FSL-1.1-ALv2
"""Exercise expression resolution through its public API. Run pytest on this file."""
import json
import os
from copy import deepcopy
from importlib.util import find_spec
from itertools import product

import pytest

from uchc_operators import answer, definitions, replay, resolve, resolve_closed


def result(source, profile, bindings=None):
    record = resolve(source, profile=profile, bindings=bindings)
    assert record['status'] == 'evaluated', record
    return record['value']


def test_same_occurrences_accept_two_different_answers_to_the_profile_question():
    source = 'a ^ b'
    request = resolve(source)
    assert request['status'] == 'needs_context'
    question = request['question']
    assert question['field'] == 'profile'
    assert question['text'].strip().endswith('?')
    assert {'rational', 'boolean'} <= set(question['choices'])
    assert 'value' not in request
    assert result(source, 'rational', {'a': 2, 'b': 3}) == '8'
    assert result(source, 'boolean', {'a': True, 'b': True}) is False


def test_only_first_needed_operand_is_requested_with_its_original_span():
    source = 'true ∧ (left ∨ right)'
    first = resolve(source, profile='boolean')
    assert first['status'] == 'needs_context'
    question = first['question']
    assert question['field'] == 'bindings.left'
    assert question['span'] == [8, 12]
    assert source[slice(*question['span'])] == 'left'
    assert question['text'].strip().endswith('?')
    second = resolve(source, profile='boolean', bindings={'left': False})
    assert second['question']['field'] == 'bindings.right'
    assert result(source, 'boolean', {'left': True}) is True
    assert result(source, 'boolean', {'left': False, 'right': False}) is False


def test_answer_completes_the_original_question_one_field_at_a_time():
    source = 'a ^ b'
    start = resolve(source, bindings={'a': 3})
    assert start['question']['field'] == 'profile'
    pending = answer(start, 'rational')
    assert pending['question']['field'] == 'bindings.b'
    assert pending['bindings'] == {'a': 3}
    finished = answer(json.loads(json.dumps(pending)), 2)
    assert finished == resolve(source, profile='rational', bindings={'a': 3, 'b': 2})
    assert finished['value'] == '9'
    assert replay(finished) == finished
    assert 'b' not in start['bindings']
    with pytest.raises(ValueError):
        answer(finished, 0)


def test_profile_question_offers_only_readings_that_admit_known_operand_types():
    request = resolve('2 ^ 3')
    assert request['status'] == 'needs_context'
    assert request['question']['choices'] == ['rational']
    assert answer(request, 'rational')['value'] == '8'
    assert resolve('not 42')['status'] == 'invalid'


def test_bare_name_question_describes_both_legal_answers_in_the_mixed_profile():
    pending = resolve('x', profile='rational')
    assert pending['question']['field'] == 'bindings.x'
    text = pending['question']['text'].casefold()
    assert 'rational' in text and 'boolean' in text
    assert answer(pending, True)['value'] is True
    assert answer(pending, '1/3')['value'] == '1/3'


def test_undispatched_unknown_mark_asks_at_its_occurrence():
    pending = resolve('2 ∫ 3')
    assert pending['status'] == 'needs_context'
    assert pending['question']['field'] == 'profile'
    assert pending['question']['span'] == [2, 3]
    assert answer(pending, 'rational')['status'] == 'unsupported'


@pytest.mark.parametrize(('source', 'expected'), [
    ('0.1 + 0.2', '3/10'), ('7 ÷ 2', '7/2'), ('3 × (2 + 4)', '18'),
    ('20 - 4 - 3', '13'), ('2 ^ 3 ^ 2', '512'), ('-2 ^ 2', '-4'),
    ('(-2) ** 2', '4'), ('2 ^ -2', '1/4'), ('-7 // 3', '-3'),
    ('-7 % 3', '2'), ('2/3 ≠ 4/6', False), ('1/3 ≤ 2/6', True),
])
def test_exact_rational_semantics_and_grouping(source, expected):
    value = result(source, 'rational')
    assert type(value) is type(expected)
    assert value == expected


def test_a_bound_on_an_exact_number_can_be_expressed_as_a_single_obligation():
    source = '0 < x ∧ x ≤ 10'
    request = resolve(source, profile='rational')
    assert request['status'] == 'needs_context'
    assert request['question']['field'] == 'bindings.x'
    assert request['question']['span'] == [4, 5]
    for x, expected in [(0, False), (1, True), (10, True), (11, False)]:
        assert result(source, 'rational', {'x': x}) is expected
    assert result('0 < x ∧ y ≤ 10', 'rational', {'x': -1}) is False


def test_truth_tables_and_implication_binding():
    for p, q in product((False, True), repeat=2):
        bindings = {'p': p, 'q': q}
        for source, expected in (
            ('p ∧ q', p and q), ('p ∨ q', p or q), ('p ⊕ q', p != q),
            ('p ⇒ q', (not p) or q), ('p ⇔ q', p == q), ('¬p', not p),
        ):
            assert result(source, 'boolean', bindings) is expected
    assert result('false → true → false', 'boolean') is True
    assert result('(false → true) → false', 'boolean') is False


@pytest.mark.parametrize(('source', 'expected'), [
    ('false and missing', False), ('true or missing', True),
    ('false -> missing', True),
])
def test_skipped_operand_requires_no_binding(source, expected):
    assert result(source, 'boolean') is expected


@pytest.mark.parametrize('source', ('1 / 0', '1 // 0', '1 % 0', '0 ^ -1'))
def test_undefined_operation_is_distinct_from_missing_information(source):
    record = resolve(source, profile='rational')
    assert record['status'] == 'undefined'
    assert 'value' not in record and 'question' not in record


def test_defined_math_outside_the_admitted_integer_power_is_unsupported():
    record = resolve('4 ^ (1/2)', profile='rational')
    assert record['status'] == 'unsupported'
    assert 'value' not in record and 'question' not in record


def test_unknown_profile_and_wrong_types_produce_no_value():
    assert resolve('2 + 3', profile='tropical')['status'] == 'unsupported'
    assert resolve('2 ∫ 3', profile='rational')['status'] == 'unsupported'
    for profile, source, value in (('boolean', 'not x', 1), ('rational', 'x + 1', True)):
        record = resolve(source, profile=profile, bindings={'x': value})
        assert record['status'] == 'invalid'
        assert 'question' not in record and 'value' not in record
    assert resolve('2 +', profile='rational')['status'] == 'invalid'
    assert resolve('2 ^ 1000000000', profile='rational')['status'] == 'limit'


def test_catalog_is_public_and_serializable():
    for profile in ('rational', 'boolean'):
        catalog = definitions(profile)
        assert isinstance(catalog, list) and catalog
        assert json.loads(json.dumps(catalog)) == catalog


def test_replay_checks_the_outcome_and_type_of_its_detached_record():
    record = json.loads(json.dumps(resolve('p ⇒ q', profile='boolean',
                                           bindings={'p': True, 'q': False})))
    assert record['value'] is False
    replay(record)
    for wrong in (True, 0):
        changed = deepcopy(record)
        changed['value'] = wrong
        with pytest.raises(ValueError):
            replay(changed)
    pending = json.loads(json.dumps(resolve('x + x', profile='rational')))
    replay(pending)
    pending['question']['span'] = [4, 5]
    with pytest.raises(ValueError):
        replay(pending)


def test_answer_and_replay_remain_bound_to_the_original_closed_text():
    from uchc_halving import closed_record, construct_text

    producer = os.environ.get('UCHC_HALVING_UCNS_ROOT')
    if producer is None and find_spec('ucns') is None:
        pytest.skip('install the UCHC halving extra or set UCHC_HALVING_UCNS_ROOT')
    opts = {'ucns_source_root': producer}
    expression = 'a ^ b'
    original = closed_record(construct_text(expression, source='witness:A', **opts), **opts)
    other = closed_record(construct_text(expression, source='witness:B', **opts), **opts)
    pending = resolve_closed(original, **opts)
    with pytest.raises(ValueError):
        answer(pending, 'rational', construction=other, **opts)
    reading = pending
    for supplied in ('rational', 3, 2):
        reading = answer(reading, supplied, construction=original, **opts)
    assert reading['value'] == '9'
    assert reading['construction_receipt'] == pending['construction_receipt']
    assert replay(reading, construction=original, **opts) == reading
    altered = deepcopy(original)
    altered['graph']['nodes'][0]['construction']['participants'].reverse()
    for substitute in (None, other, altered):
        with pytest.raises(ValueError):
            replay(reading, construction=substitute, **opts)
