# 🎉 BEM-VINDO AO INSIGHTUTIL!

## 🚀 COMEÇANDO AGORA - 3 PASSOS SIMPLES

### Passo 1️⃣: Abra o PowerShell no diretório do projeto

```powershell
cd "C:\Users\iagom\Projetos VS Code\UnDF\INSIGHTUTIL"
```

### Passo 2️⃣: Execute o script de inicialização

```powershell
.\start-all.ps1
```

### Passo 3️⃣: Acesse no navegador

```
http://localhost:3000
```

---

## 📺 O QUE VOCÊ VAI VER

```
┌────────────────────────────────────────────────────────────┐
│  [✨ InsightUtil]              🟢 Sistema Online    [👤]   │ ← TopBar
├─────────────┬──────────────────────────────────────────────┤
│             │                                              │
│  📊 Monitor │  🎯 MONITORAMENTO EM TEMPO REAL              │
│  📄 Relat.  │                                              │
│  ⚠️ Alertas │  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐   │
│  ⚙️ Config. │  │ CPU  │  │ RAM  │  │PROCS │  │ REDE │   │
│             │  │ 35%  │  │ 45%  │  │ 142  │  │ 2.5GB│   │
│             │  └──────┘  └──────┘  └──────┘  └──────┘   │
│             │                                              │
│  Sidebar    │  📈 DETALHES DE CPU                          │
│             │  Core 1: ████████░░ 80%                     │
│             │  Core 2: ██████░░░░ 60%                     │
│             │  Core 3: █████░░░░░ 50%                     │
│             │  Core 4: ███░░░░░░░ 30%                     │
│             │                                              │
│             │  💾 DETALHES DE MEMÓRIA                      │
│             │  Total: 16 GB | Usado: 7.2 GB | Livre: 8.8GB│
│             │                                              │
│             │  💿 DISCOS                                   │
│             │  C:\ ████████████░░ 80% (240 GB / 300 GB)   │
│             │  D:\ ████░░░░░░░░░░ 40% (400 GB / 1 TB)     │
│             │                                              │
└─────────────┴──────────────────────────────────────────────┘
```

---

## 🎮 NAVEGAÇÃO

Clique nos itens do menu lateral:

- **📊 Monitoramento** - Veja métricas em tempo real
- **📄 Relatórios** - Gere e visualize relatórios
- **⚠️ Alertas** - Gerencie alertas do sistema
- **⚙️ Configurações** - Personalize o sistema

---

## ✨ FUNCIONALIDADES PRINCIPAIS

### 1. 📊 MONITORAMENTO EM TEMPO REAL

Veja instantaneamente:
- **CPU**: Uso total e por core
- **RAM**: Memória usada e disponível
- **DISCO**: Espaço usado em cada partição
- **REDE**: Dados enviados e recebidos
- **PROCESSOS**: Quantidade de processos rodando

🔄 **Auto-refresh**: Os dados atualizam automaticamente a cada 3 segundos!

---

### 2. 📄 RELATÓRIOS

- Visualize relatórios gerados
- Veja status (completo/processando)
- Acesse análises anteriores

---

### 3. ⚠️ ALERTAS

- **Críticos**: Alertas vermelhos 🔴
- **Avisos**: Alertas amarelos 🟡
- Dismissar alertas resolvidos

Exemplo de alerta:
```
⚠️ CPU em alta utilização
O uso de CPU ultrapassou 85% no último minuto.
```

---

### 4. ⚙️ CONFIGURAÇÕES

Personalize seu sistema:

| Configuração              | Descrição                           |
|---------------------------|-------------------------------------|
| 🔄 Atualização Automática | Liga/desliga auto-refresh           |
| 🌙 Tema Escuro            | Ativa/desativa tema escuro          |
| 🔔 Notificações           | Habilita notificações               |
| ⏱️ Intervalo              | Define tempo de atualização         |
| 🎯 Limite CPU             | Define alerta de CPU (%)            |
| 💾 Limite Memória         | Define alerta de memória (%)        |
| 🔗 URL da API             | Configura endereço do backend       |

---

## 🎨 CORES E INDICADORES

### 🟢 Verde (Normal)
- CPU < 50%
- Memória < 70%
- Tudo funcionando bem!

### 🟡 Amarelo (Atenção)
- CPU entre 50-75%
- Memória entre 70-85%
- Fique atento!

### 🔴 Vermelho (Crítico)
- CPU > 75%
- Memória > 85%
- Ação recomendada!

---

## 🔧 ATALHOS E DICAS

### Atalhos Úteis

| Ação                      | Atalho      |
|---------------------------|-------------|
| Abrir DevTools (Debug)    | F12         |
| Recarregar página         | Ctrl + R    |
| Recarregar sem cache      | Ctrl + F5   |

### Dicas

💡 **Dica 1**: Deixe o auto-refresh ativado para monitoramento contínuo

💡 **Dica 2**: Configure limites de alerta de acordo com seu hardware

💡 **Dica 3**: Acesse as configurações para personalizar intervalos

💡 **Dica 4**: Os dados são atualizados localmente - não consomem muita rede!

---

## 🆘 PRECISA DE AJUDA?

### Problema: Não consigo acessar http://localhost:3000

**Soluções:**
1. Verifique se o frontend está rodando (janela do PowerShell)
2. Tente: http://127.0.0.1:3000
3. Verifique se outra aplicação está usando a porta 3000

### Problema: Dados aparecem em zero

**Soluções:**
1. Verifique se o backend está rodando na porta 8000
2. Abra o console (F12) e procure por erros
3. Verifique a URL da API em Configurações

### Problema: Auto-refresh não funciona

**Soluções:**
1. Clique no botão "Auto Refresh" para ativar
2. Verifique se está verde (ativado)
3. Vá em Configurações e ajuste o intervalo

---

## 📚 DOCUMENTAÇÃO COMPLETA

Quer saber mais? Leia:

- 📖 **README_FRONTEND.md** - Documentação técnica completa
- 🚀 **QUICKSTART.md** - Guia de início rápido
- 🧪 **TESTING.md** - Como testar o sistema
- 📁 **STRUCTURE.md** - Estrutura detalhada do projeto
- ✅ **IMPLEMENTATION.md** - O que foi implementado

---

## 🎊 APROVEITE O INSIGHTUTIL!

Agora você tem um sistema completo de monitoramento! 

### Próximos passos sugeridos:

1. ✅ Explore todas as seções
2. ✅ Configure os limites de alerta
3. ✅ Deixe rodando para monitoramento contínuo
4. ✅ Gere relatórios quando necessário

---

## 💬 FEEDBACK

Gostou? Tem sugestões? 

O projeto está em constante evolução e suas sugestões são bem-vindas!

---

**Desenvolvido com ❤️ usando Vue.js 3 + FastAPI**

*Sistema de Monitoramento Profissional em Tempo Real*

---

🌟 **DIVIRTA-SE MONITORANDO!** 🌟
