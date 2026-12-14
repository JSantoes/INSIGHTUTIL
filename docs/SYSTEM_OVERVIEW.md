# 🌐 Visão Geral do Sistema — InsightUtil (SYSTEM_OVERVIEW)

Este documento centraliza e descreve a arquitetura completa, os módulos, os endpoints ativos, o fluxo de dados e a operação da plataforma **InsightUtil (v1.0.0)**.

---

## 🏗️ 1. Arquitetura do Sistema

O **InsightUtil** é uma plataforma **multi-tenant** de monitoramento de rede, telemetria em tempo real e governança de dispositivos, operando sob arquitetura distribuída:

```
┌──────────────────────────────────────┐    HTTPS / WSS (X-Agent-Key)
│   Agente Local (agenteV0.2.py)       │──────────────────────────────────┐
│  - Coleta contínua (psutil)          │                                  │
│  - Identificação por MAC Address     │                                  ▼
│  - Bloqueio de domínios (hosts)      │                       ┌──────────────────────┐
└──────────────────────────────────────┘                       │   Backend FastAPI    │
                                                               │  - Asyncpg / SA 2.0  │
┌──────────────────────────────────────┐   HTTPS REST (JWT)    │  - Middlewares OWASP │
│   Frontend SPA (Vue.js 3 + Vite)     │──────────────────────►│  - AlertEngine       │
│  - MVC (Controller / Model / Views)  │                       │  - WebSocketManager  │
│  - Monitoramento, Topologia, Alertas │                       └──────────┬───────────┘
└──────────────────────────────────────┘                                  │
                                                                          ▼
                                                               ┌──────────────────────┐
                                                               │ PostgreSQL/Timescale │
                                                               │  - Hypertables       │
                                                               │  - Time Buckets      │
                                                               └──────────────────────┘
```

### 1.1 Camadas
- **Frontend SPA (`resources/`)**: Vue.js 3 + Vue Router 4 + Vite 7 + CSS3 nativo com tokens de tema (`tokens.css` / `app.css`), seguindo o padrão **MVC** (`SystemModel.js`, `SystemController.js`, `auth.js`, `settingsStore.js`, `Pages/` e `Components/`). Em produção (Render ou MSI), o build `dist/` é servido diretamente pelo FastAPI.
- **Backend API (`app/`)**: FastAPI assíncrono (ASGI), SQLAlchemy 2.0 com `asyncpg`, migrations gerenciadas pelo Alembic (`alembic/`), middlewares de segurança OWASP (`SecurityHeadersMiddleware`, `RateLimitMiddleware`, `RequestSizeLimitMiddleware`), motor de alertas (`alert_engine.py`), cálculo CIDR (`network_cidr.py`) e gerenciador de conexões WebSocket (`websocket_manager.py`).
- **Agente de Telemetria (`app/services/agenteV0.2.py`)**: Serviço cliente em Python que identifica o host via MAC address físico, autentica com `X-Admin-Bootstrap-Key` (chave de vínculo da organização `iu_...` ou global) + `X-Agent-Key`, envia lotes de métricas a cada **2s** via WebSocket (`WS /ws/agente`) com reconexão *exponential backoff* (até 30s) e sincroniza bloqueio de domínios no arquivo `hosts` do sistema a cada **30s**.
- **Banco de Dados**: PostgreSQL com extensão **TimescaleDB** (`metricas` como hypertable particionada por `data_coleta` e agregações via `time_bucket`).

---

## 🔐 2. Multi-Tenancy, Perfis (RBAC) e Segurança

- **Isolamento por Organização (`Organizacao`)**: Todo usuário, setor, host, domínio bloqueado e log de auditoria pertence a uma organização (`id_org`). O módulo `app/core/tenant.py` aplica `resolve_org_scope` e `assert_same_org` para bloquear acesso cruzado (IDOR / OWASP A01).
- **Papéis de Usuário**:
  - `admin`: controle total da sua organização (setores, hosts, sub-usuários, domínios, limiares, rotação da chave de vínculo `enrollment_key`).
  - `analista`: gerenciamento operacional (setores, associação de hosts, domínios bloqueados, limiares de alertas).
  - `operador` (e `viewer` legado): visualização de monitoramento, topologia, relatórios e leitura/status de alertas.
  - `oraculo` *(pré-lançamento)*: visão global entre organizações quando `ENABLE_ORACLE_MODE=true`. Deve ser desativado (`ENABLE_ORACLE_MODE=false`) no lançamento oficial.
