from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_session
from app.db.session import get_db
from app.schemas.transaction import (
    TransactionDeleteResponse,
    TransactionPatchRequest,
    TransactionResponse,
)
from app.services.auth_service import auth_service
from app.services.transaction_service import (
    TransactionDeleteConflictError,
    TransactionNotFoundError,
    transaction_service,
)


router = APIRouter()


@router.get("/", response_model=list[TransactionResponse])
def list_transactions(
    _: str = Depends(require_session),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    category: str | None = Query(default=None),
    unreconciled: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[TransactionResponse]:
    data_key = auth_service.get_data_key()
    return transaction_service.list_transactions(
        db=db,
        data_key=data_key,
        from_date=from_date,
        to_date=to_date,
        category=category,
        unreconciled=unreconciled,
    )


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def patch_transaction(
    transaction_id: int,
    patch: TransactionPatchRequest,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    try:
        data_key = auth_service.get_data_key()
        return transaction_service.patch_transaction(
            db=db,
            data_key=data_key,
            transaction_id=transaction_id,
            patch=patch,
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{transaction_id}", response_model=TransactionDeleteResponse)
def delete_transaction(
    transaction_id: int,
    _: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> TransactionDeleteResponse:
    try:
        return transaction_service.soft_delete_transaction(
            db=db,
            transaction_id=transaction_id,
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TransactionDeleteConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
