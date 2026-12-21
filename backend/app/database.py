from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from . import settings

DATABASE_URL = settings.DATABASE_URL

_kwargs: dict = {"connect_args": {"check_same_thread": False}}
if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
    _kwargs["poolclass"] = StaticPool  # banco em memória compartilhado (testes)

engine = create_engine(DATABASE_URL, **_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
