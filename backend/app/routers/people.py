from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import manager, viewer
from ..models import Person, User
from ..schemas import PersonPatch
from ..services import audit
from ._common import get_person

router = APIRouter(prefix="/people", tags=["people"])


def _out(p: Person) -> dict:
    return {"id": p.id, "name": p.name, "weekly_capacity": p.weekly_capacity}


@router.get("")
def list_people(user: User = Depends(viewer), db: Session = Depends(get_db)):
    return [_out(p) for p in db.scalars(select(Person).where(Person.org_id == user.org_id).order_by(Person.name))]


@router.patch("/{person_id}")
def update_person(person_id: int, body: PersonPatch, user: User = Depends(manager), db: Session = Depends(get_db)):
    person = get_person(db, user, person_id)
    old = person.weekly_capacity
    person.weekly_capacity = body.weekly_capacity
    audit.record(db, user, "update", "person", person.id, name=person.name, capacity_from=old, capacity_to=body.weekly_capacity)
    db.commit()
    return _out(person)
