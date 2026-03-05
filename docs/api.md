# YEEM API Endpoints

## Auth
- `GET /api/v1/auth/status`
- `POST /api/v1/auth/setup-pin`
- `POST /api/v1/auth/unlock`

## Imports
- `POST /api/v1/imports/` (multipart file upload)
- `GET /api/v1/imports/{import_id}`
- `POST /api/v1/imports/{import_id}/commit`
- Staged transaction previews include `is_split` and `my_split_amount`.

## Transactions
- `GET /api/v1/transactions/`
- `PATCH /api/v1/transactions/{transaction_id}`
- `DELETE /api/v1/transactions/{transaction_id}`
- Transaction responses and patch payloads support `is_split` and `my_split_amount`.

## Splits
- `POST /api/v1/splits/drafts/generate`
- `GET /api/v1/splits/drafts`
- `POST /api/v1/splits/drafts/{draft_id}/push`

## Splitwise
- `POST /api/v1/splitwise/token`
- `POST /api/v1/splitwise/sync`

## Reports
- `GET /api/v1/reports/monthly?month=YYYY-MM`

## Backups
- `POST /api/v1/backups/export`
- `POST /api/v1/backups/restore`
