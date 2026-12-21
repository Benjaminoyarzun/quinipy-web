
from datetime import date

import pytest

from infrastructure.models import Draw


def create_draw(repository, draw_date=date(2026, 12, 18)):
    return repository.create_draw(
        jurisdiction="Córdoba",
        modality="Tradicional",
        shift="Nocturna",
        draw_date=draw_date,
    )


def test_create_draw_persists_draw(repository):
    draw_id = create_draw(repository)

    draw = repository.get_draw(draw_id)

    assert draw is not None
    assert draw["id"] == draw_id
    assert draw["jurisdiction"] == "Córdoba"
    assert draw["modality"] == "Tradicional"
    assert draw["shift"] == "Nocturna"
    assert draw["draw_date"] == date(2026, 12, 18)
    assert draw["results_finalized"] is False


def test_create_draw_rejects_unknown_jurisdiction(repository):
    with pytest.raises(ValueError, match="jurisdicción"):
        repository.create_draw(
            "Jurisdicción inexistente",
            "Tradicional",
            "Nocturna",
            date(2026, 12, 18),
        )


def test_get_draw_returns_none_for_missing_id(repository):
    assert repository.get_draw(9999) is None


def test_list_draws_returns_draws_in_descending_date_order(repository):
    older = create_draw(repository, date(2026, 12, 16))
    newer = create_draw(repository, date(2026, 12, 18))

    draws = repository.list_draws()

    assert [draw["id"] for draw in draws] == [newer, older]


def test_save_results_persists_results_in_position_order(repository):
    draw_id = create_draw(repository)

    repository.save_results(draw_id, {3: 81, 1: 12, 2: 45})

    results = repository.get_results(draw_id)

    assert [
        (result["position"], result["number"])
        for result in results
    ] == [(1, 12), (2, 45), (3, 81)]


def test_save_results_rejects_missing_draw(repository):
    with pytest.raises(ValueError, match="ya no existe"):
        repository.save_results(9999, {1: 12})


def test_changing_existing_result_creates_revision(repository):
    draw_id = create_draw(repository)
    repository.save_results(draw_id, {1: 12})

    repository.save_results(draw_id, {1: 34})

    results = repository.get_results(draw_id)
    revisions = repository.list_result_revisions(draw_id)

    assert results[0]["number"] == 34
    assert len(revisions) == 1
    assert revisions[0]["position"] == 1
    assert revisions[0]["previous_number"] == 12
    assert revisions[0]["replacement_number"] == 34


def test_saving_same_result_does_not_create_revision(repository):
    draw_id = create_draw(repository)
    repository.save_results(draw_id, {1: 12})

    repository.save_results(draw_id, {1: 12})

    assert repository.list_result_revisions(draw_id) == []


def test_adding_new_position_unfinalizes_draw(repository):
    draw_id = create_draw(repository)
    repository.save_results(draw_id, {1: 12})
    repository.set_draw_finalized(draw_id, True)

    repository.save_results(draw_id, {2: 34})

    draw = repository.get_draw(draw_id)
    assert draw["results_finalized"] is False


def test_changing_existing_position_does_not_unfinalize_draw(repository):
    draw_id = create_draw(repository)
    repository.save_results(draw_id, {1: 12})
    repository.set_draw_finalized(draw_id, True)

    repository.save_results(draw_id, {1: 34})

    draw = repository.get_draw(draw_id)
    assert draw["results_finalized"] is True


def test_set_draw_finalized_updates_status(repository):
    draw_id = create_draw(repository)

    repository.set_draw_finalized(draw_id, True)

    assert repository.get_draw(draw_id)["results_finalized"] is True


def test_set_draw_finalized_rejects_missing_draw(repository):
    with pytest.raises(ValueError, match="ya no existe"):
        repository.set_draw_finalized(9999, True)


def test_statistics_only_include_finalized_draws(repository):
    finalized_draw = create_draw(repository, date(2026, 12, 16))
    unfinished_draw = create_draw(repository, date(2026, 12, 18))

    repository.save_results(finalized_draw, {1: 15})
    repository.save_results(unfinished_draw, {1: 90})
    repository.set_draw_finalized(finalized_draw, True)

    results = repository.draws_for_statistics(
        jurisdiction=None,
        modality=None,
        position=1,
        start_date=None,
        end_date=None,
    )

    assert len(results) == 1
    assert results[0]["number"] == 15


def test_statistics_apply_date_filters(repository):
    first = create_draw(repository, date(2026, 12, 10))
    second = create_draw(repository, date(2026, 12, 18))

    repository.save_results(first, {1: 10})
    repository.save_results(second, {1: 20})
    repository.set_draw_finalized(first, True)
    repository.set_draw_finalized(second, True)

    results = repository.draws_for_statistics(
        jurisdiction="Córdoba",
        modality="Tradicional",
        position=1,
        start_date=date(2026, 12, 15),
        end_date=date(2026, 12, 20),
    )

    assert [result["number"] for result in results] == [20]
