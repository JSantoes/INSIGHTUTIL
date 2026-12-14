# 📁 Estrutura do Projeto — InsightUtil

```
INSIGHTUTIL/
├── app/                                      # Backend FastAPI (Python 3.13+)
│   ├── __init__.py
│   ├── main.py                               # Ponto de entrada ASGI, middlewares OWASP, routers e SPA fallback
│   ├── run.py                                # Runner auxiliar Uvicorn
│   ├── schemas.py                            # Schemas Pydantic v2 (validação Request/Response)
│   ├── tasks.py                              # Background tasks com AsyncSessionLocal isolada
│   │
│   ├── core/                                 # Núcleo de segurança, multi-tenancy e runtime
│   │   ├── dependencies.py                   # Dependências JWT, RBAC, X-Agent-Key e Bootstrap Key
│   │   ├── runtime_paths.py                  # Resolução de caminhos (Dev vs MSI congelado em %LOCALAPPDATA%)
│   │   ├── security.py                       # Bcrypt, JWT e SHA-256
│   │   ├── security_middleware.py            # SecurityHeaders, RequestSizeLimit (2MB) e RateLimit
│   │   └── tenant.py                         # Isolamento multi-tenant e modo Oráculo
│   │
│   ├── models/                               # ORM SQLAlchemy 2.0
│   │   ├── enums.py                          # TipoMetricaEnum, UnidadeEnum, AlertaNivelEnum, AlertaStatusEnum
│   │   └── models.py                         # Organizacao, Usuario, Setor, Host, Monitora, Metrica, Alerta, AlertaUsuario, RefreshToken, AgentKey, DominioBloqueado, AuditLog
│   │
│   ├── crud/                                 # Persistência assíncrona
│   │   ├── agent_keys.py                     # Chaves de agente por host
│   │   ├── alertas.py                        # Alertas e leitura por usuário
│   │   ├── auditoria.py                      # Logs de auditoria (OWASP A09 / LGPD)
│   │   ├── dominios.py                       # Domínios bloqueados
│   │   ├── hosts.py                          # Hosts e vínculo com setor
│   │   ├── hosts_metricas.py                 # Consultas combinadas
│   │   ├── metricas.py                       # Batch insert e agregações time_bucket
│   │   ├── organizacoes.py                   # Organizações e enrollment_key
│   │   ├── setores.py                        # Setores e sincronização por CIDR
│   │   └── usuarios.py                       # Usuários e refresh tokens
│   │
│   ├── routers/                              # Endpoints REST e WebSocket
│   │   ├── alertas.py                        # /api/v1/alertas
│   │   ├── dominios.py                       # /api/v1/dominios-bloqueados
│   │   ├── downloads.py                      # /api/v1/downloads
│   │   ├── hosts.py                          # /api/v1/hosts (inclui /topologia e /validar-mac)
│   │   ├── lgpd.py                           # /api/v1/lgpd
│   │   ├── metricas.py                       # /api/v1/metricas
│   │   ├── oraculo.py                        # /api/v1/oraculo
│   │   ├── relatorios.py                     # /api/v1/relatorios
│   │   ├── setores.py                        # /api/v1/setores
│   │   ├── usuarios.py                       # /api/v1/usuarios
│   │   └── websocket.py                      # /ws/agente
│   │
│   └── services/                             # Serviços de negócio e agente
│       ├── Auth/
│       │   ├── auth_router.py                # /auth/*
│       │   ├── auth_service.py
│       │   └── auth_additions.py
│       ├── agenteV0.2.py                     # Agente de telemetria e blocklist de domínios
│       ├── agente_config.json                # Cache local do agente em desenvolvimento
│       ├── alert_engine.py                   # Motor automático de alertas com histerese
│       ├── database.py                       # Engine asyncpg e AsyncSessionLocal
│       ├── network_cidr.py                   # Calculadora IPv4 CIDR e Longest Prefix Match
│       └── websocket_manager.py              # Gerenciamento de conexões WS e status dos hosts
│
├── resources/                                # Frontend SPA (Vue.js 3 + Vite)
│   ├── css/
│   │   ├── tokens.css                        # Tokens de design e temas
│   │   └── app.css                           # Estilos globais
│   └── js/
│       ├── app.js                            # Bootstrap da aplicação Vue
│       ├── router.js                         # Rotas e guard de autenticação
│       ├── Pages/                            # Login.vue, Dashboard.vue, NotFound.vue
│       ├── Components/                       # TopBar, Sidebar, MonitoringSection, TopologySection, ReportsSection, AlertsSection, SettingsSection, OracleSection, MetricCard, App
│       └── Utils/                            # auth.js, settingsStore.js, SystemController.js, SystemModel.js
│
├── alembic/                                  # Migrações de banco de dados
│   ├── env.py                                # Configuração Alembic + TimescaleDB
│   └── versions/                             # 0001_baseline até 0007_multi_tenant_oraculo_auditoria_lgpd
│
├── packaging/                                # Empacotamento Windows Installer (.MSI)
│   ├── agent_launcher.py                     # GUI Tkinter do InsightUtilAgente.exe
│   ├── server_launcher.py                    # Assistente de Setup e Painel do InsightUtil.exe
│   ├── setup_agent_msi.py                    # Build MSI do Agente (cx_Freeze)
│   ├── setup_server_msi.py                   # Build MSI da Instância Completa (cx_Freeze)
│   ├── generate_icon.py                      # Gerador do ícone .ico
│   └── assets/insightutil.ico
│
├── scripts/                                  # Scripts utilitários
│   ├── create_admin.py                       # Criação interativa de Admin/Oráculo
│   └── logging-helper.ps1                    # Logs estruturados para scripts PowerShell
│
├── docs/                                     # Documentação técnica
├── public/favicon.svg
├── dist/                                     # Build de produção do frontend (gerado por npm run build)
├── installers/output/                        # Pacotes .msi gerados por build-msi.ps1
├── logs/                                     # Logs por data (logs/YYYY-MM-DD/*.log)
│
├── index.html
├── vite.config.js
├── package.json
├── requirements.txt
├── alembic.ini
├── render.yaml                               # Blueprint de deploy no Render
├── build-msi.ps1                             # Gera dist/ + InsightUtil-Agente.msi + InsightUtil-Setup.msi
├── create-admin.ps1                          # Executa scripts/create_admin.py
├── run_alembic.ps1                           # Executa comandos Alembic no venv
├── start-all.ps1                             # Orquestra Backend + Frontend + Agente
├── start-backend.ps1                         # Inicia Backend (pip sync + alembic + uvicorn)
├── start-frontend.ps1                        # Inicia Frontend (Vite dev server)
└── start-agente.ps1                          # Inicia Agente local
```

