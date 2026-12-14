# ⚙️ Backend — Visão Geral (InsightUtil)

Este documento descreve a arquitetura interna, os módulos, a segurança e a operação do backend **FastAPI** do projeto **InsightUtil**.

---

## 1. Arquitetura Resumida

- **Framework**: FastAPI (`0.132.0`) em modo assíncrono (ASGI com `uvicorn`)
- **ORM e Banco**: SQLAlchemy 2.0 Async + driver `asyncpg` sobre PostgreSQL + **TimescaleDB**
- **Migrações**: Alembic (`1.17.1`) com conversão automática de URL para `psycopg2` no `alembic/env.py`
- **Autenticação & Autorização**:
  - JWT (`HS256`, `python-jose`) para usuários + `RefreshToken` persistido em banco com rotação e cookie `HttpOnly`
  - `X-Admin-Bootstrap-Key` (suporta `enrollment_key` por organização com hash SHA-256 ou `AGENT_BOOTSTRAP_KEY` global)
  - `X-Agent-Key` por host (`agent_keys` com hash SHA-256)
- **Tempo Real**: WebSocket `/ws/agente` gerenciado por `WebSocketManager` em memória
- **Motor de Alertas**: `alert_engine.py` avalia cada lote de métricas recebido via WebSocket e cria/escala/resolve alertas automaticamente com histerese
- **Empacotamento Standalone**: `runtime_paths.py` resolve `.env`, `dist/`, `alembic/` e `installers/` tanto em desenvolvimento quanto em binários congelados (`cx_Freeze` / MSI)

---

## 2. Estrutura do Diretório `app/`

```
app/
├── main.py                         # Aplicação FastAPI, lifespan, middlewares OWASP, routers e SPA fallback
├── run.py                          # Runner auxiliar Uvicorn
├── schemas.py                      # Schemas Pydantic v2 (Setor, Host, Metrica, Alerta, Auth, Topologia, Domínio, Relatório)
├── tasks.py                        # Background task (salvar_metrica_db) com AsyncSessionLocal isolada
│
├── core/
│   ├── dependencies.py             # get_current_user, require_papel, require_agent_key, require_bootstrap_key
│   ├── runtime_paths.py            # Resolução de caminhos (Dev vs MSI congelado em %LOCALAPPDATA%)
│   ├── security.py                 # Hashing bcrypt, JWT access token e SHA-256 de chaves de agente
│   ├── security_middleware.py      # SecurityHeadersMiddleware, RequestSizeLimitMiddleware (2MB), RateLimitMiddleware
│   └── tenant.py                   # Isolamento multi-tenant (resolve_org_scope, assert_same_org, modo Oráculo)
│
├── models/
│   ├── enums.py                    # TipoMetricaEnum, UnidadeEnum, AlertaNivelEnum, AlertaStatusEnum
│   └── models.py                   # Modelos SQLAlchemy (Organizacao, Usuario, Setor, Host, Monitora, Metrica, Alerta, AlertaUsuario, RefreshToken, AgentKey, DominioBloqueado, AuditLog)
│
├── crud/
│   ├── agent_keys.py               # Criação, busca e revogação de chaves de agente
│   ├── alertas.py                  # Listagem detalhada, status e controle de leitura por usuário
│   ├── auditoria.py                # Registro e consulta da trilha de auditoria (logs_auditoria)
│   ├── dominios.py                 # Normalização e CRUD de domínios bloqueados
│   ├── hosts.py                    # CRUD de hosts, lookup por MAC e atribuição de setor
│   ├── hosts_metricas.py           # Consultas auxiliares de hosts e métricas
│   ├── metricas.py                 # Inserção em lote (create_metricas_batch), últimas métricas e time_bucket
│   ├── organizacoes.py             # Criação de organizações e rotação de enrollment_key
│   ├── setores.py                  # CRUD de setores e sincronização automática por faixa CIDR
│   └── usuarios.py                 # CRUD de usuários e refresh tokens
│
├── routers/
│   ├── alertas.py                  # /api/v1/alertas
│   ├── dominios.py                 # /api/v1/dominios-bloqueados
│   ├── downloads.py                # /api/v1/downloads
│   ├── hosts.py                    # /api/v1/hosts (inclui /topologia e /validar-mac)
│   ├── lgpd.py                     # /api/v1/lgpd
│   ├── metricas.py                 # /api/v1/metricas
│   ├── oraculo.py                  # /api/v1/oraculo
│   ├── relatorios.py               # /api/v1/relatorios
│   ├── setores.py                  # /api/v1/setores
│   ├── usuarios.py                 # /api/v1/usuarios
│   └── websocket.py                # /ws/agente
│
└── services/
    ├── Auth/
    │   ├── auth_router.py          # /auth (signup-instancia, register, login, refresh, logout, logout-all, me, agent-key)
    │   ├── auth_service.py         # Helpers auxiliares de autenticação
    │   └── auth_additions.py       # Extensões de autenticação
    ├── agenteV0.2.py               # Agente de telemetria Windows/Linux
    ├── agente_config.json          # Cache local do agente em ambiente dev
    ├── alert_engine.py             # Avaliação automática de CPU/RAM/Disco com histerese
    ├── database.py                 # Normalização de DATABASE_URL, engine async, get_db() e check_db_connection()
    ├── network_cidr.py             # Cálculo e Longest Prefix Match de sub-redes IPv4 CIDR
    └── websocket_manager.py        # Estado ativo dos WebSockets e resolução de status dos hosts
```

