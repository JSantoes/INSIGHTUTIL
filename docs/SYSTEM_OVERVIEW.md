# 🌐 Visão Geral do Sistema — InsightUtil (SYSTEM_OVERVIEW)

Este documento centraliza e descreve a arquitetura completa, endpoints ativos, fluxo de dados e estrutura operacional do ecossistema **InsightUtil**.

---

## 🏗️ 1. Arquitetura do Sistema

O **InsightUtil** opera sob uma arquitetura distribuída e modular:

```
┌─────────────────────────────────┐       WebSocket / HTTP
│     Agente Local (v0.2+)        │──────────────────────────────┐
│  - Coleta contínua (psutil)     │                              │
│  - Identificação por MAC        │                              ▼
└─────────────────────────────────┘                   ┌──────────────────────┐
                                                      │   Backend FastAPI    │
┌─────────────────────────────────┐     HTTP REST     │  - Asyncpg / SA 2.0  │
│   Frontend SPA (Vue.js 3)       │──────────────────►│  - BackgroundTasks  │
│  - MVC (Controller / Model)     │                   │  - WebSockets        │
│  - Monitoramento & Setores      │                   └──────────┬───────────┘
└─────────────────────────────────┘                              │
                                                                 ▼
                                                      ┌──────────────────────┐
                                                      │ PostgreSQL / Timescale│
                                                      │  - Hypertables       │
                                                      │  - Time Buckets      │
                                                      └──────────────────────┘
```

### 1.1 Camadas
- **Frontend SPA**: Vue.js 3 (Composition API / Options API), Vite e CSS3 nativo, seguindo padrão arquitetural MVC (Controller em `SystemController.js`, Model em `SystemModel.js`, Views em `Components/` e `Pages/`).
- **Backend API**: FastAPI assíncrono (ASGI), SQLAlchemy 2.0 com `asyncpg`, migrations gerenciadas pelo Alembic e suporte a TimescaleDB para métricas em série temporal.
- **Agente de Monitoramento (`agenteV0.2.py`)**: Serviço cliente em Python que roda nos hosts gerenciados, descobre especificações da máquina (CPU, RAM, Disco, Rede, GPU), identifica via MAC address e transmite métricas por HTTP ou WebSocket em lotes (batch).
- **Banco de Dados**: PostgreSQL com extensão TimescaleDB para armazenamento e agregação eficiente de métricas via `time_bucket`.

---

## 📁 2. Estrutura do Projeto

```
INSIGHTUTIL/
├── app/                               # Backend FastAPI
│   ├── main.py                        # Ponto de entrada ASGI, middlewares (CORS) e routers
│   ├── schemas.py                     # Schemas Pydantic v2 (Request / Response)
│   ├── tasks.py                       # Workers assíncronos em background
│   ├── crud/                          # Camada de persistência (100% Async)
│   │   ├── hosts.py                   # Operações de hosts e vínculos
│   │   ├── metricas.py                # Inserções em lote, agregações time_bucket
│   │   └── setores.py                 # CRUD e regras de setores
│   ├── models/                        # Entidades SQLAlchemy
│   │   ├── enums.py                   # Enums (TipoMetrica, Unidade, PapelUsuario)
│   │   └── models.py                  # Modelos relacionais (Host, Setor, Metrica, etc.)
│   ├── routers/                       # Controladores HTTP e WebSocket
│   │   ├── hosts.py                   # /api/v1/hosts
│   │   ├── metricas.py                # /api/v1/metricas
│   │   ├── setores.py                 # /api/v1/setores
│   │   └── websocket.py               # /ws/agente
│   └── services/                      # Serviços auxiliares
│       ├── database.py                # Engine asyncpg, get_db, pool
│       ├── websocket_manager.py       # Gerenciamento de conexões ativas
│       ├── agenteV0.2.py              # Agente cliente de coleta
│       └── Auth/                      # Módulo de Autenticação (JWT & Refresh)
│           ├── auth_router.py         # Endpoints de login, registro e tokens
│           └── auth_service.py        # Hashing de senhas e geração de JWT
│
├── resources/                         # Frontend Vue.js
│   ├── css/
│   │   └── app.css                    # Design System (variáveis, temas)
│   └── js/
│       ├── app.js                     # Inicialização da SPA Vue
│       ├── router.js                  # Rotas Vue Router
│       ├── Components/                # Views e componentes de interface
│       │   ├── MonitoringSection.vue  # Painel de métricas, cards e setores
│       │   ├── SettingsSection.vue    # Configurações locais e CRUD de setores
│       │   ├── AlertsSection.vue      # Gestão de alertas
│       │   ├── ReportsSection.vue     # Relatórios do sistema
│       │   └── MetricCard.vue         # Cards visuais de métricas
│       ├── Pages/
│       │   ├── Dashboard.vue          # Página principal
│       │   └── NotFound.vue           # Página 404
│       └── Utils/
│           ├── SystemController.js    # Comunicação HTTP e orquestração (MVC)
│           └── SystemModel.js         # Estado, validação e formatação de dados (MVC)
│
├── alembic/                           # Migrações do banco de dados
│   ├── versions/                      # Histórico versionado de migrações
│   └── env.py                         # Conexão e configuração do Alembic
│
├── docs/                              # Documentação técnica
│   ├── SYSTEM_OVERVIEW.md             # Esta documentação centralizada
│   ├── QUICKSTART.md                  # Guia rápido de execução
│   ├── ALEMBIC_GUIDE.md               # Guia de migrações
│   └── TESTING.md                     # Roteiros e testes
│
├── index.html                         # Template HTML principal
├── vite.config.js                     # Configuração do Vite (proxy /api)
├── requirements.txt                   # Dependências Python
└── package.json                       # Dependências Node.js
```

