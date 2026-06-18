# Design: ai-em-assistant-mvp

## Context

Projeto greenfield (repositório vazio). O PRD `docs/AI_Engineering_Manager_Assistant.json` especifica o motor de ingestão (Google Sheets + Webhook GitLab); as 8 telas do Google Stitch (projeto `445948886498413713`, "FlowControl AI") definem a experiência visual do EM. O gap entre os dois — APIs de leitura e autenticação — faz parte deste design.

Restrições herdadas do PRD:

- FastAPI / Python 3.12, REST JSON versionado `/api/v1`, container Docker pronto para Kubernetes.
- MongoDB como fonte de verdade; RabbitMQ para desacoplar recepção de processamento; Redis para idempotência.
- Webhook deve responder em < 100 ms (p95); Job do Sheets processa até 1.000 linhas em < 5 s.
- Chave de unificação entre Kanban e GitLab: e-mail corporativo do colaborador.

## Goals / Non-Goals

**Goals:**

- Ingestão agendada do Kanban (planilha `cards-squadiqueijo`) com cálculo de métricas de fluxo por colaborador.
- Recepção resiliente e idempotente de eventos do GitLab (push, MR, note/approval) com consolidação por e-mail.
- APIs de leitura que alimentam todas as 8 telas do Stitch.
- Frontend React + Vite fiel ao design system do Stitch.
- Observabilidade (logs estruturados + OpenTelemetry) e empacotamento Docker.

**Non-Goals:**

- Geração de insights/perguntas por IA (fase futura do produto).
- Integração com Google Calendar.
- Multi-tenancy real / gestão de múltiplas organizações — "Minhas Squads" opera sobre dados da squad única configurada.
- Pipeline de CI/CD e manifests de Kubernetes (apenas Dockerfiles e docker-compose de desenvolvimento).

## Decisions

### D1 — Monorepo `backend/` + `frontend/`

Estrutura única de repositório com `backend/` (FastAPI) e `frontend/` (React + Vite), `docker-compose.yml` na raiz orquestrando app, worker, MongoDB, RabbitMQ e Redis. Alternativa considerada: repositórios separados — descartada por overhead desnecessário para um time pequeno e um MVP.

### D2 — Scheduler in-process (APScheduler) para o Job do Sheets

O Job de ingestão roda via APScheduler dentro do processo FastAPI (intervalo configurável, default 1h), com lock distribuído simples no Redis para evitar execução dupla quando houver múltiplas réplicas. Alternativas: Celery beat (exige mais infra) e CronJob do Kubernetes (fora do escopo de infra do MVP). APScheduler é suficiente e o lock garante segurança ao escalar.

### D3 — Webhook fino + worker dedicado

O endpoint do webhook apenas valida token (`X-Gitlab-Token`), valida o shape mínimo do JSON e publica o payload bruto na fila `gitlab.events` (aio-pika), retornando `202`. Todo parsing/persistência acontece num processo worker separado (container próprio), que consome a fila e atualiza o MongoDB. Razão: cumprir p95 < 100 ms e isolar falhas de processamento da disponibilidade do endpoint.

### D4 — Idempotência em Redis com fallback de unicidade no Mongo

Chave `gitlab:event:<X-Gitlab-Event-UUID>` (ou hash do commit em push events) com TTL 24h via `SET NX`. Caso o evento já exista, o worker descarta silenciosamente. Como segunda linha de defesa, os documentos de eventos no Mongo têm índice único por `event_uuid`/`commit_sha`. Alternativa considerada: só índice único no Mongo — mantida como fallback, mas o Redis evita round-trips de escrita rejeitada.

### D5 — Modelo de dados no MongoDB

Coleções principais:

