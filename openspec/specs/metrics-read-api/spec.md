# metrics-read-api

## Purpose
API de leitura que expõe métricas agregadas da squad, listagem de membros e perfil individual, métricas de fluxo e status da ingestão, todas protegidas por JWT.

## Requirements

### Requirement: Métricas agregadas da squad
A API SHALL expor `GET /api/v1/squad/metrics` retornando a volumetria consolidada da squad: cards ativos, bloqueados, concluídos na semana, totais de commits, MRs e approvals no período.

#### Scenario: Dashboard Geral carrega métricas
- **WHEN** um usuário autenticado requisita as métricas da squad
- **THEN** a API responde 200 com os agregados consolidados a partir do MongoDB, incluindo data/hora da última sincronização do Kanban

### Requirement: Listagem de membros e perfil individual
A API SHALL expor `GET /api/v1/collaborators` (lista de membros com resumo de métricas) e `GET /api/v1/collaborators/{email}` (perfil completo: métricas de Kanban + contadores de GitLab unificados pelo e-mail).

#### Scenario: Lista de membros da squad
- **WHEN** um usuário autenticado lista os colaboradores
- **THEN** a API responde 200 com nome, e-mail e resumo de métricas de cada membro

#### Scenario: Perfil de colaborador existente
- **WHEN** um usuário autenticado requisita o perfil por e-mail existente
- **THEN** a API responde 200 com métricas de fluxo do Kanban e contadores de GitLab (commits, MRs, approvals) do colaborador

#### Scenario: Colaborador inexistente
- **WHEN** o e-mail informado não existe na base
- **THEN** a API responde `404 Not Found`

### Requirement: Métricas de fluxo
A API SHALL expor `GET /api/v1/flow/metrics` com lead time, cycle time e distribuição de tempos de execução calculados a partir de `kanban_cards` (datas `createdAt`, `doneDate`, `executionTime`), com filtro opcional por período e por colaborador.

#### Scenario: Tela de Métricas de Fluxo
- **WHEN** um usuário autenticado requisita as métricas de fluxo com um intervalo de datas
- **THEN** a API responde 200 com séries e agregados (lead/cycle time) restritos ao período solicitado

### Requirement: Status e configuração da ingestão
A API SHALL expor `GET /api/v1/ingestion/status` retornando o histórico recente de `sync_runs` (status, linhas processadas, timestamps) e o estado da conexão de webhook (último evento recebido).

#### Scenario: Tela de Configurações de Ingestão
- **WHEN** um usuário autenticado consulta o status da ingestão
- **THEN** a API responde 200 com as últimas execuções do Job do Sheets e o timestamp do último evento de webhook processado

#### Scenario: Falha recente de sincronização visível
- **WHEN** a última execução do Job falhou
- **THEN** a resposta sinaliza a falha e inclui a data/hora da última sincronização bem-sucedida

### Requirement: Proteção das rotas de leitura
Todas as rotas de leitura SHALL exigir JWT válido via header `Authorization: Bearer`.

#### Scenario: Requisição sem token
- **WHEN** qualquer rota de leitura é chamada sem JWT válido
- **THEN** a API responde `401 Unauthorized`
