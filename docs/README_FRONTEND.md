# 💻 Frontend — Documentação Técnica (InsightUtil)

O frontend do **InsightUtil** é uma Single Page Application (SPA) desenvolvida com **Vue.js 3**, **Vue Router 4**, **Vite 7** e **CSS3 nativo** (sem TypeScript e sem frameworks CSS externos), organizada sob o padrão arquitetural **MVC (Model-View-Controller)**.

---

## 1. Estrutura do Frontend (`resources/`)

```
resources/
├── css/
│   ├── tokens.css                  # Design tokens (paleta escura/clara, cores de status, tipografia)
│   └── app.css                     # Estilos globais, utilitários e variáveis de tema
│
└── js/
    ├── app.js                      # Ponto de entrada Vue + aplicação inicial do tema
    ├── router.js                   # Rotas (/login, /, /:pathMatch(.*)*) + navigation guard JWT
    │
    ├── Pages/                      # VIEW - Páginas
    │   ├── Login.vue               # Login e auto-cadastro de nova Organização (com aceite LGPD)
    │   ├── Dashboard.vue           # Shell principal (TopBar + Sidebar + seção ativa + modal LGPD)
    │   └── NotFound.vue            # Página 404
    │
    ├── Components/                 # VIEW - Seções e Componentes
    │   ├── App.vue                 # Componente raiz (<router-view />)
    │   ├── TopBar.vue              # Barra superior, sino de alertas em tempo real, menu do usuário e logout
    │   ├── Sidebar.vue             # Navegação lateral, metadados de polling/perfil e aba Oráculo condicional
    │   ├── MonitoringSection.vue   # Monitoramento em tempo real de hosts, filtros por setor e associação
    │   ├── MetricCard.vue          # Card reutilizável de métrica
    │   ├── TopologySection.vue     # Mapa de Fluxo interativo (Core -> Setores -> Hosts)
    │   ├── ReportsSection.vue      # Relatórios (Infraestrutura, Rede/Quedas e Setores) + exportação
    │   ├── AlertsSection.vue       # Gestão de alertas ativos/resolvidos/ignorados e filtros
    │   ├── SettingsSection.vue     # Preferências, Setores (CIDR), Domínios Bloqueados, Equipe, Instaladores MSI e LGPD
    │   └── OracleSection.vue       # Painel global de instâncias (exibido apenas para papel 'oraculo')
    │
    └── Utils/                      # CONTROLLER, MODEL & STORES
        ├── auth.js                 # Gerenciamento de JWT em memória, refresh cookie HttpOnly e apiFetch()
        ├── settingsStore.js        # Persistência reativa de preferências em localStorage + troca de tema
        ├── SystemController.js     # Comunicação REST centralizada com o backend
        └── SystemModel.js          # Estado dos hosts, getters, faixas de utilização e formatação
```

---

## 2. Arquitetura MVC e Fluxo de Dados

1. **Auth & Sessão (`resources/js/Utils/auth.js`)**:
   - Mantém o `accessToken` JWT apenas em memória (proteção contra XSS).
   - Restaura sessões automaticamente ao recarregar a página via `restoreSession()` usando o cookie `HttpOnly` `refresh_token` (`POST /auth/refresh`), com deduplicação de chamadas concorrentes.
   - `apiFetch()` injeta `Authorization: Bearer <token>` e renova o token automaticamente se receber `401`.
2. **Controller (`resources/js/Utils/SystemController.js`)**:
   - Centraliza todas as chamadas à API (`/api/v1/hosts`, `/api/v1/metricas`, `/api/v1/setores`, `/api/v1/alertas`, `/api/v1/dominios-bloqueados`, `/api/v1/relatorios`, `/api/v1/usuarios`, `/api/v1/downloads`, `/api/v1/lgpd`, `/api/v1/oraculo`).
   - Suporta URL relativa em desenvolvimento (via proxy do Vite) e em produção (servido pelo próprio FastAPI), além de URL customizada configurável em *Configurações*.
3. **Model (`resources/js/Utils/SystemModel.js`)**:
   - Armazena a lista de hosts com suas métricas mais recentes e status (`online`, `warning`, `offline`, `sem_dados`).
   - Fornece helpers de cor e severidade (`getStatusColor`, `getUtilizationColor`, `getUtilizationLevel`, `formatBandwidth`).
4. **Views (`Pages/` e `Components/`)**:
   - `Dashboard.vue` gerencia a seção ativa (`monitoring`, `topology`, `reports`, `alerts`, `settings`, `oracle`) e o ciclo de auto-atualização baseado em `settingsStore.js`.

---

## 3. Funcionalidades das Seções

- **Monitoramento (`MonitoringSection.vue`)**: cards de resumo da frota, filtro por setor, grade de hosts com CPU, RAM, Disco, Processos e Rede, histórico recente e vinculação rápida de setor.
- **Mapa de Fluxo (`TopologySection.vue`)**: visualização topológica `Core -> Setores -> Hosts` alimentada por `GET /api/v1/hosts/topologia`, mostrando enlaces WebSocket ativos, carga principal e tráfego bidirecional (download/upload kbps).
- **Relatórios (`ReportsSection.vue`)**: três visões analíticas conectadas ao backend:
  - *Infraestrutura*: estatísticas (média, pico, mínimo, amostras) por host e alertas no período.
  - *Rede & Quedas*: consumo de banda, detecção de quedas e dispositivos offline.
  - *Setores*: comparativo por setor com taxa de incidentes por host.
- **Alertas (`AlertsSection.vue`)**: listagem filtrável por status/nível/host/setor, alteração de status (`resolvido`, `ignorado`, `ativo`) e marcação de leitura integrada ao sino da `TopBar.vue`.
- **Configurações (`SettingsSection.vue`)**:
  - Preferências locais (Auto Refresh, Intervalo em ms, Tema Escuro/Claro, Limites de CPU/Memória sincronizados com `/api/v1/alertas/limiares`, URL da API).
  - Gestão de **Setores** com calculadora automática de faixa **CIDR** e sincronização de hosts por IP.
  - Gestão de **Domínios Bloqueados** (global da organização ou por setor).
  - Gestão de **Usuários & Equipe** (para Admins) e rotação da **Chave de Vínculo de Agentes** (`enrollment_key`).
  - Central de **Instaladores (.MSI)** com cópia de URL, chave de vínculo, download e hash SHA-256.
  - Painel **LGPD & Privacidade** (exportação JSON dos dados, trilha de auditoria e exclusão/anonimização de conta).
- **Oráculo (`OracleSection.vue`)**: exibido apenas quando `ENABLE_ORACLE_MODE=true` e o usuário possui papel `oraculo`, listando todas as organizações/instâncias e hosts conectados globalmente.

---

## 4. Proxy Vite e Build de Produção

Em `vite.config.js`:
- Porta padrão do servidor de desenvolvimento: `3000` (configurável via `FRONTEND_PORT` no `.env`).
- Proxy automático de `/api` e `/auth` para o backend (`http://127.0.0.1:8000` ou `DEV_HOST_IP:API_PORT`).
- Build de produção (`npm run build`): gera os arquivos estáticos em `dist/`, servidos diretamente pelo FastAPI em `app/main.py` tanto no Render quanto no `InsightUtil-Setup.msi`.

```powershell
# Desenvolvimento
npm install
npm run dev

# Build de produção (gera dist/)
npm run build
```
