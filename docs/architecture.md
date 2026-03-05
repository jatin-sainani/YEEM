# YEEM Architecture

## Runtime Topology
- Frontend: React app served by Vite on `localhost:5173`.
- Backend: FastAPI app on `localhost:8000`.
- Database: local SQLite at `~/.yeem/yeem.db`.
- Keychain: stores DEK and Splitwise token.

## Security Flow
1. First run sets a 6-digit PIN (`/api/v1/auth/setup-pin`).
2. PIN hash is stored in `~/.yeem/config.json` using Argon2.
3. DEK is generated and stored in OS keychain.
4. On unlock, session token is created and checked on each request.
5. Sensitive merchant text is encrypted with AES-GCM before DB persistence.

## Import Pipeline
1. Upload CSV or PDF statement to `/api/v1/imports`.
2. Parser detects provider and source type.
3. Transactions are normalized and fingerprinted.
4. Duplicates are skipped, uncertain records are flagged for review.
5. Commit approved records via `/api/v1/imports/{id}/commit`.

## Split Workflow
1. Generate drafts from committed transactions.
2. Use item-level splits when item inputs are present.
3. Fall back to transaction-level equal split.
4. Review and push via `/api/v1/splits/drafts/{id}/push`.

## Reporting and Backup
- Monthly totals by category via `/api/v1/reports/monthly`, with split-aware expenses using
  `my_split_amount` when `is_split` is enabled on expense transactions.
- Encrypted backup export/restore via `/api/v1/backups/export` and `/api/v1/backups/restore`.
