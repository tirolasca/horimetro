from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import importer

router = APIRouter(prefix="/import", tags=["import"])


async def _run(fn, file: UploadFile, db: Session) -> dict:
    try:
        result = fn(db, await file.read())
    except importer.CsvFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"imported": result.imported, "errors": result.errors}


@router.post("/budgets")
async def import_budgets(file: UploadFile, db: Session = Depends(get_db)):
    return await _run(importer.import_budgets, file, db)


@router.post("/time-entries")
async def import_time_entries(file: UploadFile, db: Session = Depends(get_db)):
    return await _run(importer.import_time_entries, file, db)
