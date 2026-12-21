from sqlalchemy import inspect, select, text

from infrastructure.models import Jurisdiction, User


def test_database_migrations_create_all_tables(session_factory):
    engine = session_factory.kw["bind"]
    inspector = inspect(engine)

    expected_tables = {
        "users",
        "jurisdictions",
        "plays",
        "favorites",
        "draws",
        "draw_results",
        "draw_result_revisions",
        "participations",
        "declared_balances",
        "economic_movements",
        "alembic_version",
    }

    assert expected_tables.issubset(set(inspector.get_table_names()))


def test_database_initializes_local_user_and_jurisdictions(db_session):
    user = db_session.get(User, 1)

    jurisdictions = db_session.scalars(
        select(Jurisdiction.name).order_by(Jurisdiction.id)
    ).all()

    assert user is not None
    assert user.username == "local"

    assert jurisdictions == [
        "Córdoba",
        "Provincia",
        "Ciudad",
    ]


def test_sqlite_foreign_keys_are_enabled(db_session):
    result = db_session.scalar(text("PRAGMA foreign_keys"))

    assert result == 1


def test_database_initialization_is_idempotent(database_url):
    from infrastructure.database import create_session_factory

    first_factory = create_session_factory(database_url)
    second_factory = create_session_factory(database_url)

    with second_factory() as session:
        users = session.scalars(select(User)).all()
        jurisdictions = session.scalars(select(Jurisdiction)).all()

    assert len(users) == 1
    assert len(jurisdictions) == 3
