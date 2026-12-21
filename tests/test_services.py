from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from application.services import QuinipyService, summarize_movement_categories
from infrastructure.models import Base, Jurisdiction, User
from infrastructure.repository import SQLAlchemyQuinipyRepository


@pytest.fixture
def service():
    engine = create_engine("sqlite:///:memory:")
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        session.add_all([
            User(id=1, username="local"),
            Jurisdiction(name="Córdoba"),
            Jurisdiction(name="Provincia"),
            Jurisdiction(name="Ciudad"),
        ])
        session.commit()
        yield QuinipyService(SQLAlchemyQuinipyRepository(session))
    engine.dispose()


def test_participation_preserves_play_numbers_after_play_edit(service):
    play_id = service.save_play([3, 21], "Base")
    draw_id = service.create_draw("Córdoba", "Modalidad pendiente", "Turno pendiente", date(2026, 1, 1))
    participation_id = service.create_participation(
        draw_id,
        [3, 21],
        play_id=play_id,
        stake_per_number="2.50",
        multiplier_declared="70",
        potential_prize_declared="140",
    )

    service.save_play([8, 41], "Actualizada", play_id=play_id)

    participation = service.repository.list_participations(service.owner_id)[0]
    assert participation["id"] == participation_id
    assert participation["numbers"] == [3, 21]
    assert participation["stake_per_number"] == Decimal("2.50")
    assert participation["investment_total"] == Decimal("5.00")
    assert participation["multiplier_declared"] == Decimal("70")
    assert participation["potential_prize_declared"] == Decimal("140")
    assert service.repository.get_play(service.owner_id, play_id)["numbers"] == [8, 41]

    service.delete_play(play_id)
    remaining = service.repository.list_participations(service.owner_id)[0]
    assert remaining["play_id"] is None
    assert remaining["numbers"] == [3, 21]


def test_result_correction_keeps_revision_and_allows_repeated_numbers(service):
    draw_id = service.create_draw("Provincia", "Modalidad", "Turno", date(2026, 1, 2))
    service.save_results(draw_id, {1: 7, 2: 7})
    service.save_results(draw_id, {1: 12})

    results = service.repository.get_results(draw_id)
    revisions = service.repository.list_result_revisions(draw_id)
    assert [(row["position"], row["number"]) for row in results] == [(1, 12), (2, 7)]
    assert [(row["position"], row["previous_number"], row["replacement_number"]) for row in revisions] == [
        (1, 7, 12)
    ]


def test_economic_movement_and_declared_balance_remain_separate(service):
    draw_id = service.create_draw("Córdoba", "Modalidad", "Turno", date(2026, 1, 3))
    participation_id = service.create_participation(draw_id, [10])
    service.set_declared_balance("100.25")
    service.add_economic_movement(
        "Ingreso",
        "Premio cobrado",
        "10.75",
        date(2026, 1, 3),
        participation_id=participation_id,
    )

    assert service.repository.get_declared_balance(service.owner_id) == Decimal("100.25")
    movement = service.repository.list_economic_movements(service.owner_id)[0]
    assert movement["amount"] == Decimal("10.75")
    assert movement["category"] == "Premio cobrado"
    assert movement["participation_id"] == participation_id


def test_service_rejects_unknown_jurisdiction_and_empty_results(service):
    with pytest.raises(ValueError):
        service.create_draw("Otra", "Modalidad", "Turno", date(2026, 1, 1))
    draw_id = service.create_draw("Ciudad", "Modalidad", "Turno", date(2026, 1, 1))
    with pytest.raises(ValueError):
        service.save_results(draw_id, {})


def test_finalized_draw_requires_results_and_new_positions_reopen_it(service):
    draw_id = service.create_draw("Ciudad", "Modalidad", "Turno", date(2026, 1, 4))
    with pytest.raises(ValueError):
        service.set_draw_finalized(draw_id, True)

    service.save_results(draw_id, {1: 5})
    service.set_draw_finalized(draw_id, True)
    service.save_results(draw_id, {2: 8})
    draw = service.repository.get_draw(draw_id)
    assert draw["results_finalized"] is False


def test_movement_summary_groups_declared_amounts_by_flow_and_category():
    summary = summarize_movement_categories([
        {"direction": "Ingreso", "category": "Premio cobrado", "amount": Decimal("12.50")},
        {"direction": "Ingreso", "category": "Premio cobrado", "amount": Decimal("2.50")},
        {"direction": "Egreso", "category": "Apuesta", "amount": Decimal("5")},
    ])
    assert summary == [
        {"direction": "Egreso", "category": "Apuesta", "amount": Decimal("5")},
        {"direction": "Ingreso", "category": "Premio cobrado", "amount": Decimal("15.00")},
    ]


def test_statistics_respect_date_jurisdiction_modality_and_position(service):
    first_draw = service.create_draw("Córdoba", "Modalidad A", "Turno", date(2026, 1, 1))
    second_draw = service.create_draw("Provincia", "Modalidad A", "Turno", date(2026, 1, 2))
    service.save_results(first_draw, {1: 1, 2: 2})
    service.save_results(second_draw, {1: 3})
    service.set_draw_finalized(first_draw, True)

    rows = service.repository.draws_for_statistics(
        "Córdoba",
        "Modalidad A",
        1,
        date(2026, 1, 1),
        date(2026, 1, 1),
    )
    assert [row["number"] for row in rows] == [1]

