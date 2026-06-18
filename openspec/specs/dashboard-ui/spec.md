# dashboard-ui

## Purpose
SPA React do FlowControl AI que implementa o design system, as telas de login, visão geral, squad/colaborador, métricas de fluxo e configurações de ingestão, além do layout e navegação compartilhados.

## Requirements

### Requirement: Aplicação React com design system FlowControl AI
O frontend SHALL ser uma SPA React + Vite + Tailwind cujo theme implementa os tokens do design system do Stitch: background `#121212`, surfaces em tonal layering (`#181818`, `#282828`), primary `#1DB954`, tipografia Hanken Grotesk (UI) e JetBrains Mono (labels/metadados), botões primários em pill e cards com radius `0.5rem` sem bordas.

#### Scenario: Tokens aplicados globalmente
- **WHEN** qualquer tela é renderizada
- **THEN** cores, fontes e radii seguem o theme do Tailwind derivado do design system, sem valores hardcoded divergentes nos componentes

### Requirement: Tela de Login
O frontend SHALL implementar a tela de Login (referência Stitch `501635c2e26b42db8d02e0700b9de16b`) que autentica via `POST /api/v1/auth/login`, armazena o JWT e redireciona para o Dashboard.

#### Scenario: Login bem-sucedido
- **WHEN** o usuário submete credenciais válidas
- **THEN** o token é armazenado e o usuário é redirecionado ao Dashboard Geral

#### Scenario: Login inválido
- **WHEN** a API retorna 401
- **THEN** a tela exibe mensagem de erro usando a cor de erro do design system, sem limpar o campo de e-mail

#### Scenario: Acesso sem autenticação
- **WHEN** um usuário sem JWT válido acessa qualquer rota protegida da SPA
- **THEN** é redirecionado para a tela de Login

### Requirement: Telas de visão geral
O frontend SHALL implementar o Engineering Dashboard (referência `1462683580ab46af83c3cd100b38996b`) e o Dashboard Geral (referência `92ab82ae302a4b61b793e3399ed35e71`), exibindo as métricas consolidadas da squad consumidas de `GET /api/v1/squad/metrics`, incluindo indicador da última sincronização do Kanban.

#### Scenario: Dashboard com dados
- **WHEN** a API retorna métricas da squad
- **THEN** os cards de volumetria e gráficos são renderizados com os dados reais e o timestamp do último sync visível

#### Scenario: Dados desatualizados por falha de sync
- **WHEN** o status de ingestão indica falha na última sincronização
- **THEN** o dashboard mantém os dados em cache exibidos e sinaliza visualmente a data/hora da última sincronização bem-sucedida

### Requirement: Telas de squad e colaborador
O frontend SHALL implementar Membros da Squad (referência `5a8cfae3b41446f382844ceac3b49c06`), Minhas Squads (referência `b1c73aee759f4edcbd1f152d096788bf`) e Perfil do Colaborador (referência `3decd688b33f4ef196f6167244451ff0`), consumindo `GET /api/v1/collaborators` e `GET /api/v1/collaborators/{email}`.

#### Scenario: Navegação da lista para o perfil
- **WHEN** o usuário clica em um membro na tela de Membros da Squad
- **THEN** navega para o Perfil do Colaborador com métricas de Kanban e GitLab unificadas pelo e-mail

### Requirement: Tela de Métricas de Fluxo
O frontend SHALL implementar a tela Métricas de Fluxo (referência `ed64f48c872048e093441e0c22334dfb`) com gráficos de lead/cycle time alimentados por `GET /api/v1/flow/metrics`, incluindo filtro por período.

#### Scenario: Filtro por período
- **WHEN** o usuário ajusta o intervalo de datas
- **THEN** os gráficos são atualizados com os dados do período selecionado

### Requirement: Tela de Configurações de Ingestão
O frontend SHALL implementar a tela Configurações de Ingestão (referência `fbd57b28c55a4dc7a6462f81fdc1cb37`) exibindo o histórico de execuções do Job do Sheets e o estado do webhook, via `GET /api/v1/ingestion/status`.

#### Scenario: Histórico de sincronizações
- **WHEN** o usuário abre a tela de Configurações
- **THEN** vê as últimas execuções com status (sucesso/falha), linhas processadas e timestamps, e o último evento de webhook recebido

### Requirement: Layout e navegação compartilhados
O frontend SHALL usar layout com sidebar fixa de 240px (colapsável abaixo de 1024px) e workspace fluido, com navegação entre as telas via React Router e estado de servidor gerenciado por TanStack Query (loading/erro padronizados).

#### Scenario: Estados de carregamento e erro
- **WHEN** uma chamada de API está pendente ou falha
- **THEN** a tela exibe skeleton/spinner no padrão do design system ou mensagem de erro com ação de retry
