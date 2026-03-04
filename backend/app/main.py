from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, backups, imports, reports, splits, splitwise, transactions
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import init_db


configure_logging()
init_db()

app = FastAPI(
    title="YEEM API",
    version="0.1.0",
    description="Local-first secure expense tracking API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(imports.router, prefix="/api/v1/imports", tags=["imports"])
app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["transactions"])
app.include_router(splits.router, prefix="/api/v1/splits", tags=["splits"])
app.include_router(splitwise.router, prefix="/api/v1/splitwise", tags=["splitwise"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["reports"])
app.include_router(backups.router, prefix="/api/v1/backups", tags=["backups"])


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}

