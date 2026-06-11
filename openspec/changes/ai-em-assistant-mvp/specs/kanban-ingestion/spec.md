# kanban-ingestion

## ADDED Requirements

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
O parser SHALL extrair de cada linha as colunas `codCard`, `type`, `createdAt`, `owner`, `email`, `deadline`, `finished`, `doneDate` e `executionTime`, convertendo `executionTime` para número decimal, e fazer upsert em `kanban_cards` usando `codCard` como chave.

#### Scenario: Linha válida
- **WHEN** uma linha contém as 9 colunas com valores válidos
- **THEN** o card é salvo/atualizado em `kanban_cards` com `executionTime` decimal e associado ao colaborador pelo `email`

#### Scenario: executionTime inválido
- **WHEN** `executionTime` contém uma string não numérica
- **THEN** o sistema persiste o valor 0 e registra um warning estruturado no log do parser

#### Scenario: Linha totalmente vazia encerra a iteração
- **WHEN** o parser encontra uma linha inteira vazia
- **THEN** a iteração da tabela é encerrada e as linhas seguintes são ignoradas

#### Scenario: E-mail ausente ou fora do padrão
- **WHEN** o campo `email` está em branco ou não é um e-mail válido
- **THEN** o card é computado apenas nas métricas macro da squad, sem associação a perfil individual

### Requirement: Cálculo de métricas de fluxo por colaborador
O Job SHALL calcular e persistir em `collaborators`, agrupado por e-mail, a volumetria agregada: cards ativos, cards bloqueados, cards concluídos na semana e tempo médio de execução.

#### Scenario: Consolidação por e-mail
- **WHEN** o Job termina de processar as linhas
- **THEN** cada documento de `collaborators` reflete os agregados de Kanban recalculados a partir dos cards associados ao seu e-mail

### Requirement: Resiliência a falhas de acesso à planilha
O Job SHALL aplicar retry exponencial em falhas transitórias e, em falha persistente (permissão revogada, URL alterada), registrar log de erro crítico preservando os dados da última sincronização bem-sucedida.

#### Scenario: Planilha inacessível
- **WHEN** todas as tentativas de leitura falham por erro de permissão ou URL inválida
- **THEN** o sistema registra log de erro crítico (visível para alerta no Grafana), grava `sync_runs` com status de falha e mantém intactos os dados do último sync bem-sucedido no MongoDB