---

## 🌐 3. Endpoints da API (Catálogo Oficial)

> [!NOTE]
> Os endpoints legados `/cpu`, `/memory`, `/disk`, `/network` e `/process_count` (antigo `system.py`) foram descontinuados em favor da arquitetura distribuída orientada a agentes. Todos os dados são agregados por Host e Setor.

### 3.1 Hosts (`/api/v1/hosts`)
| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/api/v1/hosts/` | Lista hosts cadastrados. Suporta filtros por query params: `ativo` (bool), `id_setor` (int), `skip` e `limit`. |
| `GET` | `/api/v1/hosts/{id_host}` | Obtém os detalhes cadastrais e hardware de um host específico. |
| `GET` | `/api/v1/hosts/validar-mac` | Valida se um host já está registrado a partir do parâmetro `mac_address`. |
| `POST`| `/api/v1/hosts/registrar` | Registra um host a partir do agente; se já existir pelo MAC, retorna o host conhecido. |
| `POST`| `/api/v1/hosts/` | Criação direta de host via API com retorno do modelo completo. |
| `PATCH`| `/api/v1/hosts/{id_host}/setor` | Associa ou remove o setor de um host (`{"id_setor": int | null}`). |

### 3.2 Métricas (`/api/v1/metricas`)
| Método | Endpoint | Descrição |
|---|---|---|
| `POST` | `/api/v1/metricas/` | Recebe métrica avulsa e enfileira em segundo plano (`BackgroundTasks`) para gravação segura. |
| `GET` | `/api/v1/metricas/` | Listagem geral de métricas com paginação (`skip`, `limit`). |
| `GET` | `/api/v1/metricas/host/{id_host}` | Histórico de métricas de um determinado host (ordenado da mais recente para a mais antiga). |
| `GET` | `/api/v1/metricas/ultimas/{id_host}` | Retorna o snapshot com a métrica mais recente de cada tipo para o host. |
| `GET` | `/api/v1/metricas/setor/{id_setor}` | Métricas agregadas por bucket temporal (`1 minute`, `5 minutes`, `15 minutes`, `1 hour`) via TimescaleDB. Filtro `desde` é obrigatório. |

### 3.3 Setores (`/api/v1/setores`)
| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/api/v1/setores/` | Lista setores com filtro opcional por `ativo` (bool), `skip` e `limit`. |
| `GET` | `/api/v1/setores/{id_setor}` | Retorna dados do setor solicitado (ou 404). |
| `POST` | `/api/v1/setores/` | Cria novo setor (retorna 409 se nome já estiver cadastrado). |
| `PUT` | `/api/v1/setores/{id_setor}` | Atualiza nome, descrição ou status. Retorna 409 caso tente inativar um setor com hosts ativos associados. |

