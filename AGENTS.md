# YEEM Agent Guide

## Project Context
- Project: `YEEM`
- Goal: Secure local-first expense manager with Splitwise automation.
- Architecture: FastAPI backend (`backend/`) + React frontend (`frontend/`).

## Engineering Rules
- Do not log raw secrets, API tokens, or unencrypted merchant text.
- Keep `payment_origin` semantics stable: `direct` and `others`.
- Preserve fingerprint dedup logic compatibility unless migration is included.
- Add or update tests for parsing, split math, or encryption changes.

## Security Constraints
- PIN hash is persisted in `~/.yeem/config.json`.
- DEK and Splitwise token are keychain-only secrets.
- Sensitive transaction text should remain encrypted at rest.
- Session lock timeout is 15 minutes by default.

## Local Commands
- Backend install: `cd backend && pip install -e .[dev]`
- Backend run: `cd backend && uvicorn app.main:app --reload --port 8000`
- Backend tests: `cd backend && pytest`
- Frontend install: `cd frontend && npm install`
- Frontend run: `cd frontend && npm run dev`
- Frontend build: `cd frontend && npm run build`

## Change Expectations
- Keep API responses backward-compatible for existing frontend pages.
- Update docs in `docs/` when endpoint contracts or workflows change.
- Use concise migration notes in PRs when schema changes are introduced.

## Definition of Done
- Endpoint + UI path works end-to-end for target flow.
- Tests for changed logic are present and passing locally.
- No sensitive data leaks to logs or committed files.
- README/docs reflect user-visible behavior changes.

# Codex instructions

- You may edit any file in this repository.
- Prefer minimal patches.
- Run backend tests before committing.
- Do not modify environment files.
