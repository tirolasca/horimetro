from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project
from ..services import analytics

router = APIRouter(tags=["analytics"])


def _today(as_of: date | None) -> date:
    return as_of or date.today()


@router.get("/projects")
def list_projects(as_of: date | None = None, db: Session = Depends(get_db)):
    return analytics.project_summaries(db, _today(as_of))


@router.get("/projects/{project_id}/burn")
def project_burn(project_id: int, as_of: date | None = None, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    return analytics.project_burn(db, project, _today(as_of))


@router.get("/alerts")
def list_alerts(as_of: date | None = None, db: Session = Depends(get_db)):
    return analytics.alerts(db, _today(as_of))


@router.get("/overallocation")
def list_overallocation(week: str | None = None, as_of: date | None = None, db: Session = Depends(get_db)):
    return analytics.overallocation(db, week, as_of)
