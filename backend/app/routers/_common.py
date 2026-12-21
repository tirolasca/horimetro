from datetime import date

from fastapi import HTTPException, Query
from sqlalchemy.orm import Session

from ..models import Person, Project, User


def get_project(db: Session, user: User, project_id: int) -> Project:
    """Busca o projeto garantindo que pertence à organização do usuário (404 caso contrário)."""
    project = db.get(Project, project_id)
    if project is None or project.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    return project


def get_person(db: Session, user: User, person_id: int) -> Person:
    person = db.get(Person, person_id)
    if person is None or person.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada")
    return person


def today(as_of: date | None) -> date:
    return as_of or date.today()


def page_params(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)) -> tuple[int, int]:
    return limit, offset
