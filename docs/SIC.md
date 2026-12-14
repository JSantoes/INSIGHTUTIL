# 📡 Referência da API REST & WebSocket — InsightUtil

Documentação prática de payloads, headers e respostas dos principais módulos da API **InsightUtil**.

- **Base URL (Dev)**: `http://localhost:8000`
- **Swagger / ReDoc (quando `ENV != production`)**: `http://localhost:8000/docs` e `http://localhost:8000/redoc`

---

## 1. Convenções de Autenticação

| Contexto | Header / Mecanismo | Uso |
|---|---|---|
| **Usuário Web** | `Authorization: Bearer <access_token>` | Endpoints de painel (`/api/v1/hosts/`, `/setores/`, `/alertas/`, `/relatorios/`, etc.) |
| **Refresh de Sessão** | Cookie `HttpOnly` `refresh_token` | `POST /auth/refresh` e `POST /auth/logout` |
| **Bootstrap de Agente** | `X-Admin-Bootstrap-Key: <enrollment_key \| AGENT_BOOTSTRAP_KEY>` | `POST /api/v1/hosts/registrar`, `GET /api/v1/hosts/validar-mac`, `POST /auth/agent-key` |
| **Agente Autenticado** | `X-Agent-Key: <api_key>` | `POST /api/v1/metricas/`, `GET /api/v1/dominios-bloqueados/agente/ativos` |

---

## 2. Saúde & Autenticação

### `GET /api/v1/health`
```json
{
  "status": "ok",
  "version": "1.0.0"
}
```

### `POST /auth/signup-instancia`
Cria uma organização e seu primeiro usuário `admin` (ou `oraculo` conforme `ENABLE_ORACLE_MODE` / `ORACLE_EMAIL`).
```json
{
  "nome_organizacao": "Minha Empresa",
  "nome": "João Silva",
  "email": "joao@empresa.com",
  "senha": "SenhaForte123",
  "consentimento_lgpd": true,
  "origem_instalacao": "web"
}
```
**Resposta (`201 Created`):**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "papel": "admin",
  "nome": "João Silva",
  "id_org": 1,
  "organizacao_nome": "Minha Empresa",
  "enrollment_key": "iu_...",
  "enrollment_key_prefix": "iu_xxxx"
}
```

### `POST /auth/login`
```json
{
  "email": "joao@empresa.com",
  "senha": "SenhaForte123"
}
```

### `POST /auth/agent-key`
Emite uma nova chave `X-Agent-Key` para o host (requer `X-Admin-Bootstrap-Key` ou usuário `admin`).
```json
{
  "id_host": 1
}
```

---

## 3. Hosts & Topologia (`/api/v1/hosts`)

### `POST /api/v1/hosts/registrar`
Header obrigatório: `X-Admin-Bootstrap-Key`
```json
{
  "nome": "ESTACAO-01",
  "ip": "192.168.10.25",
  "sistema_operacional": "Windows 11",
  "ram_total_gb": 16,
  "cpu_modelo": "Intel Core i7-12700",
  "cpu_nucleos": 12,
  "armazenamento_total_gb": 512,
  "gpu_modelo": "NVIDIA RTX 3060",
  "mac_address": "AA:BB:CC:DD:EE:FF"
}
```
**Resposta:**
```json
{
  "mensagem": "Host registado com sucesso",
  "id_host": 1,
  "id_setor": 2,
  "id_org": 1
}
```
*(Se houver um setor ativo com `cidr_block` compatível com o IP, `id_setor` é preenchido automaticamente.)*

### `GET /api/v1/hosts/validar-mac?mac_address=AA:BB:CC:DD:EE:FF`
Header obrigatório: `X-Admin-Bootstrap-Key` ou `X-Agent-Key`.

### `PATCH /api/v1/hosts/{id_host}/setor`
```json
{
  "id_setor": 2
}
```

### `GET /api/v1/hosts/topologia`
Retorna `resumo`, `nodes` (`core`, `setor`, `host`) e `edges` (`core_setor`, `setor_host`) com métricas e status WebSocket em tempo real.

---

## 4. Métricas (`/api/v1/metricas`)

Valores válidos para `tipo_metrica` (`TipoMetricaEnum`):
`cpu_uso`, `ram_uso`, `disco_uso`, `rede_download`, `rede_upload`, `processos_total`.

Valores válidos para `unidade` (`UnidadeEnum`):
`percentual`, `gb`, `mb`, `kbps`, `quantidade`.

### `POST /api/v1/metricas/`
Header obrigatório: `X-Agent-Key`
```json
{
  "id_host": 1,
  "tipo_metrica": "cpu_uso",
  "valor": 42.5,
  "unidade": "percentual"
}
```

### `GET /api/v1/metricas/ultimas/{id_host}`
Retorna o snapshot mais recente de cada tipo de métrica, além de `ws_conectado` e `status`.

### `GET /api/v1/metricas/setor/{id_setor}?desde=2026-12-01T00:00:00&bucket=5 minutes`
Agregação temporal via TimescaleDB `time_bucket` (`1 minute`, `5 minutes`, `15 minutes`, `1 hour`).

---

## 5. WebSocket de Telemetria (`WS /ws/agente`)

1. **Conexão**: `ws://localhost:8000/ws/agente?id_host=1` (ou `wss://...` em HTTPS).
2. **Autenticação (1º frame, timeout 15s)**:
   ```json
   {
     "auth": {
       "x_agent_key": "sua_agent_key"
     }
   }
   ```
   Resposta esperada: `{"status": "autenticado"}`.
