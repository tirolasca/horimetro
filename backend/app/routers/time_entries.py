from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import manager, viewer
from ..models import DisciplineBudget, Person, Project, TimeEntry, User
from ..schemas import TimeEntryIn
from ..services import audit
from ._common import get_project, page_params

router = APIRouter(prefix="/time-entries", tags=["time-entries"])


def _row(e: TimeEntry, project: str, person: str) -> dict:
    return {"id": e.id, "project_id": e.project_id, "project": project, "discipline": e.discipline,
            "person": person, "date": e.date.isoformat(), "hours": e.hours}


@router.get("")
def list_entries(
    project_id: int | None = None,
    person: str | None = Query(None, max_length=120),
    date_from: date | None = None,
    date_to: date | None = None,
    page: tuple[int, int] = Depends(page_params),
    user: User = Depends(viewer),
    db: Session = Depends(get_db),
):
    limit, offset = page
    filters = [Project.org_id == user.org_id]
    if project_id:
        filters.append(TimeEntry.project_id == project_id)
    if person:
        filters.append(Person.name.ilike(f"%{person}%"))
    if date_from:
        filters.append(TimeEntry.date >= date_from)
    if date_to:
        filters.append(TimeEntry.date <= date_to)

    base = select(TimeEntry, Project.name, Person.name).join(Project, TimeEntry.project_id == Project.id) \
        .join(Person, TimeEntry.person_id == Person.id).where(*filters)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(TimeEntry.date.desc(), TimeEntry.id.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "limit": limit, "offset": offset, "items": [_row(e, pn, pe) for e, pn, pe in rows]}


@router.post("", status_code=201)
def upsert_entry(body: TimeEntryIn, user: User = Depends(manager), db: Session = Depends(get_db)):
    project = get_project(db, user, body.project_id)
    if not db.scalar(select(DisciplineBudget.id).where(
            DisciplineBudget.project_id == project.id, DisciplineBudget.discipline == body.discipline)):
        raise HTTPException(status_code=422, detail=f"Disciplina '{body.discipline}' não orçada neste projeto")

    person = db.scalar(select(Person).where(Person.org_id == user.org_id, Person.name == body.person))
    if person is None:
        person = Person(org_id=user.org_id, name=body.person)
        db.add(person)
        db.flush()

    entry = db.scalar(select(TimeEntry).where(
        TimeEntry.project_id == project.id, TimeEntry.discipline == body.discipline,
        TimeEntry.person_id == person.id, TimeEntry.date == body.date))
    created = entry is None
    if created:
        entry = TimeEntry(project_id=project.id, discipline=body.discipline, person_id=person.id,
                          date=body.date, hours=body.hours)
        db.add(entry)
    else:
        entry.hours = body.hours
    db.flush()
    audit.record(db, user, "create" if created else "update", "time_entry", entry.id,
                 project=project.name, person=person.name, date=body.date, hours=body.hours)
    db.commit()
    return _row(entry, project.name, person.name)


@router.delete("/{entry_id}", status_code=204)
def delete_entry(entry_id: int, user: User = Depends(manager), db: Session = Depends(get_db)):
    entry = db.get(TimeEntry, entry_id)
    project = db.get(Project, entry.project_id) if entry else None
    if entry is None or project is None or project.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Apontamento não encontrado")
    audit.record(db, user, "delete", "time_entry", entry.id, project=project.name, date=entry.date, hours=entry.hours)
    db.delete(entry)
    db.commit()
