from app import settings

from .test_api import _load_sample

BUDGET = b"projeto,inicio,fim,disciplina,horas_orcadas\nP1,2026-01-01,2026-12-31,Civil,100\n"


def test_health_checks_database_and_sets_request_id(client):
    r = client.get("/health", headers={"X-Request-ID": "abc123"})
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert r.headers["X-Request-ID"] == "abc123"
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_hours_above_limit_are_rejected(client):
    client.post("/import/budgets", files={"file": ("o.csv", BUDGET)})
    csv = b"projeto,disciplina,pessoa,data,horas\nP1,Civil,Ana,2026-02-02,25\nP1,Civil,Ana,2026-02-03,24\n"
    r = client.post("/import/time-entries", files={"file": ("a.csv", csv)}).json()
    assert r["imported"] == 1
    assert "limite" in r["errors"][0]


def test_upload_larger_than_limit_returns_413(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0.0001)
    r = client.post("/import/budgets", files={"file": ("o.csv", BUDGET * 50)})
    assert r.status_code == 413


def test_invalid_date_returns_readable_422(client):
    r = client.get("/alerts?as_of=ontem")
    assert r.status_code == 422
    assert "as_of" in r.json()["detail"]


def test_overallocation_respects_as_of(client):
    _load_sample(client)
    assert client.get("/overallocation?as_of=2026-12-15").json()
    assert client.get("/overallocation?as_of=2026-10-01").json() == []
