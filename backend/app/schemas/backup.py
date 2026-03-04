from pydantic import BaseModel, Field


class BackupExportRequest(BaseModel):
    passphrase: str = Field(min_length=8)


class BackupExportResponse(BaseModel):
    backup_path: str


class BackupRestoreRequest(BaseModel):
    backup_path: str
    passphrase: str = Field(min_length=8)


class BackupRestoreResponse(BaseModel):
    restored: bool

