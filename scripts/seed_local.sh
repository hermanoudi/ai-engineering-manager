#!/usr/bin/env bash
# Popula dados locais: sincroniza planilha real (se credenciais existirem)
# e injeta eventos GitLab mockados via webhook local.
#
# Uso: bash scripts/seed_local.sh [API_URL] [WEBHOOK_SECRET]
#
# Padrões:
#   API_URL         = http://localhost:8001
#   WEBHOOK_SECRET  = valor de GITLAB_WEBHOOK_SECRET no .env (default: change-me-gitlab-secret)

set -euo pipefail

API_URL="${1:-http://localhost:8001}"
SECRET="${2:-}"

# Ler secret do .env se não passado como argumento
if [[ -z "$SECRET" && -f ".env" ]]; then
  SECRET=$(grep -E '^GITLAB_WEBHOOK_SECRET=' .env | cut -d= -f2- | tr -d '"' | tr -d "'")
fi
SECRET="${SECRET:-change-me-gitlab-secret}"

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
YESTERDAY=$(date -u -d "yesterday" +"%Y-%m-%dT%H:%M:%SZ" 2>/dev/null || date -u -v-1d +"%Y-%m-%dT%H:%M:%SZ")

echo ""
echo "========================================"
echo "  AI EM Assistant — Seed Local"
echo "========================================"
echo "  API: $API_URL"
echo "========================================"
echo ""

# --------------------------------------------------------------------------
# 1. Verificar API disponível
# --------------------------------------------------------------------------
echo "[1/3] Verificando API..."
if ! curl -sf "$API_URL/api/v1/health" > /dev/null; then
  echo "ERRO: API não disponível em $API_URL"
  echo "Execute: docker compose up -d"
  exit 1
fi
echo "      OK — API respondendo"
echo ""

# --------------------------------------------------------------------------
# 2. Sincronizar planilha (se credencial existir)
# --------------------------------------------------------------------------
echo "[2/3] Sincronizando Google Sheets..."

SA_FILE=$(grep -E '^GOOGLE_SERVICE_ACCOUNT_FILE=' .env 2>/dev/null | cut -d= -f2- | tr -d '"' | tr -d "'" || echo "/secrets/service-account.json")
# Ajusta path relativo: dentro do container é /secrets, localmente pode ser ./secrets
SA_LOCAL="./secrets/service-account.json"

if [[ -f "$SA_LOCAL" ]]; then
  echo "      Credencial encontrada em $SA_LOCAL — disparando sync real..."
  docker compose exec -T api python -c "
import asyncio
from app.db import connect_mongo, get_db
from app.services.sync_job import run_kanban_sync

async def main():
    await connect_mongo()
    result = await run_kanban_sync(get_db())
    status = result.get('status')
    rows = result.get('rows_processed', 0)
    if status == 'success':
        print(f'      SUCESSO — {rows} cards sincronizados da planilha real')
    elif status == 'skipped':
        print('      AVISO: sync ignorado (outro processo com lock ativo — aguarde e tente de novo)')
    else:
        print(f'      ERRO no sync: {result}')

asyncio.run(main())
" 2>&1 | grep -v "^$" || echo "      AVISO: falha ao executar sync dentro do container"
else
  echo "      Credencial não encontrada em $SA_LOCAL"
  echo "      Usando dados MOCK da planilha (sheets_mock.py)"
  echo "      Para dados reais: coloque o service-account.json em ./secrets/"
  echo "      e preencha SHEETS_SPREADSHEET_ID no .env"
fi
echo ""

# --------------------------------------------------------------------------
# 3. Injetar eventos GitLab mockados
# --------------------------------------------------------------------------
echo "[3/3] Injetando eventos GitLab mockados..."

send_event() {
  local label="$1"
  local payload="$2"
  local http_code

  http_code=$(curl -s -o /dev/null -w "%{http_code}" \
    -X POST "$API_URL/api/v1/webhooks/gitlab" \
    -H "Content-Type: application/json" \
    -H "X-Gitlab-Token: $SECRET" \
    -H "X-Gitlab-Event: $(echo "$label" | sed 's/push/Push Hook/;s/mr/Merge Request Hook/;s/note/Note Hook/')" \
    -d "$payload")

  if [[ "$http_code" == "202" ]]; then
    echo "      OK [$http_code] $label"
  else
    echo "      ERRO [$http_code] $label — verifique GITLAB_WEBHOOK_SECRET"
  fi
}

