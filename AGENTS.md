# Agent Instructions Template

Use this file to guide coding agents and collaborators working in this repository.

## Project Context
- Project: `YEEM`
- Goal: Build an expense manager application
- Primary audience: Personal finance tracking users

## Engineering Rules
- Keep changes focused and minimal.
- Prefer readable, maintainable code over clever abstractions.
- Add tests for all business logic changes.
- Update documentation when behavior changes.

## Branching and Commits
- Branch naming: `feature/<name>`, `fix/<name>`, `chore/<name>`
- Commit format: `type(scope): short description`
- Open PRs with clear summary, risk notes, and test evidence.

## Code Quality Standards
- Lint and format before opening PRs.
- Avoid introducing secrets or credentials.
- Validate user input and handle error states explicitly.
- Keep dependencies minimal and justified.

## Suggested Project Milestones
1. Define architecture and choose tech stack
2. Implement transaction CRUD and categories
3. Add dashboards and monthly summary views
4. Add authentication and backup/export options

## Local Commands
Document these once stack is chosen:
- Install:
- Dev:
- Test:
- Lint:
- Build:

## Definition of Done
- Feature works end-to-end
- Tests updated and passing
- Documentation updated
- No lint/type errors
