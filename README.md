# InsightUtil

Plataforma **multi-tenant** de monitoramento de infraestrutura, topologia de rede e telemetria de hosts em tempo real, com instaladores nativos Windows (`.msi`), blindagem **OWASP Top 10**, conformidade **LGPD** e arquitetura pronta para nuvem.

---

## 1. Finalidade da Aplicação

O **InsightUtil** foi projetado para permitir que instituições de ensino, laboratórios de informática, equipes de TI e administradores de redes acompanhem, em tempo real e a partir de um painel único:

- **Saúde e desempenho de computadores/servidores (hosts)** via telemetria contínua (CPU, RAM, Disco, Processos e tráfego de rede Upload/Download em kbps);
- **Organização de dispositivos por salas/setores de rede** usando cálculo automático de **CIDR Block** (enquadramento automático por faixa IP);
- **Visualização estilo NOC (Mapa de Topologia)** dos enlaces ativos entre servidor central, setores e estações;
- **Detecção automática de anomalias e alertas**, com notificações em tempo real e limiares configuráveis;
- **Relatórios gerenciais filtráveis** (Infraestrutura, Análise de Rede e Setores) com exportação CSV e JSON;
- **Política de bloqueio de domínios** (global ou por setor) sincronizada automaticamente nos agentes;
- **Implantação simplificada via instaladores `.msi`**, permitindo que cada usuário crie sua conta administradora, gerencie sua equipe de sub-usuários e vincule agentes diretamente sob sua **tutela/organização**.

---

## 2. Arquitetura e Stack Tecnológica

```text
┌──────────────────────────────┐        HTTPS / WSS         ┌──────────────────────────────────┐
│  Dispositivos Monitorados    │ ─────────────────────────► │  InsightUtil Backend (FastAPI)   │
│  InsightUtil-Agente.msi      │   X-Agent-Key / Tutela     │  • API REST (/api/v1/*)          │
│  (psutil + websocket-client) │ ◄───────────────────────── │  • WebSocket (/ws/agente)        │
└──────────────────────────────┘   Blocklist DNS (30s)      │  • Motor de Alertas em Tempo Real│
                                                            │  • SPA Vue 3 Embutida (dist/)    │
┌──────────────────────────────┐        HTTPS (JWT +        │  • Middlewares OWASP + GZip      │
│  Navegador (Painel Web)      │        HttpOnly Refresh)   └───────────────┬──────────────────┘
│  Vue 3 + CSS3 Terminal Dark  │ ◄──────────────────────────────────────────┤
└──────────────────────────────┘                                            ▼
                                                            ┌──────────────────────────────────┐
                                                            │  PostgreSQL + TimescaleDB        │
                                                            │  • Hypertable de séries temporais│
                                                            │  • Isolamento Multi-Tenant       │
                                                            │  • Migrations Alembic (0001-0007)│
                                                            └──────────────────────────────────┘
```

| Camada | Tecnologias |
|---|---|
| **Backend** | Python 3.13, FastAPI (async), Uvicorn, SQLAlchemy 2.0 (`asyncpg`), Alembic (`psycopg2`), WebSockets nativos |
| **Banco de Dados** | PostgreSQL + TimescaleDB (fallback automático para PostgreSQL padrão em provedores gerenciados como Render) |
| **Frontend** | Vue 3 (Options API), Vue Router, Vite 7, CSS3 puro com Design System *Terminal Dark* e suporte a *Tema Claro* |
| **Agente & Desktop** | `psutil`, `websocket-client`, `py-cpuinfo`, `requests`, interface gráfica nativa `tkinter` |
| **Empacotamento Windows** | `cx_Freeze` + `python-msilib` gerando pacotes `.msi` oficiais com atalhos e `launch_on_finish` |

---

## 3. Funcionalidades por Módulo

### 3.1 Monitoramento de Agentes (`MonitoringSection.vue`)
- Visão geral dos hosts sob tutela da organização (`Online`, `Inativos`, `Offline`, `Total de Hosts`).
- Seleção de host com cartões detalhados de **CPU, Memória RAM, Disco, Processos**, inventário completo de hardware (SO, modelo de CPU/núcleos, RAM, armazenamento, MAC) e atribuição de setor.
- Botão rápido **Baixar Agente (.MSI)** direto no cabeçalho e auto-refresh sincronizado com as Configurações.

