# Deployment Guide

## Local Development Stack

Use the development compose file:

```bash
make dev
```

This starts:

- frontend
- backend
- postgres
- qdrant

## Build Production Images

```bash
make build
```

## Start Production Stack

```bash
make deploy
```

The production stack uses Traefik to route:

- `/` to the frontend
- `/api` to the backend

## Stop Services

```bash
make down
make prod-down
```

## Deployment Scripts

- `scripts/deploy.sh`
- `scripts/full-deploy.sh`
- `scripts/update-and-deploy.sh`
- `scripts/undeploy.sh`

These scripts wrap Docker Compose commands and are intended for server-side operations.
