#!/usr/bin/env bash
# Sobe a aplicação completa forçando o rebuild das imagens.
set -euo pipefail

cd "$(dirname "$0")/.."

docker compose up -d --build

echo ""
echo "Aplicação no ar:"
echo "  Frontend:  http://localhost:5173"
echo "  API:       http://localhost:8001"
echo "  RabbitMQ:  http://localhost:15672 (guest/guest)"