### 3.4 WebSockets & Tempo Real
| Protocolo | Rota | Descrição |
|---|---|---|
| `WS` | `/ws/agente?id_host={id}` | Conexão persistente para envio em fluxo contínuo de lotes (`MetricaBatch`) pelos agentes locais. |

### 3.5 Autenticação (`/auth`)
| Método | Endpoint | Descrição |
|---|---|---|
| `POST` | `/auth/register` | Cadastro de novo usuário (`nome`, `email`, `senha`, `papel`). |
| `POST` | `/auth/login` | Autenticação com credenciais; retorna `access_token` (JWT) e `refresh_token`. |
| `POST` | `/auth/refresh` | Renovação com rotação automática de refresh token. |
| `POST` | `/auth/logout` | Revogação do refresh token. |
| `GET` | `/auth/me` | Dados do usuário autenticado no momento. |

---

## 💻 4. Frontend & Padrão MVC

O frontend Vue 3 dispensa dependências pesadas de UI, utilizando CSS variables para temas escuro/claro e arquitetura MVC:

1. **Model (`resources/js/Utils/SystemModel.js`)**:
   - Centraliza o estado dos hosts, métricas associadas e cálculos derivados.
   - Determina estados operacionais (`online`, `warning`, `offline`) baseado na defasagem temporal da última coleta.
   - Fornece getters de status, cores e formatações.

2. **Controller (`resources/js/Utils/SystemController.js`)**:
   - Gerencia chamadas HTTP (REST) à API do backend.
   - Trata resolução dinâmica de URL da API (configurável no localStorage via Settings).
   - Métodos de agregação (ex: `getAllSystemData()` que busca hosts e resolve as últimas métricas em paralelo).
   - CRUD de setores e associação com hosts.

3. **Views (`resources/js/Components/` & `Pages/`)**:
   - `Dashboard.vue`: Orquestra as seções da aplicação.
   - `MonitoringSection.vue`: Grade de hosts com filtros por setor, cards dinâmicos, gauges e detalhes de uso (CPU, RAM, Disco, Rede).
   - `SettingsSection.vue`: Painel de preferências (auto-refresh, tema, limites de alertas) e gerenciamento completo de Setores.
   - `AlertsSection.vue` & `ReportsSection.vue`: Gestão de incidentes e exportação/visualização de relatórios.

---

## ⚙️ 5. Configuração e Variáveis de Ambiente

Crie ou configure o arquivo `.env` na raiz do projeto:

```ini
# Ambiente
ENV=development

# Banco de Dados (Asyncpg obrigatório)
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/insightutil

# Segurança & JWT
SECRET_KEY=sua_chave_secreta_super_segura
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_HOURS=8

# CORS
ALLOWED_ORIGINS_DEV=http://localhost:3000,http://localhost:5173
ALLOWED_ORIGINS_PROD=https://insightutil.empresa.com

# Agente Local
API_BASE_URL=http://127.0.0.1:8000/api/v1
```

---

## 🚀 6. Como Executar o Sistema

### 6.1 Backend
```powershell
# 1. Ativar ambiente virtual
.\.venv\Scripts\activate

# 2. Executar migrações do banco
alembic upgrade head

# 3. Iniciar servidor ASGI
uvicorn app.main:app --reload --port 8000
```

### 6.2 Frontend
```powershell
# 1. Instalar dependências
npm install

# 2. Executar servidor de desenvolvimento Vite
npm run dev
```

### 6.3 Agente de Coleta
```powershell
python app/services/agenteV0.2.py
```

---

## 🔒 7. Notas Operacionais e Segurança

1. **CORS**: O backend está configurado com `allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"]`. Requisições `PATCH` utilizadas na associação de setores possuem suporte total a preflight.
2. **Camadas & Transações**:
   - Rotas FastAPI dependem de `get_db` que gerencia o ciclo da transação.
   - Operações em segundo plano (`app/tasks.py`) e WebSockets utilizam `AsyncSessionLocal` explicitamente isolado.
3. **Setores & Integridade Relacional**:
   - Hosts possuem chave estrangeira `hosts.id_setor` configurada como `ON DELETE SET NULL`. A exclusão de um setor preserva o histórico de métricas e o cadastro do host.
   - Inativação de setores ocupados é bloqueada com status `409 Conflict`.

