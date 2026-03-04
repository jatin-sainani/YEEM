from fastapi import APIRouter, Header, HTTPException

from app.schemas.auth import AuthStatusResponse, AuthTokenResponse, PinSetupRequest, UnlockRequest
from app.services.auth_service import auth_service


router = APIRouter()


@router.get("/status", response_model=AuthStatusResponse)
def auth_status(x_session_token: str | None = Header(default=None)) -> AuthStatusResponse:
    pin_configured, session_valid = auth_service.auth_status(token=x_session_token)
    return AuthStatusResponse(pin_configured=pin_configured, session_valid=session_valid)


@router.post("/setup-pin")
def setup_pin(payload: PinSetupRequest) -> dict[str, bool]:
    if auth_service.is_pin_configured():
        raise HTTPException(status_code=409, detail="PIN already configured.")
    auth_service.setup_pin(payload.pin)
    return {"configured": True}


@router.post("/unlock", response_model=AuthTokenResponse)
def unlock(payload: UnlockRequest) -> AuthTokenResponse:
    try:
        token = auth_service.unlock(payload.pin)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return AuthTokenResponse(session_token=token, expires_in_seconds=15 * 60)

