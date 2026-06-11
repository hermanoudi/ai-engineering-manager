### PRD: AI Engineering Manager Assistant Ingestão e Consolidação de Dados (Kanban & GitLab)

Versão: 1.1

Data: 2026-06-11 (1.0 em 2026-06-10; 1.1 alinha o documento à implementação: APScheduler, regra de finalização de cards, linhas vazias ignoradas, credencial via volume Docker e observabilidade Prometheus)

Responsável: Hermano Flávio de Moura

---

### Resumo

Esta feature implementa o motor de ingestão e consolidação de dados operacionais do **AI Engineering Manager Assistant**. Ela estabelece a conexão transacional com o Kanban através da leitura estruturada da planilha `cards-squadiqueijo` e expõe uma API de Webhook para receber eventos em tempo real do GitLab. O objetivo é centralizar o histórico de atividades, tempos de ciclo (Lead/Cycle Time) e indicadores de participação (Commits, MRs, Aprovações) por colaborador, servindo como base única de verdade para os dashboards gerenciais.

---

### Contexto e problema

Público-alvo

* Engineering Managers (EMs) que necessitam de dados consolidados para preparação de 1:1.
* Tech Leads (TLs) focados em analisar gargalos e fluxo do time.

Cenários de uso chave

* O sistema executa um Job assíncrono programado que lê a planilha do Kanban, mapeia os cards pelo e-mail do desenvolvedor e calcula métricas de fluxo.
* Um desenvolvedor interage no GitLab (abre MR, commita ou aprova), o GitLab dispara um Webhook em tempo real para a API do assistente, que valida e armazena os metadados vinculados ao e-mail do colaborador.

Onde essa feature será implantada

* Novo microsserviço de Backend (FastAPI / Python 3.12).
* Persistência estruturada no banco de dados (MongoDB) e fila de mensageria (RabbitMQ) para processamento assíncrono dos Webhooks.

Problemas priorizados

* **Dispersão e coleta manual de dados:** Atualmente o EM gasta cerca de 2 horas semanais por colaborador coletando métricas manualmente entre planilhas e o GitLab antes de reuniões.
* **Falta de visibilidade consolidada:** Dificuldade em cruzar o tempo que um card levou no Kanban (`executionTime`) com o comportamento de revisões de código no GitLab.

---

### Objetivos e métricas

| Objetivo | Métrica | Meta |
| --- | --- | --- |
| Centralizar dados operacionais | Tempo gasto na coleta e consolidação manual por colaborador | Redução de 2 horas para menos de 24 minutos por colaborador (-80%) |
| Prover dados atualizados do Kanban | Latência de sincronização programada do Google Sheets | Sincronização automática em intervalo configurável (`SYNC_INTERVAL_MINUTES`; default 60 min, 5 min em desenvolvimento local) |
| Processar eventos do GitLab em tempo real | Tempo de resposta do endpoint de Webhook | p95 < 100 ms para recepção e enfileiramento do payload |

---

### Escopo

Incluso

* Job assíncrono programado (APScheduler embarcado no processo FastAPI) para leitura da planilha Google Sheets (`cards-squadiqueijo`) utilizando Google Sheets API, com lock distribuído em Redis para impedir execução concorrente entre réplicas.
* Mapeamento e parser das colunas do Kanban: `codCard`, `type`, `createdAt`, `owner`, `email`, `deadline`, `finished`, `doneDate` e `executionTime`. Um card é considerado finalizado somente quando `finished` contém "FINALIZADO" (ou valor equivalente: "TRUE", "sim") e `doneDate` está preenchida com a data de fechamento; demais cards contam como ativos. Linhas inteiramente vazias da planilha são ignoradas pelo parser.
* Exposição de endpoint REST POST público e autenticado via Token Securo para recebimento de Webhooks do GitLab.
* Parser de payloads do GitLab para os eventos: *Push Events* (Commits), *Merge Request Events* (Abertura/Merge) e *Note Events* (Reviews/Aprovações).
* Estruturação do modelo de dados unificado por colaborador baseado no e-mail corporativo (`@luizalabs.com`).

Fora de escopo

* Interface visual dos gráficos do Dashboard Geral e Perfil (foco exclusivo na ingestão e persistência).
* Geração automática de relatórios de insights e perguntas por Inteligência Artificial.
* Integração nativa com o Google Calendar (foco inicial Kanban + GitLab).

---

### User Story

#### US-001 Ingestão Agendada do Kanban (Google Sheets)

Como assistente técnico do sistema, preciso ler periodicamente a planilha de controle de cards para mapear, calcular e persistir as métricas de fluxo do Kanban de cada colaborador.

**Template User Story**
EU COMO Sistema Backend

PRECISO ler as linhas e colunas da planilha `cards-squadiqueijo` periodicamente

PARA calcular as métricas de Lead Time, Cycle Time e vazão por desenvolvedor de forma automatizada.

**Fluxo principal**

