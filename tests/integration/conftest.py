
from pathlib import Path

import pytest

from infrastructure.database import create_session_factory
from infrastructure.models import User
from infrastructure.repository import SQLAlchemyQuinipyRepository


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    database_path = tmp_path / "quinipy_test.db"
    return f"sqlite:///{database_path.as_posix()}"


@pytest.fixture
def session_factory(database_url: str):
    return create_session_factory(database_url)


@pytest.fixture
def db_session(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture
def repository(db_session):
    return SQLAlchemyQuinipyRepository(db_session)


@pytest.fixture
def second_user(db_session):
    user = User(username="test_user_2")
    db_session.add(user)
    db_session.commit()
    return user
