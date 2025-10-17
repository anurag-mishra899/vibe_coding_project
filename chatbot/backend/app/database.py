"""Database configuration and session management."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy.engine import make_url
from sqlmodel import Session, SQLModel, create_engine

from .config import get_settings

_engine = None


def _prepare_sqlite_url(raw_url: str) -> tuple[str, dict]:
    url = make_url(raw_url)
    connect_args = {"check_same_thread": False}

    if url.database and url.database != ":memory:":
        db_path = Path(url.database).expanduser()
        if not db_path.is_absolute():
            db_path = (Path.cwd() / db_path).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        url = url.set(database=str(db_path))

    return url.render_as_string(hide_password=False), connect_args


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.database_url
        connect_args = {}

        if db_url.startswith("sqlite"):
            db_url, connect_args = _prepare_sqlite_url(db_url)

        _engine = create_engine(
            db_url,
            echo=settings.db_echo,
            connect_args=connect_args,
        )
    return _engine


def init_db() -> None:
    """Create tables if they do not exist."""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    engine = get_engine()
    with Session(engine) as session:
        yield session


@contextmanager
def session_context() -> Iterator[Session]:
    """Context manager for scripts."""
    engine = get_engine()
    with Session(engine) as session:
        yield session


def reset_engine() -> None:
    global _engine
    _engine = None
