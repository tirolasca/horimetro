from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin
from ..models import AuditLog, User
from ._common import page_params

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit(
    entity: str | None = Query(None, max_length=40),
    page: tuple[int, int] = Depends(page_params),
    user: User = Depends(admin),
    db: Session = Depends(get_db),
):
    limit, offset = page
    query = select(AuditLog).where(AuditLog.org_id == user.org_id)
    if entity:
        query = query.where(AuditLog.entity == entity)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(AuditLog.id.desc()).limit(limit).offset(offset))
    return {
        "total": total, "limit": limit, "offset": offset,
        "items": [{"id": a.id, "at": a.created_at.isoformat(), "user": a.user_email, "action": a.action,
                   "entity": a.entity, "entity_id": a.entity_id, "detail": a.detail} for a in rows],
    }
