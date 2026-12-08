from sqlmodel import SQLModel, Session, create_engine

from . import config

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(config.DB_URL, connect_args={"check_same_thread": False})
    return _engine


def _migrate(engine):
    """create_all never alters tables: add columns introduced after the first release."""
    from sqlalchemy import inspect, text
    insp = inspect(engine)
    if insp.has_table("user") and "role" not in [c["name"] for c in insp.get_columns("user")]:
        with engine.begin() as c:
            c.execute(text("ALTER TABLE \"user\" ADD COLUMN role VARCHAR NOT NULL DEFAULT 'member'"))


def init_db():
    from . import models  # noqa: F401  (register tables)
    SQLModel.metadata.create_all(get_engine())
    _migrate(get_engine())


def reset_db():
    from . import models  # noqa: F401
    SQLModel.metadata.drop_all(get_engine())
    SQLModel.metadata.create_all(get_engine())


def get_session():
    with Session(get_engine()) as s:
        yield s
