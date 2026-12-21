import pytest

from app import security, settings

from .conftest import PASSWORD, make_client
from .test_api import _load_sample

BUDGET = b"projeto,inicio,fim,disciplina,horas_orcadas\nP1,2026-01-01,2026-12-31,Civil,100\n"


def test_password_hash_roundtrip():
    stored = security.hash_password("uma-senha-longa")
    assert stored != "uma-senha-longa" and stored.startswith("scrypt$")
    assert security.verify_password("uma-senha-longa", stored)
    assert not security.verify_password("outra-senha", stored)
    assert not security.verify_password("x", "formato-invalido")


def test_token_roundtrip_and_tampering():
    token = security.create_access_token(7)
    assert security.decode_access_token(token) == 7
    assert security.decode_access_token(token + "x") is None
    assert security.decode_access_token("lixo") is None


@pytest.mark.parametrize("path", ["/projects", "/alerts", "/overallocation", "/people", "/time-entries", "/audit", "/users", "/auth/me"])
def test_endpoints_require_authentication(anon, path):
    assert anon.get(path).status_code == 401


def test_health_is_public(anon):
    assert anon.get("/health").status_code == 200


def test_login_wrong_password_and_unknown_user_look_the_same(anon):
    a = anon.post("/auth/login", json={"email": "admin.a@teste.com", "password": "errada-errada"})
    b = anon.post("/auth/login", json={"email": "ninguem@teste.com", "password": "errada-errada"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_login_is_throttled(anon, monkeypatch):
    monkeypatch.setattr(settings, "LOGIN_MAX_ATTEMPTS", 3)
    for _ in range(3):
        assert anon.post("/auth/login", json={"email": "admin.a@teste.com", "password": "errada-errada"}).status_code == 401
    r = anon.post("/auth/login", json={"email": "admin.a@teste.com", "password": PASSWORD})
    assert r.status_code == 429


def test_inactive_user_loses_access(client, world):
    viewer = make_client("viewer.a@teste.com")
    uid = viewer.get("/auth/me").json()["id"]
    assert client.patch(f"/users/{uid}", json={"is_active": False}).status_code == 200
    assert viewer.get("/projects").status_code == 401


def test_roles_are_enforced(client, manager, viewer):
    assert viewer.get("/projects").status_code == 200
    assert viewer.post("/import/budgets", files={"file": ("o.csv", BUDGET)}).status_code == 403
    assert viewer.get("/audit").status_code == 403
    assert manager.post("/import/budgets", files={"file": ("o.csv", BUDGET)}).status_code == 200
    assert manager.get("/users").status_code == 403
    pid = client.get("/projects").json()[0]["id"]
    assert manager.delete(f"/projects/{pid}").status_code == 403
    assert client.delete(f"/projects/{pid}").status_code == 204


def test_tenant_isolation(client, other):
    _load_sample(client)
    assert client.get("/projects").json() != []
    assert other.get("/projects").json() == []
    assert other.get("/alerts").json() == []
    assert other.get("/overallocation").json() == []
    pid = client.get("/projects").json()[0]["id"]
    for call in (other.get(f"/projects/{pid}"), other.get(f"/projects/{pid}/burn"), other.get(f"/projects/{pid}/burn.csv")):
        assert call.status_code == 404
    assert other.delete(f"/projects/{pid}").status_code == 404
    assert other.get("/time-entries").json()["total"] == 0
    assert other.get("/people").json() == []
    assert len(other.get("/users").json()) == 3  # só os usuários da própria organização


def test_same_project_name_allowed_in_different_orgs(client, other):
    for c in (client, other):
        assert c.post("/projects", json={"name": "Obra X", "start_date": "2026-01-01", "end_date": "2026-12-31"}).status_code == 201


def test_cannot_remove_last_admin(client):
    me = client.get("/auth/me").json()
    assert client.patch(f"/users/{me['id']}", json={"role": "viewer"}).status_code == 409
    assert client.patch(f"/users/{me['id']}", json={"is_active": False}).status_code == 409


def test_change_password(client, anon):
    r = client.post("/auth/password", json={"current_password": PASSWORD, "new_password": "nova-senha-muito-boa"})
    assert r.status_code == 204
    assert anon.post("/auth/login", json={"email": "admin.a@teste.com", "password": PASSWORD}).status_code == 401
    assert anon.post("/auth/login", json={"email": "admin.a@teste.com", "password": "nova-senha-muito-boa"}).status_code == 200