- **Autenticação**:
  - **Usuários Web**: Access Token JWT (`Authorization: Bearer ...`, 30 min em memória) + Refresh Token com rotação automática em cookie `HttpOnly` (`SameSite=Lax`, path `/auth`).
  - **Agentes**: Registro/validação com `X-Admin-Bootstrap-Key` (hash SHA-256 no banco para `enrollment_key` da organização ou `AGENT_BOOTSTRAP_KEY` global) e emissão de `X-Agent-Key` exclusiva por host (armazenada como SHA-256 em `agent_keys`).
- **Conformidade LGPD (`app/routers/lgpd.py`)**: Política de privacidade pública (`/politica`), aceite de consentimento (`/consentimento`), exportação/portabilidade em JSON (`/meus-dados`), trilha de auditoria (`/auditoria`) e anonimização irreversível (`/minha-conta`).

---

## 🌐 3. Catálogo Oficial de Endpoints

### 3.1 Sistema & Saúde
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/health` | Pública | Health check da API (`{"status": "ok", "version": "1.0.0"}`). |

### 3.2 Autenticação (`/auth`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `POST` | `/auth/signup-instancia` | Pública | Cria nova Organização + conta Admin inicial (exige `consentimento_lgpd=true`) e retorna `enrollment_key` única. |
| `POST` | `/auth/register` | Admin | Cadastro de usuário vinculado à organização (ou global no modo Oráculo). |
| `POST` | `/auth/login` | Pública | Login com e-mail e senha; retorna `access_token` e grava cookie `refresh_token`. |
| `POST` | `/auth/refresh` | Cookie / Body | Renova `access_token` com rotação de `refresh_token`. |
| `POST` | `/auth/logout` | Cookie / Body | Revoga o refresh token atual e limpa o cookie. |
| `POST` | `/auth/logout-all` | Bearer | Revoga todas as sessões ativas do usuário. |
| `GET` | `/auth/me` | Bearer | Retorna os dados do usuário autenticado. |
| `POST` | `/auth/agent-key` | Bootstrap / Admin | Emite nova `X-Agent-Key` para um `id_host` (revoga anteriores do mesmo host). |
| `GET` | `/auth/agent-key/{id_host}` | Admin | Lista chaves emitidas (sem expor segredo) para o host. |
| `DELETE` | `/auth/agent-key/{id_host}` | Admin | Revoga todas as chaves ativas do host. |

### 3.3 Hosts & Topologia (`/api/v1/hosts`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/hosts/` | Bearer | Lista hosts da organização (filtros: `ativo`, `id_setor`, `id_org` para Oráculo, `skip`, `limit`). |
| `GET` | `/api/v1/hosts/topologia` | Bearer | Retorna grafo em tempo real (`Core -> Setores -> Hosts`), enlaces WebSocket e tráfego agregado. |
| `GET` | `/api/v1/hosts/validar-mac` | Bootstrap / AgentKey | Valida host pelo `mac_address` e vincula/transfere à organização da chave, se aplicável. |
| `GET` | `/api/v1/hosts/{id_host}` | Bearer | Detalhes cadastrais e hardware do host. |
| `POST` | `/api/v1/hosts/registrar` | Bootstrap | Registra ou atualiza host pelo agente e aplica enquadramento automático por CIDR do setor. |
| `POST` | `/api/v1/hosts/` | Admin | Criação direta de host via API. |
| `PATCH` | `/api/v1/hosts/{id_host}/setor` | Admin / Analista | Associa ou desvincula um host de um setor (`{"id_setor": int \| null}`). |

### 3.4 Métricas (`/api/v1/metricas`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `POST` | `/api/v1/metricas/` | AgentKey | Enfileira métrica avulsa via `BackgroundTasks` (valida `agent_key.id_host == metric.id_host`). |
| `GET` | `/api/v1/metricas/` | Oráculo | Listagem global paginada de métricas. |
| `GET` | `/api/v1/metricas/host/{id_host}` | Bearer | Histórico paginado de métricas de um host. |
| `GET` | `/api/v1/metricas/ultimas/{id_host}` | Bearer | Snapshot mais recente de cada tipo de métrica + status WebSocket do host. |
| `GET` | `/api/v1/metricas/setor/{id_setor}` | Bearer | Agregação por bucket (`1 minute`, `5 minutes`, `15 minutes`, `1 hour`) via TimescaleDB `time_bucket`. |

