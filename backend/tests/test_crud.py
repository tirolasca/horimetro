from .test_api import _load_sample

PROJECT = {"name": "Obra Y", "start_date": "2026-01-01", "end_date": "2026-12-31"}


def _project(client):
    return client.post("/projects", json=PROJECT).json()["id"]


def test_project_crud_and_audit(client):
    pid = _project(client)
    assert client.post("/projects", json=PROJECT).status_code == 409
    assert client.post("/projects", json={**PROJECT, "name": "Z", "end_date": "2025-01-01"}).status_code == 422
    assert client.patch(f"/projects/{pid}", json={"name": "Obra Y2"}).json()["name"] == "Obra Y2"
    assert client.patch(f"/projects/{pid}", json={"end_date": "2025-01-01"}).status_code == 422
    assert client.get(f"/projects/{pid}").json()["name"] == "Obra Y2"  # a falha não gravou nada
    assert client.delete(f"/projects/{pid}").status_code == 204
    actions = [(a["action"], a["entity"]) for a in client.get("/audit").json()["items"]]
    assert actions == [("delete", "project"), ("update", "project"), ("create", "project")]


def test_budget_and_time_entry_flow(client, manager):
    pid = _project(client)
    assert manager.put(f"/projects/{pid}/budgets/Civil", json={"budget_hours": 100}).status_code == 200
    assert manager.put(f"/projects/{pid}/budgets/Civil", json={"budget_hours": 0}).status_code == 422

    entry = {"project_id": pid, "discipline": "Civil", "person": "Ana", "date": "2026-03-02", "hours": 8}
    r = manager.post("/time-entries", json=entry)
    assert r.status_code == 201
    assert manager.post("/time-entries", json={**entry, "hours": 6}).json()["hours"] == 6  # upsert
    assert manager.post("/time-entries", json={**entry, "discipline": "Elétrica"}).status_code == 422
    assert manager.post("/time-entries", json={**entry, "hours": 30}).status_code == 422

    assert manager.delete(f"/projects/{pid}/budgets/Civil").status_code == 409  # há apontamentos
    assert manager.delete(f"/time-entries/{r.json()['id']}").status_code == 204
    assert manager.delete(f"/projects/{pid}/budgets/Civil").status_code == 204


def test_time_entries_pagination_and_filters(client):
    _load_sample(client)
    page = client.get("/time-entries?limit=10&offset=0").json()
    assert page["total"] > 10 and len(page["items"]) == 10
    assert page["items"][0]["date"] >= page["items"][-1]["date"]
    only = client.get("/time-entries?person=bruno&limit=200").json()
    assert only["total"] and all(i["person"] == "Bruno Lima" for i in only["items"])
    assert client.get("/time-entries?limit=1000").status_code == 422


def test_deleting_project_removes_its_entries(client):
    _load_sample(client)
    pid = client.get("/projects").json()[0]["id"]
    before = client.get("/time-entries?limit=1").json()["total"]
    assert client.delete(f"/projects/{pid}").status_code == 204
    assert client.get("/time-entries?limit=1").json()["total"] < before


def test_people_capacity_changes_overallocation(client):
    _load_sample(client)
    assert any(o["person"] == "Bruno Lima" for o in client.get("/overallocation?as_of=2026-12-15").json())
    bruno = next(p for p in client.get("/people").json() if p["name"] == "Bruno Lima")
    assert client.patch(f"/people/{bruno['id']}", json={"weekly_capacity": 60}).status_code == 200
    assert not any(o["person"] == "Bruno Lima" for o in client.get("/overallocation?as_of=2026-12-15").json())


def test_csv_exports(client):
    _load_sample(client)
    pid = client.get("/projects").json()[0]["id"]
    r = client.get(f"/projects/{pid}/burn.csv?as_of=2026-12-15")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "Disciplina" in r.text and ";" in r.text
    assert "Pessoa;Semana" in client.get("/overallocation.csv?as_of=2026-12-15").text


def test_csv_export_neutralizes_formulas(client):
    from app.routers.exports import _safe
    assert _safe("=1+1") == "'=1+1" and _safe("@x") == "'@x" and _safe("normal") == "normal" and _safe(5) == 5


def test_import_is_audited(client):
    _load_sample(client)
    items = client.get("/audit?entity=budgets").json()["items"]
    assert items and items[0]["action"] == "import"
