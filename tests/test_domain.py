from decimal import Decimal

import pytest

from domain.economy import multiply_amount, parse_positive_amount
from domain.numbers import (
    PARITY_GROUPS,
    analyze_history,
    classify,
    filter_numbers,
    reduce_to_one_digit,
    validate_number_selection,
)


@pytest.mark.parametrize(
    ("number", "parity"),
    [(0, "PP"), (1, "PI"), (10, "IP"), (11, "II"), (99, "II")],
)
def test_classification_preserves_parity_groups(number, parity):
    assert classify(number).parity == parity


def test_classification_assigns_tesla_only_for_three_six_or_nine():
    assert classify(12).tesla == "Tesla 3"
    assert classify(15).tesla == "Tesla 6"
    assert classify(18).tesla == "Tesla 9"
    assert classify(10).tesla is None


def test_number_validation_rejects_out_of_range_and_boolean_values():
    with pytest.raises(ValueError):
        classify(100)
    with pytest.raises(ValueError):
        classify(True)


def test_reduction_and_heuristic_filter_match_legacy_rules():
    assert reduce_to_one_digit(48) == 3
    filtered = filter_numbers(13)
    assert 15 in filtered
    assert 23 in filtered
    assert 24 not in filtered
    assert 3 in filter_numbers(12)


def test_all_hundred_numbers_are_classified_into_balanced_parity_groups():
    counts = {group: 0 for group in PARITY_GROUPS}
    for number in range(100):
        counts[classify(number).parity] += 1
    assert counts == {"PP": 25, "PI": 25, "IP": 25, "II": 25}


def test_analyze_history_counts_frequencies_and_consecutive_transitions():
    absolute, relative, transitions = analyze_history([0, 1, 10, 11])
    assert absolute == {"PP": 1, "PI": 1, "IP": 1, "II": 1}
    assert all(relative[group] == 0.25 for group in PARITY_GROUPS)
    assert transitions["PP"]["PI"] == 1
    assert transitions["PI"]["IP"] == 1
    assert transitions["IP"]["II"] == 1
    assert sum(sum(row.values())for row in transitions.values()) == 3


def test_analyze_empty_history_returns_zero_counts():
    absolute, relative, transitions = analyze_history([])
    assert all(absolute[group] == 0 for group in PARITY_GROUPS)
    assert all(relative[group] == 0 for group in PARITY_GROUPS)
    assert sum(sum(row.values()) for row in transitions.values()) == 0


def test_play_selection_requires_distinct_numbers_in_range():
    assert validate_number_selection([0, 99]) == [0, 99]
    with pytest.raises(ValueError):
        validate_number_selection([])
    with pytest.raises(ValueError):
        validate_number_selection([1, 1])
    with pytest.raises(ValueError):
        validate_number_selection([100])


def test_decimal_amount_validation_keeps_exact_values():
    amount = parse_positive_amount("0.000000123")
    assert str(amount) == "1.23E-7"
    assert parse_positive_amount("12,50") == Decimal("12.50")
    with pytest.raises(ValueError):
        parse_positive_amount("0")
    with pytest.raises(ValueError):
        parse_positive_amount("NaN")
    with pytest.raises(ValueError):
        parse_positive_amount("1.234,56")
    assert multiply_amount(Decimal("123456789012345678901234567890.01"), 2) == Decimal(
        "246913578024691357802469135780.02"
    )

