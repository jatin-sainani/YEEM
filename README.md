# YEEM

YEEM is a local-first expense manager that consolidates statement imports, shared-expense splits, and Splitwise reconciliation while keeping sensitive data secure.

## What Is Implemented
- FastAPI backend with secure PIN auth and in-memory session lock.
- Local encrypted fields for sensitive transaction text using AES-GCM with keychain-backed DEK.
- Import pipeline for CSV and template-based PDF statements.
- Deduplication via transaction fingerprinting.
- Review/commit flow for staged imports.
- Transaction listing and patch updates with category rule capture.
- Split draft generation (item-mode and transaction-mode).
- Splitwise token storage, push endpoint, and inbound sync endpoint.
- Monthly report endpoint with direct + others-paid totals.
- Encrypted backup export/restore.
- React + Vite frontend covering all core flows.

## Repository Layout
- `backend/` FastAPI API, data model, services, tests.
- `frontend/` React app with routes for auth/imports/transactions/splits/reports/backups.
- `docs/` architecture and API notes.

## Quick Start
1. Backend:
   - `cd backend`
   - `python -m venv .venv`
   - `.venv\\Scripts\\activate` (Windows PowerShell)
   - `pip install -e .[dev]`
   - `uvicorn app.main:app --reload --port 8000`
2. Frontend:
   - `cd frontend`
   - `npm install`
   - `npm run dev`
3. Open `http://localhost:5173`.

## Security Notes
- PIN hash is stored in `~/.yeem/config.json`.
- Data encryption key (DEK) and Splitwise token are stored in OS keychain.
- Sensitive merchant text is encrypted before persistence.
- Session timeout is 15 minutes.

## Current MVP Limits
- Single local user.
- USD only.
- One default Splitwise group.
- Manual token setup for Splitwise API.
- No Plaid/real-time bank feeds.
