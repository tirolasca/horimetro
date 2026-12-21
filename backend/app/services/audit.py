import json

from sqlalchemy.orm import Session

from ..models import AuditLog, User


def record(db: Session, user: User, action: str, entity: str, entity_id: object = None, **detail) -> None:
    """Registra a operação na mesma transação da mudança (confirma junto com ela)."""
    db.add(
        AuditLog(
            org_id=user.org_id,
            user_id=user.id,
            user_email=user.email,
            action=action,
            entity=entity,
            entity_id=None if entity_id is None else str(entity_id),
            detail=json.dumps(detail, ensure_ascii=False, default=str) if detail else None,
        )
    )
