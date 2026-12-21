"""Criação de organizações e usuários (usada no bootstrap, na CLI e nos testes)."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Organization, User
from ..security import hash_password


def create_organization(db: Session, name: str) -> Organization:
    org = Organization(name=name.strip())
    db.add(org)
    db.flush()
    return org


def create_user(db: Session, org: Organization, email: str, name: str, password: str, role: str) -> User:
    user = User(org_id=org.id, email=email.strip().lower(), name=name.strip(), role=role,
                password_hash=hash_password(password))
    db.add(user)
    db.flush()
    return user


def bootstrap_admin(db: Session, org_name: str, email: str, password: str) -> bool:
    """Cria a primeira organização e o administrador, apenas se ainda não houver usuários."""
    if not (email and password) or db.scalar(select(func.count()).select_from(User)):
        return False
    org = create_organization(db, org_name)
    create_user(db, org, email, "Administrador", password, "admin")
    db.commit()
    return True