### 3.5 Setores (`/api/v1/setores`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `POST` | `/api/v1/setores/calcular-cidr` | Bearer | Pré-calcula sub-rede CIDR a partir de `cidr_block` ou `ip_base` + `quantidade_dispositivos`. |
| `GET` | `/api/v1/setores/` | Bearer | Lista setores da organização com `cidr_info`, `total_hosts` e `host_ids`. |
| `GET` | `/api/v1/setores/{id_setor}` | Bearer | Detalhes de um setor específico. |
| `POST` | `/api/v1/setores/` | Admin / Analista | Cria setor (com CIDR opcional e sincronização automática de hosts por IP). |
| `PUT` | `/api/v1/setores/{id_setor}` | Admin / Analista | Atualiza setor, CIDR e vínculos de hosts (bloqueia inativação com 409 se houver hosts vinculados). |
| `POST` | `/api/v1/setores/{id_setor}/sincronizar-hosts` | Admin / Analista | Reaplica associação automática de hosts que pertencem à faixa CIDR do setor. |

### 3.6 Alertas (`/api/v1/alertas`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/alertas/limiares` | Bearer | Retorna limiares atuais de CPU, RAM e Disco do motor de alertas. |
| `PUT` | `/api/v1/alertas/limiares` | Admin / Analista | Atualiza dinamicamente os limiares (`cpu_threshold`, `memory_threshold`, `disk_threshold`). |
| `GET` | `/api/v1/alertas/resumo` | Bearer | Resumo de alertas ativos e não lidos para o sino da TopBar. |
| `GET` | `/api/v1/alertas/` | Bearer | Lista alertas detalhados com filtros (`status`, `nivel`, `id_host`, `id_setor`). |
| `PATCH` | `/api/v1/alertas/{id_alerta}/status` | Bearer | Atualiza status do alerta (`ativo`, `resolvido`, `ignorado`). |
| `POST` | `/api/v1/alertas/{id_alerta}/ler` | Bearer | Marca alerta como lido para o usuário atual. |
| `POST` | `/api/v1/alertas/ler-todos` | Bearer | Marca todos os alertas ativos da organização como lidos. |

### 3.7 Domínios Bloqueados (`/api/v1/dominios-bloqueados`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/dominios-bloqueados/agente/ativos` | AgentKey | Lista domínios ativos aplicáveis ao host (globais da organização + do setor do host). |
| `GET` | `/api/v1/dominios-bloqueados/` | Bearer | Lista regras de bloqueio da organização. |
| `POST` | `/api/v1/dominios-bloqueados/` | Admin / Analista | Cadastra novo domínio bloqueado (global da organização ou por setor) e registra auditoria. |
| `PATCH` | `/api/v1/dominios-bloqueados/{id_dominio}` | Admin / Analista | Atualiza motivo, setor ou status ativo. |
| `DELETE` | `/api/v1/dominios-bloqueados/{id_dominio}` | Admin / Analista | Remove regra de bloqueio e registra auditoria. |

### 3.8 Relatórios (`/api/v1/relatorios`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/relatorios/infraestrutura` | Bearer | Médias, picos, mínimos e amostras por host + alertas no período (`1h`, `6h`, `24h`, `7d`, `30d`, `custom`). |
| `GET` | `/api/v1/relatorios/rede` | Bearer | Consumo de banda (download/upload kbps), detecção de quedas de rede e dispositivos offline. |
| `GET` | `/api/v1/relatorios/setores` | Bearer | Comparativo consolidado por setor (hosts, incidentes, taxa de incidentes/host e telemetria). |

### 3.9 Usuários & Organização (`/api/v1/usuarios`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/usuarios/organizacao` | Bearer | Dados da organização atual (`nome`, `slug`, `enrollment_key_prefix`, totais). |
| `POST` | `/api/v1/usuarios/organizacao/rotacionar-chave` | Admin / Oráculo | Gera/rotaciona a chave de vínculo de agentes (`iu_...`), exibida uma única vez. |
| `GET` | `/api/v1/usuarios/` | Admin / Oráculo | Lista usuários da organização. |
| `POST` | `/api/v1/usuarios/` | Admin / Oráculo | Cria sub-usuário (`admin`, `analista`, `operador`) na organização. |
| `PATCH` | `/api/v1/usuarios/{id_user}` | Admin / Oráculo | Atualiza nome, papel ou status ativo de sub-usuário. |

