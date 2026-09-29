# INSIGHTUTIL

Sistema de monitoramento de rede e dispositivos em tempo real.

- **Backend:** FastAPI (Python) — porta `8000`
- **Frontend:** Vue 3 + Vite — porta `3000`
- **Banco de dados:** PostgreSQL (asyncpg) + Alembic para migrations
- **Agente:** coleta métricas locais (psutil) e envia via WebSocket (`/ws/agente`)

---

## 1. Pré-requisitos

- Python 3.12+
- Node.js 18+
- PostgreSQL em execução

## 2. Configuração do ambiente

### 2.1 Ambiente virtual (Python)

```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate
```

Para sair do ambiente virtual:

```bash
deactivate
```

> **Nota:** os scripts `start-*.ps1` e `run_alembic.ps1` esperam o venv na raiz do projeto.

### 2.2 Dependências

```bash
# Backend
pip install -r requirements.txt

# Frontend
npm install
```

### 2.3 Variáveis de ambiente (`.env`)

Crie um arquivo `.env` na raiz do projeto:

```env
# Backend (obrigatório)
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/nome_do_banco
SECRET_KEY=<token-secreto-gerado>
ALLOWED_ORIGINS=http://localhost:3000

# Backend (opcional)
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_HOURS=8

# Frontend (opcional — proxy do Vite)
FRONTEND_PORT=3000
DEV_HOST_IP=localhost
API_PORT=8000
```

Gerar uma `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

O backend checa a conexão com o banco no startup e aborta se o DB estiver inacessível.

---

## 3. Migrations (Alembic)

> Garanta o `.env` configurado e o PostgreSQL rodando antes de aplicar migrations.

### Via script (recomendado)

```powershell
.\run_alembic.ps1                     # aplica todas (upgrade head)
.\run_alembic.ps1 downgrade -1        # reverte a última
.\run_alembic.ps1 current             # versão atual do banco
.\run_alembic.ps1 history             # histórico de migrações
```

### Manual

```bash
# Ativar o venv primeiro (.\.venv\Scripts\activate)
alembic upgrade head                                  # aplica todas as pendentes
alembic upgrade +1                                    # aplica a próxima
alembic downgrade -1                                  # reverte a última
alembic current                                       # versão atual do banco
alembic history                                       # histórico
alembic revision --autogenerate -m "descricao"        # gera migration a partir dos modelos
alembic stamp head                                    # marca como aplicada sem executar
```

Guia completo: [`docs/ALEMBIC_GUIDE.md`](docs/ALEMBIC_GUIDE.md). As migrations ficam em `alembic/versions/`.

---

## 4. Rodando o projeto

### 4.1 Tudo de uma vez (backend + frontend + agente)

```powershell
.\start-all.ps1
```

Abre backend, frontend e agente em janelas separadas do PowerShell.
- Backend: http://localhost:8000
- Frontend: http://localhost:3000
- Agente: coleta de métricas a cada 2s (inicia após o backend, com espera de 5s)

Para parar, feche as janelas dos servidores (ou `Ctrl+C`).

### 4.2 Backend (individual)

```powershell
# Via script (ativa o venv e instala dependências se faltarem)
.\start-backend.ps1

# Ou manualmente
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs

### 4.3 Frontend (individual)

```powershell
# Via script (instala node_modules se faltarem)
.\start-frontend.ps1

# Ou manualmente
npm run dev
```

- Aplicação: http://localhost:3000 (o Vite faz proxy de `/api` para o backend)

---

## 5. Outros comandos úteis

### Agente de monitoramento

```bash
# Na máquina monitorada (config em app/services/agente_config.json)
python app/services/agenteV0.2.py
```

O agente valida o host por MAC (`GET /api/v1/hosts/validar-mac`), envia métricas por WebSocket (`/ws/agente`) e reconecta automaticamente com backoff (1s a 30s).

### Frontend — build de produção

```bash
npm run build      # gera os assets em dist/
npm run preview    # serve o build localmente
```

### Verificação rápida

| Comando | Verificação |
|---|---|
| `alembic current` | DB no estado esperado |
| `GET http://localhost:8000/docs` | API no ar |
| `pip list` / `npm ls` | dependências instaladas |

---

## 6. Estrutura resumida

```
app/            Backend FastAPI (routers, crud, models, services, schemas)
alembic/        Migrations do banco de dados
resources/js/   Frontend Vue 3 (components, views, utils)
docs/           Documentação detalhada do projeto
*.ps1           Scripts de inicialização (start-all, start-backend, start-frontend, start-agente, run_alembic)
```

Documentação completa em [`docs/`](docs/):
- [`docs/BACKEND_OVERVIEW.md`](docs/BACKEND_OVERVIEW.md) — arquitetura do backend
- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — início rápido
- [`docs/ALEMBIC_GUIDE.md`](docs/ALEMBIC_GUIDE.md) — guia de migrations
- [`docs/README_FRONTEND.md`](docs/README_FRONTEND.md) — detalhes do frontend
- [`docs/MERGE_PR4_ANALISE.md`](docs/MERGE_PR4_ANALISE.md) — análise do último merge (WebSocket)
