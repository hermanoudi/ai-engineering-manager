# gitlab-webhook-ingestion

## Purpose
Ingestão de eventos do GitLab via webhook autenticado, com enfileiramento assíncrono no RabbitMQ, worker de processamento de eventos por colaborador, idempotência e observabilidade ponta a ponta.

## Requirements

### Requirement: Endpoint de Webhook autenticado
O sistema SHALL expor `POST /api/v1/webhooks/gitlab` que valida o header `X-Gitlab-Token` contra o Secret Token configurado em variável de ambiente antes de aceitar qualquer payload.

#### Scenario: Token válido
- **WHEN** uma requisição chega com `X-Gitlab-Token` correto e JSON válido
- **THEN** o payload é publicado na fila `gitlab.events` e o endpoint responde `202 Accepted`

#### Scenario: Token ausente ou inválido
- **WHEN** o header `X-Gitlab-Token` está ausente ou não confere com o secret configurado
- **THEN** o endpoint responde `401 Unauthorized` sem enfileirar nada

#### Scenario: Payload corrompido
- **WHEN** o corpo da requisição não é JSON válido ou foge da especificação padrão do GitLab
- **THEN** o endpoint responde `422 Unprocessable Entity`

### Requirement: Resposta rápida com enfileiramento assíncrono
O endpoint SHALL delegar todo o processamento ao RabbitMQ (fila `gitlab.events`) e responder em menos de 100 ms (p95), sem realizar parsing pesado ou escrita no MongoDB de forma síncrona.

#### Scenario: Latência sob carga
- **WHEN** o endpoint recebe uma rajada de 100 req/s
- **THEN** o p95 do tempo de resposta permanece abaixo de 100 ms e nenhuma mensagem é perdida

#### Scenario: Fila indisponível
- **WHEN** o RabbitMQ está inacessível no momento da requisição
- **THEN** o endpoint responde `503 Service Unavailable`, permitindo o retry nativo do GitLab

### Requirement: Worker de processamento de eventos
Um worker SHALL consumir a fila `gitlab.events`, identificar o e-mail do autor da ação e processar Push Events (commits), Merge Request Events (abertura/merge) e Note Events (reviews/aprovações), atualizando os contadores do colaborador no MongoDB.

#### Scenario: Push event
- **WHEN** o worker consome um Push Event com N commits de um autor identificável por e-mail
- **THEN** o contador de commits do colaborador é incrementado em N e os eventos são registrados em `gitlab_events`

#### Scenario: Merge Request event
- **WHEN** o worker consome um Merge Request Event de abertura ou merge
- **THEN** o contador correspondente (MRs abertos ou mergeados) do autor é incrementado

#### Scenario: Note event de aprovação
- **WHEN** o worker consome um Note Event que representa review/aprovação
- **THEN** o contador de approvals do autor do comentário é incrementado

#### Scenario: Branch não monitorada
- **WHEN** o evento pertence a uma branch de testes/legada fora da lista de branches monitoradas (configurável por env var)
- **THEN** o worker descarta o payload sem gerar erro

### Requirement: Idempotência de eventos
O sistema SHALL deduplicar eventos usando `X-Gitlab-Event-UUID` (ou hash do commit em push events) com chave Redis `SET NX` e TTL de 24 horas, tendo como segunda linha de defesa índice único no MongoDB.

#### Scenario: Webhook reenviado pelo GitLab
- **WHEN** o worker consome um evento cujo UUID/hash já foi processado nas últimas 24 horas
- **THEN** o payload é descartado silenciosamente e nenhum contador é incrementado

#### Scenario: Duplicata após expiração do TTL
- **WHEN** um evento duplicado chega após o TTL do Redis expirar
- **THEN** o índice único no MongoDB rejeita a inserção e os contadores não são incrementados novamente

### Requirement: Observabilidade da ingestão
O sistema SHALL emitir logs estruturados (payloads recebidos por tipo, descartes por idempotência/branch) e spans OpenTelemetry no endpoint e no worker (um span por mensagem consumida).

#### Scenario: Tracing ponta a ponta
- **WHEN** um webhook é recebido e processado pelo worker
- **THEN** existem spans correlacionados cobrindo recepção HTTP, publicação na fila e processamento no worker
