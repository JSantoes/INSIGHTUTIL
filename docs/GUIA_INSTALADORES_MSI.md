# Guia Completo dos Instaladores Windows (.MSI) — InsightUtil

Este documento explica minuciosamente a arquitetura interna, o funcionamento e o passo a passo de instalação e operação dos dois pacotes Windows Installer (`.msi`) do **InsightUtil**:

1. **`InsightUtil-Setup.msi`** — Instalador completo de uma **nova instância** (Servidor FastAPI + Painel Web Vue 3 + Assistente de Primeiro Uso + Migrations Alembic + Agente local opcional + redistribuidor embutido do MSI do Agente).
2. **`InsightUtil-Agente.msi`** — Instalador leve do **Agente de Telemetria** para instalar nos computadores Windows que serão monitorados e vinculá-los em tempo real à tutela de um administrador/organização.

---

## 1. Qual Instalador Utilizar?

| Cenário do Usuário Final | Pacote Recomendado | Requisitos na Máquina |
|---|---|---|
| **Cenário A (Nuvem / Render ou servidor central já existente):** o usuário criou sua conta Admin no painel web e deseja monitorar seus PCs/notebooks/laboratórios | **`InsightUtil-Agente.msi`** nos dispositivos monitorados | Windows 10/11 (64-bit) com acesso HTTP/HTTPS à URL da instância. **Não precisa de Python, Node.js nem PostgreSQL.** |
| **Cenário B (Instância própria local / on-premise):** o usuário deseja hospedar sua própria instância independente do InsightUtil em um servidor ou PC Windows da sua rede | **`InsightUtil-Setup.msi`** no servidor + **`InsightUtil-Agente.msi`** nas demais estações | Windows 10/11 ou Windows Server (64-bit) + acesso a um banco **PostgreSQL** (local ou remoto). **Não precisa de Python nem Node.js.** |

---

## 2. Arquitetura Interna e Funcionamento dos MSIs

Ambos os pacotes são gerados em formato padrão **Windows Installer (OLE/MSI)** via `cx_Freeze` + `python-msilib`, empacotando um runtime Python 3.13 isolado com todas as bibliotecas necessárias, ícone dedicado (`insightutil.ico`), atalhos na **Área de Trabalho** e no **Menu Iniciar**, opção de abertura imediata ao concluir (`launch_on_finish`) e suporte a atualizações limpas via `UpgradeCode`.

### 2.1 Instalação sem Privilégios de Administrador (Per-User) e Separação de Dados

Para evitar falhas de permissão (UAC) em redes corporativas ou laboratórios, ambos os MSIs instalam por padrão no perfil do usuário atual (`all_users=False`):

