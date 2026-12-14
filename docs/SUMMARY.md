# 📋 Resumo Executivo — InsightUtil (v1.0.0)

## 🎯 Visão Geral

O **InsightUtil** é uma plataforma completa e multi-tenant para monitoramento de infraestrutura, topologia de rede e governança de dispositivos em tempo real, composta por:

- **Backend**: FastAPI assíncrono + SQLAlchemy 2.0 (`asyncpg`) + PostgreSQL / **TimescaleDB** + Alembic
- **Frontend**: SPA em Vue.js 3 + Vue Router 4 + Vite 7 + CSS3 nativo (arquitetura MVC sem TypeScript)
- **Agente de Telemetria**: Cliente Python (`agenteV0.2.py`) com identificação por MAC address, streaming WebSocket em lote e sincronização de bloqueio de domínios
- **Distribuição**: Scripts locais (`.ps1`), Blueprint Cloud ([`render.yaml`](../render.yaml)) e Instaladores Windows (`.msi`)

---

## ✅ Funcionalidades Implementadas

| Módulo | Status | Detalhes Principais |
|---|---|---|
| **Multi-Tenancy & RBAC** | ✅ | Organizações isoladas (`id_org`), papéis `admin`, `analista`, `operador` e modo pré-lançamento `oraculo` (`ENABLE_ORACLE_MODE`). |
| **Autenticação & Segurança OWASP** | ✅ | JWT em memória + Refresh Token em cookie `HttpOnly` com rotação, `X-Agent-Key` e `enrollment_key` com hash SHA-256, `RateLimitMiddleware`, `SecurityHeadersMiddleware` e `RequestSizeLimitMiddleware`. |
| **Telemetria em Tempo Real** | ✅ | WebSocket `/ws/agente` com autenticação no primeiro frame, envio de `MetricaBatch` a cada 2s e `WebSocketManager` com snapshot instantâneo. |
| **Banco Temporal (TimescaleDB)** | ✅ | Hypertable `metricas` particionada por `data_coleta` e consultas agregadas via `time_bucket`. |
| **Setores com CIDR** | ✅ | Cálculo automático de sub-rede IPv4, sincronização de hosts por IP (*Longest Prefix Match*) e proteção contra inativação de setor ocupado (`409`). |
| **Mapa de Fluxo (Topologia)** | ✅ | Grafo `Core -> Setores -> Hosts` em tempo real com estado de enlaces WebSocket e tráfego agregado. |
| **Motor Automático de Alertas** | ✅ | Avaliação contínua de CPU, RAM e Disco com escalonamento `aviso`/`critico` e resolução automática por histerese, mais controle de leitura por usuário. |
| **Bloqueio de Domínios** | ✅ | Regras globais da organização ou por setor sincronizadas pelo agente no arquivo `hosts` do sistema a cada 30s. |
| **Relatórios Analíticos** | ✅ | Relatórios de Infraestrutura, Rede & Quedas e Setores com filtros por período e setor. |
| **Conformidade LGPD & Auditoria** | ✅ | Política pública, registro de consentimento, exportação/portabilidade JSON (`/meus-dados`), trilha `logs_auditoria` e anonimização (`/minha-conta`). |
| **Instaladores Windows (.MSI)** | ✅ | `InsightUtil-Setup.msi` (instância completa com assistente GUI) e `InsightUtil-Agente.msi` (agente leve com autostart) + verificação SHA-256. |

---

## 🚀 Como Executar Rapidamente

```powershell
# Subir Backend + Frontend + Agente local
.\start-all.ps1
```

Acesse: **`http://localhost:3000`** (ou `http://localhost:8000/docs` para explorar a API OpenAPI em desenvolvimento).

---

## 📚 Índice da Documentação (`docs/`)

| Documento | Conteúdo |
|---|---|
| [WELCOME.md](./WELCOME.md) | Apresentação e guia de navegação |
| [QUICKSTART.md](./QUICKSTART.md) | Passo a passo de configuração e execução |
| [SYSTEM_OVERVIEW.md](./SYSTEM_OVERVIEW.md) | Arquitetura, catálogo completo de endpoints e variáveis de ambiente |
| [BACKEND_OVERVIEW.md](./BACKEND_OVERVIEW.md) | Detalhes internos do backend FastAPI, middlewares e serviços |
| [README_FRONTEND.md](./README_FRONTEND.md) | Arquitetura MVC do frontend Vue 3, páginas e componentes |
| [STRUCTURE.md](./STRUCTURE.md) | Árvore de arquivos e fluxos de dados |
| [ALEMBIC_GUIDE.md](./ALEMBIC_GUIDE.md) | Guia de migrações de banco de dados com Alembic e TimescaleDB |
| [SIC.md](./SIC.md) | Referência prática de payloads REST e WebSocket |
| [TESTING.md](./TESTING.md) | Roteiro de testes e troubleshooting |
| [GUIA_INSTALADORES_MSI.md](./GUIA_INSTALADORES_MSI.md) | Arquitetura e uso de `InsightUtil-Setup.msi` e `InsightUtil-Agente.msi` |
| [WEBSOCKETS-UPDATE.md](./WEBSOCKETS-UPDATE.md) | Histórico técnico da adoção de WebSockets em lote |
