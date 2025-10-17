"""Create the SQLite database and ensure all tables exist."""

import sys
from pathlib import Path

from sqlalchemy.engine import make_url

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings  # noqa: E402
from app.database import init_db  # noqa: E402


def ensure_sqlite_path(database_url: str) -> Path | None:
    if not database_url.startswith("sqlite"):
        return None

    url = make_url(database_url)
    if url.database in (None, ":memory:"):
        return None

    db_path = Path(url.database).expanduser()
    if not db_path.is_absolute():
        db_path = (Path.cwd() / db_path).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


def main() -> None:
    settings = get_settings()
    db_path = ensure_sqlite_path(settings.database_url)
    init_db()
    if db_path:
        print(f"Database ready at {db_path}")
    else:
        print("Database initialized.")


if __name__ == "__main__":
    main()
