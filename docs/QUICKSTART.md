# 🚀 Guia Rápido — InsightUtil (QUICKSTART)

Este guia mostra como subir o **InsightUtil** localmente para desenvolvimento ou testes em poucos minutos.

---

## 📋 Pré-requisitos

- **Python 3.13+** (recomendado 3.13.6)
- **Node.js 20+** e **npm**
- **PostgreSQL** (com extensão **TimescaleDB** recomendada)
- Arquivo `.env` configurado na raiz do repositório

---

## ⚙️ 1. Configurar o `.env`

Crie ou revise o arquivo `.env` na raiz do projeto:

```ini
ENV=development
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/insightutil

# Gere com: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=sua_chave_secreta_aqui
AGENT_BOOTSTRAP_KEY=sua_chave_bootstrap_aqui

ALLOWED_ORIGINS_DEV=http://localhost:3000,http://localhost:5173
API_BASE_URL=http://127.0.0.1:8000/api/v1

# Opcional (Pré-lançamento): promove seu e-mail para perfil Oráculo
ENABLE_ORACLE_MODE=true
ORACLE_EMAIL=admin@suaempresa.com
```

---

## ▶️ 2. Iniciar Todo o Sistema (Recomendado)

Na raiz do projeto (PowerShell):

```powershell
.\start-all.ps1
```

O orquestrador `start-all.ps1`:
1. Inicia o **Backend** (`start-backend.ps1`), aguarda `http://127.0.0.1:8000/api/v1/health` responder `200 OK`.
2. Inicia o **Frontend** (`start-frontend.ps1`) na porta `3000`.
3. Inicia o **Agente local** (`start-agente.ps1`).
4. Salva logs organizados por data em `logs\YYYY-MM-DD\`.

---

## 🛠️ 3. Execução Manual (Passo a Passo)

### Passo 1 — Banco e Migrações
```powershell
.\run_alembic.ps1
# ou manualmente:
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

### Passo 2 — Backend (FastAPI)
```powershell
.\start-backend.ps1
# ou manualmente:
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API e Swagger (em dev): `http://localhost:8000/docs`

### Passo 3 — Frontend (Vite + Vue 3)
```powershell
.\start-frontend.ps1
# ou manualmente:
npm install
npm run dev
```
Acesse no navegador: **`http://localhost:3000`**

### Passo 4 — Agente de Coleta (Opcional)
```powershell
.\start-agente.ps1
# ou manualmente:
python app\services\agenteV0.2.py
```

---

## 👤 4. Primeiro Acesso (Criar Organização e Admin)

1. Acesse `http://localhost:3000/login`.
2. Clique na aba **Criar Conta Admin** (usa `POST /auth/signup-instancia`).
3. Informe o **Nome da Organização**, seu **Nome**, **E-mail**, **Senha** (mín. 8 caracteres com letras e números) e aceite a **Política de Privacidade (LGPD)**.
4. Após o cadastro, copie a **Chave de Vínculo da Organização (`iu_...`)** em **Configurações → Instaladores (.MSI)** para conectar agentes Windows.

> **Alternativa via CLI**: também é possível criar um usuário Admin pelo terminal executando `.\create-admin.ps1`.

---

## 🔧 Comandos Úteis

```powershell
# Build de produção do frontend (gera pasta dist/)
npm run build

# Gerar instaladores Windows (.msi)
.\build-msi.ps1

# Verificar status atual das migrações
.\run_alembic.ps1 "current"
```

---

## 🛠️ Solução de Problemas Rápida

- **Backend aborta no startup**: verifique se o serviço PostgreSQL está rodando e se a `DATABASE_URL` no `.env` está correta.
- **Agente retorna `401 X-Admin-Bootstrap-Key inválida`**: configure `AGENT_BOOTSTRAP_KEY` no `.env` (ou use a `enrollment_key` da sua organização em `agente_settings.json`).
- **Porta 3000 ou 8000 ocupada**: altere `API_PORT` ou `FRONTEND_PORT` no `.env`, ou encerre o processo conflitante.
- **Documentação completa**: consulte [SYSTEM_OVERVIEW.md](./SYSTEM_OVERVIEW.md) e [GUIA_INSTALADORES_MSI.md](./GUIA_INSTALADORES_MSI.md).
