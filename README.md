# AI Engineering Manager Assistant

Motor de ingestão e consolidação de dados operacionais (Kanban + GitLab) com dashboard gerencial para Engineering Managers.

## Stack

- **Backend**: FastAPI, Python 3.12, MongoDB, RabbitMQ, Redis
- **Frontend**: React, Vite, TypeScript, Tailwind CSS
- **Observabilidade**: OpenTelemetry, Prometheus, logs estruturados
- **Infraestrutura**: Docker, Docker Compose

## Quick Start (Local)

### Pré-requisitos

- Docker & Docker Compose v2
- Python 3.12+ (opcional, para testes)
- Node 20+ (opcional, para build do frontend)

### 1. Clonar e entrar no diretório

```bash
git clone <repo>
cd ai-engineering-manager-assistant
```

### 2. Iniciar infraestrutura

```bash
docker compose up -d
```

Isso sobe:
- MongoDB (27017)
- RabbitMQ (5672, admin em 15672)
- Redis (6379)
- Backend FastAPI (8000)
- Worker (background)
- Frontend (5173)

### 3. Acessar

- **Frontend**: http://localhost:5173
  - E-mail: `em@local.dev`
  - Senha: `password123`

- **Backend API**: http://localhost:8000/api/v1
  - Health check: `GET /health`
  - Métricas Prometheus: `GET /metrics`
  - Docs interativa: `GET /docs`

- **RabbitMQ Admin**: http://localhost:15672
  - User: `guest` / `guest`

### 4. Testar fluxo ponta a ponta

#### A. Validar seed e databases

```bash
# Conexão ao MongoDB
docker compose exec mongodb mongosh

# No mongosh:
use ai_em_assistant
db.users.find()  # Deve listar o usuário em@local.dev
db.collaborators.find()  # Deve estar vazio inicialmente
```

#### B. Disparar sync manual do Kanban

```bash
# Chamar a rota de health para validar que backend está up
curl http://localhost:8000/api/v1/health

# O Job do Kanban roda a cada 5 min (SYNC_INTERVAL_MINUTES=5 no .env)
# Aguarde ou modifique .env para SYNC_INTERVAL_MINUTES=1 e reinicie o backend

# Verificar que sync correu
curl -H "Authorization: Bearer $(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"em@local.dev","password":"password123"}' | jq -r '.access_token')" \
  http://localhost:8000/api/v1/ingestion/status | jq .sync_runs[0]
```

#### C. Simular webhook do GitLab

```bash
# Enviar um Push Event fictício
curl -X POST http://localhost:8000/api/v1/webhooks/gitlab \
  -H "Content-Type: application/json" \
  -H "X-Gitlab-Token: local-webhook-secret-test-0123456789abcdef" \
  -H "X-Gitlab-Event-UUID: test-event-001" \
  -d '{
    "object_kind": "push",
    "ref": "refs/heads/main",
    "commits": [
      {
        "id": "abc123def456",
        "message": "feat: new login flow",
        "author": {"email": "ana@local.dev"}
      }
    ]
  }'

# Resposta esperada: 202 Accepted
```

#### D. Verificar dados no frontend

1. Acessar http://localhost:5173
2. Login com `em@local.dev` / `password123`
3. Navegar por:
   - **Dashboard** (página inicial) — métricas da squad do Kanban mock
   - **Dashboard Geral** — visão macro + atividade por colaborador
   - **Membros da Squad** — lista de Ana Silva e Bob Santos
   - **Perfil** → clicar em um membro para ver cards e métricas de GitLab
   - **Métricas de Fluxo** — lead/cycle time (dados mockados)
   - **Configurações de Ingestão** — histórico de syncs

## Endpoints da API

### Autenticação

```
POST /api/v1/auth/login
  Body: {"email": "em@local.dev", "password": "password123"}
  Response: {access_token: "...", email: "...", name: "..."}
```

### Leitura de dados (requer JWT no header `Authorization: Bearer <token>`)

```
GET /api/v1/squad/metrics
GET /api/v1/collaborators
GET /api/v1/collaborators/{email}
GET /api/v1/flow/metrics?start=2026-06-01T00:00:00Z&end=2026-06-30T23:59:59Z
GET /api/v1/ingestion/status
```

### Webhook (requer `X-Gitlab-Token` no header)

```
POST /api/v1/webhooks/gitlab
  Headers: X-Gitlab-Token: local-webhook-secret-test-0123456789abcdef
  Body: GitLab payload (push, merge_request, note)
  Response: 202 Accepted
```

## Configuração

### Google Sheets (integração real)

1. Criar Service Account no Google Cloud
2. Baixar credenciais JSON
3. Copiar para `backend/secrets/service-account.json`
4. Compartilhar planilha `cards-squadiqueijo` com o e-mail da SA
5. Colocar ID da planilha em `SHEETS_SPREADSHEET_ID` no `.env`
6. Remover comentário de `GOOGLE_SERVICE_ACCOUNT_FILE` no `.env`

### GitLab Webhook (integração real)

