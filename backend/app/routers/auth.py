from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Organization, User
from ..schemas import LoginIn, PasswordChangeIn
from ..security import create_access_token, hash_password, login_throttle, verify_password
from ..services import audit

router = APIRouter(prefix="/auth", tags=["auth"])

# Hash de uma senha qualquer, para gastar o mesmo tempo quando o e-mail não existe.
_DUMMY_HASH = hash_password("dummy-password-for-timing")


def user_payload(db: Session, user: User) -> dict:
    org = db.get(Organization, user.org_id)
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role,
            "organization": org.name if org else None}


@router.post("/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    key = f"{request.client.host if request.client else '-'}|{body.email}"
    if login_throttle.blocked(key):
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde alguns minutos e tente novamente.")

    user = db.scalar(select(User).where(User.email == body.email))
    valid = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not valid or not user.is_active:
        login_throttle.fail(key)
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")

    login_throttle.reset(key)
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": user_payload(db, user)}


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_payload(db, user)


@router.post("/password", status_code=204)
def change_password(body: PasswordChangeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Senha atual incorreta")
    user.password_hash = hash_password(body.new_password)
    audit.record(db, user, "password_change", "user", user.id)
    db.commit()
