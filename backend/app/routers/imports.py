from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import settings
from ..database import get_db
from ..deps import manager
from ..models import User
from ..services import audit, importer

router = APIRouter(prefix="/import", tags=["import"])


async def _run(fn, kind: str, file: UploadFile, user: User, db: Session) -> dict:
    limit = int(settings.MAX_UPLOAD_MB * 1024 * 1024)
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(status_code=413, detail=f"Arquivo acima do limite de {settings.MAX_UPLOAD_MB:g} MB")
    try:
        result = fn(db, user.org_id, content)
    except importer.CsvFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    audit.record(db, user, "import", kind, None, file=file.filename, imported=result.imported, errors=len(result.errors))
    db.commit()
    return {"imported": result.imported, "errors": result.errors}


@router.post("/budgets")
async def import_budgets(file: UploadFile, user: User = Depends(manager), db: Session = Depends(get_db)):
    return await _run(importer.import_budgets, "budgets", file, user, db)


@router.post("/time-entries")
async def import_time_entries(file: UploadFile, user: User = Depends(manager), db: Session = Depends(get_db)):
    return await _run(importer.import_time_entries, "time_entries", file, user, db)
