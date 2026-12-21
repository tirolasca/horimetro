from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import settings
from ..database import get_db
from ..services import importer

router = APIRouter(prefix="/import", tags=["import"])


async def _run(fn, file: UploadFile, db: Session) -> dict:
    limit = int(settings.MAX_UPLOAD_MB * 1024 * 1024)
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(status_code=413, detail=f"Arquivo acima do limite de {settings.MAX_UPLOAD_MB:g} MB")
    try:
        result = fn(db, content)
    except importer.CsvFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"imported": result.imported, "errors": result.errors}


@router.post("/budgets")
async def import_budgets(file: UploadFile, db: Session = Depends(get_db)):
    return await _run(importer.import_budgets, file, db)


@router.post("/time-entries")
async def import_time_entries(file: UploadFile, db: Session = Depends(get_db)):
    return await _run(importer.import_time_entries, file, db)
