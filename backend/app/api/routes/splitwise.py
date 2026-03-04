from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_session
from app.db.session import get_db
from app.services.auth_service import auth_service
from app.services.splitwise_service import splitwise_service


router = APIRouter()


class SplitwiseTokenRequest(BaseModel):
    token: str


class SplitwiseSyncRequest(BaseModel):
    group_id: str
    self_user_id: str | None = None


@router.post("/token")
def set_splitwise_token(payload: SplitwiseTokenRequest, _: str = Depends(require_session)) -> dict[str, bool]:
    splitwise_service.set_token(payload.token)
    return {"configured": True}


@router.post("/sync")
def sync_splitwise_group(
    payload: SplitwiseSyncRequest,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    try:
        data_key = auth_service.get_data_key()
        inserted = splitwise_service.sync_group_expenses(
            db=db,
            group_id=payload.group_id,
            self_user_id=payload.self_user_id,
            data_key=data_key,
        )
        return {"inserted_count": inserted}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