1. O agendador (APScheduler) embarcado no FastAPI dispara o Job assíncrono no intervalo configurado por `SYNC_INTERVAL_MINUTES`.
2. O sistema realiza autenticação na API do Google via Service Account e consome as linhas da aba `cards-squadiqueijo`.
3. O parser itera sobre cada linha válida, extraindo o identificador `codCard`, o e-mail do colaborador (`email`) e o tempo de execução (`executionTime`).
4. O sistema calcula a volumetria agregada (cards ativos, cards bloqueados e concluídos na semana).
5. Os dados coletados são salvos ou atualizados no MongoDB associados ao e-mail do colaborador.

**Fluxos alternativos e exceções**

* Se o e-mail do colaborador na planilha estiver em branco ou fora do padrão, o card é computado apenas nas métricas macro da Squad (Dashboard Geral), pulando a associação ao Perfil Individual.
* Se uma linha inteira estiver vazia (inclusive entre o cabeçalho e os dados), o parser a ignora e continua nas linhas seguintes — a API do Sheets já omite as linhas vazias do final da aba.
* Em ambiente de desenvolvimento sem a credencial de Service Account presente, o sistema usa dados mock locais no lugar da API do Google (fallback transparente, com log informativo).

**Erros previstos**

* Planilha inacessível (Erro de permissão da Service Account ou URL alterada): após retry exponencial (até 4 tentativas), registrar log de erro crítico estruturado, gravar a falha em `sync_runs` e incrementar o contador Prometheus `sync_runs_total{status="failure"}` (base para alerta no Grafana).
* Erro de tipo de dados (ex: `executionTime` contendo string inválida em vez de número): Salvar o registro como zero e logar warning no parser.

**Prioridade:** Alta

---

#### US-002 Endpoint de Webhook para Eventos do GitLab

Como API do assistente, preciso expor um endpoint público e protegido para receber notificações do GitLab sobre as interações de código do time.

**Template User Story**
EU COMO Engineering Manager

PRECISO que o sistema possua um Webhook para receber os dados do GitLab em tempo real

PARA acompanhar a participação técnica (commits, merge requests e revisões) do time de forma automatizada.

**Fluxo principal**

1. O GitLab dispara uma requisição HTTP POST para o endpoint `/api/v1/webhooks/gitlab` quando um evento configurado ocorre.
2. O FastAPI intercepta a requisição e valida o Token Secreto contido no header `X-Gitlab-Token`.
3. O sistema valida o JSON recebido, identifica o e-mail do autor da ação (autor do commit, do MR ou do comentário de approval).
4. O payload é publicado de forma assíncrona na fila do RabbitMQ (`gitlab.events`) para evitar travamento da requisição HTTP.
5. O endpoint retorna imediatamente HTTP 202 Accepted.
6. O Worker consome a fila, realiza o parser (incrementa contadores de commits, MRs ou approvals feitos) e atualiza o Perfil do Colaborador no MongoDB.

**Fluxos alternativos e exceções**

* Se o evento recebido for de uma branch de testes/legada não monitorada, o Worker descarta o payload sem gerar erro.

**Erros previstos**

* HTTP 401 Unauthorized: Token `X-Gitlab-Token` ausente ou inválido.
* HTTP 422 Unprocessable Entity: Payload JSON corrompido ou fora da especificação padrão do GitLab.

**Prioridade:** Alta

---

### Requisitos não funcionais

Performance

* O endpoint de Webhook do GitLab deve responder em menos de 100 ms (p95), delegando o processamento pesado de forma assíncrona ao RabbitMQ.
* O Job de leitura do Google Sheets deve processar a planilha inteira (até 1.000 linhas) em menos de 5 segundos.

Disponibilidade

* 99.5 por cento de uptime para o endpoint de Webhook, garantindo que nenhum evento de push ou merge request do GitLab seja perdido.

Segurança e autorização

* Autenticação obrigatória do GitLab via Secret Token configurado nas variáveis de ambiente do assistente.
* Acesso à planilha restrito via credenciais de Service Account em arquivo JSON montado no container em `/secrets/service-account.json` (volume Docker somente leitura, fora do controle de versão; caminho configurável via `GOOGLE_SERVICE_ACCOUNT_FILE`).

Observabilidade

* Tracing distribuído ponta a ponta com OpenTelemetry integrado no FastAPI e nos Workers do RabbitMQ.
* Logs estruturados registrando a quantidade de linhas processadas e payloads recebidos.

Confiabilidade e integridade de dados

* A ingestão de eventos do GitLab deve tratar idempotência baseada no `X-Gitlab-Event-UUID` ou hash do commit, evitando duplicidade de contagem caso o GitLab reenvie o Webhook.

Compatibilidade e portabilidade

* API construída em FastAPI (Python 3.12) exposta como REST JSON versionado `/api/v1`.
* Serviço empacotado como containers Docker orquestrados via Docker Compose (api, worker, frontend, MongoDB, RabbitMQ e Redis), portável para Kubernetes.

---

### Arquitetura e abordagem

