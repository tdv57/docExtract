#!/bin/bash
set -euo pipefail

(
    cd ..;
    docker build -f deploy/backend/Dockerfile  -t joblens-back  .
    docker build -f deploy/frontend/Dockerfile -t joblens-front .
    docker compose -f deploy/compose.yml up -d
)