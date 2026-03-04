from pydantic import BaseModel, Field, field_validator


class PinSetupRequest(BaseModel):
    pin: str = Field(min_length=6, max_length=6)

    @field_validator("pin")
    @classmethod
    def validate_pin_digits(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("PIN must contain exactly 6 digits.")
        return value


class UnlockRequest(BaseModel):
    pin: str = Field(min_length=6, max_length=6)

    @field_validator("pin")
    @classmethod
    def validate_pin_digits(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("PIN must contain exactly 6 digits.")
        return value


class AuthStatusResponse(BaseModel):
    pin_configured: bool
    session_valid: bool


class AuthTokenResponse(BaseModel):
    session_token: str
    expires_in_seconds: int

