#!/bin/bash
bash undeploy.sh
GIT_SSH_COMMAND="ssh -i /home/viscon/.github-deploy-key  -o IdentitiesOnly=yes" git pull
bash deploy.sh