# Tasks: ai-em-assistant-mvp

## 1. Fundação do projeto

- [x] 1.1 Criar estrutura do monorepo: `backend/` (FastAPI, pyproject com Python 3.12, ruff, pytest) e `frontend/` (Vite + React + TypeScript + Tailwind)
- [x] 1.2 Criar `docker-compose.yml` na raiz com MongoDB, RabbitMQ, Redis, API, worker e frontend; Dockerfiles do backend e frontend
- [x] 1.3 Configurar settings do backend via Pydantic Settings (env vars: Mongo/Rabbit/Redis URIs, secrets do GitLab e JWT, credenciais da Service Account, ID da planilha, branches monitoradas, intervalo do job)
- [x] 1.4 Bootstrap do FastAPI: app factory, router `/api/v1`, healthcheck, conexão Mongo (motor) e structlog configurado

## 2. Modelo de dados e autenticação

- [x] 2.1 Definir modelos/coleções: `collaborators`, `kanban_cards`, `gitlab_events`, `sync_runs`, `users` com índices (e-mail, `codCard` único, `event_uuid` único)
- [x] 2.2 Implementar `POST /api/v1/auth/login` (bcrypt + JWT HS256) e dependency de validação de token nas rotas protegidas
- [x] 2.3 Seed do usuário administrador inicial via env vars no startup quando `users` estiver vazia
- [x] 2.4 Testes unitários de auth (login válido/inválido, token expirado, seed)

## 3. Ingestão do Kanban (Google Sheets)

- [x] 3.1 Implementar cliente Google Sheets com Service Account e leitura da aba `cards-squadiqueijo`
- [x] 3.2 Implementar parser das 9 colunas (mapeadas pelo nome no cabeçalho, colunas extras ignoradas): conversão de `executionTime` para decimal (inválido → 0 + warning), linha vazia ignorada, card finalizado somente com `finished` truthy ("FINALIZADO"/"TRUE"/"sim") + `doneDate` válida, card sem e-mail só nas métricas macro
- [x] 3.3 Implementar upsert de `kanban_cards` por `codCard` e recálculo dos agregados de Kanban em `collaborators` (ativos, bloqueados, concluídos na semana, tempo médio)
- [x] 3.4 Implementar Job com APScheduler (intervalo configurável), lock distribuído via Redis `SET NX`, retry exponencial (tenacity) e registro em `sync_runs` (sucesso/falha, linhas processadas)
- [x] 3.5 Testes unitários do parser (linha válida, executionTime inválido, linha vazia ignorada, regra de finalização FINALIZADO + doneDate, e-mail ausente) e teste do job com Sheets mockado

## 4. Ingestão de Webhooks do GitLab

- [x] 4.1 Implementar `POST /api/v1/webhooks/gitlab`: validação do `X-Gitlab-Token` (401), validação de shape do JSON (422), publicação na fila `gitlab.events` via aio-pika e resposta `202`; `503` se RabbitMQ indisponível
- [x] 4.2 Implementar worker (processo separado) consumindo `gitlab.events` com parsers de Push Events, Merge Request Events e Note Events, identificando o autor por e-mail
- [x] 4.3 Implementar idempotência: Redis `SET NX` com TTL 24h por `X-Gitlab-Event-UUID`/hash de commit + índice único em `gitlab_events` como fallback; descarte silencioso de duplicatas
- [x] 4.4 Implementar filtro de branches monitoradas (env var, default main/master) com descarte sem erro
- [x] 4.5 Atualizar contadores em `collaborators` com operadores atômicos (`$inc`) e gravar evento parseado em `gitlab_events`
- [x] 4.6 Testes unitários dos parsers de payload e testes de integração simulando chamadas HTTP do GitLab (token válido/inválido, payload corrompido, duplicata)

## 5. APIs de leitura

- [x] 5.1 Implementar `GET /api/v1/squad/metrics` (volumetria consolidada + última sincronização)
- [x] 5.2 Implementar `GET /api/v1/collaborators` e `GET /api/v1/collaborators/{email}` (404 quando inexistente)
- [x] 5.3 Implementar `GET /api/v1/flow/metrics` (lead/cycle time com filtros de período e colaborador)
- [x] 5.4 Implementar `GET /api/v1/ingestion/status` (histórico de `sync_runs` + último evento de webhook)
- [x] 5.5 Testes de integração das rotas de leitura (autenticadas, 401 sem token, payloads esperados)

## 6. Observabilidade

- [x] 6.1 Integrar OpenTelemetry: auto-instrumentação FastAPI, span por mensagem no worker, exportação OTLP configurável
- [x] 6.2 Logs estruturados de negócio: linhas processadas por sync, payloads por tipo de evento, descartes por idempotência/branch
- [x] 6.3 Expor métricas Prometheus (contadores de eventos, erros por endpoint) para consumo no Grafana

## 7. Frontend — fundação e design system

- [x] 7.1 Configurar theme Tailwind com os tokens do Stitch (cores, Hanken Grotesk/JetBrains Mono, radii, tonal layering) e fontes via Google Fonts
- [x] 7.2 Baixar o HTML das 8 telas do Stitch (projeto `445948886498413713`) como referência em `frontend/design-reference/`
- [x] 7.3 Implementar componentes base: Button (pill primário, secondary, ghost), Card, Input, StatusChip, DataTable, Sidebar (240px, colapsável) e layout autenticado
- [x] 7.4 Configurar React Router (rotas protegidas com redirect para Login), TanStack Query e cliente HTTP com JWT

## 8. Frontend — telas

- [x] 8.1 Tela de Login (ref. `501635c2e26b42db8d02e0700b9de16b`): formulário, erro 401, armazenamento de token e redirect
- [x] 8.2 Engineering Dashboard (ref. `1462683580ab46af83c3cd100b38996b`) e Dashboard Geral (ref. `92ab82ae302a4b61b793e3399ed35e71`) com Recharts consumindo `/squad/metrics`, incluindo indicador de última sincronização e sinalização de sync falho
- [x] 8.3 Membros da Squad (ref. `5a8cfae3b41446f382844ceac3b49c06`) e Minhas Squads (ref. `b1c73aee759f4edcbd1f152d096788bf`) consumindo `/collaborators`
- [x] 8.4 Perfil do Colaborador (ref. `3decd688b33f4ef196f6167244451ff0`) com métricas unificadas Kanban + GitLab
- [x] 8.5 Métricas de Fluxo (ref. `ed64f48c872048e093441e0c22334dfb`) com gráficos de lead/cycle time e filtro por período
- [x] 8.6 Configurações de Ingestão (ref. `fbd57b28c55a4dc7a6462f81fdc1cb37`) com histórico de syncs e estado do webhook
- [x] 8.7 Estados de loading (skeleton) e erro com retry padronizados em todas as telas

## 9. Validação final

- [x] 9.1 Teste de carga do webhook (100 req/s) validando p95 < 100 ms e ausência de perda de mensagens
- [x] 9.2 Rodar fluxo ponta a ponta via docker-compose: seed → sync do Sheets (planilha de teste/mock) → webhook simulado → dados visíveis nas telas
- [x] 9.3 Documentar setup no README (env vars, Service Account, configuração do webhook no GitLab, docker-compose)
