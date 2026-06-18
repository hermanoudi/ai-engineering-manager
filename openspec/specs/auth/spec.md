# auth

## Purpose
Autenticação de Engineering Managers via login e-mail/senha com emissão e validação de JWT, provisionamento de usuário inicial e proteção das rotas da aplicação.

## Requirements

### Requirement: Login com e-mail e senha
O sistema SHALL expor `POST /api/v1/auth/login` que valida e-mail e senha contra a coleção `users` (hash bcrypt) e, em sucesso, emite um JWT (HS256, secret em variável de ambiente, expiração configurável).

#### Scenario: Credenciais válidas
- **WHEN** o EM submete e-mail e senha corretos
- **THEN** a API responde 200 com o token JWT e dados básicos do usuário

#### Scenario: Credenciais inválidas
- **WHEN** e-mail ou senha não conferem
- **THEN** a API responde `401 Unauthorized` sem revelar qual campo está incorreto

### Requirement: Usuário inicial provisionado
O sistema SHALL criar um usuário administrador inicial a partir de variáveis de ambiente (e-mail e senha) na inicialização, caso a coleção `users` esteja vazia.

#### Scenario: Primeiro boot
- **WHEN** o backend inicia com a coleção `users` vazia e as env vars de seed definidas
- **THEN** o usuário inicial é criado com a senha armazenada como hash bcrypt

### Requirement: Validação de token nas rotas protegidas
O backend SHALL validar assinatura e expiração do JWT em todas as rotas protegidas, respondendo `401` para tokens inválidos ou expirados. O endpoint de webhook do GitLab fica fora do esquema JWT (usa exclusivamente o Secret Token).

#### Scenario: Token expirado
- **WHEN** uma rota protegida recebe um JWT expirado
- **THEN** a API responde `401 Unauthorized` e o frontend redireciona para a tela de Login