| Componente | Pasta dos Binários (Somente Leitura) | Pasta de Dados & Configurações (Gravável) |
|---|---|---|
| **InsightUtil (Instância)** | `%LOCALAPPDATA%\Programs\InsightUtil\` | `%LOCALAPPDATA%\InsightUtil\.env` |
| **InsightUtil Agente** | `%LOCALAPPDATA%\Programs\InsightUtil Agente\` | `%LOCALAPPDATA%\InsightUtilAgente\` (`agente_settings.json` e `agente_config.json`) |

A resolução de caminhos é controlada por `app/core/runtime_paths.py`, que detecta automaticamente quando a aplicação está rodando congelada (`sys.frozen == True`) e redireciona a leitura/escrita de `.env`, caches e credenciais para `%LOCALAPPDATA%`.

---

### 2.2 Como Funciona o `InsightUtil-Setup.msi` (Instância Completa)

**Identificadores do Pacote:**
- **Arquivo:** `InsightUtil-Setup.msi` (~36,9 MB)
- **Executável principal:** `InsightUtil.exe` (`packaging/server_launcher.py`)
- **UpgradeCode:** `{7B2D91E4-3C8A-4D62-B845-1F7E9A2C0001}`

**Conteúdo embutido no pacote:**
- `InsightUtil.exe` + runtime Python 3.13 + FastAPI, Uvicorn, SQLAlchemy, `asyncpg`, `psycopg2`, Alembic, `bcrypt`, `python-jose`, `psutil`, `tkinter`;
- `dist/` — Build compilado de produção do frontend Vue 3 (HTML, CSS e JS minificados), servido diretamente pelo FastAPI (sem necessidade de Node.js ou Vite);
- `alembic.ini` + `alembic/versions/` — Todas as migrations do banco (`0001` até `0007`);
- `app/services/agenteV0.2.py` — Agente local opcional integrado;
- `installers/InsightUtil-Agente.msi` — O instalador do Agente já embutido para que a nova instância consiga oferecer download direto pela própria interface web desde o primeiro minuto.

**Ciclo de execução ao abrir o `InsightUtil.exe`:**
1. **Verificação inicial:** verifica se `%LOCALAPPDATA%\InsightUtil\.env` existe com `DATABASE_URL` e `SECRET_KEY`.
2. **Assistente de Primeiro Uso (se não configurado ou ao clicar em *Reconfigurar Banco / Admin*):**
   - **Passo 1 — PostgreSQL:** solicita Host, Porta (`5432`), Banco (`insightutil`), Usuário e Senha, com botão **Testar Conexão PostgreSQL** (executa `SELECT version()` real via `psycopg2`).
   - **Passo 2 — Instância e Segurança:** define Porta HTTP (padrão `8000`) e gera automaticamente chaves criptográficas fortes (`SECRET_KEY`, `AGENT_BOOTSTRAP_KEY`, `ADMIN_BOOTSTRAP_KEY`).
   - **Passo 3 — Conta Admin Inicial:** solicita Nome, E-mail e Senha (mín. 8 caracteres).
   - **Aplicação automática:** grava o `.env`, executa `alembic upgrade head` programaticamente (criando tabelas, índices e organização), cria a organização da instância (`origem_instalacao = 'msi-setup'`), vincula o usuário Admin com consentimento LGPD registrado e salva o hash SHA-256 da chave de vínculo.
3. **Painel de Controle da Instância:**
   - Inicia o servidor Uvicorn (`0.0.0.0:<porta>`) em background servindo a API (`/api/v1/*`, `/auth/*`), WebSockets (`/ws/agente`), Downloads MSI (`/api/v1/downloads/*`) e o frontend Vue (`dist/`);
   - Monitora `GET /api/v1/health` e, ao receber `200 OK`, abre automaticamente o navegador em `http://localhost:<porta>`;
   - Exibe a **URL na Rede LAN** (ex.: `http://192.168.10.5:8000`) e o botão **Copiar Chave Agentes** para conectar outras máquinas;
   - Oferece a opção **Monitorar este computador automaticamente**, iniciando o agente local integrado na mesma janela;
   - Ao fechar a janela, encerra de forma limpa o agente local e o servidor Uvicorn.

---

### 2.3 Como Funciona o `InsightUtil-Agente.msi` (Dispositivos Monitorados)

**Identificadores do Pacote:**
- **Arquivo:** `InsightUtil-Agente.msi` (~13,2 MB)
- **Executável principal:** `InsightUtilAgente.exe` (`packaging/agent_launcher.py`)
- **UpgradeCode:** `{7B2D91E4-3C8A-4D62-B845-1F7E9A2C0002}`

**Conteúdo embutido no pacote:**
- `InsightUtilAgente.exe` + runtime Python 3.13 mínimo (`psutil`, `requests`, `websocket-client`, `py-cpuinfo`, `python-dotenv`, `tkinter`), sem dependências pesadas de servidor ou banco;
- `app/services/agenteV0.2.py` — Motor de coleta de telemetria e bloqueio de domínios.

**Fluxo de autenticação, tutela e telemetria:**
1. **Configuração:** o usuário informa a **URL da Instância** (ex.: `https://insightutil.onrender.com` ou `http://192.168.10.5:8000`) e a **Chave de Vínculo da Organização** (`iu_...`, gerada pelo administrador no painel). As preferências são salvas em `%LOCALAPPDATA%\InsightUtilAgente\agente_settings.json`.
2. **Descoberta de identidade (MAC Address):** o agente inspeciona as interfaces físicas reais (ignorando adaptadores virtuais como Docker/VMware/VirtualBox) para identificar unicamente o dispositivo.
3. **Registro e Vínculo à Tutela (`POST /api/v1/hosts/registrar`):** envia o cabeçalho `X-Admin-Bootstrap-Key` com a chave da organização. O backend calcula o hash **SHA-256** da chave, identifica a `Organizacao` correspondente, associa o host (`id_org`) sob tutela daquela organização e, se houver um setor com **CIDR Block** compatível com o IP do host, enquadra o dispositivo automaticamente no setor!
4. **Emissão de credencial individual (`POST /auth/agent-key`):** gera uma `X-Agent-Key` exclusiva para aquele `id_host` (salva localmente em `agente_config.json` e apenas como hash SHA-256 no banco).
5. **Streaming em tempo real (`WS /ws/agente?id_host=X`):** autentica o túnel WebSocket com `x_agent_key` e transmite lotes a cada **2 segundos** contendo:
   - `cpu_uso` (%)
   - `ram_uso` (%)
   - `disco_uso` (%)
   - `processos_total` (quantidade)
   - `rede_download` e `rede_upload` (kbps calculados por delta de bytes)
   - Reconexão automática com *exponential backoff* (1s até 30s) em caso de queda de rede.
6. **Bloqueio de domínios (a cada 30 segundos):** consulta `GET /api/v1/dominios-bloqueados/agente/ativos` autenticado via `X-Agent-Key` e sincroniza o bloco gerenciado no arquivo `hosts` do Windows (quando executado com permissão administrativa).
7. **Inicialização automática com o Windows:** ao marcar a opção na interface do agente, grava a entrada `InsightUtilAgente` em `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` com o parâmetro `--minimized`, conectando automaticamente ao ligar o computador sem incomodar o usuário.

---

## 3. Passo a Passo para o Usuário Final

### 3.1 Cenário A — Instalar apenas o Agente e vincular à sua conta/instância

1. **Crie ou acesse sua conta Admin** no painel web da instância (ex.: `https://sua-instancia.onrender.com` ou `http://localhost:8000`).
   - Para novos usuários: clique na aba **Criar Conta Admin**, preencha o nome da organização, seus dados, senha forte (mín. 8 caracteres com letras e números), aceite a Política de Privacidade (LGPD) e conclua o cadastro.
2. **Obtenha sua Chave de Vínculo e baixe o MSI do Agente:**
   - Acesse **Configurações → Instaladores (.MSI)** (ou clique em **Baixar Agente (.MSI)** no topo da tela *Monitoramento de Agentes*).
   - Clique em **Copiar URL** para copiar o endereço da sua instância.
   - Clique em **Gerar / Rotacionar Chave de Tutela** (se ainda não tiver copiado a chave inicial) e clique em **Copiar Chave**.
   - Clique em **Baixar InsightUtil-Agente.msi**.
   - *(Opcional — Verificação de integridade OWASP)*: compare o hash **SHA-256** exibido no card com o comando no PowerShell:
     ```powershell
     Get-FileHash .\InsightUtil-Agente.msi -Algorithm SHA256
     ```
3. **Instale no dispositivo Windows que deseja monitorar:**
   - Dê duplo clique em **`InsightUtil-Agente.msi`**.
   - Caso o Windows Defender SmartScreen exiba aviso de aplicativo não assinado digitalmente, clique em **Mais informações → Executar assim mesmo**.
   - Clique em **Avançar (Next)** → **Instalar (Install)** → **Concluir (Finish)**.
4. **Conecte o dispositivo à sua tutela:**
   - O **InsightUtil Agente** abrirá automaticamente (ou abra pelo ícone na Área de Trabalho / Menu Iniciar).
   - Cole a **URL da Instância** e a **Chave de Vínculo da Organização**.
   - Clique em **Testar Conexão** para confirmar que o servidor está acessível (`Conexão OK`).
   - Marque **Iniciar automaticamente com o Windows (minimizado)** se desejar monitoramento contínuo.
   - Clique em **Salvar e Conectar**.
5. **Confirme no painel web:** em poucos segundos o status mudará para **`● Conectado à Instância (Host #X)`** exibindo CPU, RAM, Disco e Rede ao vivo, e o host aparecerá automaticamente em **Monitoramento** e no **Mapa de Fluxo (Topologia)** da sua conta.

---

### 3.2 Cenário B — Instalar uma Instância Completa Própria (`InsightUtil-Setup.msi`)

1. **Pré-requisito:** tenha um servidor **PostgreSQL** acessível (instalado na mesma máquina ou em outro servidor da rede) e um banco criado (ex.: `insightutil`).
2. **Baixe o instalador:** em uma instância existente acesse **Configurações → Instaladores (.MSI) → Baixar InsightUtil-Setup.msi**, ou utilize o arquivo gerado em `installers\output\InsightUtil-Setup.msi`.
3. **Execute o instalador:** dê duplo clique em **`InsightUtil-Setup.msi`** e conclua o assistente do Windows Installer (**Next → Install → Finish**).
4. **Conclua o Assistente de Primeiro Uso (abre automaticamente):**
   - Preencha os dados do **PostgreSQL** e clique em **Testar Conexão PostgreSQL**.
   - Confirme a **Porta HTTP** (padrão `8000`) e a **Chave Bootstrap Agentes**.
   - Preencha **Nome, E-mail e Senha** da sua conta Admin inicial.
   - Clique em **Aplicar Migrations, Criar Admin e Iniciar Instância**.
5. **Use a instância:**
   - O assistente executará as migrations, criará a conta Admin, iniciará o servidor e abrirá o navegador automaticamente em `http://localhost:8000`.
   - Faça login com o e-mail e a senha recém-criados.
   - Para gerenciar outros usuários menores (Analistas ou Operadores), acesse **Configurações → Usuários & Equipe**.
   - Para conectar outras máquinas da rede, libere a porta `8000` (TCP) no Firewall do Windows do servidor e instale o `InsightUtil-Agente.msi` nas estações apontando para a **URL na Rede** exibida no launcher.

---

### 3.3 Instalação Silenciosa em Lote (Laboratórios / TI Corporativa)

Para implantar o agente em dezenas de computadores via GPO, script de logon ou ferramentas de MDM, utilize o `msiexec` nativo do Windows:

```powershell
# Instalação silenciosa sem interface gráfica
msiexec /i "InsightUtil-Agente.msi" /qn /norestart

# Desinstalação silenciosa
msiexec /x "InsightUtil-Agente.msi" /qn /norestart
```

Após a instalação silenciosa, você pode pré-provisionar o arquivo `%LOCALAPPDATA%\InsightUtilAgente\agente_settings.json` em cada estação para conexão imediata sem interação do usuário:

```json
{
  "server_url": "https://sua-instancia.onrender.com",
  "api_base_url": "https://sua-instancia.onrender.com/api/v1",
  "bootstrap_key": "iu_sua_chave_de_vinculo_aqui",
  "autostart": true
}
```

---

## 4. Atualização e Desinstalação

- **Atualização:** ao executar uma nova versão do `.msi`, o Windows Installer identifica automaticamente o mesmo `UpgradeCode`, substituindo os binários e preservando as configurações em `%LOCALAPPDATA%\InsightUtil` / `%LOCALAPPDATA%\InsightUtilAgente`.
- **Desinstalação:** acesse **Configurações do Windows → Aplicativos → Aplicativos Instalados**, procure por **InsightUtil** ou **InsightUtil Agente** e clique em **Desinstalar**.
  - Caso deseje remover também os arquivos de configuração locais, exclua manualmente `%LOCALAPPDATA%\InsightUtil` ou `%LOCALAPPDATA%\InsightUtilAgente`.

---

## 5. Solução de Problemas Comuns (Troubleshooting)

| Sintoma | Causa Provável | Solução |
|---|---|---|
| **Aviso azul do Windows Defender SmartScreen** | O instalador ainda não possui certificado digital EV pago (Code Signing). | Clique em **Mais informações → Executar assim mesmo**. Em ambientes corporativos, valide antes via hash SHA-256. |
| **Agente falha em `Testar Conexão` em outro PC da rede** | Firewall do Windows bloqueando a porta `8000` no servidor, ou URL usando `localhost` em vez do IP LAN. | Use o IP da rede (ex.: `http://192.168.10.5:8000`) e libere entrada TCP porta `8000` no Firewall do Windows do servidor. |
| **Erro `401 X-Admin-Bootstrap-Key inválida` no Agente** | Chave digitada incorretamente ou chave rotacionada no painel. | Gere/copie a chave atual em **Configurações → Instaladores (.MSI)** e cole novamente no Agente. |
| **Erro `403 Este dispositivo (MAC) já está vinculado a outra organização`** | Segurança anti-sequestro multi-tenant (OWASP A01): o MAC já pertence a outro tenant. | Utilize a chave da organização proprietária do host ou remova o vínculo antigo. |
| **Bloqueio de domínios não altera o arquivo `hosts`** | O arquivo `C:\Windows\System32\drivers\etc\hosts` exige permissão elevada no Windows. | Execute o `InsightUtilAgente.exe` clicando com o botão direito → **Executar como administrador** (a telemetria normal funciona sem administrador). |
| **Erro de conexão PostgreSQL no Assistente de Setup** | Serviço do PostgreSQL parado, senha incorreta ou banco ainda não criado. | Verifique se o serviço `postgresql` está em execução e crie o banco `insightutil` antes de clicar em *Aplicar Migrations*. |

---

## 6. Para Desenvolvedores — Como Gerar / Regerar os MSIs

Na raiz do repositório (Windows PowerShell com `venv` e `node_modules` instalados):

```powershell
.\build-msi.ps1
```

Etapas executadas automaticamente pelo script:
1. **`npm run build`** — Compila o frontend Vue 3 atualizado em `dist/`.
2. **`packaging/generate_icon.py`** — Gera o ícone multi-resolução `packaging/assets/insightutil.ico`.
3. **`packaging/setup_agent_msi.py bdist_msi`** — Gera `installers/output/InsightUtil-Agente.msi`.
4. **`packaging/setup_server_msi.py bdist_msi`** — Gera `installers/output/InsightUtil-Setup.msi` embutindo `dist/`, `alembic/`, `agenteV0.2.py` e o próprio `InsightUtil-Agente.msi`.
5. Limpa pastas temporárias `*.egg-info` na raiz do projeto.
