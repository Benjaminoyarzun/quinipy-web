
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


def create_participation(
    repository,
    owner_id=1,
    draw_id=None,
    play_id=None,
    numbers=None,
):
    if draw_id is None:
        draw_id = create_draw(repository)

    if numbers is None:
        numbers = [12, 34, 56]

    return repository.create_participation(
        owner_id=owner_id,
        draw_id=draw_id,
        play_id=play_id,
        numbers=numbers,
        stake_per_number=Decimal("100.00"),
        investment_total=Decimal("300.00"),
        multiplier_declared=Decimal("70"),
        potential_prize_declared=Decimal("7000.00"),
        notes="Participación de prueba",
    )


def test_create_participation_persists_data(repository):
    draw_id = create_draw(repository)

    participation_id = create_participation(
        repository,
        draw_id=draw_id,
    )

    participations = repository.list_participations(1)

    assert len(participations) == 1
    participation = participations[0]

    assert participation["id"] == participation_id
    assert participation["draw_id"] == draw_id
    assert participation["numbers"] == [12, 34, 56]
    assert participation["stake_per_number"] == Decimal("100.00")
    assert participation["investment_total"] == Decimal("300.00")
    assert participation["multiplier_declared"] == Decimal("70")
    assert participation["potential_prize_declared"] == Decimal("7000.00")
    assert participation["notes"] == "Participación de prueba"


def test_create_participation_rejects_missing_draw(repository):
    with pytest.raises(ValueError, match="ya no existe"):
        create_participation(repository, draw_id=9999)


def test_create_participation_rejects_play_from_another_owner(
    repository, second_user
):
    draw_id = create_draw(repository)
    play_id = repository.save_play(
        1, None, "Privada", "", [12, 34]
    )

    with pytest.raises(ValueError, match="no pertenece"):
        create_participation(
            repository,
            owner_id=second_user.id,
            draw_id=draw_id,
            play_id=play_id,
        )


def test_create_participation_accepts_no_linked_play(repository):
    draw_id = create_draw(repository)

    participation_id = create_participation(
        repository,
        draw_id=draw_id,
        play_id=None,
    )

    participation = repository.list_participations(1)[0]

    assert participation["id"] == participation_id
    assert participation["play_id"] is None


def test_participations_are_isolated_between_owners(
    repository, second_user
):
    draw_id = create_draw(repository)

    first_id = create_participation(
        repository, owner_id=1, draw_id=draw_id
    )
    second_id = create_participation(
        repository, owner_id=second_user.id, draw_id=draw_id
    )

    first_list = repository.list_participations(1)
    second_list = repository.list_participations(second_user.id)

    assert [item["id"] for item in first_list] == [first_id]
    assert [item["id"] for item in second_list] == [second_id]


def test_participation_keeps_number_snapshot_after_play_update(repository):
    draw_id = create_draw(repository)
    play_id = repository.save_play(
        1, None, "Jugada original", "", [12, 34]
    )

    participation_id = create_participation(
        repository,
        draw_id=draw_id,
        play_id=play_id,
        numbers=[12, 34],
    )

    repository.save_play(
        1, play_id, "Jugada modificada", "", [70, 80]
    )

    participation = repository.list_participations(1)[0]

    assert participation["id"] == participation_id
    assert participation["numbers"] == [12, 34]


def test_deleting_linked_play_preserves_participation_snapshot(repository):
    draw_id = create_draw(repository)
    play_id = repository.save_play(
        1, None, "Jugada vinculada", "", [12, 34]
    )

    participation_id = create_participation(
        repository,
        draw_id=draw_id,
        play_id=play_id,
        numbers=[12, 34],
    )

    repository.delete_play(1, play_id)

    participation = repository.list_participations(1)[0]

    assert participation["id"] == participation_id
    assert participation["play_id"] is None
    assert participation["numbers"] == [12, 34]


def test_participation_accepts_optional_economic_values(repository):
    draw_id = create_draw(repository)

    repository.create_participation(
        owner_id=1,
        draw_id=draw_id,
        play_id=None,
        numbers=[25],
        stake_per_number=None,
        investment_total=None,
        multiplier_declared=None,
        potential_prize_declared=None,
        notes="Sin importes declarados",
    )

    participation = repository.list_participations(1)[0]

    assert participation["stake_per_number"] is None
    assert participation["investment_total"] is None
    assert participation["multiplier_declared"] is None
    assert participation["potential_prize_declared"] is None
