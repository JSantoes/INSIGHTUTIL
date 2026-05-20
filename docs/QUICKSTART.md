# Guia Rápido - InsightUtil

## 🚀 Início Rápido

### Passo 1: Iniciar o Backend

```powershell
# Terminal 1 - Backend
cd "C:\Users\iagom\Projetos VS Code\UnDF\INSIGHTUTIL"

# Ativar ambiente virtual Python
.\venv\Scripts\Activate.ps1

# Iniciar servidor FastAPI
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend rodando em: **http://localhost:8000**

### Passo 2: Iniciar o Frontend

```powershell
# Terminal 2 - Frontend
cd "C:\Users\iagom\Projetos VS Code\UnDF\INSIGHTUTIL"

# Iniciar servidor Vite
npm run dev
```

Frontend rodando em: **http://localhost:3000**

### Passo 3: Acessar a Aplicação

Abra o navegador e acesse: **http://localhost:3000**

### Passo 4: Aplicar Migrações do Banco de Dados

#### **Opção 1: Usar o Script (Recomendado para Developers)**

```powershell
# Terminal 3 - Executar migrações
.\run_alembic.ps1
```

Este script:
- ✅ Ativa o ambiente virtual automaticamente
- ✅ Verifica se o Alembic está instalado
- ✅ Aplica as migrações do banco de dados
- ✅ Fornece feedback visual com cores

#### **Opção 2: Comando Manual**

```powershell
# Terminal 3 - Aplicar migrações Alembic
.\venv\Scripts\Activate.ps1

# Aplicar migrações
alembic upgrade head
```

**Resultado esperado:**
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
✅ Migrações aplicadas com sucesso!
```

---

## 📁 Estrutura do Projeto (MVC)

```
resources/js/
├── Pages/           # VIEW - Páginas
│   ├── Dashboard.vue
│   └── NotFound.vue
│
├── Components/      # VIEW - Componentes reutilizáveis
│   ├── TopBar.vue
│   ├── Sidebar.vue
│   ├── MonitoringSection.vue
│   ├── MetricCard.vue
│   ├── ReportsSection.vue
│   ├── AlertsSection.vue
│   └── SettingsSection.vue
│
└── Utils/           # CONTROLLER + MODEL
    ├── SystemController.js  # Comunicação com API
    └── SystemModel.js       # Lógica de dados
```

---

## 🎯 Funcionalidades Principais

### 1. Monitoramento
- CPU (total e por core)
- Memória RAM
- Discos
- Rede
- Processos

### 2. Relatórios
- Geração de relatórios
- Histórico de análises

### 3. Alertas
- Alertas configuráveis
- Notificações em tempo real

### 4. Configurações
- Personalização de limites
- Intervalo de atualização
- URL da API

---

## 🔧 Comandos Úteis

### Frontend

```powershell
# Desenvolvimento
npm run dev

# Build para produção
npm run build

# Preview do build
npm run preview
```

### Backend

```powershell
# Executar servidor
python -m uvicorn app.main:app --reload

# Executar em modo debug
python -m uvicorn app.main:app --reload --log-level debug
```

---

## 🛠️ Solução de Problemas

### Erro de CORS
Se tiver problemas de CORS, verifique se o backend está configurado corretamente no `app/main.py`.

### Porta em uso
Se a porta 3000 ou 8000 estiver em uso:

```powershell
# Frontend - mudar porta
npm run dev -- --port 3001

# Backend - mudar porta
python -m uvicorn app.main:app --reload --port 8001
```

### Dependências não instaladas

```powershell
# Frontend
npm install

# Backend
pip install -r requirements.txt
```

### Problemas com Alembic

#### Erro: "No module named alembic"
O Alembic não está instalado no ambiente virtual.

**Solução:**
```powershell
pip install -r requirements.txt
```

#### Erro: "sqlalchemy.exc.DatabaseError"
Verifique se o banco de dados PostgreSQL está rodando e a conexão está configurada corretamente em `.env`.

**Verificar/Configurar variáveis de ambiente:**
```powershell
# Arquivo .env deve conter:
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost/insightutil
```

#### Erro: "No changes in schema detected"
Alembic não encontrou mudanças para gerar uma migração.

**Solução:**
```powershell
# Verifique se o arquivo de modelo foi alterado e salvo
# Depois execute:
alembic upgrade head
```

---

## 📝 Próximos Passos

1. ✅ Backend configurado
2. ✅ Frontend configurado
3. ✅ Arquitetura MVC implementada
4. ⬜ Adicionar autenticação (opcional)
5. ⬜ Adicionar gráficos históricos (opcional)
6. ⬜ Deploy em produção (opcional)

---

## 📚 Documentação Completa

Veja `README_FRONTEND.md` para documentação completa.

---

**Desenvolvido com Vue.js 3 + FastAPI**
