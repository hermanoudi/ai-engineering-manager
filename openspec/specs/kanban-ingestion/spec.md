# kanban-ingestion

## Purpose
Job agendado que lê a planilha Kanban do Google Sheets, faz parsing das colunas operacionais, calcula métricas de fluxo por colaborador e persiste no MongoDB, com fallback mock em desenvolvimento e resiliência a falhas de acesso.

## Requirements

### Requirement: Job agendado de leitura da planilha
O sistema SHALL executar um Job assíncrono em intervalo configurável (default 1 hora) que autentica na Google Sheets API via Service Account e lê todas as linhas da aba `cards-squadiqueijo`.

#### Scenario: Execução periódica bem-sucedida
- **WHEN** o agendador dispara o Job e a planilha está acessível
- **THEN** o sistema lê todas as linhas válidas, persiste os dados no MongoDB e registra um documento em `sync_runs` com status de sucesso, timestamp e quantidade de linhas processadas

#### Scenario: Lock distribuído impede execução concorrente
- **WHEN** uma réplica tenta iniciar o Job enquanto outra execução está em andamento (lock Redis ativo)
- **THEN** a réplica pula o ciclo sem processar nem registrar erro

#### Scenario: Performance com planilha grande
- **WHEN** a planilha contém até 1.000 linhas
- **THEN** o Job completa o processamento em menos de 5 segundos

### Requirement: Parser das colunas operacionais
O parser SHALL localizar as colunas pelo nome no cabeçalho (primeira linha), ignorando colunas extras presentes na planilha, e extrair de cada linha as colunas `codCard`, `type`, `createdAt`, `owner`, `email`, `deadline`, `finished`, `doneDate` e `executionTime`, convertendo `executionTime` para número decimal, e fazer upsert em `kanban_cards` usando `codCard` como chave. Um card SHALL ser considerado finalizado somente quando `finished` contém um valor truthy (ex.: "FINALIZADO", "TRUE", "sim") E `doneDate` está preenchida com data válida; caso contrário o card é considerado ativo.

#### Scenario: Card finalizado
- **WHEN** `finished` contém "FINALIZADO" e `doneDate` contém uma data válida
- **THEN** o card é persistido com `finished = true` e sai da contagem de cards ativos

#### Scenario: Card marcado como finalizado sem data de conclusão
- **WHEN** `finished` contém valor truthy mas `doneDate` está vazia ou inválida
- **THEN** o card permanece ativo e um warning estruturado é registrado no log

#### Scenario: Linha válida
- **WHEN** uma linha contém as 9 colunas com valores válidos
- **THEN** o card é salvo/atualizado em `kanban_cards` com `executionTime` decimal e associado ao colaborador pelo `email`

#### Scenario: executionTime inválido
- **WHEN** `executionTime` contém uma string não numérica
- **THEN** o sistema persiste o valor 0 e registra um warning estruturado no log do parser

#### Scenario: Linha totalmente vazia é ignorada
- **WHEN** o parser encontra uma linha inteira vazia (inclusive entre o cabeçalho e os dados)
- **THEN** a linha é pulada e a iteração continua nas linhas seguintes (a API do Sheets já omite as linhas vazias do final da aba)

#### Scenario: E-mail ausente ou fora do padrão
- **WHEN** o campo `email` está em branco ou não é um e-mail válido
- **THEN** o card é computado apenas nas métricas macro da squad, sem associação a perfil individual

### Requirement: Cálculo de métricas de fluxo por colaborador
O Job SHALL calcular e persistir em `collaborators`, agrupado por e-mail, a volumetria agregada: cards ativos, cards bloqueados, cards concluídos na semana e tempo médio de execução.

#### Scenario: Consolidação por e-mail
- **WHEN** o Job termina de processar as linhas
- **THEN** cada documento de `collaborators` reflete os agregados de Kanban recalculados a partir dos cards associados ao seu e-mail

### Requirement: Fallback de dados mock em desenvolvimento
Quando o arquivo de credencial da Service Account (`GOOGLE_SERVICE_ACCOUNT_FILE`, default `/secrets/service-account.json`) não existir, o sistema SHALL usar dados mock locais no lugar da Google Sheets API, registrando log informativo, para permitir desenvolvimento sem credenciais.

#### Scenario: Credencial ausente em ambiente local
- **WHEN** o Job executa e o arquivo de Service Account não está presente no caminho configurado
- **THEN** o sync processa os dados mock embutidos e registra `sheets_using_mock_data` no log, sem falhar

### Requirement: Resiliência a falhas de acesso à planilha
O Job SHALL aplicar retry exponencial em falhas transitórias e, em falha persistente (permissão revogada, URL alterada), registrar log de erro crítico preservando os dados da última sincronização bem-sucedida.

#### Scenario: Planilha inacessível
- **WHEN** todas as tentativas de leitura falham por erro de permissão ou URL inválida
- **THEN** o sistema registra log de erro crítico (visível para alerta no Grafana), grava `sync_runs` com status de falha e mantém intactos os dados do último sync bem-sucedido no MongoDB
