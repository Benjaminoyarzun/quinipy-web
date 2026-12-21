
from datetime import date
from decimal import Decimal

import pytest


def create_draw(repository):
    return repository.create_draw(
        "Córdoba",
        "Tradicional",
        "Nocturna",
        date(2026, 12, 18),
    )


def create_participation(repository, owner_id=1):
    draw_id = create_draw(repository)

    return repository.create_participation(
        owner_id=owner_id,
        draw_id=draw_id,
        play_id=None,
        numbers=[12, 34],
        stake_per_number=Decimal("100"),
        investment_total=Decimal("200"),
        multiplier_declared=Decimal("70"),
        potential_prize_declared=Decimal("14000"),
        notes="Participación de prueba",
    )


def test_declared_balance_is_none_initially(repository):
    assert repository.get_declared_balance(1) is None


def test_set_declared_balance_persists_amount(repository):
    repository.set_declared_balance(1, Decimal("1500.50"))

    assert repository.get_declared_balance(1) == Decimal("1500.50")


def test_set_declared_balance_updates_existing_amount(repository):
    repository.set_declared_balance(1, Decimal("1500"))
    repository.set_declared_balance(1, Decimal("2500.75"))

    assert repository.get_declared_balance(1) == Decimal("2500.75")


def test_declared_balances_are_isolated_between_owners(
    repository, second_user
):
    repository.set_declared_balance(1, Decimal("1000"))
    repository.set_declared_balance(
        second_user.id, Decimal("5000")
    )

    assert repository.get_declared_balance(1) == Decimal("1000")
    assert repository.get_declared_balance(
        second_user.id
    ) == Decimal("5000")


def test_add_economic_movement_persists_data(repository):
    movement_id = repository.add_economic_movement(
        owner_id=1,
        direction="income",
        category="Premio",
        amount=Decimal("2500.50"),
        occurred_on=date(2026, 12, 18),
        notes="Premio de prueba",
        participation_id=None,
    )

    movements = repository.list_economic_movements(1)

    assert len(movements) == 1
    movement = movements[0]

    assert movement["id"] == movement_id
    assert movement["direction"] == "income"
    assert movement["category"] == "Premio"
    assert movement["amount"] == Decimal("2500.50")
    assert movement["occurred_on"] == date(2026, 12, 18)
    assert movement["notes"] == "Premio de prueba"
    assert movement["participation_id"] is None


def test_add_economic_movement_can_link_owned_participation(repository):
    participation_id = create_participation(repository)

    movement_id = repository.add_economic_movement(
        owner_id=1,
        direction="expense",
        category="Apuesta",
        amount=Decimal("200"),
        occurred_on=date(2026, 12, 18),
        notes="Inversión",
        participation_id=participation_id,
    )

    movement = repository.list_economic_movements(1)[0]

    assert movement["id"] == movement_id
    assert movement["participation_id"] == participation_id


def test_add_economic_movement_rejects_other_owner_participation(
    repository, second_user
):
    participation_id = create_participation(repository, owner_id=1)

    with pytest.raises(ValueError, match="no pertenece"):
        repository.add_economic_movement(
            owner_id=second_user.id,
            direction="income",
            category="Premio",
            amount=Decimal("1000"),
            occurred_on=date(2026, 12, 18),
            notes="Movimiento inválido",
            participation_id=participation_id,
        )


def test_economic_movements_are_isolated_between_owners(
    repository, second_user
):
    first_id = repository.add_economic_movement(
        1, "income", "Premio", Decimal("1000"),
        date(2026, 12, 17), "", None,
    )
    second_id = repository.add_economic_movement(
        second_user.id, "expense", "Apuesta", Decimal("200"),
        date(2026, 12, 18), "", None,
    )

    first_movements = repository.list_economic_movements(1)
    second_movements = repository.list_economic_movements(second_user.id)

    assert [item["id"] for item in first_movements] == [first_id]
    assert [item["id"] for item in second_movements] == [second_id]


def test_economic_movements_are_ordered_by_date_descending(repository):
    older_id = repository.add_economic_movement(
        1, "expense", "Apuesta", Decimal("100"),
        date(2026, 12, 16), "", None,
    )
    newer_id = repository.add_economic_movement(
        1, "income", "Premio", Decimal("500"),
        date(2026, 12, 18), "", None,
    )

    movements = repository.list_economic_movements(1)

    assert [item["id"] for item in movements] == [newer_id, older_id]


def test_economic_movement_rejects_missing_participation(repository):
    with pytest.raises(ValueError, match="no pertenece"):
        repository.add_economic_movement(
            owner_id=1,
            direction="income",
            category="Premio",
            amount=Decimal("1000"),
            occurred_on=date(2026, 12, 18),
            notes="Referencia inexistente",
            participation_id=9999,
        )


def test_deleting_participation_preserves_movement_without_link(
    repository, db_session
):
    from infrastructure.models import Participation

    participation_id = create_participation(repository)

    repository.add_economic_movement(
        owner_id=1,
        direction="expense",
        category="Apuesta",
        amount=Decimal("200"),
        occurred_on=date(2026, 12, 18),
        notes="Movimiento asociado",
        participation_id=participation_id,
    )

    participation = db_session.get(Participation, participation_id)
    db_session.delete(participation)
    db_session.commit()
    db_session.expire_all()

    movement = repository.list_economic_movements(1)[0]

    assert movement["participation_id"] is None
    assert movement["amount"] == Decimal("200")
