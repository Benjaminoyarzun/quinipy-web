from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Iterable

from domain.economy import multiply_amount, parse_positive_amount, sum_amounts
from domain.numbers import validate_number, validate_number_selection
from repositories.ports import QuinipyRepository


class QuinipyService:
    def __init__(self, repository: QuinipyRepository, owner_id: int = 1):
        self.repository = repository
        self.owner_id = owner_id

    def save_play(
        self,
        numbers: list[int],
        name: str = "",
        notes: str = "",
        play_id: int | None = None,
    ) -> int:
        selected = validate_number_selection(numbers)
        return self.repository.save_play(
            self.owner_id,
            play_id,
            name.strip(),
            notes.strip(),
            selected,
        )

    def delete_play(self, play_id: int) -> None:
        self.repository.delete_play(self.owner_id, play_id)

    def save_favorites(self, numbers: list[int]) -> None:
        selected = list(numbers)
        for number in selected:
            validate_number(number)
        if len(set(selected)) != len(selected):
            raise ValueError("Los favoritos no pueden repetirse.")
        self.repository.save_favorites(self.owner_id, selected)

    def create_draw(self, jurisdiction: str, modality: str, shift: str, draw_date: date) -> int:
        if jurisdiction not in self.repository.list_jurisdictions():
            raise ValueError("Seleccione una jurisdicción del catálogo inicial.")
        if not modality.strip() or not shift.strip():
            raise ValueError("La modalidad y el turno son obligatorios.")
        return self.repository.create_draw(
            jurisdiction,
            modality.strip(),
            shift.strip(),
            draw_date,
        )

    def save_results(self, draw_id: int, results: dict[int, int]) -> None:
        if not results:
            raise ValueError("Ingrese al menos una posición y un número.")
        for position, number in results.items():
            if isinstance(position, bool) or not isinstance(position, int) or position < 1:
                raise ValueError("Las posiciones deben ser enteros positivos.")
            validate_number(number)
        self.repository.save_results(draw_id, results)

    def set_draw_finalized(self, draw_id: int, finalized: bool) -> None:
        if finalized and not self.repository.get_results(draw_id):
            raise ValueError("No se puede confirmar un sorteo sin resultados cargados.")
        self.repository.set_draw_finalized(draw_id, finalized)

    def create_participation(
        self,
        draw_id: int,
        numbers: list[int],
        play_id: int | None = None,
        stake_per_number: str | Decimal | None = None,
        multiplier_declared: str | Decimal | None = None,
        potential_prize_declared: str | Decimal | None = None,
        notes: str = "",
    ) -> int:
        selected = validate_number_selection(numbers)
        stake = parse_positive_amount(stake_per_number) if stake_per_number not in (None, "") else None
        multiplier = (
            parse_positive_amount(multiplier_declared)
            if multiplier_declared not in (None, "")
            else None
        )
        potential_prize = (
            parse_positive_amount(potential_prize_declared, allow_zero=True)
            if potential_prize_declared not in (None, "")
            else None
        )
        investment_total = multiply_amount(stake, len(selected)) if stake is not None else None

        if play_id is not None:
            play = self.repository.get_play(self.owner_id, play_id)
            if play is None:
                raise ValueError("La jugada seleccionada ya no está disponible.")
        return self.repository.create_participation(
            self.owner_id,
            draw_id,
            play_id,
            selected,
            stake,
            investment_total,
            multiplier,
            potential_prize,
            notes.strip(),
        )

    def set_declared_balance(self, amount: str | Decimal) -> None:
        self.repository.set_declared_balance(
            self.owner_id,
            parse_positive_amount(amount, allow_zero=True),
        )

    def add_economic_movement(
        self,
        direction: str,
        category: str,
        amount: str | Decimal,
        occurred_on: date,
        notes: str = "",
        participation_id: int | None = None,
    ) -> int:
        if direction not in ("Ingreso", "Egreso", "Movimiento interno"):
            raise ValueError("Seleccione una dirección válida.")
        if not category.strip():
            raise ValueError("La categoría es obligatoria.")
        return self.repository.add_economic_movement(
            self.owner_id,
            direction,
            category.strip(),
            parse_positive_amount(amount),
            occurred_on,
            notes.strip(),
            participation_id,
        )


def summarize_movement_categories(movements: Iterable[dict]) -> list[dict]:
    grouped: dict[tuple[str, str], list[Decimal]] = defaultdict(list)
    for movement in movements:
        key = (movement["direction"], movement["category"])
        grouped[key].append(movement["amount"])
    return [
        {
            "direction": direction,
            "category": category,
            "amount": sum_amounts(amounts),
        }
        for (direction, category), amounts in sorted(grouped.items())
    ]

