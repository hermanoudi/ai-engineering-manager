#!/usr/bin/env bash
# Reinicia a aplicação do zero: para tudo e sobe novamente com rebuild forçado.
# Recriar todos os containers juntos evita o problema do nginx do frontend
# apontar para o IP antigo da API.
set -euo pipefail

cd "$(dirname "$0")/.."

docker compose down
docker compose up -d --build

echo ""
echo "Aplicação reiniciada:"
echo "  Frontend:  http://localhost:5173"
echo "  API:       http://localhost:8001"
echo "  RabbitMQ:  http://localhost:15672 (guest/guest)"
