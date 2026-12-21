from dataclasses import dataclass
from typing import Iterable


PARITY_GROUPS = ("PP", "PI", "IP", "II")


@dataclass(frozen=True)
class NumberClassification:
    parity: str
    tesla: str | None
    tens: int
    units: int


def validate_number(number: int) -> int:
    if isinstance(number, bool) or not isinstance(number, int) or not 0 <= number <= 99:
        raise ValueError("El número debe ser un entero entre 00 y 99.")
    return number


def validate_number_selection(numbers: Iterable[int]) -> list[int]:
    selected = list(numbers)
    if not 1 <= len(selected) <= 100:
        raise ValueError("La selección debe contener entre 1 y 100 números.")
    for number in selected:
        validate_number(number)
    if len(set(selected)) != len(selected):
        raise ValueError("La selección no puede contener números duplicados.")
    return selected


def reduce_to_one_digit(number: int) -> int:
    if isinstance(number, bool) or not isinstance(number, int) or number < 0:
        raise ValueError("El valor debe ser un entero no negativo.")
    while number >= 10:
        number = sum(int(digit) for digit in str(number))
    return number


def classify(number: int) -> NumberClassification:
    validate_number(number)
    tens = number // 10
    units = number % 10
    parity = ("P" if tens % 2 == 0 else "I") + ("P" if units % 2 == 0 else "I")
    reduced = reduce_to_one_digit(tens + units)
    tesla = f"Tesla {reduced}" if reduced in (3, 6, 9) else None
    return NumberClassification(parity, tesla, tens, units)


def filter_numbers(previous_winner: int) -> list[int]:
    validate_number(previous_winner)
    previous = classify(previous_winner)
    filtered = []

    for number in range(100):
        candidate = classify(number)
        if candidate.parity == previous.parity:
            filtered.append(number)
        elif candidate.tens == previous.tens or candidate.units == previous.units:
            filtered.append(number)
        elif previous.tesla is not None and candidate.tesla == previous.tesla:
            filtered.append(number)
    return filtered


def analyze_history(numbers: Iterable[int]) -> tuple[dict[str, int], dict[str, float], dict[str, dict[str, int]]]:
    classifications = [classify(number).parity for number in numbers]
    absolute = {group: 0 for group in PARITY_GROUPS}
    transitions = {
        source: {target: 0 for target in PARITY_GROUPS}
        for source in PARITY_GROUPS
    }

    for group in classifications:
        absolute[group] += 1

    for source, target in zip(classifications, classifications[1:]):
        transitions[source][target] += 1

    total = len(classifications)
    relative = {
        group: absolute[group] / total if total else 0
        for group in PARITY_GROUPS
    }
    return absolute, relative, transitions

