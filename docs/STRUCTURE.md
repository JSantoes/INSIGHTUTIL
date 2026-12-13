# Estrutura do Projeto InsightUtil

```
INSIGHTUTIL/
│
├── 📁 app/                                    # BACKEND (FastAPI)
│   ├── __init__.py
│   ├── main.py                               # ⚙️ Aplicação principal + CORS + Lifespan
│   ├── models.py                             # 📦 Modelos SQLAlchemy (Host, Metrica, Alerta)
│   ├── schemas.py                            # 🗂️ Esquemas Pydantic de validação
│   ├── tasks.py                              # 🛠️ Worker assíncrono para gravação de métricas
│   ├── crud.py                               # 🔧 Funções CRUD (opcional)
│   │
│   ├── 📁 routers/
│   │   ├── __init__.py
│   │   ├── system.py                         # 🛣️ Endpoints de monitoramento (CPU, RAM, Disco, Rede)
│   │   ├── metricas.py                       # 🛣️ Endpoints /api/v1/metricas (POST, GET com paginação)
│   │   └── hosts.py                          # 🛣️ Endpoints /api/v1/hosts (registrar, criar)
│   │
│   ├── 📁 services/
│   │   ├── __init__.py
│   │   ├── database.py                        # 🗄️ Configuração AsyncSessionLocal e get_db()
│   │   ├── monitor.py                         # 📊 Monitoramento (psutil)
│   │   └── Auth/                              # 🔐 Autenticação (JWT + refresh tokens)
│   │       ├── auth_router.py
│   │       └── auth_service.py
│   │   └── agenteV0.2.py                      # 🤖 Agente local (registro e envio de métricas)
│   │
│   └── 📁 models/
│       ├── __init__.py
│       ├── enums.py                          # 🔤 Enums (TipoMetricaEnum, UnidadeEnum, etc)
│       └── models.py                         # 📦 Modelos SQLAlchemy principais
│
├── 📁 resources/                              # FRONTEND (Vue.js)
│   ├── 📁 css/
│   │   └── app.css                           # 🎨 Estilos globais do projeto
│   │
│   └── 📁 js/
│       ├── app.js                            # 🚀 Ponto de entrada
│       ├── router.js                         # 🗺️ Configuração de rotas Vue
│       │
│       ├── 📁 Components/                    # 🧩 VIEW (MVC) - Componentes
│       │   ├── App.vue                       # Componente raiz
│       │   ├── TopBar.vue                    # Barra superior
│       │   ├── Sidebar.vue                   # Menu lateral
│       │   ├── MonitoringSection.vue         # Seção de monitoramento
│       │   ├── MetricCard.vue                # Card de métrica
│       │   ├── ReportsSection.vue            # Seção de relatórios
│       │   ├── AlertsSection.vue             # Seção de alertas
│       │   └── SettingsSection.vue           # Seção de configurações
│       │
│       ├── 📁 Pages/                         # 📄 VIEW (MVC) - Páginas
│       │   ├── Dashboard.vue                 # Página principal
│       │   └── NotFound.vue                  # Página 404
│       │
│       └── 📁 Utils/                         # 🎮 CONTROLLER + MODEL (MVC)
│           ├── SystemController.js           # Controller - Comunicação API
│           └── SystemModel.js                # Model - Lógica de dados
│
├── 📁 public/
│   └── favicon.svg                           # 🎯 Ícone do site
│
├── 📄 index.html                             # 📝 HTML principal
├── 📄 vite.config.js                         # ⚙️ Configuração Vite
├── 📄 package.json                           # 📦 Dependências Node.js
├── 📄 requirements.txt                       # 🐍 Dependências Python
├── 📄 .gitignore                             # 🚫 Arquivos ignorados
│
├── 📄 README.md                              # 📖 README original
├── 📄 README_FRONTEND.md                     # 📚 Documentação completa
├── 📄 QUICKSTART.md                          # 🚀 Guia rápido
├── 📄 TESTING.md                             # 🧪 Guia de testes
├── 📄 IMPLEMENTATION.md                      # ✅ Resumo da implementação
├── 📄 STRUCTURE.md                           # 📁 Este arquivo
│
├── 📜 start-backend.ps1                      # 🟢 Script backend
├── 📜 start-frontend.ps1                     # 🔵 Script frontend
└── 📜 start-all.ps1                          # 🟣 Script completo
```

---

## 🎯 Fluxo de Dados (MVC)

