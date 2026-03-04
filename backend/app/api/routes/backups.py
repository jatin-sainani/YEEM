from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import require_session
from app.schemas.backup import (
    BackupExportRequest,
    BackupExportResponse,
    BackupRestoreRequest,
    BackupRestoreResponse,
)
from app.services.backup_service import backup_service


router = APIRouter()


@router.post("/export", response_model=BackupExportResponse)
def export_backup(
    payload: BackupExportRequest,
    _: str = Depends(require_session),
) -> BackupExportResponse:
    try:
        backup_path = backup_service.export_backup(passphrase=payload.passphrase)
        return BackupExportResponse(backup_path=backup_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/restore", response_model=BackupRestoreResponse)
def restore_backup(
    payload: BackupRestoreRequest,
    _: str = Depends(require_session),
) -> BackupRestoreResponse:
    try:
        restored = backup_service.restore_backup(
            backup_path=payload.backup_path,
            passphrase=payload.passphrase,
        )
        return BackupRestoreResponse(restored=restored)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
