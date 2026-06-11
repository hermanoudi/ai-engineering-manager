# Proposal: ai-em-assistant-mvp

## Why

Engineering Managers da squad gastam ~2 horas semanais por colaborador coletando manualmente métricas dispersas entre a planilha do Kanban (Google Sheets) e o GitLab antes de reuniões de 1:1. Não existe visão consolidada que cruze tempo de fluxo dos cards com atividade de código (commits, MRs, aprovações). Este change cria o MVP completo do AI Engineering Manager Assistant: motor de ingestão/consolidação (PRD `docs/AI_Engineering_Manager_Assistant.json`) mais o dashboard gerencial baseado nas 8 telas desenhadas no Google Stitch.

## What Changes

- Novo backend FastAPI (Python 3.12) containerizado em Docker, com MongoDB como fonte de verdade, RabbitMQ para processamento assíncrono e Redis para idempotência.
- Job agendado (a cada 1h) que lê a planilha `cards-squadiqueijo` via Google Sheets API (Service Account), parseia as 9 colunas operacionais (`codCard`, `type`, `createdAt`, `owner`, `email`, `deadline`, `finished`, `doneDate`, `executionTime`) e consolida métricas de fluxo por e-mail do colaborador no MongoDB.
- Endpoint `POST /api/v1/webhooks/gitlab` autenticado via header `X-Gitlab-Token`, que valida e publica payloads na fila RabbitMQ `gitlab.events`, respondendo `202 Accepted` em < 100 ms (p95).
- Worker que consome a fila, parseia Push Events, Merge Request Events e Note Events (aprovações/reviews), trata idempotência via `X-Gitlab-Event-UUID`/hash de commit (Redis, TTL 24h) e incrementa contadores por colaborador no MongoDB.
- APIs REST de leitura (`/api/v1/...`) para alimentar os dashboards — escopo adicional ao PRD: métricas agregadas da squad, perfil individual do colaborador, listagem de squads e membros, métricas de fluxo (lead/cycle time) e status/configuração da ingestão.
- Autenticação simples do EM (login com e-mail/senha + JWT) para proteger as rotas de leitura — requisito implícito da tela de Login do Stitch.
- Novo frontend React + Vite + Tailwind implementando as 8 telas do projeto Stitch (`445948886498413713`): Login, Engineering Dashboard, Dashboard Geral, Membros da Squad, Perfil do Colaborador, Minhas Squads, Métricas de Fluxo e Configurações de Ingestão — seguindo o design system (dark `#121212`, primary `#1DB954`, Hanken Grotesk + JetBrains Mono, tonal layering).
- Observabilidade: logs estruturados (linhas processadas, payloads recebidos) e tracing OpenTelemetry no FastAPI e nos workers.

## Capabilities

### New Capabilities

- `kanban-ingestion`: Job agendado de leitura da planilha Google Sheets, parser das colunas do Kanban, cálculo de volumetria/fluxo e persistência consolidada por colaborador no MongoDB.
- `gitlab-webhook-ingestion`: Endpoint público autenticado de Webhook do GitLab, enfileiramento assíncrono no RabbitMQ, parser de eventos (push/MR/note) com idempotência e atualização do perfil do colaborador.
- `metrics-read-api`: APIs REST de leitura que expõem métricas consolidadas (squad, colaborador, fluxo, status de ingestão) para o frontend.
- `auth`: Autenticação do Engineering Manager (login, JWT, proteção das rotas de leitura).
- `dashboard-ui`: Frontend React + Vite com as 8 telas do Stitch, consumindo as APIs de leitura e seguindo o design system FlowControl AI.

### Modified Capabilities

(nenhuma — projeto greenfield, não há specs existentes)

## Impact

- **Código**: repositório atualmente vazio; cria estrutura de monorepo com `backend/` (FastAPI) e `frontend/` (React + Vite), além de `docker-compose` para MongoDB, RabbitMQ e Redis em desenvolvimento.
- **APIs**: novas rotas versionadas `/api/v1` (webhook, leitura, auth).
- **Dependências externas**: Google Sheets API (Service Account com leitura na planilha), Webhooks configurados no GitLab corporativo (URL + Secret Token), instâncias MongoDB/RabbitMQ/Redis.
- **Infra/Observabilidade**: containers Docker orquestrados via Docker Compose (portáveis para Kubernetes); métricas Prometheus expostas em `/metrics` e logs estruturados (prontos para Grafana); tracing OpenTelemetry.
- **Riscos conhecidos** (do PRD): indisponibilidade da planilha (retry exponencial + fallback do último sync), webhooks duplicados (idempotência via Redis).