1. No repositório GitLab: **Settings** → **Webhooks**
2. URL: `https://seu-dominio.com/api/v1/webhooks/gitlab`
3. Secret token: copiar valor de `GITLAB_WEBHOOK_SECRET` do `.env`
4. Eventos a habilitar:
   - Push events
   - Merge request events
   - Note events (para approvals/reviews)
5. Salvar

## Desenvolvimento

### Backend (teste local)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Rodar testes
pytest tests/ -v

# Ruff check
ruff check app tests
```

### Frontend (dev server)

```bash
cd frontend
npm install
npm run dev
```

## Observabilidade

### Logs estruturados

O backend usa `structlog` — logs aparecem em JSON na stderr:

```bash
docker compose logs -f api | grep "webhook_accepted\|sync_success\|worker_failed"
```

### Métricas Prometheus

```
GET http://localhost:8000/metrics
```

Métricas disponíveis:
- `webhook_events_total` — eventos recebidos por tipo
- `webhook_errors_total` — erros no webhook
- `worker_events_total` — eventos processados (success/error)
- `sync_runs_total` — jobs de sync (success/failure)

### OpenTelemetry (opcional)

Para ativar: configurar `OTEL_EXPORTER_OTLP_ENDPOINT` no `.env` (ex: `http://localhost:4317`)

## Troubleshooting

### Backend não sobe

```bash
# Verificar logs
docker compose logs api

# Validar conectividade
docker compose exec api curl http://mongodb:27017
docker compose exec api curl amqp://rabbitmq:5672
```

### Frontend não carrega dados

1. Abrir DevTools → Network/Console
2. Validar que JWT está sendo enviado nas requisições para a API
3. Verificar logs do backend: `docker compose logs api`

### Webhook rejeitado (401)

- Verificar que `X-Gitlab-Token` no curl/GitLab matches `GITLAB_WEBHOOK_SECRET` no `.env`
- URL deve ser acessível do servidor GitLab

### Kanban sync não roda

- Verificar `SYNC_INTERVAL_MINUTES` no `.env` (padrão 5 minutos)
- Se usando Google Sheets real: validar credenciais em `backend/secrets/service-account.json`
- Se usando mock: log deve mostrar "sheets_using_mock_data"

## Testes

### Teste de carga do Webhook

```bash
# Instalar Apache Bench
apt-get install apache2-utils

# 100 requisições, 10 concorrentes
ab -n 100 -c 10 -H "X-Gitlab-Token: local-webhook-secret-test-0123456789abcdef" \
  -H "Content-Type: application/json" \
  -p payload.json \
  http://localhost:8000/api/v1/webhooks/gitlab

# Esperado: p95 < 100ms, todas as requisições retornando 202
```

Arquivo `payload.json` para teste:

```json
{
  "object_kind": "push",
  "ref": "refs/heads/main",
  "commits": [
    {
      "id": "abc123",
      "message": "test commit",
      "author": {"email": "test@local.dev"}
    }
  ]
}
```

## Arquitetura

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│         Frontend (React + Vite)                         │
│         http://localhost:5173                           │
│                                                         │
└──────────────────┬──────────────────────────────────────┘
                   │ (TanStack Query + JWT)
                   ▼
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  Backend API (FastAPI)                                 │
│  http://localhost:8000/api/v1                          │
│                                                         │
│  ┌─ Webhook Endpoint ──┐                               │
│  │ POST /webhooks/gitlab (202)                         │
│  └────────┬────────────┘                               │
│           │ aio-pika                                    │
│           ▼                                             │
│  ┌─ RabbitMQ Fila ─────┐                               │
│  │ gitlab.events       │                               │
│  └────────┬────────────┘                               │
│           │                                             │
│           ▼                                             │
│  ┌─ Worker Process ────┐                               │
│  │ consume + process   │ (idempotência Redis)          │
│  └────────┬────────────┘                               │
│           │                                             │
│           ▼                                             │
│  ┌─ MongoDB (dados) ───┐                               │
│  │ collaborators       │                               │
│  │ kanban_cards        │                               │
│  │ gitlab_events       │                               │
│  │ sync_runs           │                               │
│  │ users               │                               │
│  └─────────────────────┘                               │
│                                                         │
│  ┌─ Job Agendado ──────┐                               │
│  │ APScheduler (a cada 5min)                           │
│  │ Google Sheets → parse → upsert Mongo                │
│  └─────────────────────┘                               │
│                                                         │
└─────────────────────────────────────────────────────────┘

┌─ Redis ────────────────┐
│ Idempotência webhooks  │
│ Lock do Job agendado   │
└────────────────────────┘
```

## Próximas fases (fora do MVP)

- Multi-tenancy (múltiplas squads)
- Integração com Google Calendar ( 1:1s agendados)
- Insights via IA (análise de gargalos, recomendações)
- Dashboard de insights preditivos
- Export de relatórios (PDF, CSV)

## Contato & Contribuição

Para dúvidas ou contribuições: [GitHub Issues](https://github.com/hermanoudi/ai-em-assistant/issues)

---

**Última atualização**: 2026-06-10 | **Status**: MVP
