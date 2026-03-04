from fastapi import Header, HTTPException

from app.services.auth_service import auth_service


def require_session(x_session_token: str | None = Header(default=None)) -> str:
    if not x_session_token:
        raise HTTPException(status_code=401, detail="Missing session token.")
    if not auth_service.validate_session(x_session_token):
        raise HTTPException(status_code=401, detail="Session expired or invalid.")
    return x_session_token