### 3.10 Downloads MSI (`/api/v1/downloads`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/downloads/disponiveis` | Bearer | Metadados dos pacotes `.msi`, hashes SHA-256, URL sugerida e status da chave de vínculo. |
| `GET` | `/api/v1/downloads/agente-msi` | Bearer | Download de `InsightUtil-Agente.msi` (local ou redirect para URL externa). |
| `GET` | `/api/v1/downloads/setup-msi` | Bearer | Download de `InsightUtil-Setup.msi` (local ou redirect para URL externa). |

### 3.11 LGPD & Privacidade (`/api/v1/lgpd`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/lgpd/politica` | Pública | Política de privacidade, bases legais, retenção e direitos (Art. 18 LGPD). |
| `POST` | `/api/v1/lgpd/consentimento` | Bearer | Registra aceite/revogação de consentimento LGPD. |
| `GET` | `/api/v1/lgpd/meus-dados` | Bearer | Exportação/portabilidade completa dos dados do titular em JSON. |
| `GET` | `/api/v1/lgpd/auditoria` | Bearer | Consulta trilha de auditoria (organização para Admin/Oráculo; própria para demais). |
| `DELETE` | `/api/v1/lgpd/minha-conta` | Bearer | Anonimização irreversível da conta e revogação de tokens. |

### 3.12 Oráculo — Gestor Global (`/api/v1/oraculo`)
| Método | Endpoint | Auth | Descrição |
|---|---|---|---|
| `GET` | `/api/v1/oraculo/status` | Bearer | Indica se `ENABLE_ORACLE_MODE` está ativo e se o usuário é `oraculo`. |
| `GET` | `/api/v1/oraculo/instancias` | Oráculo | Visão consolidada de todas as organizações/instâncias e hosts conectados. |
| `POST` | `/api/v1/oraculo/registrar-instancia` | Pública* | Heartbeat opcional de instâncias MSI standalone (*404 quando `ENABLE_ORACLE_MODE=false`). |
| `GET` | `/api/v1/oraculo/auditoria` | Oráculo | Trilha de auditoria global entre organizações. |

### 3.13 WebSocket (`/ws/agente`)
| Protocolo | Rota | Auth | Descrição |
|---|---|---|---|
| `WS` | `/ws/agente?id_host={id}` | Frame inicial `{"auth": {"x_agent_key": "..."}}` | Canal persistente para streaming de lotes `MetricaBatch` e atualização em tempo real do `WebSocketManager` e `AlertEngine`. |

---

## ⚙️ 4. Variáveis de Ambiente (`.env`)

```ini
# Ambiente e Servidor
ENV=development
API_HOST=127.0.0.1
API_PORT=8000
FRONTEND_PORT=3000

# Banco de Dados (PostgreSQL + asyncpg)
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/insightutil
DB_POOL_SIZE=8
DB_MAX_OVERFLOW=16

# Segurança & JWT
SECRET_KEY=sua_chave_secreta_hex_64_caracteres
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_HOURS=8
AGENT_BOOTSTRAP_KEY=sua_chave_bootstrap_global
ADMIN_BOOTSTRAP_KEY=sua_chave_admin_bootstrap

# CORS
ALLOWED_ORIGINS_DEV=http://localhost:3000,http://localhost:5173
ALLOWED_ORIGINS_PROD=https://seu-dominio.onrender.com

# Modo Oráculo (Pré-Lançamento)
ENABLE_ORACLE_MODE=true
ORACLE_EMAIL=admin@suaempresa.com

# LGPD e Retenção
METRICS_RETENTION_DAYS=90
AUDIT_RETENTION_DAYS=180
LGPD_DPO_EMAIL=privacidade@insightutil.local

# Agente Local
API_BASE_URL=http://127.0.0.1:8000/api/v1
```

---

## 🚀 5. Modos de Execução e Distribuição

1. **Desenvolvimento Local (Windows PowerShell)**: execute `.\start-all.ps1` para iniciar Backend, Frontend e Agente com logs estruturados em `logs/YYYY-MM-DD/`.
2. **Cloud (Render Blueprint)**: configurado em [`render.yaml`](../render.yaml), executando build do frontend (`npm ci && npm run build`), migrations (`alembic upgrade head`) e `uvicorn app.main:app` servindo API + SPA `dist/`.
3. **Instaladores Windows (`.msi`)**: empacotamento standalone via `.\build-msi.ps1` gerando `InsightUtil-Setup.msi` e `InsightUtil-Agente.msi` (detalhes em [GUIA_INSTALADORES_MSI.md](./GUIA_INSTALADORES_MSI.md)).
