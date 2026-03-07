COMPOSE_DEV := docker compose -f compose.yaml
COMPOSE_BUILD := docker compose -f compose.build.yaml
COMPOSE_PROD := docker compose -f compose.prod.yaml

.PHONY: dev build deploy down prod-down logs restart clean test-backend test-frontend typecheck-frontend

dev:
	$(COMPOSE_DEV) up --build

build:
	$(COMPOSE_BUILD) build

deploy:
	$(COMPOSE_PROD) up -d

down:
	$(COMPOSE_DEV) down

prod-down:
	$(COMPOSE_PROD) down

logs:
	$(COMPOSE_DEV) logs -f

test-backend:
	cd backend && .venv/bin/python -m pytest tests

test-frontend:
	cd frontend && pnpm test

typecheck-frontend:
	cd frontend && pnpm typecheck

restart:
	$(COMPOSE_DEV) down && $(COMPOSE_DEV) up --build

clean:
	$(COMPOSE_DEV) down -v
	$(COMPOSE_PROD) down -v
