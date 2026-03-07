#!/bin/bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname -- "$SCRIPT_DIR")"

bash "$SCRIPT_DIR/undeploy.sh"
GIT_SSH_COMMAND="ssh -i /home/viscon/.github-deploy-key -o IdentitiesOnly=yes" git -C "$REPO_ROOT" pull
bash "$SCRIPT_DIR/deploy.sh"