---

## 🎯 Fluxo de Dados em Tempo Real

```
1. Agente (agenteV0.2.py)
   ├─ Descobre MAC físico, IP e hardware (psutil)
   ├─ Registra/valida host (POST /api/v1/hosts/registrar + X-Admin-Bootstrap-Key)
   ├─ Emite/recupera X-Agent-Key (POST /auth/agent-key)
   ├─ Conecta WS /ws/agente?id_host=X (auth no 1º frame com x_agent_key)
   ├─ Envia MetricaBatch a cada 2s (CPU, RAM, Disco, Processos, Rede Down/Up)
   └─ Sincroniza domínios bloqueados a cada 30s (GET /api/v1/dominios-bloqueados/agente/ativos)
        │
        ▼
2. Backend (FastAPI + WebSocketManager + AlertEngine)
   ├─ Grava lote em PostgreSQL / TimescaleDB (hypertable metricas)
   ├─ Avalia limiares e cria/escala/resolve alertas automaticamente
   └─ Mantém snapshot instantâneo em memória para Topologia e Monitoramento
        │
        ▼
3. Frontend SPA (Vue 3 MVC)
   ├─ auth.js gerencia JWT em memória + cookie HttpOnly de refresh
   ├─ SystemController.js consome /api/v1/* via fetch autenticado
   ├─ SystemModel.js normaliza status (online/warning/offline/sem_dados)
   └─ Views exibem Monitoramento, Mapa de Fluxo, Relatórios, Alertas e Configurações
```