Abordagem

* O motor de consolidação rodará como um microsserviço assíncrono. A recepção de dados via Webhook e Jobs será decoupled do processamento através de filas, garantindo resiliência se o storage (MongoDB) sofrer oscilações.

Componentes

* **API FastAPI:** Expõe o endpoint do Webhook e as rotas internas de controle.
* **Google Sheets Integration Módulo:** Utiliza as bibliotecas oficiais do Google para ler dados do Sheets de forma transacional.
* **RabbitMQ:** Fila para gerenciar e distribuir as mensagens recebidas do GitLab e Jobs pesados.
* **MongoDB:** Banco de dados NoSQL utilizado como repositório final para persistir os documentos de agregação por colaborador.

Integrações

* Google Sheets API (Leitura da planilha de cards da Squad).
* Webhooks Nativos do GitLab (Disparo automatizado em eventos de repositório).

### Decisões e trade-offs

#### Decisão: Uso de Processamento Assíncrono com RabbitMQ para Webhooks

* **Justificativa:** O GitLab possui timeouts rígidos para Webhooks. Processar o JSON e salvar no banco de dados de forma síncrona degradaria a latência da requisição HTTP.
* **Trade-off:** Aumenta a complexidade de infraestrutura, exigindo a manutenção de uma instância do RabbitMQ e workers dedicados em background.

#### Decisão: MongoDB como Fonte de Verdade para Consolidação Operacional

* **Justificativa:** Dados operacionais de Kanban (cards, prazos) e metadados de git (commits, pull requests) mudam de estrutura facilmente e possuem natureza de documento semiestruturado, encaixando-se perfeitamente no modelo NoSQL.
* **Trade-off:** Não possui consistência ACID nativa multi-documento com facilidade como bancos relacionais (PostgreSQL), exigindo tratativa de concorrência a nível de aplicação.

---

### Dependências

#### Técnica: Provisionamento de Service Account do Google

* Necessário criar uma conta de serviço no Google Cloud Platform com permissão de leitura no Google Drive/Sheets e compartilhar o acesso à planilha compartilhada com este e-mail gerado.

#### Organizacional: Configuração de Webhook no GitLab Corporativo

* Necessário que o administrador ou os mantenedores do projeto no GitLab corporativo configurem a URL de Webhook apontando para o assistente e definam o Secret Token.

---

### Riscos e mitigação

#### Queda ou indisponibilidade da planilha Google Sheets

* **Probabilidade:** Baixa
* **Impacto:** Alto (Interrompe o cálculo atualizado de métricas de fluxo do Kanban).
* **Mitigação:**
* Implementar uma política de Retry exponencial no Job de leitura.
* Manter os dados da última sincronização bem-sucedida ativos no MongoDB como fallback histórico.


* **Plano de contingência:** Notificar o EM via log e manter o Dashboard com dados em cache sinalizando a data e hora da última sincronização com sucesso.

#### Payload de Webhook duplicado enviado pelo GitLab

* **Probabilidade:** Média
* **Impacto:** Médio (Pode inflar falsamente os contadores de Commits ou MRs do colaborador).
* **Mitigação:**
* Implementar validação de idempotência utilizando Redis como cache temporário com TTL de 24 horas, salvando o ID único do evento do GitLab.


* **Plano de contingência:** Criar uma rotina diária de reconciliação (sanitização de duplicidades) que verifica a unicidade dos IDs de commits/MRs salvos.

---

### Critérios de aceitação

Checklist objetivo que define se a feature está pronta.

* O Job agendado consegue conectar, ler as 9 colunas operacionais do arquivo `cards-squadiqueijo` e converter o `executionTime` em número decimal persistido.
* O endpoint `/api/v1/webhooks/gitlab` valida com sucesso o Secret Token e recusa conexões com HTTP 401 se o token estiver errado ou ausente.
* Payload recebido do GitLab é inserido com sucesso na fila do RabbitMQ e processado sem travar a resposta HTTP do endpoint.
* O sistema unifica as métricas do Sheets e do GitLab usando o e-mail do desenvolvedor como chave única no MongoDB.
* Logs estruturados emitidos e métricas Prometheus expostas em `/metrics` (sincronizações, webhooks, eventos processados), prontas para scraping e visualização no Grafana.

---

### Testes e validação

Tipos de teste obrigatórios

* Testes unitários para os parsers do payload do GitLab (garantir que extrai o e-mail e contadores perfeitamente).
* Testes unitários para o parser de linhas do Sheets (garantir tratamento de campos nulos e conversão de string para float).
* Testes de integração simulando chamadas HTTP fictícias de Webhooks do GitLab validando o comportamento com tokens certos e errados.
* Teste de carga simulando rajada de Webhooks (100 req/s) para validar a resiliência da fila assíncrona do RabbitMQ.

Estratégia de validação

* Execução automatizada via CI/CD pipelines no GitLab.
* Validação exploratória local em ambiente de desenvolvimento consumindo dados mockados da planilha original de teste.
