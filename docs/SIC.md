# InsightUtil - Backend API Documentation

## Project Overview

InsightUtil é um sistema de monitoramento em tempo real desenvolvido com **FastAPI** e **SQLAlchemy** que coleta e gerencia métricas de sistema usando a biblioteca `psutil`. O backend fornece endpoints REST para:

- ✅ **Monitoramento de Sistema**: CPU, Memória, Disco, Rede, Processos
- ✅ **Gerenciamento de Hosts**: Registro e rastreamento de hosts
- ✅ **Coleta de Métricas**: Armazenamento assíncrono em PostgreSQL/TimescaleDB
- ✅ **Alertas**: Sistema de alertas por métrica e nível de severidade

## Project Structure

```
app/
├── __init__.py
├── main.py                          # Aplicação FastAPI + CORS + Lifespan
├── models.py                        # Modelos SQLAlchemy (Host, Metrica, Alerta)
├── schemas.py                       # Esquemas Pydantic para validação
├── database.py                      # Configuração AsyncSessionLocal
├── tasks.py                         # Worker assíncrono
├── crud.py                          # Operações CRUD (opcional)
│
├── routers/
│   ├── __init__.py
│   ├── system.py                    # Endpoints de monitoramento
│   ├── metricas.py                  # Endpoints /api/v1/metricas
│   └── hosts.py                     # Endpoints /api/v1/hosts
│
├── services/
│   ├── __init__.py
│   └── monitor.py                   # Serviço psutil
│
└── models/
    ├── __init__.py
    ├── enums.py                     # TipoMetricaEnum, UnidadeEnum, etc
    └── models.py                    # Import alternativo
```

## Setup Instructions

### 1. Criar e Ativar Ambiente Virtual

```powershell
# Navegar até o diretório do projeto
cd C:\Users\João\Documents\INSIGHTUTIL

# Criar ambiente virtual
python -m venv .venv

# Ativar (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Ativar (Windows CMD)
.\.venv\Scripts\activate.bat

# Ativar (Linux/Mac)
source .venv/bin/activate
```

### 2. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar Banco de Dados

Crie um arquivo `.env` na raiz do projeto:

```env
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/insightutil
```

## Usage - Iniciando o Backend

### Opção 1: Com Script PowerShell (Recomendado)

```powershell
.\start-backend.ps1
```

### Opção 2: Comando Direto

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

O servidor estará disponível em: `http://localhost:8000`

## 🌐 API Endpoints

### 🖥️ Monitoramento do Sistema (sem autenticação)

Todos os endpoints retornam dados em tempo real do sistema.

#### GET `/cpu`
```bash
curl http://localhost:8000/cpu
```
**Response:**
```json
{
  "cpu_percent": 45.2,
  "per_cpu": [22.1, 68.3],
  "cores": 2
}
```

#### GET `/memory`
```bash
curl http://localhost:8000/memory
```
**Response:**
```json
{
  "total": 16384,
  "used": 8192,
  "available": 8192,
  "percent": 50.0
}
```

#### GET `/disk`
```bash
curl http://localhost:8000/disk
```
**Response:**
```json
[
  {
    "device": "C:\\",
    "total": 500000000000,
    "used": 250000000000,
    "free": 250000000000,
    "percent": 50.0
  }
]
```

#### GET `/network`
```bash
curl http://localhost:8000/network
```
**Response:**
```json
{
  "bytes_sent": 1000000,
  "bytes_recv": 5000000
}
```

#### GET `/process_count`
```bash
curl http://localhost:8000/process_count
```
**Response:**
```json
{
  "process_count": 125
}
```

---

### 🏠 Gerenciamento de Hosts

#### POST `/api/v1/hosts/registrar`
Registra um novo host no sistema (sem duplicatas).

```bash
curl -X POST http://localhost:8000/api/v1/hosts/registrar \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "PC-João",
    "ip": "192.168.1.100",
    "sistema_operacional": "Windows 11",
    "ram_total_gb": 16,
    "cpu_modelo": "Intel i7-10700K",
    "cpu_nucleos": 8,
    "armazenamento_total_gb": 500,
    "gpu_modelo": "NVIDIA RTX 2080"
  }'
```

**Response:**
```json
{
  "mensagem": "Host registado com sucesso",
  "id_host": 1
}
```

#### POST `/api/v1/hosts/`
Cria um novo host com resposta completa.

```bash
curl -X POST http://localhost:8000/api/v1/hosts/ \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "PC-João",
    "ip": "192.168.1.100",
    "sistema_operacional": "Windows 11",
    "ram_total_gb": 16,
    "cpu_modelo": "Intel i7-10700K",
    "cpu_nucleos": 8,
    "armazenamento_total_gb": 500,
    "gpu_modelo": "NVIDIA RTX 2080"
  }'
```

**Response:**
```json
{
  "id_host": 1,
  "nome": "PC-João",
  "ip": "192.168.1.100",
  "sistema_operacional": "Windows 11",
  "ram_total_gb": 16,
  "cpu_modelo": "Intel i7-10700K",
  "cpu_nucleos": 8,
  "armazenamento_total_gb": 500,
  "gpu_modelo": "NVIDIA RTX 2080",
  "criado_em": "2026-05-20T10:30:00",
  "ativo": true
}
```

