# Development Guide

## Environment Setup

1. Copy `.env.example` to `.env`
2. Fill in database and API credentials
3. Start the local stack with `make dev`

## Frontend Local Work

```bash
cd frontend
pnpm install
pnpm dev
```

## Backend Local Work

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## Test Commands

```bash
make test-backend
make test-frontend
make typecheck-frontend
```

## Data Utilities

Scripts for parsing local exam data and populating Qdrant live in `scripts/data/`.

## Documentation Expectations

- Update `README.md` when onboarding or command flows change.
- Update `docs/api.md` when endpoints change.
- Update `docs/deployment.md` when runtime topology changes.