---

## 3. Segurança & Middlewares (`app/main.py` e `app/core/`)

1. **GZipMiddleware**: compressão automática para respostas maiores que 1024 bytes.
2. **SecurityHeadersMiddleware**: injeta `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy` e `Strict-Transport-Security` (em HTTPS).
3. **RequestSizeLimitMiddleware**: limita requisições JSON a **2 MB** (`413 Payload Too Large`).
4. **RateLimitMiddleware**: janela deslizante por IP:
   - `/auth/login`, `/auth/register`, `/auth/signup-instancia`: **25 req/min**
   - `/api/v1/hosts/registrar`: **40 req/min**
   - `/api/v1/*` e `/auth/*` gerais: **360 req/min**
5. **Global Exception Handler**: captura erros não tratados (`500`) sem vazar stack traces para o cliente (OWASP A05).
6. **Documentação OpenAPI**: `/docs` e `/redoc` ficam ativos apenas quando `ENV != "production"`.

---

## 4. Banco de Dados & TimescaleDB (`app/services/database.py`)

- `DATABASE_URL` é normalizada automaticamente: URLs `postgres://`, `postgresql://` ou `postgresql+psycopg2://` são convertidas para `postgresql+asyncpg://`.
- O `lifespan` em `app/main.py` executa `check_db_connection()` (`SELECT 1`) e aborta a inicialização caso o PostgreSQL esteja inacessível.
- A tabela `metricas` é uma **hypertable** do TimescaleDB particionada por `data_coleta`, com chave primária composta `(id_metrica, id_host, tipo_metrica, data_coleta)`.
- Consultas agregadas por setor (`GET /api/v1/metricas/setor/{id_setor}`) utilizam `time_bucket` nativo do TimescaleDB.

---

## 5. Motor de Alertas (`app/services/alert_engine.py`)

A cada lote `MetricaBatch` recebido no WebSocket `/ws/agente`, o motor avalia:

| Métrica | Limite Aviso (padrão) | Limite Crítico (padrão) | Histerese de Resolução |
|---|---:|---:|---:|
| `cpu_uso` | `80.0%` | `90.0%` | `< 70.0%` |
| `ram_uso` | `85.0%` | `95.0%` | `< 75.0%` |
| `disco_uso` | `85.0%` | `95.0%` | `< 80.0%` |

- Evita duplicação de alertas ativos para o mesmo `(id_host, tipo_metrica)`.
- Escala automaticamente um alerta de `aviso` para `critico` caso o valor atinja o limite crítico.
- Resolve automaticamente o alerta quando o valor cai abaixo do limite de histerese.
- Os limiares podem ser consultados e ajustados em tempo de execução via `GET/PUT /api/v1/alertas/limiares`.

---

## 6. Como Rodar em Desenvolvimento

```powershell
# 1. Criar e ativar ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Configurar .env (DATABASE_URL, SECRET_KEY, etc.)

# 4. Aplicar migrações
alembic upgrade head

# 5. Iniciar API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Ou simplesmente execute `.\start-backend.ps1` (que cria o `venv` se necessário, instala dependências, aplica `alembic upgrade head` e inicia o `uvicorn` com logs gravados em `logs/YYYY-MM-DD/backend.log`).

---

## 7. Checklist para Novo Ambiente

- [ ] PostgreSQL rodando com extensão TimescaleDB disponível
- [ ] `.env` configurado com `DATABASE_URL` e `SECRET_KEY` (mín. 32 bytes hex)
- [ ] `alembic upgrade head` aplicado com sucesso
- [ ] `GET /api/v1/health` retornando `{"status": "ok", "version": "1.0.0"}`