### 3.2 Mapa de Fluxo / Topologia NOC (`TopologySection.vue`)
- Visualização interativa em SVG com **Pan & Zoom**, layouts **Hierárquico** e **Radial NOC**, e animação de fluxo de pacotes proporcional ao tráfego.
- Recálculo dinâmico de cor, status e tráfego dos setores conforme o filtro ativo (hosts inativos/offline exibem enlaces em cinza tracejado sem métricas falsas de tráfego).
- Botões interativos no HUD inferior (**Setores**, **Online**, **Inativos**, **Offline** e **Limpar filtro**) sincronizados com os seletores do topo e painel lateral de inspeção.

### 3.3 Alertas e Central de Notificações (`TopBar.vue` + `AlertsSection.vue`)
- Motor automático (`app/services/alert_engine.py`) avalia cada lote de telemetria e abre, escala (`aviso` → `critico`) ou resolve alertas com histerese.
- Sino na barra superior com contador real de **alertas não lidos**, dropdown clicável que direciona para o alerta específico, botão **Marcar lidos** e **Ver todos os alertas**.
- Limiares de CPU e Memória configuráveis em tempo real (`GET/PUT /api/v1/alertas/limiares`).

### 3.4 Relatórios Gerenciais (`ReportsSection.vue` + `app/routers/relatorios.py`)
Todos os relatórios possuem filtro de periodicidade (`1h`, `6h`, `24h`, `7d`, `30d` e intervalo personalizado), filtro por setor e exportação em **CSV** (protegido contra *CSV Formula Injection*) e **JSON**:
1. **Relatório de Infraestrutura**: detalhamento de hosts, seleção livre de telemetrias (CPU, RAM, Disco, Processos, Download, Upload), filtro de dispositivos offline e ocorrências de alertas.
2. **Análise de Rede**: médias e picos de Download/Upload, detecção de quedas de rede via janela SQL `LAG()` com sensibilidade configurável e dispositivos offline com tempo sem resposta.
3. **Relatório de Setores**: consolidação por setor, ocupação frente à capacidade CIDR, ranking de setores com maior taxa de incidentes e mais dispositivos offline, além de telemetria agregada.

### 3.5 Configurações, Setores CIDR Block e Bloqueio de Domínios (`SettingsSection.vue`)
Organizado em 6 abas funcionais:
- **Geral & Monitoramento**: Auto-atualização, Tema Escuro/Claro imediato, Notificações, Intervalo de Polling, Limites de CPU/RAM sincronizados com o backend e teste de conexão da API.
- **Setores & CIDR Block**: cadastro opcional de faixa de rede por **IP base + quantidade de dispositivos** (ex.: `192.168.10.0` + `40` dispositivos → `192.168.10.0/26`, 62 hosts úteis) ou CIDR manual, prévia instantânea e enquadramento automático de hosts por IP (*Longest Prefix Match* + botão **Sincronizar IPs**).
- **Bloqueio de Domínios**: cadastro de domínios bloqueados (escopo **Global** ou **Por Setor**) sincronizados automaticamente pelos agentes a cada 30 segundos.
- **Instaladores (.MSI)**: download direto de `InsightUtil-Agente.msi` e `InsightUtil-Setup.msi`, checksum **SHA-256**, URL sugerida da instância e geração/rotação da **Chave de Vínculo da Organização**.
- **Usuários & Equipe**: criação e gestão de sub-usuários (`admin`, `analista`, `operador`) estritamente vinculados à organização do administrador.
- **Privacidade & LGPD**: transparência, portabilidade de dados (JSON), trilha de auditoria, encerramento de todas as sessões e anonimização de conta.

### 3.6 Módulo Oráculo — Gestor Global (`OracleSection.vue` + `app/routers/oraculo.py`)
- Exclusivo do perfil **`oraculo`** para acompanhamento global de todas as instâncias instaladas/conectadas durante a fase de pré-lançamento/validação.
- Exibe total de organizações, responsáveis, status de conexão em tempo real, hosts por instância e trilha global de auditoria.
- **Desativação imediata para lançamento oficial**: basta definir `ENABLE_ORACLE_MODE=false` no ambiente (ou remover `app/routers/oraculo.py`) para desabilitar completamente a visibilidade entre organizações em respeito estrito à privacidade dos usuários.

---

## 4. Módulo de Instaladores Windows (`.msi`)

O projeto inclui um pipeline nativo de empacotamento Windows que gera dois instaladores independentes em `installers/output/`:

