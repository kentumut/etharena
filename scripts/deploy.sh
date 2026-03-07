#!/bin/bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname -- "$SCRIPT_DIR")"

sudo docker compose -f "$REPO_ROOT/compose.build.yaml" build
sudo docker compose -f "$REPO_ROOT/compose.prod.yaml" up -d
