from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin, manager, viewer
from ..models import DisciplineBudget, Project, TimeEntry, User
from ..schemas import BudgetIn, Discipline, ProjectIn, ProjectPatch
from ..services import audit
from ._common import get_project

router = APIRouter(prefix="/projects", tags=["projects"])


def _out(p: Project) -> dict:
    return {
        "id": p.id, "name": p.name, "start_date": p.start_date.isoformat(), "end_date": p.end_date.isoformat(),
        "budgets": [{"discipline": b.discipline, "budget_hours": b.budget_hours}
                    for b in sorted(p.budgets, key=lambda b: b.discipline)],
    }


@router.post("", status_code=201)
def create_project(body: ProjectIn, user: User = Depends(manager), db: Session = Depends(get_db)):
    project = Project(org_id=user.org_id, **body.model_dump())
    db.add(project)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Já existe um projeto com este nome") from None
    audit.record(db, user, "create", "project", project.id, name=project.name)
    db.commit()
    return _out(project)


@router.get("/{project_id}")
def read_project(project_id: int, user: User = Depends(viewer), db: Session = Depends(get_db)):
    return _out(get_project(db, user, project_id))


@router.patch("/{project_id}")
def update_project(project_id: int, body: ProjectPatch, user: User = Depends(manager), db: Session = Depends(get_db)):
    project = get_project(db, user, project_id)
    changes = body.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(project, field, value)
    if project.end_date < project.start_date:
        db.rollback()
        raise HTTPException(status_code=422, detail="A data de fim não pode ser anterior ao início")
    audit.record(db, user, "update", "project", project.id, fields=sorted(changes))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Já existe um projeto com este nome") from None
    return _out(project)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, user: User = Depends(admin), db: Session = Depends(get_db)):
    project = get_project(db, user, project_id)
    entries = db.scalar(select(func.count()).select_from(TimeEntry).where(TimeEntry.project_id == project.id))
    audit.record(db, user, "delete", "project", project.id, name=project.name, entries_removed=entries)
    db.delete(project)
    db.commit()


@router.put("/{project_id}/budgets/{discipline}")
def upsert_budget(project_id: int, discipline: Discipline, body: BudgetIn,
                  user: User = Depends(manager), db: Session = Depends(get_db)):
    project = get_project(db, user, project_id)
    budget = db.scalar(select(DisciplineBudget).where(
        DisciplineBudget.project_id == project.id, DisciplineBudget.discipline == discipline))
    created = budget is None
    if created:
        db.add(DisciplineBudget(project_id=project.id, discipline=discipline, budget_hours=body.budget_hours))
    else:
        budget.budget_hours = body.budget_hours
    audit.record(db, user, "create" if created else "update", "budget", f"{project.id}/{discipline}",
                 hours=body.budget_hours)
    db.commit()
    db.refresh(project)
    return _out(project)


@router.delete("/{project_id}/budgets/{discipline}", status_code=204)
def delete_budget(project_id: int, discipline: Discipline, user: User = Depends(manager), db: Session = Depends(get_db)):
    project = get_project(db, user, project_id)
    budget = db.scalar(select(DisciplineBudget).where(
        DisciplineBudget.project_id == project.id, DisciplineBudget.discipline == discipline))
    if budget is None:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada")
    used = db.scalar(select(func.count()).select_from(TimeEntry).where(
        TimeEntry.project_id == project.id, TimeEntry.discipline == discipline))
    if used:
        raise HTTPException(status_code=409, detail=f"Há {used} apontamentos nesta disciplina; remova-os antes")
    db.delete(budget)
    audit.record(db, user, "delete", "budget", f"{project.id}/{discipline}")
    db.commit()
