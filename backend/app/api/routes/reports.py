from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_session
from app.db.session import get_db
from app.schemas.report import MonthlyReportResponse
from app.services.report_service import report_service


router = APIRouter()


@router.get("/monthly", response_model=MonthlyReportResponse)
def monthly_report(
    _: str = Depends(require_session),
    month: str = Query(pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
) -> MonthlyReportResponse:
    try:
        return report_service.monthly_report(db=db, month=month)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

