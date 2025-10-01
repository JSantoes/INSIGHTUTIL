# InsightUtil - Sistema de Monitoramento

Sistema de monitoramento de rede e recursos de sistema em tempo real, desenvolvido com Vue.js 3 e FastAPI.

## 📋 Arquitetura

O projeto segue a arquitetura **MVC (Model-View-Controller)**:

```
INSIGHTUTIL/
├── app/                          # Backend (FastAPI)
│   ├── main.py                   # Aplicação principal
│   ├── routers/                  # Rotas da API
│   │   └── system.py            # Endpoints do sistema
│   └── services/                 # Serviços/Lógica de negócio
│       └── monitor.py           # Monitoramento do sistema
│
├── resources/                    # Frontend (Vue.js)
│   ├── css/                     # Estilos globais
│   │   └── app.css              # CSS principal do projeto
│   │
│   └── js/                      # JavaScript/Vue
│       ├── app.js               # Ponto de entrada
│       ├── router.js            # Configuração de rotas
│       │
│       ├── Components/          # VIEW - Componentes Vue
│       │   ├── App.vue
│       │   ├── TopBar.vue
│       │   ├── Sidebar.vue
│       │   ├── MonitoringSection.vue
│       │   ├── MetricCard.vue
│       │   ├── ReportsSection.vue
│       │   ├── AlertsSection.vue
│       │   └── SettingsSection.vue
│       │
│       ├── Pages/               # VIEW - Páginas
│       │   ├── Dashboard.vue
│       │   └── NotFound.vue
│       │
│       └── Utils/               # CONTROLLER & MODEL
│           ├── SystemController.js  # CONTROLLER
│           └── SystemModel.js       # MODEL
│
├── index.html                   # HTML principal
├── vite.config.js              # Configuração do Vite
├── package.json                # Dependências Node
└── requirements.txt            # Dependências Python
```

## 🚀 Tecnologias

### Frontend
- **Vue.js 3** - Framework JavaScript progressivo
- **Vue Router** - Gerenciamento de rotas
- **Vite** - Build tool e dev server
- **CSS3** - Estilização (sem frameworks CSS externos)

### Backend
- **Python 3.8+**
- **FastAPI** - Framework web moderno para APIs
- **psutil** - Monitoramento de sistema
- **uvicorn** - Servidor ASGI

## 📦 Instalação

### 1. Configurar o Backend (Python)

```powershell
# Navegar até o diretório do projeto
cd C:\Users\iagom\Projetos VS Code\UnDF\INSIGHTUTIL

# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
.\venv\Scripts\Activate.ps1

# Instalar dependências
pip install -r requirements.txt
```

### 2. Configurar o Frontend (Node.js)

```powershell
# Instalar dependências do Node
npm install
```

## ▶️ Executando o Projeto

### Iniciar o Backend

```powershell
# Com o ambiente virtual ativado
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

O backend estará disponível em: `http://localhost:8000`

### Iniciar o Frontend

Em outro terminal:

```powershell
# No diretório do projeto
npm run dev
```

O frontend estará disponível em: `http://localhost:3000`

## 🎯 Funcionalidades

### 1. **Monitoramento em Tempo Real**
- Uso de CPU (total e por core)
- Uso de Memória RAM
- Espaço em disco
- Estatísticas de rede
- Contagem de processos
- Atualização automática configurável

### 2. **Relatórios**
- Geração de relatórios do sistema
- Histórico de análises
- Visualização de métricas passadas

### 3. **Alertas**
- Notificações de uso crítico de recursos
- Alertas configuráveis
- Gerenciamento de alertas

### 4. **Configurações**
- Intervalo de atualização personalizável
- Limites de alerta configuráveis
- URL da API configurável
- Tema escuro/claro

## 🔌 API Endpoints

| Método | Endpoint         | Descrição                    |
|--------|------------------|------------------------------|
| GET    | `/cpu`           | Informações de CPU           |
| GET    | `/memory`        | Informações de memória       |
| GET    | `/disk`          | Informações de disco         |
| GET    | `/network`       | Estatísticas de rede         |
| GET    | `/process_count` | Contagem de processos        |

## 🏗️ Arquitetura MVC

### Model (`SystemModel.js`)
Representa os dados do sistema e fornece métodos para manipulação:
- Getters para acesso aos dados
- Validação de dados
- Métodos de atualização

### View (Componentes `.vue`)
Interface do usuário:
- Componentes reutilizáveis
- Páginas organizadas
- Estilização modular

### Controller (`SystemController.js`)
Intermediário entre View e Model:
- Comunicação com a API
- Gerenciamento de estado
- Tratamento de erros

## 🎨 Personalização

### Cores do Tema

Edite `resources/css/app.css` para personalizar as cores:

```css
:root {
  --color-primary: #3b82f6;
  --color-secondary: #8b5cf6;
  --color-success: #10b981;
  --color-warning: #f59e0b;
  --color-danger: #ef4444;
  --color-bg-dark: #0f172a;
  --color-bg-card: #1e293b;
  --color-bg-hover: #334155;
  --color-text-primary: #f8fafc;
  --color-text-secondary: #94a3b8;
  --color-border: #334155;
}
```

## 📝 Desenvolvimento

### Adicionar Novos Componentes

1. Criar arquivo `.vue` em `resources/js/Components/`
2. Importar no componente pai
3. Registrar no `components` do Vue

### Adicionar Novas Rotas

1. Criar página em `resources/js/Pages/`
2. Adicionar rota em `resources/js/router.js`

### Adicionar Novos Endpoints da API

1. Adicionar função no `SystemMonitor` (`app/services/monitor.py`)
2. Criar endpoint em `app/routers/system.py`
3. Adicionar método no `SystemController.js`

## 🔧 Build para Produção

```powershell
# Build do frontend
npm run build

# Os arquivos estarão em dist/
```

## 📄 Licença

ISC

## 👥 Autor

JSantoes

---

**Nota**: Este projeto foi desenvolvido seguindo a arquitetura MVC com Vue.js, sem uso de TypeScript, conforme especificado.
