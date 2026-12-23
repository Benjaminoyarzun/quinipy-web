import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from infrastructure.models import Jurisdiction, User


DEFAULT_DATABASE_URL = "sqlite:///./data/quinipy.db"


def create_session_factory(database_url: str | None = None) -> sessionmaker:
    url = database_url or os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    parsed_url = make_url(url)
    connect_args = {}

    if parsed_url.get_backend_name() == "sqlite":
        connect_args["check_same_thread"] = False
        if parsed_url.database and parsed_url.database != ":memory:":
            Path(parsed_url.database).parent.mkdir(parents=True, exist_ok=True)

    config = Config(str(Path(__file__).resolve().parent / "alembic.ini"))
    migration_database_url = (
    os.environ.get("DATABASE_URL_UNPOOLED") or url
)

    config.attributes["database_url"] = migration_database_url
    command.upgrade(config, "head")

    engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)
    if parsed_url.get_backend_name() == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        if session.get(User, 1) is None:
            session.add(User(id=1, username="local"))
        for name in ("Córdoba", "Provincia", "Ciudad"):
            if session.scalar(select(Jurisdiction).where(Jurisdiction.name == name)) is None:
                session.add(Jurisdiction(name=name))
    return factory