```
┌─────────────────────────────────────────────────────────────┐
│                         USUÁRIO                             │
│                     (Browser - Vue.js)                      │
└──────────────┬──────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────────┐
│                      VIEW (Components)                        │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Pages: Dashboard.vue, NotFound.vue                    │  │
│  │  Components: TopBar, Sidebar, MonitoringSection, etc. │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────┬───────────────────────────────────────────────┘
               │ eventos / dados para exibir
               ▼
┌──────────────────────────────────────────────────────────────┐
│                  CONTROLLER (Utils)                          │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  SystemController.js                                   │  │
│  │  - getCpuInfo()                                        │  │
│  │  - getMemoryInfo()                                     │  │
│  │  - getDiskInfo()                                       │  │
│  │  - getNetworkInfo()                                    │  │
│  │  - getProcessCount()                                   │  │
│  │  - getAllSystemData()                                  │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────┬───────────────────────────────────────────────┘
               │ fetch API calls
               ▼
┌──────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                         │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Endpoints (routers/system.py)                         │  │
│  │  GET /cpu                                              │  │
│  │  GET /memory                                           │  │
│  │  GET /disk                                             │  │
│  │  GET /network                                          │  │
│  │  GET /process_count                                    │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────┬───────────────────────────────────────────────┘
               │ chama serviços
               ▼
┌──────────────────────────────────────────────────────────────┐
│                SERVICE (services/monitor.py)                 │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  SystemMonitor                                         │  │
│  │  - get_cpu_info()        → psutil.cpu_percent()       │  │
│  │  - get_memory_info()     → psutil.virtual_memory()    │  │
│  │  - get_disk_info()       → psutil.disk_usage()        │  │
│  │  - get_network_info()    → psutil.net_io_counters()   │  │
│  │  - get_process_count()   → psutil.pids()              │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────┬───────────────────────────────────────────────┘
               │ retorna dados
               ▼
┌──────────────────────────────────────────────────────────────┐
│                    MODEL (Utils)                             │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  SystemModel.js                                        │  │
│  │  - Valida dados                                        │  │
│  │  - Calcula status (normal/warning/critical)           │  │
│  │  - Fornece getters para acesso aos dados              │  │
│  └────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────┘
```

---

## 🚀 Fluxo de Inicialização

```
1. Usuário executa: start-all.ps1
                │
                ├──► Abre janela 1: start-backend.ps1
                │         │
                │         ├──► Ativa venv
                │         ├──► Instala dependências (se necessário)
                │         └──► Executa: uvicorn app.main:app --reload
                │                       │
                │                       └──► Backend rodando em :8000
                │
                └──► Abre janela 2: start-frontend.ps1
                          │
                          ├──► Verifica node_modules
                          ├──► Instala dependências (se necessário)
                          └──► Executa: npm run dev (vite)
                                        │
                                        └──► Frontend rodando em :3000

2. Usuário acessa: http://localhost:3000
                │
                └──► Vite serve index.html
                          │
                          └──► Carrega resources/js/app.js
                                        │
                                        └──► Monta Vue App
                                                  │
                                                  └──► Router carrega Dashboard.vue
                                                            │
                                                            └──► MonitoringSection.vue
                                                                      │
                                                                      └──► SystemController.getAllSystemData()
                                                                                │
                                                                                └──► Fetch API calls para :8000
```

---


## 📊 Rotas e Fluxo Backend

### Hosts
- `POST /api/v1/hosts/registrar` — Registra host se não existir (retorna id_host existente ou novo)
- `POST /api/v1/hosts/` — Cria host e retorna todos os dados (HostResponse)

### Métricas
- `POST /api/v1/metricas/` — Enfileira métrica para gravação assíncrona (sem SELECT manual de host)
    - Validação de host é feita pelo banco (FK constraint)
    - Erros de integridade são logados pelo worker

### Worker
- `tasks.py` — Função assíncrona que grava métricas, com logging e rollback automático

### Schemas
- Uso de enums (TipoMetricaEnum, UnidadeEnum, etc) nos schemas e models

---

## 📊 Componentes e Suas Responsabilidades

| Componente              | Tipo       | Responsabilidade                           |
|-------------------------|------------|--------------------------------------------|
| `App.vue`               | Root       | Componente raiz, renderiza router-view     |
| `Dashboard.vue`         | Page       | Layout principal, gerencia seções          |
| `NotFound.vue`          | Page       | Página 404                                 |
| `TopBar.vue`            | Component  | Barra superior com logo e status           |
| `Sidebar.vue`           | Component  | Menu lateral de navegação                  |
| `MonitoringSection.vue` | Component  | Seção de monitoramento em tempo real       |
| `MetricCard.vue`        | Component  | Card reutilizável para exibir métrica      |
| `ReportsSection.vue`    | Component  | Seção de relatórios                        |
| `AlertsSection.vue`     | Component  | Seção de alertas do sistema                |
| `SettingsSection.vue`   | Component  | Seção de configurações                     |
| `SystemController.js`   | Controller | Comunicação com API, gerencia requisições  |
| `SystemModel.js`        | Model      | Representa dados, validação, lógica        |

