from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[2] / "sample-data"
AS_OF = "2026-12-15"


def _load_sample(client):
    b = client.post("/import/budgets", files={"file": ("o.csv", (SAMPLE / "orcamento.csv").read_bytes())})
    e = client.post("/import/time-entries", files={"file": ("a.csv", (SAMPLE / "apontamentos.csv").read_bytes())})
    return b, e


def test_import_sample_data(client):
    b, e = _load_sample(client)
    assert b.status_code == 200 and b.json() == {"imported": 7, "errors": []}
    assert e.status_code == 200 and e.json()["errors"] == []


def test_import_is_idempotent(client):
    _load_sample(client)
    before = client.get(f"/projects?as_of={AS_OF}").json()
    _load_sample(client)
    assert client.get(f"/projects?as_of={AS_OF}").json() == before


def test_invalid_rows_are_reported_not_fatal(client):
    client.post("/import/budgets", files={"file": ("o.csv", b"projeto,inicio,fim,disciplina,horas_orcadas\nP1,2026-01-01,2026-12-31,Civil,100\n")})
    csv = (
        "projeto,disciplina,pessoa,data,horas\n"
        "P1,Civil,Ana,2026-02-02,8\n"
        "P1,Civil,Ana,31/02/2026,8\n"
        "P1,Mecânica,Ana,2026-02-03,8\n"
        "P9,Civil,Ana,2026-02-03,8\n"
        "P1,Civil,Ana,2026-02-04,abc\n"
    )
    r = client.post("/import/time-entries", files={"file": ("a.csv", csv.encode())}).json()
    assert r["imported"] == 1
    assert len(r["errors"]) == 4
    assert r["errors"][0].startswith("linha 3")


def test_semicolon_and_decimal_comma(client):
    client.post("/import/budgets", files={"file": ("o.csv", "projeto;inicio;fim;disciplina;horas_orcadas\nP1;01/01/2026;31/12/2026;Civil;100,5\n".encode())})
    burn = client.get("/projects/1/burn?as_of=2026-06-01").json()
    assert burn[0]["budget_hours"] == 100.5


def test_missing_columns_returns_422(client):
    r = client.post("/import/budgets", files={"file": ("o.csv", b"projeto,inicio\nP1,2026-01-01\n")})
    assert r.status_code == 422
    assert "colunas ausentes" in r.json()["detail"]


def test_burn_and_alerts_with_sample(client):
    _load_sample(client)
    projects = {p["name"]: p for p in client.get(f"/projects?as_of={AS_OF}").json()}
    plant = projects["Planta de Fertilizantes - FEED"]
    assert plant["status"] == "critical"

    burn = {r["discipline"]: r for r in client.get(f"/projects/{plant['id']}/burn?as_of={AS_OF}").json()}
    assert burn["Civil"]["status"] == "critical"
    assert burn["Planejamento"]["status"] == "ok"

    alerts = client.get(f"/alerts?as_of={AS_OF}").json()
    assert alerts[0]["status"] == "critical"
    assert all(a["status"] != "ok" for a in alerts)


def test_overallocation_endpoint(client):
    _load_sample(client)
    rows = client.get("/overallocation?week=2026-W50").json()
    assert [r["person"] for r in rows] == ["Bruno Lima"]
    assert rows[0]["hours"] == 50.0


def test_unknown_project_404(client):
    assert client.get("/projects/999/burn").status_code == 404
