# 🎉 Bem-vindo ao InsightUtil!

O **InsightUtil** é uma plataforma multi-tenant de monitoramento de infraestrutura, topologia de rede e governança de dispositivos em tempo real.

---

## 🚀 Começando em 3 Passos (Ambiente Local)

1. **Configure o `.env`** na raiz do projeto com `DATABASE_URL`, `SECRET_KEY` e `AGENT_BOOTSTRAP_KEY`.
2. **Execute o inicializador completo** no PowerShell:
   ```powershell
   .\start-all.ps1
   ```
3. **Acesse no navegador**:
   ```
   http://localhost:3000
   ```
   Na tela de login, crie sua organização na aba **Criar Conta Admin** (aceitando os termos LGPD) ou entre com uma conta existente.

> Se estiver usando os instaladores Windows prontos (`InsightUtil-Setup.msi` ou `InsightUtil-Agente.msi`), consulte o [Guia dos Instaladores MSI](./GUIA_INSTALADORES_MSI.md).

---

## 🧭 Navegação do Painel

No menu lateral (**Sidebar**), você encontra as seções principais:

- **📊 Monitoramento**: visão da frota de hosts com uso de CPU, RAM, Disco, Processos e Rede (download/upload), filtro por setor e histórico recente.
- **🕸️ Mapa de Fluxo**: topologia dinâmica (`Core -> Setores -> Hosts`) mostrando enlaces WebSocket ativos, carga e tráfego bidirecional.
- **📄 Relatórios**: análises de **Infraestrutura**, **Rede & Quedas** e **Setores** com filtros de período (`1h`, `6h`, `24h`, `7d`, `30d` ou personalizado).
- **⚠️ Alertas**: painel de incidentes gerados automaticamente pelo motor de alertas (CPU, RAM e Disco) com marcação de leitura integrada ao sino da barra superior.
- **⚙️ Configurações**:
  - Preferências locais (Auto Refresh, Intervalo, Tema Escuro/Claro, Limites de alerta, URL da API).
  - **Setores & Sub-redes CIDR** (com cálculo automático de máscara e associação de hosts por IP).
  - **Domínios Bloqueados** (regras aplicadas nos agentes).
  - **Usuários & Equipe** e **Chave de Vínculo de Agentes** (`enrollment_key`).
  - **Instaladores (.MSI)** com download direto e hash SHA-256.
  - **LGPD & Privacidade** (exportação de dados em JSON, auditoria e anonimização de conta).
- **👁️ Oráculo (Global)** *(quando habilitado)*: visão consolidada de todas as instâncias e organizações conectadas.

---

## 🎨 Indicadores de Status dos Hosts

| Indicador | Significado |
|---|---|
| 🟢 **Online** | Agente conectado via WebSocket (ou última coleta há menos de 15s) |
| 🟡 **Inativo (`warning`)** | Sem WebSocket ativo e última coleta entre 15s e 60s |
| 🔴 **Offline** | WebSocket desconectado ou sem telemetria há mais de 60s |
| ⚪ **Sem dados** | Host cadastrado ainda sem métricas recebidas |

### Faixas de Utilização de Recursos
- **< 50%**: Normal (verde)
- **50% – 75%**: Atenção (âmbar)
- **76% – 90%**: Alto (laranja)
- **> 90%**: Crítico (vermelho)

---

## 📚 Próximas Leituras

- [QUICKSTART.md](./QUICKSTART.md) — Instalação e execução passo a passo
- [SYSTEM_OVERVIEW.md](./SYSTEM_OVERVIEW.md) — Arquitetura completa e catálogo de endpoints
- [GUIA_INSTALADORES_MSI.md](./GUIA_INSTALADORES_MSI.md) — Instalação standalone e em estações Windows
- [TESTING.md](./TESTING.md) — Roteiro de testes e solução de problemas
