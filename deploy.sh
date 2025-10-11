#!/bin/bash

sudo docker compose -f compose.build.yaml build --no-cache
sudo docker compose -f compose.prod.yaml up -d