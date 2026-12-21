from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import viewer
from ..models import User
from ..services import analytics
from ._common import get_project, today

router = APIRouter(tags=["analytics"])


@router.get("/projects")
def list_projects(as_of: date | None = None, user: User = Depends(viewer), db: Session = Depends(get_db)):
    return analytics.project_summaries(db, user.org_id, today(as_of))


@router.get("/projects/{project_id}/burn")
def project_burn(project_id: int, as_of: date | None = None, user: User = Depends(viewer), db: Session = Depends(get_db)):
    return analytics.project_burn(db, get_project(db, user, project_id), today(as_of))


@router.get("/alerts")
def list_alerts(as_of: date | None = None, user: User = Depends(viewer), db: Session = Depends(get_db)):
    return analytics.alerts(db, user.org_id, today(as_of))


@router.get("/overallocation")
def list_overallocation(week: str | None = None, as_of: date | None = None,
                        user: User = Depends(viewer), db: Session = Depends(get_db)):
    return analytics.overallocation(db, user.org_id, week, as_of)