---

### 📊 Gerenciamento de Métricas

#### POST `/api/v1/metricas/`
Enfileira uma métrica para gravação assíncrona no banco de dados.

```bash
curl -X POST http://localhost:8000/api/v1/metricas/ \
  -H "Content-Type: application/json" \
  -d '{
    "id_host": 1,
    "tipo_metrica": "cpu",
    "valor": 45.2,
    "unidade": "percent"
  }'
```

**Response:**
```json
{
  "status": "sucesso",
  "mensagem": "Métrica enfileirada para gravação segura."
}
```

#### GET `/api/v1/metricas/`
Lista todas as métricas com paginação.

```bash
curl "http://localhost:8000/api/v1/metricas/?skip=0&limit=100"
```

**Response:**
```json
[
  {
    "id_metrica": 1,
    "id_host": 1,
    "tipo_metrica": "cpu",
    "valor": 45.2,
    "unidade": "percent",
    "data_coleta": "2026-05-20T10:30:00"
  },
  {
    "id_metrica": 2,
    "id_host": 1,
    "tipo_metrica": "memory",
    "valor": 8192,
    "unidade": "mb",
    "data_coleta": "2026-05-20T10:30:05"
  }
]
```

#### GET `/api/v1/metricas/host/{id_host}`
Lista todas as métricas de um host específico.

```bash
curl "http://localhost:8000/api/v1/metricas/host/1?skip=0&limit=100"
```

**Response:**
```json
[
  {
    "id_metrica": 1,
    "id_host": 1,
    "tipo_metrica": "cpu",
    "valor": 45.2,
    "unidade": "percent",
    "data_coleta": "2026-05-20T10:30:00"
  }
]
```

---

## 📦 Modelos do Banco de Dados

### Host
```python
class Host:
    id_host: int (PK)
    nome: str
    ip: INET
    sistema_operacional: str
    ram_total_gb: int
    cpu_modelo: str
    cpu_nucleos: int
    armazenamento_total_gb: int
    gpu_modelo: str (nullable)
    criado_em: datetime
    ativo: bool
```

### Metrica
```python
class Metrica:
    id_metrica: int (PK)
    id_host: int (FK → Host)
    tipo_metrica: enum (cpu, memory, disk, network, process)
    valor: float
    unidade: enum (percent, mb, gb, kbps, mbps)
    data_coleta: datetime (PK para TimescaleDB)
```

### Alerta
```python
class Alerta:
    id_alerta: int (PK)
    id_host: int (FK → Host)
    tipo_metrica: enum
    nivel: enum (critico, aviso, info)
    descricao: str
    valor_disparo: float (nullable)
    status: enum (ativo, resolvido)
    criado_em: datetime
    resolvido_em: datetime (nullable)
```

---

## 🔑 Enums Utilizados

### TipoMetricaEnum
- `cpu` - Uso de CPU
- `memory` - Uso de memória
- `disk` - Uso de disco
- `network` - Estatísticas de rede
- `process` - Contagem de processos

### UnidadeEnum
- `percent` - Percentual
- `mb` - Megabytes
- `gb` - Gigabytes
- `kbps` - Kilobits por segundo
- `mbps` - Megabits por segundo

### AlertaNivelEnum
- `critico` - Nível crítico
- `aviso` - Nível aviso
- `info` - Nível informativo

### AlertaStatusEnum
- `ativo` - Alerta ativo
- `resolvido` - Alerta resolvido

---

## 🛠️ Configuração CORS

O backend está configurado para aceitar requisições de:
- `http://localhost:3000` (Frontend local)
- `http://127.0.0.1:3000` (Frontend localhost)

---

## 🧪 Teste Rápido

```powershell
# Teste se a API está respondendo
Invoke-WebRequest -Uri "http://localhost:8000/cpu" -Method GET

# Teste com curl
curl http://localhost:8000/cpu
```

---

## 📝 Variáveis de Ambiente

Crie um arquivo `.env` na raiz:

```env
# Banco de Dados
DATABASE_URL=postgresql+asyncpg://usuario:senha@localhost:5432/insightutil

# FastAPI
DEBUG=true
LOG_LEVEL=info
```

---

## 📚 Tecnologias

| Tecnologia | Versão | Descrição |
|------------|--------|-----------|
| Python | 3.8+ | Linguagem |
| FastAPI | Latest | Framework web |
| SQLAlchemy | 2.0+ | ORM |
| psutil | Latest | Monitoramento do sistema |
| uvicorn | Latest | Servidor ASGI |
| PostgreSQL | 12+ | Banco de dados |
| asyncpg | Latest | Driver async PostgreSQL |

---

## 📄 License

Este projeto é licenciado sob a **MIT License**. Veja o arquivo LICENSE para mais detalhes.

---

**Desenvolvido com ❤️ usando FastAPI + SQLAlchemy + PostgreSQL**