3. **Envio contínuo de lotes (`MetricaBatch`)**:
   ```json
   {
     "id_host": 1,
     "metricas": [
       {"tipo_metrica": "cpu_uso", "valor": 28.4, "unidade": "percentual"},
       {"tipo_metrica": "ram_uso", "valor": 61.2, "unidade": "percentual"},
       {"tipo_metrica": "disco_uso", "valor": 48.0, "unidade": "percentual"},
       {"tipo_metrica": "processos_total", "valor": 178, "unidade": "quantidade"},
       {"tipo_metrica": "rede_download", "valor": 320.5, "unidade": "kbps"},
       {"tipo_metrica": "rede_upload", "valor": 84.1, "unidade": "kbps"}
     ]
   }
   ```
   Resposta esperada: `{"status": "sucesso", "id_host": 1, "quantidade": 6}`.
4. **Encerramento gracioso**: enviar `{"action": "disconnect"}`.

---

## 6. Setores, Alertas, Domínios e Relatórios

- **Setores (`/api/v1/setores`)**:
  - `POST /api/v1/setores/calcular-cidr`: calcula sub-rede a partir de `ip_base` + `quantidade_dispositivos` ou `cidr_block`.
  - `POST /api/v1/setores/{id_setor}/sincronizar-hosts`: vincula hosts da organização cujo IP pertence ao CIDR do setor.
- **Alertas (`/api/v1/alertas`)**:
  - `GET/PUT /api/v1/alertas/limiares`: consulta/ajusta `cpu_threshold`, `memory_threshold`, `disk_threshold`.
  - `GET /api/v1/alertas/resumo`: contadores de alertas ativos e não lidos para o sino da barra superior.
  - `PATCH /api/v1/alertas/{id_alerta}/status`: altera entre `ativo`, `resolvido`, `ignorado`.
- **Domínios Bloqueados (`/api/v1/dominios-bloqueados`)**:
  - `POST /api/v1/dominios-bloqueados/`: bloqueia domínio para toda a organização (`id_setor: null`) ou setor específico.
  - `GET /api/v1/dominios-bloqueados/agente/ativos` (`X-Agent-Key`): consumido pelo agente a cada 30s.
- **Relatórios (`/api/v1/relatorios`)**:
  - `GET /api/v1/relatorios/infraestrutura?periodo=24h`
  - `GET /api/v1/relatorios/rede?periodo=24h`
  - `GET /api/v1/relatorios/setores?periodo=24h`
- **LGPD (`/api/v1/lgpd`)**:
  - `GET /api/v1/lgpd/politica`, `POST /api/v1/lgpd/consentimento`, `GET /api/v1/lgpd/meus-dados`, `GET /api/v1/lgpd/auditoria`, `DELETE /api/v1/lgpd/minha-conta`.
