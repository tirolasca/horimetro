import os

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite://")  # antes de importar a app
os.environ.pop("BOOTSTRAP_ADMIN_EMAIL", None)

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import login_throttle
from app.services import accounts

PASSWORD = "senha-de-teste-123"


def _seed():
    with SessionLocal() as db:
        a = accounts.create_organization(db, "Empresa A")
        b = accounts.create_organization(db, "Empresa B")
        for org, tag in ((a, "a"), (b, "b")):
            for role in ("admin", "manager", "viewer"):
                accounts.create_user(db, org, f"{role}.{tag}@teste.com", f"{role} {tag}", PASSWORD, role)
        db.commit()


def make_client(email: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return c


@pytest.fixture()
def world():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    login_throttle.reset()
    _seed()


@pytest.fixture()
def client(world):
    """Administrador da Empresa A (autenticado por padrão)."""
    return make_client("admin.a@teste.com")


@pytest.fixture()
def manager(world):
    return make_client("manager.a@teste.com")


@pytest.fixture()
def viewer(world):
    return make_client("viewer.a@teste.com")


@pytest.fixture()
def other(world):
    """Administrador da Empresa B (outra organização)."""
    return make_client("admin.b@teste.com")


@pytest.fixture()
def anon(world):
    return TestClient(app)
