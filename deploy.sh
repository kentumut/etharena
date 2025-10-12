#!/bin/bash

sudo docker compose -f compose.build.yaml build
sudo docker compose -f compose.prod.yaml up -d