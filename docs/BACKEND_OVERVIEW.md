# Backend — Visão Geral (InsightUtil)

Este documento descreve a arquitetura e instruções práticas para o backend (FastAPI) do projeto.

## Arquitetura resumida
- Framework: FastAPI (ASGI)
- Servidor recomendado: `uvicorn`
- Banco de dados: PostgreSQL (driver `asyncpg`) com sessions assíncronas via SQLAlchemy Async
- Migrations: Alembic
- Autenticação: JWT (access token) + refresh tokens persistidos no banco
- Coleta de métricas: endpoints públicos para receber métricas e worker assíncrono (`app/tasks.py`) que grava usando `AsyncSessionLocal`

## Localização principal de código
- `app/main.py` — inicialização da aplicação, middlewares, lifespan
- `app/routers/` — endpoints (hosts, metricas, system, auth proxy)
- `app/services/database.py` — engine async, `get_db()`, `check_db_connection()`
- `app/services/Auth/` — `auth_router.py`, `auth_service.py` (JWT, refresh tokens)
- `app/tasks.py` — gravação das métricas em background (usa `AsyncSessionLocal`)
- `app/models/` — modelos SQLAlchemy e enums
- `app/services/agenteV0.2.py` — agente local que registra/valida hosts e envia métricas

## Variáveis de ambiente importantes (.env)
- `DATABASE_URL` (obrigatório) — ex: `postgresql+asyncpg://user:pass@localhost:5432/dbname`
- `SECRET_KEY` (obrigatório) — usado para assinar JWT
- `ALLOWED_ORIGINS` — origem(s) do frontend (ex: `http://localhost:3000`)
- `ACCESS_TOKEN_EXPIRE_MINUTES` (opcional, default: 30)
- `REFRESH_TOKEN_EXPIRE_HOURS` (opcional, default: 8)
- `API_BASE_URL` (usado pelo agente local; padrão `http://127.0.0.1:8000/api/v1`)

## Como rodar (desenvolvimento)
1. Crie e ative um venv, instale dependências:

```bash
python -m venv .venv
. .\.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

2. Configure o `.env` (veja Variáveis acima).
3. Aplique migrações Alembic:

```bash
alembic upgrade head
```

4. Inicie a API:

```bash
uvicorn app.main:app --reload --port 8000
```

Observação: `app.main` checa a conexão com o banco no `lifespan` e aborta o startup se o DB estiver inacessível.

## Rotas principais (resumo)
- Setores
  - `GET /api/v1/setores/` — lista todos os setores (filtro `ativo` via query params opcional)
  - `GET /api/v1/setores/{id_setor}` — retorna um setor
  - `POST /api/v1/setores/` — cria um setor
  - `PUT /api/v1/setores/{id_setor}` — atualiza um setor (desativar é bloqueado se houver hosts ativos vinculados)

- Hosts
  - `GET /api/v1/hosts/` — lista hosts (query `id_setor` opcional)
  - `PATCH /api/v1/hosts/{id_host}/setor` — vincula um host a um setor (id_setor=null remove o vínculo)
  - `POST /api/v1/hosts/registrar` — registra host se não existir (retorna `id_host` existente/novo)
  - `POST /api/v1/hosts/` — cria host e retorna `HostResponse`

- Métricas
  - `GET /api/v1/metricas/setor/{id_setor}` — lista métricas agregadas do setor via TimescaleDB `time_bucket`
  - `POST /api/v1/metricas/` — enfileira métrica para gravação assíncrona (worker grava no DB)
  - `GET /api/v1/metricas/` — lista métricas (paginado)
  - `GET /api/v1/metricas/host/{id_host}` — lista métricas por host (paginado)

- Autenticação
  - `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`

## Migrações e notas importantes
- As migrations estão em `alembic/versions/`.
- Há uma migração que adiciona `mac_address` à tabela `hosts` (ex.: `alembic/versions/20260603_add_mac_address_to_hosts.py`). Ela adiciona a coluna, popula valores default para registros existentes e cria constraint `UNIQUE`.

## Agente local (app/services/agenteV0.2.py)
- O agente coleta métricas locais (psutil), valida/identifica o host por MAC address e registra/atualiza o host na API.
- Endpoint usado para validação/registro: o agente tenta `POST {API_BASE_URL}/hosts/validar-mac` e `POST {API_BASE_URL}/hosts/registrar`.
- Verifique se existe um endpoint que atenda `/hosts/validar-mac`; caso não exista, adapte o agente ou adicione a rota correspondente no backend.

## Observações operacionais
- `app/services/database.py` exige que `DATABASE_URL` use `asyncpg`. Erros de configuração abortam o startup.
- `tasks.salvar_metrica_db` abre sua própria sessão (`AsyncSessionLocal`) para evitar problemas com o ciclo de vida do request.
- JWT tokens: se `SECRET_KEY` estiver ausente, o backend levanta erro crítico.

## Check-list rápido antes de executar em um ambiente novo
- [ ] `.env` preenchido com `DATABASE_URL` e `SECRET_KEY`
- [ ] Banco criado e acessível
- [ ] Alembic apontando para o mesmo `DATABASE_URL`
- [ ] `alembic upgrade head` executado
- [ ] Dependências instaladas (`pip install -r requirements.txt`)

---

Para alterações adicionais na documentação (ex.: diagramas, exemplos de payloads, ou coleção Postman), posso gerar arquivos de exemplo e anexá-los aqui — quer que eu gere exemplos de requests/responses para as rotas de hosts e métricas?