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

### 3. Configuração do Banco de Dados

Certifique-se de criar um arquivo `.env` na raiz do projeto com a seguinte variável de ambiente:

```
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/nome_do_banco
```

Substitua `usuario`, `senha`, `localhost`, `5432` e `nome_do_banco` pelos valores correspondentes ao seu ambiente.

### 4. Instalação do Vue.js

Para o frontend, instale o Vue:

```bash
npm init -y
npm install vue

## Rodando o Backend (FastAPI)

1. Crie um arquivo `.env` na raiz com pelo menos as variáveis:

```
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/nome_do_banco
SECRET_KEY=<token-secreto-gerado>
ALLOWED_ORIGINS=http://localhost:3000
# Opcional
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_HOURS=8
```

2. Instale dependências Python (veja `requirements.txt`) e ative o ambiente virtual:

```bash
python -m venv .venv
.\.venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

3. Execute migrações Alembic (garanta `DATABASE_URL` configurada):

```bash
alembic upgrade head
```

4. Rode a API (desenvolvimento):

```bash
uvicorn app.main:app --reload --port 8000
```

5. Dicas rápidas:
- O arquivo `start-backend.ps1` contém um atalho para ativar o venv e iniciar o servidor.
- Se receber erro sobre `SECRET_KEY` faltando, gere um com: `python -c "import secrets; print(secrets.token_hex(32))"`.

```