from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_session
from app.db.session import get_db
from app.schemas.split import SplitDraftGenerateRequest, SplitDraftResponse, SplitPushRequest, SplitPushResponse
from app.services.split_service import split_service
from app.services.splitwise_service import splitwise_service


router = APIRouter()


@router.post("/drafts/generate", response_model=list[SplitDraftResponse])
def generate_split_drafts(
    payload: SplitDraftGenerateRequest,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> list[SplitDraftResponse]:
    try:
        return split_service.generate_drafts(db=db, payload=payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/drafts", response_model=list[SplitDraftResponse])
def list_split_drafts(
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> list[SplitDraftResponse]:
    return split_service.list_drafts(db=db)


@router.post("/drafts/{draft_id}/push", response_model=SplitPushResponse)
def push_split_draft(
    draft_id: int,
    payload: SplitPushRequest,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> SplitPushResponse:
    if not payload.approve:
        raise HTTPException(status_code=400, detail="Set approve=true after review before pushing.")
    try:
        splitwise_expense_id = splitwise_service.push_draft(db=db, draft_id=draft_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SplitPushResponse(draft_id=draft_id, status="pushed", splitwise_expense_id=splitwise_expense_id)

