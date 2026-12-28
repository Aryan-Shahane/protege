"""Database engine and session helpers.

Local development uses SQLite in api/data/. Set DATABASE_URL to point at
Azure Database for PostgreSQL in production.
"""
import os
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

DATA_DIR = Path(os.environ.get("PROTEGE_DATA_DIR", Path(__file__).parent / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA_DIR / 'protege.db'}")

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)


def init_db() -> None:
    # Import models so their tables are registered before create_all.
    import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _add_missing_columns()


# Columns added after a table first shipped. create_all doesn't alter existing
# tables, so add them here (Alembic migrations replace this on Postgres).
_LATER_COLUMNS = {
    "material": {"role": "VARCHAR NOT NULL DEFAULT 'slides'"},
    "course": {"mode": "VARCHAR NOT NULL DEFAULT 'class'"},
}


def _add_missing_columns() -> None:
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    with engine.begin() as conn:
        for table, cols in _LATER_COLUMNS.items():
            if not insp.has_table(table):
                continue
            have = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in have:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def get_session():
    with Session(engine) as session:
        yield session
