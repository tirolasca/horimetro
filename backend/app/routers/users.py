from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin
from ..models import User
from ..schemas import UserIn, UserPatch
from ..security import hash_password
from ..services import audit

router = APIRouter(prefix="/users", tags=["users"])


def _out(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "is_active": u.is_active}


@router.get("")
def list_users(user: User = Depends(admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).where(User.org_id == user.org_id).order_by(User.name))
    return [_out(u) for u in rows]


@router.post("", status_code=201)
def create_user(body: UserIn, user: User = Depends(admin), db: Session = Depends(get_db)):
    new = User(org_id=user.org_id, name=body.name, email=body.email, role=body.role,
               password_hash=hash_password(body.password))
    db.add(new)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Já existe um usuário com este e-mail") from None
    audit.record(db, user, "create", "user", new.id, email=new.email, role=new.role)
    db.commit()
    return _out(new)


@router.patch("/{user_id}")
def update_user(user_id: int, body: UserPatch, user: User = Depends(admin), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if target is None or target.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    changes = body.model_dump(exclude_unset=True)
    loses_admin = target.role == "admin" and (
        changes.get("role", "admin") != "admin" or changes.get("is_active", True) is False
    )
    if loses_admin:
        other_admins = db.scalar(
            select(func.count()).select_from(User).where(
                User.org_id == user.org_id, User.role == "admin", User.is_active.is_(True), User.id != target.id
            )
        )
        if not other_admins:
            raise HTTPException(status_code=409, detail="A organização precisa manter ao menos um administrador ativo")

    password = changes.pop("password", None)
    for field, value in changes.items():
        setattr(target, field, value)
    if password:
        target.password_hash = hash_password(password)
    audit.record(db, user, "update", "user", target.id, fields=sorted([*changes, *(["password"] if password else [])]))
    db.commit()
    return _out(target)