| Instalador | Finalidade | Conteúdo Principal |
|---|---|---|
| **`InsightUtil-Setup.msi`** | Instalar uma **instância completa** do InsightUtil em qualquer PC/servidor Windows | `InsightUtil.exe` (Assistente gráfico de primeiro uso para configurar PostgreSQL, gerar chaves, rodar `alembic upgrade head` e criar o Admin), backend FastAPI + frontend Vue `dist/` embutido, agente local opcional e `InsightUtil-Agente.msi` embutido para redistribuição pelo painel. |
| **`InsightUtil-Agente.msi`** | Instalar **apenas o Agente** nos hosts Windows que serão monitorados | `InsightUtilAgente.exe` (configurador gráfico com URL da instância, Chave de Vínculo da Organização, teste de conexão, inicialização automática com o Windows em modo minimizado e monitor ao vivo da telemetria enviada). |

### Como conectar dispositivos sob sua tutela
1. Crie sua conta administradora na tela de login (**Criar Conta Admin**) ou instale sua instância via `InsightUtil-Setup.msi`.
2. Acesse **Configurações → Instaladores (.MSI)**, clique em **Gerar / Rotacionar Chave de Tutela** (formato `iu_...`) e baixe o **`InsightUtil-Agente.msi`**.
3. Instale o `InsightUtil-Agente.msi` nos computadores desejados, informe a URL da sua instância (ex.: URL do Render ou IP local) e cole sua **Chave de Vínculo**.
4. Os dispositivos se registram automaticamente via MAC address e passam a enviar telemetria em tempo real exclusivamente para a sua organização.

### Como gerar / regerar os pacotes `.msi`
```powershell
.\build-msi.ps1
```
O script compila o frontend (`npm run build`), gera o ícone `.ico`, constrói `InsightUtil-Agente.msi` e em seguida constrói `InsightUtil-Setup.msi` (embutindo o MSI do agente e os assets compilados).

> Documentação completa sobre o funcionamento interno e passo a passo de instalação para o usuário final: **[`docs/GUIA_INSTALADORES_MSI.md`](docs/GUIA_INSTALADORES_MSI.md)**.

---

## 5. Cibersegurança (OWASP Top 10) e Conformidade LGPD

### Proteções OWASP Implementadas
- **A01 — Broken Access Control**: isolamento multi-tenant rigoroso (`id_org`) em todos os CRUDs e endpoints (`hosts`, `setores`, `metricas`, `alertas`, `dominios`, `relatorios`, `usuarios`), prevenção de IDOR, verificação de vínculo `agent_key.id_host == metrica.id_host` no envio de métricas e bloqueio de escalonamento de privilégios para `oraculo`.
- **A02 — Cryptographic Failures**: senhas com hash `bcrypt` + política de senha forte (mín. 8 caracteres com letras e números); refresh tokens, `agent_keys` e `enrollment_keys` armazenados exclusivamente como hash **SHA-256**; cookies `HttpOnly`, `SameSite=Lax` e `Secure` automático em HTTPS.
- **A03 — Injection**: queries 100% parametrizadas via SQLAlchemy/PostgreSQL, validação estrita via Pydantic (IPv4/CIDR/Regex de domínio) e neutralização de **CSV Formula Injection** nas exportações de relatórios.
- **A04 & A07 — Insecure Design / Auth Failures**: `RateLimitMiddleware` deslizante por IP (proteção contra força bruta em `/auth/login`, `/auth/signup-instancia` e flood na API), `RequestSizeLimitMiddleware` (limite de 2 MB), rotação/revogação de refresh tokens e endpoint `/auth/logout-all`.
- **A05 — Security Misconfiguration**: `SecurityHeadersMiddleware` (`Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy` e `Strict-Transport-Security` em HTTPS), Swagger/ReDoc desabilitados em produção e tratador global de exceções sem vazamento de stack traces.
- **A08 — Software & Data Integrity**: publicação de checksums **SHA-256** para os instaladores `.msi` e autenticação obrigatória no handshake WebSocket antes de aceitar lotes de métricas.
- **A09 — Security Logging & Monitoring**: trilha de auditoria persistida (`logs_auditoria`) registrando logins, falhas de autenticação, cadastros, criação/alteração de sub-usuários, rotação de chaves, bloqueios de domínios, ações LGPD e consultas Oráculo.

