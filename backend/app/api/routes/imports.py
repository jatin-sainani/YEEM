from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_session
from app.db.session import get_db
from app.schemas.imports import ImportBatchDetailResponse, ImportCommitResponse
from app.services.auth_service import auth_service
from app.services.import_service import import_service


router = APIRouter()


@router.post("/", response_model=ImportBatchDetailResponse)
async def upload_import(
    _: str = Depends(require_session),
    file: UploadFile = File(...),
    source_hint: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> ImportBatchDetailResponse:
    try:
        data_key = auth_service.get_data_key()
        payload = await file.read()
        return import_service.import_file(
            db=db,
            file_name=file.filename or "uploaded.csv",
            file_bytes=payload,
            source_hint=source_hint,
            data_key=data_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{import_id}", response_model=ImportBatchDetailResponse)
def get_import_batch(
    import_id: int,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> ImportBatchDetailResponse:
    try:
        data_key = auth_service.get_data_key()
        return import_service.get_import_batch(db=db, import_id=import_id, data_key=data_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{import_id}/commit", response_model=ImportCommitResponse)
def commit_import_batch(
    import_id: int,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> ImportCommitResponse:
    try:
        committed, skipped, status = import_service.commit_import_batch(db=db, import_id=import_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ImportCommitResponse(
        import_batch_id=import_id,
        committed_count=committed,
        skipped_count=skipped,
        status=status,
    )

