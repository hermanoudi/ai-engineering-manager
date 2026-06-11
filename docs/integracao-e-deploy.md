# Integração, Deploy e Verificação de Dados

## 1. O que falta para a planilha Google Sheets funcionar

O código já está completo (`backend/app/services/sheets.py`). Faltam apenas as credenciais e a configuração.

### Passo a passo

**1.1 Criar Service Account no Google Cloud Console**

1. Acesse [console.cloud.google.com](https://console.cloud.google.com)
2. Selecione (ou crie) um projeto
3. Menu lateral → **APIs e Serviços → Credenciais**
4. **Criar Credenciais → Conta de Serviço**
5. Nome: `ai-em-assistant` → Criar → Concluir
6. Clique na conta criada → aba **Chaves → Adicionar Chave → JSON**
7. O arquivo JSON será baixado — guarde-o com segurança

**1.2 Ativar a Google Sheets API**

- Menu → **APIs e Serviços → Biblioteca**
- Busque "Google Sheets API" → Ativar

**1.3 Compartilhar a planilha com a Service Account**

- Abra a planilha no Google Sheets
- Botão **Compartilhar**
- Cole o email da service account (campo `client_email` no JSON, ex: `ai-em-assistant@projeto.iam.gserviceaccount.com`)
- Permissão: **Leitor** → Enviar

**1.4 Configurar as variáveis de ambiente**

No arquivo `.env`:

```env
GOOGLE_SERVICE_ACCOUNT_FILE=/secrets/service-account.json
SHEETS_SPREADSHEET_ID=<ID da planilha na URL: /d/<AQUI>/edit>
SHEETS_TAB_NAME=<nome exato da aba, ex: cards-squadiqueijo>
```

**1.5 Colocar o JSON no lugar certo**

```bash
mkdir -p secrets
cp ~/Downloads/seu-arquivo-sa.json secrets/service-account.json
```

> O `.gitignore` deve conter `secrets/` — nunca comite credenciais.

### Colunas obrigatórias na aba da planilha

A primeira linha deve ser exatamente (case-sensitive):

| codCard | type | createdAt | owner | email | deadline | finished | doneDate | executionTime |
|---------|------|-----------|-------|-------|----------|----------|----------|---------------|

- `finished`: valores aceitos — `TRUE`, `SIM`, `YES`, `1`, `X` (case-insensitive)
- `createdAt` / `doneDate` / `deadline`: formatos `YYYY-MM-DD` ou `DD/MM/YYYY`
- `executionTime`: número decimal (ponto ou vírgula como separador)
- `email`: e-mails inválidos são ignorados (card entra apenas nas métricas macro)

---

## 2. O que falta para receber dados do GitLab

O endpoint já está pronto (`POST /api/v1/webhooks/gitlab`). Para funcionar em produção o sistema precisa ter URL pública — daí a necessidade do VPS.

### Configuração no GitLab

1. Abra o projeto no GitLab → **Settings → Webhooks**
2. URL: `https://SEU_DOMINIO/api/v1/webhooks/gitlab`
3. Secret Token: valor do `GITLAB_WEBHOOK_SECRET` no `.env` (use algo forte)
4. Marque os eventos:
   - **Push events** (branch: `main,master` ou o que estiver em `MONITORED_BRANCHES`)
   - **Merge request events**
   - **Comments** (opcional)
5. SSL Verification: ativada (requer certificado válido no VPS)
6. Salvar → **Test → Push events** para validar

### Para desenvolvimento local sem VPS (ngrok)

```bash
# Instale o ngrok (https://ngrok.com)
ngrok http 8001

# Use a URL gerada, ex: https://abc123.ngrok.io/api/v1/webhooks/gitlab
```

---

## 3. Deploy em VPS

### Pré-requisitos

- Ubuntu 22.04+ com Docker e Docker Compose instalados
- Domínio apontando para o IP do VPS (ou use o IP diretamente com HTTP)
- Portas 80 e 443 abertas no firewall; 8001 e 5173 fechadas externamente

### 3.1 Preparar o servidor

```bash
# Instalar Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Instalar Docker Compose plugin
sudo apt install docker-compose-plugin -y
```

### 3.2 Clonar e configurar

```bash
cd /opt
sudo git clone <URL_DO_REPO> ai-em-assistant
sudo chown -R $USER:$USER ai-em-assistant
cd ai-em-assistant

# Criar .env de produção
cp .env.example .env
nano .env   # preencher todos os valores
```

Valores críticos para produção:

```env
GITLAB_WEBHOOK_SECRET=<string aleatória longa, ex: openssl rand -hex 32>
JWT_SECRET=<string aleatória longa>
ADMIN_EMAIL=seu@email.com
ADMIN_PASSWORD=<senha forte>
SHEETS_SPREADSHEET_ID=<ID da planilha>
SHEETS_TAB_NAME=<aba correta>
```

```bash
# Colocar a service account
mkdir -p secrets
nano secrets/service-account.json   # cole o conteúdo do JSON
```

### 3.3 Nginx como reverse proxy

```bash
sudo apt install nginx certbot python3-certbot-nginx -y
```

Crie `/etc/nginx/sites-available/ai-em-assistant`:

```nginx
server {
    listen 80;
    server_name SEU_DOMINIO;

    location /api/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/ai-em-assistant /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# SSL gratuito com Let's Encrypt
sudo certbot --nginx -d SEU_DOMINIO
```

### 3.4 Subir a aplicação

```bash
cd /opt/ai-em-assistant
docker compose up -d

# Verificar logs
docker compose logs -f api
docker compose logs -f worker
```

### 3.5 Auto-restart com systemd

Crie `/etc/systemd/system/ai-em-assistant.service`:

```ini
[Unit]
Description=AI Engineering Manager Assistant
Requires=docker.service
After=docker.service

[Service]
WorkingDirectory=/opt/ai-em-assistant
ExecStart=/usr/bin/docker compose up
ExecStop=/usr/bin/docker compose down
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now ai-em-assistant
```

---

## 4. Como testar que os dados são reais

### 4.1 Verificar sincronização com Google Sheets

**Via logs:**
```bash
# Local
docker compose logs api | grep kanban_sync

# Deve aparecer:
# kanban_sync_success  rows_processed=42
```

**Via API:**
```bash
# Fazer login
TOKEN=$(curl -s -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"sua-senha"}' | jq -r .access_token)

# Ver histórico de syncs
curl -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/metrics/syncs
```

**Sinal positivo:** `rows_processed` > 0 e `status: success` com timestamp recente.

**Sinal que ainda está no mock:** nomes como "Ana Silva", "Bob Santos" no dashboard — são os dados fictícios de `sheets_mock.py`.

### 4.2 Forçar sincronização imediata (sem esperar 60 min)

```bash
# Dentro do container da API
docker compose exec api python -c "
import asyncio
from app.db import connect_mongo, get_db
from app.services.sync_job import run_kanban_sync

async def main():
    await connect_mongo()
    result = await run_kanban_sync(get_db())
    print(result)

asyncio.run(main())
"
```

Ou temporariamente: `SYNC_INTERVAL_MINUTES=1` no `.env` e reiniciar o container.

### 4.3 Verificar ingestão do GitLab

```bash
# Enviar evento de push simulado
curl -s -X POST http://localhost:8001/api/v1/webhooks/gitlab \
  -H "Content-Type: application/json" \
  -H "X-Gitlab-Token: change-me-gitlab-secret" \
  -H "X-Gitlab-Event: Push Hook" \
  -d '{
    "object_kind": "push",
    "ref": "refs/heads/main",
    "user_name": "Bob Santos",
    "user_email": "bob@example.com",
    "commits": [
      {
        "id": "abc123def456",
        "message": "feat: add feature X",
        "timestamp": "2026-06-11T12:00:00Z",
        "author": {"name": "Bob Santos", "email": "bob@example.com"}
      }
    ],
    "project": {"id": 1, "name": "meu-projeto"}
  }'

# Resposta esperada: HTTP 202 (vazio)

# Verificar que o worker processou
docker compose logs worker | tail -20
```

**Sinal positivo:** worker logando `gitlab_event_processed` com `object_kind=push`.

---

## 5. Populando dados locais agora

Para ter dados locais vindos da planilha real + eventos GitLab mockados, use o script:

```bash
# Com o stack rodando (docker compose up -d)
bash scripts/seed_local.sh
```

O script:
1. Detecta se há credenciais Google disponíveis e dispara sync da planilha
2. Injeta 5 eventos GitLab mockados (2 push + 2 merge request + 1 note) via webhook local
3. Exibe o resultado de cada etapa

Veja `scripts/seed_local.sh` para personalizar os dados dos eventos mockados.
