
import pytest

from infrastructure.models import Play


def test_save_play_creates_and_persists_play(repository):
    play_id = repository.save_play(
        owner_id=1,
        play_id=None,
        name="Jugadita semanal",
        notes="Prueba de persistencia",
        numbers=[12, 34, 56],
    )

    saved_play = repository.get_play(1, play_id)

    assert saved_play is not None
    assert saved_play["id"] == play_id
    assert saved_play["name"] == "Jugadita semanal"
    assert saved_play["notes"] == "Prueba de persistencia"
    assert saved_play["numbers"] == [12, 34, 56]


def test_save_play_updates_existing_play(repository):
    play_id = repository.save_play(
        1, None, "Original", "Notas originales", [10, 20]
    )

    updated_id = repository.save_play(
        1, play_id, "Actualizada", "Notas nuevas", [30, 40, 50]
    )

    saved_play = repository.get_play(1, play_id)

    assert updated_id == play_id
    assert saved_play["name"] == "Actualizada"
    assert saved_play["notes"] == "Notas nuevas"
    assert saved_play["numbers"] == [30, 40, 50]


def test_list_plays_returns_only_plays_from_requested_owner(
    repository, second_user
):
    first_play = repository.save_play(
        1, None, "Cuenta local", "", [11]
    )
    second_play = repository.save_play(
        second_user.id, None, "Otra cuenta", "", [22]
    )

    owner_one_plays = repository.list_plays(1)
    owner_two_plays = repository.list_plays(second_user.id)

    assert [play["id"] for play in owner_one_plays] == [first_play]
    assert [play["id"] for play in owner_two_plays] == [second_play]


def test_get_play_does_not_expose_another_owner_play(
    repository, second_user
):
    play_id = repository.save_play(
        1, None, "Privada", "", [77]
    )

    assert repository.get_play(second_user.id, play_id) is None


def test_save_play_rejects_updating_another_owner_play(
    repository, second_user
):
    play_id = repository.save_play(
        1, None, "Privada", "", [77]
    )

    with pytest.raises(ValueError, match="no pertenece"):
        repository.save_play(
            second_user.id, play_id, "Modificada", "", [99]
        )

    original = repository.get_play(1, play_id)
    assert original["name"] == "Privada"
    assert original["numbers"] == [77]


def test_delete_play_removes_owned_play(repository):
    play_id = repository.save_play(
        1, None, "Para borrar", "", [15]
    )

    repository.delete_play(1, play_id)

    assert repository.get_play(1, play_id) is None


def test_delete_play_rejects_another_owner_play(
    repository, second_user
):
    play_id = repository.save_play(
        1, None, "No borrar", "", [15]
    )

    with pytest.raises(ValueError, match="no pertenece"):
        repository.delete_play(second_user.id, play_id)

    assert repository.get_play(1, play_id) is not None


def test_save_favorites_persists_and_returns_sorted_numbers(repository):
    repository.save_favorites(1, [80, 12, 45])

    assert repository.get_favorites(1) == [12, 45, 80]


def test_save_favorites_replaces_previous_selection(repository):
    repository.save_favorites(1, [10, 20, 30])
    repository.save_favorites(1, [40, 50])

    assert repository.get_favorites(1) == [40, 50]


def test_favorites_are_isolated_between_owners(repository, second_user):
    repository.save_favorites(1, [10, 20])
    repository.save_favorites(second_user.id, [30, 40])

    assert repository.get_favorites(1) == [10, 20]
    assert repository.get_favorites(second_user.id) == [30, 40]


def test_save_empty_favorites_clears_existing_selection(repository):
    repository.save_favorites(1, [10, 20])

    repository.save_favorites(1, [])

    assert repository.get_favorites(1) == []