- `collaborators` — documento por e-mail: identidade (nome, e-mail, squad) + contadores agregados de GitLab (commits, MRs abertos/mergeados, approvals) + agregados de Kanban (cards ativos, bloqueados, concluídos na semana, médias de execução).
- `kanban_cards` — uma linha da planilha por documento (`codCard` como chave de upsert), com `executionTime` convertido para decimal (valor inválido → 0 + warning).
- `gitlab_events` — eventos brutos parseados (auditoria e reconciliação), índice único de idempotência.
- `sync_runs` — histórico das execuções do Job do Sheets (status, linhas processadas, timestamp) — alimenta a tela "Configurações de Ingestão" e o fallback "última sincronização bem-sucedida".
- `users` — usuários do dashboard (EM/TL) com hash de senha (bcrypt).

Leituras dos dashboards usam agregações sobre essas coleções; contadores pré-agregados em `collaborators` mantêm as telas rápidas sem pipeline de agregação pesado por request.

### D6 — Autenticação simples com JWT

Login e-mail/senha (`POST /api/v1/auth/login`) emitindo JWT (HS256, secret em env var); rotas de leitura exigem `Authorization: Bearer`. Usuário inicial criado por seed/env. Alternativas: OAuth Google (dependência organizacional desnecessária no MVP) e sessões server-side (estado extra). O webhook do GitLab usa exclusivamente o Secret Token, fora do esquema JWT.

### D7 — Frontend React + Vite + Tailwind, telas geradas a partir do HTML do Stitch

As telas do Stitch já são HTML/Tailwind; serão convertidas em componentes React (layout compartilhado: sidebar fixa 240px + workspace fluido). Tokens do design system (cores, tipografia Hanken Grotesk/JetBrains Mono, radii, tonal layering) entram como theme do Tailwind. Gráficos com Recharts (composável, leve). Estado de servidor com TanStack Query; roteamento com React Router. Build servido como estático (nginx no container) com proxy para a API.

### D8 — Observabilidade

`structlog` para logs JSON estruturados (linhas processadas por sync, payloads recebidos por tipo de evento, descartes por idempotência). OpenTelemetry SDK com auto-instrumentação FastAPI + instrumentação manual no worker (span por mensagem consumida), exportação OTLP configurável por env var. Métricas expostas para scraping (endpoint Prometheus) para visualização no Grafana.

## Risks / Trade-offs

- [Planilha inacessível (permissão/URL)] → Retry exponencial (tenacity) no Job; em falha persistente, log crítico + última sincronização permanece válida no Mongo; tela de Configurações exibe data/hora do último sync com sucesso.
- [`executionTime` inválido na planilha] → Persistir 0 + warning estruturado no parser (regra do PRD).
- [E-mail ausente/inválido na linha do Kanban] → Card entra apenas nas métricas macro da squad, sem associação a perfil individual.
- [Webhook duplicado do GitLab] → Idempotência dupla (Redis TTL 24h + índice único no Mongo).
- [RabbitMQ indisponível no momento do webhook] → Endpoint retorna 503; GitLab faz retry nativo de webhooks. Trade-off aceito: preferimos sinalizar falha a perder evento silenciosamente.
- [APScheduler in-process com múltiplas réplicas] → Lock Redis `SET NX` por execução; se o lock falhar, a réplica pula o ciclo.
- [Contadores pré-agregados podem divergir dos eventos brutos] → `gitlab_events` é a trilha de auditoria; rotina de reconciliação fica como contingência (conforme PRD), não implementada no MVP.
- [Sem consistência ACID multi-documento no Mongo] → Upserts idempotentes por chave natural (`codCard`, `event_uuid`, e-mail) e operadores atômicos `$inc`/`$set` por documento.

## Migration Plan

Greenfield — sem migração. Ordem de deploy: subir MongoDB/RabbitMQ/Redis → backend (API + worker) → configurar Service Account do Google e Webhook no GitLab (dependências organizacionais do PRD) → frontend. Rollback: containers anteriores; dados são aditivos.

## Open Questions

- Quais branches do GitLab são "monitoradas"? (PRD manda descartar eventos de branches de teste/legadas — assumiremos lista configurável por env var, default `main`/`master` + branches de MR.)
- Volumetria "concluídos na semana": semana corrente (segunda a domingo) — confirmar com o EM se é janela móvel de 7 dias.
- A tela "Minhas Squads" exibirá apenas a squad configurada no MVP; expansão multi-squad fica para fase futura.