# Push na main — colaborador 1
send_event "push" '{
  "object_kind": "push",
  "ref": "refs/heads/main",
  "checkout_sha": "aabbcc001122",
  "user_name": "Ana Silva",
  "user_email": "ana@squadiqueijo.dev",
  "commits": [
    {
      "id": "aabbcc001122",
      "message": "feat: implementa autenticação JWT",
      "timestamp": "'"$NOW"'",
      "author": {"name": "Ana Silva", "email": "ana@squadiqueijo.dev"},
      "added": ["src/auth.py"], "modified": [], "removed": []
    }
  ],
  "project": {"id": 42, "name": "backend-api", "path_with_namespace": "squad/backend-api"}
}'

# Push na main — colaborador 2
send_event "push" '{
  "object_kind": "push",
  "ref": "refs/heads/main",
  "checkout_sha": "ddeeff334455",
  "user_name": "Bob Santos",
  "user_email": "bob@squadiqueijo.dev",
  "commits": [
    {
      "id": "ddeeff334455",
      "message": "fix: corrige race condition no worker",
      "timestamp": "'"$YESTERDAY"'",
      "author": {"name": "Bob Santos", "email": "bob@squadiqueijo.dev"},
      "added": [], "modified": ["workers/processor.py"], "removed": []
    },
    {
      "id": "ddeeff334456",
      "message": "refactor: extrai módulo de parsing",
      "timestamp": "'"$YESTERDAY"'",
      "author": {"name": "Bob Santos", "email": "bob@squadiqueijo.dev"},
      "added": ["workers/parsers.py"], "modified": [], "removed": []
    }
  ],
  "project": {"id": 42, "name": "backend-api", "path_with_namespace": "squad/backend-api"}
}'

# Merge Request aberto
send_event "mr" '{
  "object_kind": "merge_request",
  "user": {"name": "Ana Silva", "email": "ana@squadiqueijo.dev"},
  "object_attributes": {
    "id": 101,
    "iid": 23,
    "title": "feat: dashboard de métricas",
    "state": "opened",
    "action": "open",
    "source_branch": "feature/metrics-dashboard",
    "target_branch": "main",
    "created_at": "'"$YESTERDAY"'",
    "updated_at": "'"$NOW"'",
    "author_id": 1,
    "merge_status": "can_be_merged",
    "url": "https://gitlab.example.com/squad/frontend/-/merge_requests/23"
  },
  "project": {"id": 43, "name": "frontend", "path_with_namespace": "squad/frontend"}
}'

# Merge Request merged
send_event "mr" '{
  "object_kind": "merge_request",
  "user": {"name": "Bob Santos", "email": "bob@squadiqueijo.dev"},
  "object_attributes": {
    "id": 99,
    "iid": 22,
    "title": "fix: timeout no kanban sync",
    "state": "merged",
    "action": "merge",
    "source_branch": "fix/kanban-timeout",
    "target_branch": "main",
    "created_at": "'"$YESTERDAY"'",
    "updated_at": "'"$NOW"'",
    "author_id": 2,
    "merge_status": "merged",
    "url": "https://gitlab.example.com/squad/backend-api/-/merge_requests/22"
  },
  "project": {"id": 42, "name": "backend-api", "path_with_namespace": "squad/backend-api"}
}'

# Note (comment em MR)
send_event "note" '{
  "object_kind": "note",
  "user": {"name": "Ana Silva", "email": "ana@squadiqueijo.dev"},
  "object_attributes": {
    "id": 501,
    "note": "LGTM! Aprovado.",
    "noteable_type": "MergeRequest",
    "created_at": "'"$NOW"'",
    "updated_at": "'"$NOW"'"
  },
  "merge_request": {"iid": 22, "title": "fix: timeout no kanban sync"},
  "project": {"id": 42, "name": "backend-api", "path_with_namespace": "squad/backend-api"}
}'

echo ""
echo "========================================"
echo "  Seed concluído!"
echo ""
echo "  Próximos passos:"
echo "  - Abra http://localhost:5173 e faça login"
echo "  - Aguarde ~5s para o worker processar os eventos"
echo "  - Verifique logs: docker compose logs worker -f"
echo "========================================"
echo ""
