# INSIGHTUTIL

## Configuração do Ambiente

### 1. Configuração e Ativação do Ambiente Virtual (venv)

Primeiro, crie e ative o ambiente virtual:

```bash
python -m venv .venv
# No Windows:
.\venv\Scripts\activate
# No Linux/Mac:
source .venv/bin/activate
```
Para executar comandos fora do .venv utilize o comando

```bash
deactivate
```

### 2. Instalação das Bibliotecas Python

Instale as bibliotecas necessárias:

```bash
pip install psutil
```

### 3. Instalação do Vue.js

Para o frontend, instale o Vue:

```bash
npm init -y
npm install vue
```