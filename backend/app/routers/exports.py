import csv
import io
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import viewer
from ..models import User
from ..services import analytics
from ._common import get_project, today

router = APIRouter(tags=["exports"])


def _safe(value):
    """Evita injeção de fórmulas ao abrir o CSV no Excel/Planilhas."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _csv_response(filename: str, header: list[str], rows: list[list]) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(header)
    writer.writerows([[_safe(c) for c in row] for row in rows])
    return Response(
        content="\ufeff" + buf.getvalue(),  # BOM para o Excel reconhecer UTF-8
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}/burn.csv")
def export_burn(project_id: int, as_of: date | None = None, user: User = Depends(viewer), db: Session = Depends(get_db)):
    project = get_project(db, user, project_id)
    rows = analytics.project_burn(db, project, today(as_of))
    return _csv_response(
        f"consumo-projeto-{project.id}.csv",
        ["Projeto", "Disciplina", "Horas orçadas", "Horas realizadas", "% consumido", "Ritmo semanal (h)",
         "Esgota em", "Fim do projeto", "Status"],
        [[r["project"], r["discipline"], r["budget_hours"], r["spent_hours"], r["consumed_pct"], r["weekly_rate"],
          r["depletion_date"] or "", r["project_end"], r["status"]] for r in rows],
    )


@router.get("/overallocation.csv")
def export_overallocation(as_of: date | None = None, user: User = Depends(viewer), db: Session = Depends(get_db)):
    rows = analytics.overallocation(db, user.org_id, None, as_of)
    return _csv_response(
        "superalocacao.csv", ["Pessoa", "Semana", "Horas", "Capacidade", "Excesso"],
        [[r["person"], r["week"], r["hours"], r["capacity"], r["excess"]] for r in rows],
    )
