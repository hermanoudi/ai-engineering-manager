#!/usr/bin/env bash
# Para a aplicação. Os dados do MongoDB são preservados (volume mongo_data).
set -euo pipefail

cd "$(dirname "$0")/.."

docker compose down

echo ""
echo "Aplicação parada. Dados preservados no volume mongo_data."