---

## 🎨 Estrutura de Estilos

```
resources/css/app.css (Global)
    │
    ├── Reset CSS (* { margin: 0; padding: 0; })
    ├── Variáveis CSS (:root { --color-primary, etc. })
    ├── Estilos base (body, #app)
    ├── Classes utilitárias (.container, .card, .btn)
    ├── Animações (@keyframes fadeIn, spin)
    └── Scrollbar customizada (::-webkit-scrollbar)

Componentes .vue (Scoped)
    │
    ├── TopBar.vue         → <style scoped>
    ├── Sidebar.vue        → <style scoped>
    ├── MonitoringSection  → <style scoped>
    └── ...                → <style scoped>
```

---

## 🔌 Arquitetura de Comunicação

```
Frontend (Vue.js - Port 3000)
    │
    │ HTTP Requests
    ├── GET /cpu
    ├── GET /memory
    ├── GET /disk
    ├── GET /network
    └── GET /process_count
    │
    ▼
Vite Proxy (vite.config.js)
    │
    │ Proxy Rules
    └── proxy: { '/cpu': 'http://localhost:8000', ... }
    │
    ▼
Backend (FastAPI - Port 8000)
    │
    │ CORS Middleware
    ├── allow_origins: ["http://localhost:3000"]
    ├── allow_methods: ["*"]
    └── allow_headers: ["*"]
    │
    ▼
Routers (app/routers/system.py)
    │
    │ Routes
    ├── @router.get("/cpu")
    ├── @router.get("/memory")
    ├── @router.get("/disk")
    ├── @router.get("/network")
    └── @router.get("/process_count")
    │
    ▼
Services (app/services/monitor.py)
    │
    │ SystemMonitor Class
    └── psutil library
```

---

## 📦 Dependências e Suas Funções

### Frontend (package.json)

| Pacote                 | Versão  | Função                                    |
|------------------------|---------|-------------------------------------------|
| `vue`                  | 3.5.22  | Framework JavaScript reativo              |
| `vue-router`           | 4.4.5   | Sistema de rotas para SPA                 |
| `@vitejs/plugin-vue`   | 5.2.1   | Plugin Vite para suporte a Vue            |
| `vite`                 | 6.0.7   | Build tool e dev server                   |

### Backend (requirements.txt)

| Pacote     | Função                                           |
|------------|--------------------------------------------------|
| `FastAPI`  | Framework web para criar APIs REST               |
| `psutil`   | Biblioteca para monitoramento do sistema         |
| `uvicorn`  | Servidor ASGI para executar FastAPI              |

---

## 🎯 Padrões de Código

### Nomenclatura
- **Componentes**: PascalCase (`TopBar.vue`, `MetricCard.vue`)
- **Funções JS**: camelCase (`getCpuInfo()`, `getAllSystemData()`)
- **Variáveis CSS**: kebab-case (`--color-primary`, `--color-bg-dark`)
- **Classes CSS**: kebab-case (`.metric-card`, `.section-header`)

### Estrutura de Componente Vue
```vue
<template>
  <!-- HTML do componente -->
</template>

<script>
export default {
  name: 'ComponentName',
  props: { ... },
  data() { return { ... } },
  computed: { ... },
  methods: { ... },
  mounted() { ... }
}
</script>

<style scoped>
/* Estilos específicos do componente */
</style>
```

---

## ✅ Conformidade com Requisitos

| Requisito                              | Status | Observação                           |
|----------------------------------------|--------|--------------------------------------|
| Arquitetura MVC                        | ✅     | Implementada com clareza             |
| Apenas arquivos .vue                   | ✅     | Nenhum .html/.css para páginas       |
| Sem TypeScript                         | ✅     | JavaScript puro                      |
| CSS apenas para estilos padrão         | ✅     | app.css global, resto scoped         |
| Integração com backend FastAPI         | ✅     | SystemController + API endpoints     |
| Funcionalidades do original            | ✅     | Todas implementadas                  |
| Seguir exemplo de imagens              | ✅     | Estrutura similar ao exemplo         |

---

**Estrutura 100% completa e organizada! 🎉**