### Conformidade LGPD (Lei nº 13.709/2018) e Marco Civil da Internet
- **Consentimento explícito e rastreável**: checkbox obrigatório no cadastro com registro de data/hora e versão dos termos (`consentimento_lgpd`, `consentimento_lgpd_em`, `versao_termos`).
- **Minimização de dados**: coleta estritamente limitada a telemetria técnica de hardware e rede (sem captura de tela, keylogger ou arquivos pessoais).
- **Direitos do Titular (Art. 18)**:
  - `GET /api/v1/lgpd/politica` — Transparência, bases legais, retenção e contato do DPO;
  - `GET /api/v1/lgpd/meus-dados` — Acesso e **Portabilidade em JSON**;
  - `DELETE /api/v1/lgpd/minha-conta` — **Eliminação/Anonimização irreversível** dos dados pessoais e revogação imediata de sessões;
  - Retenção mínima de 6 meses para logs de auditoria em conformidade com o Art. 15 do Marco Civil da Internet.

---

## 6. Deploy em Produção no Render

O projeto inclui o Blueprint **[`render.yaml`](render.yaml)** pronto para implantação automática:

1. Faça push do repositório para o GitHub/GitLab.
2. No painel do **Render**, escolha **New → Blueprint** e selecione este repositório.
3. O Render provisionará automaticamente o banco **PostgreSQL (`insightutil-db`)** e o serviço web **`insightutil`**, executando:
   - `pip install -r requirements.txt && npm ci && npm run build`
   - `preDeployCommand: alembic upgrade head`
   - `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`
4. A normalização automática de `DATABASE_URL` (`postgres://` → `postgresql+asyncpg://`) e o suporte a `RENDER_EXTERNAL_URL` no CORS já estão configurados.
5. **Antes do lançamento oficial público**, altere a variável `ENABLE_ORACLE_MODE` para `false` no painel do Render.

---

## 7. Execução Local (Desenvolvimento)

### Pré-requisitos
- Python 3.12+ (`venv` na raiz do projeto)
- Node.js 18+
- PostgreSQL 15+ (com TimescaleDB recomendado)

### Variáveis de ambiente (`.env`)
```env
ENV=development
DATABASE_URL=postgresql+asyncpg://postgres:senha@localhost:5432/insightutil
SECRET_KEY=<chave-hex-64-caracteres>
AGENT_BOOTSTRAP_KEY=<chave-bootstrap-agentes>
ADMIN_BOOTSTRAP_KEY=<chave-bootstrap-admin>
ALLOWED_ORIGINS=http://localhost:3000
ENABLE_ORACLE_MODE=true
METRICS_RETENTION_DAYS=90
AUDIT_RETENTION_DAYS=180
LGPD_DPO_EMAIL=privacidade@insightutil.local
```

### Inicialização rápida (Windows PowerShell)
```powershell
# Inicia Backend (com migrations automáticas), Frontend e Agente local
.\start-all.ps1

# Ou individualmente:
.\start-backend.ps1
.\start-frontend.ps1
.\start-agente.ps1

# Migrations manuais:
.\run_alembic.ps1
```

- **Painel Web (dev):** `http://localhost:3000`
- **API / SPA (produção/standalone):** `http://localhost:8000`
- **Documentação Swagger (apenas `ENV=development`):** `http://localhost:8000/docs`

---

## 8. Estrutura do Projeto

```text
INSIGHTUTIL/
├── alembic/                 # Migrations PostgreSQL/TimescaleDB (0001 → 0007)
├── app/
│   ├── core/                # Segurança JWT/bcrypt, middlewares OWASP, multi-tenant, runtime_paths
│   ├── crud/                # Acesso a dados isolado por organização + auditoria
│   ├── models/              # ORM SQLAlchemy (Organizacao, Usuario, Setor, Host, Metrica, Alerta, AuditLog...)
│   ├── routers/             # Endpoints REST/WS (hosts, setores, metricas, alertas, dominios, relatorios, usuarios, lgpd, downloads, oraculo)
│   ├── services/            # Banco async, WebSocketManager, motor de alertas, calculadora CIDR, agenteV0.2.py
│   └── main.py              # Entrypoint FastAPI + SPA dist/ + middlewares OWASP
├── packaging/               # Launchers GUI (server_launcher.py, agent_launcher.py) e scripts cx_Freeze MSI
├── installers/output/       # Binários gerados: InsightUtil-Setup.msi e InsightUtil-Agente.msi
├── resources/               # Frontend Vue 3 + CSS3 Terminal Dark / Light Theme
├── build-msi.ps1            # Gerador automatizado dos dois instaladores .msi
├── render.yaml              # Blueprint de deploy escalável no Render
└── start-*.ps1              # Scripts de inicialização local (com Ctrl+C integrado)
```
