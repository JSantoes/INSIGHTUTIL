# Análise do Merge PR #4 (`dev-backend` → `dev`)

> [!NOTE]
> **Registro Histórico:** este documento registra as mudanças do PR #4 (20/09/2026). Nas versões seguintes, os pontos de atenção listados ao final foram endereçados: `/ws/agente` agora exige autenticação via `x_agent_key` no primeiro frame, possui timeout de recepção (`15s`) e integra o motor automático de alertas (`app/services/alert_engine.py`). Para a documentação atualizada, consulte [SYSTEM_OVERVIEW.md](./SYSTEM_OVERVIEW.md).

- **Merge commit:** `8bdf515` (20/09/2026 20:56)
- **Branch de origem:** `dev-backend` (`bb7bd2e`)
- **Branch de destino:** `dev` (base: `abad452`)
- **Autor:** JOÃO LUCAS NASCIMENTO DOS SANTOS
- **Commits incluídos:**
  - `dd45298` — feat: adição de websocket para envio de métricas ao servidor (banco)
  - `bb7bd2e` — refact: ajuste no web-socket (sessões que ficavam duplicadas no agente e ajuste no crud)

**Resumo:** substituição do envio HTTP individual de métricas pelo agente por um **WebSocket em lote**, com correções no CRUD e no roteamento de hosts.

**Impacto:** 11 arquivos alterados — 169 inserções, 48 remoções. 2 arquivos novos.

---

## 1. Novidades

### 1.1 Rota WebSocket `/ws/agente` (NOVO — `app/routers/websocket.py`)

Endpoint WebSocket dedicado à recepção de métricas dos agentes:

1. Valida o parâmetro de query `id_host` (deve ser inteiro > 0). Em caso inválido, fecha a conexão com código `1008`.
2. Registra a conexão no `WebSocketManager`.
3. Em loop, recebe JSON e valida contra o schema `MetricaBatch`:
   - Batch inválido → responde `{"status": "erro", "mensagem": "Batch inválido"}` e mantém a conexão.
   - `id_host` do payload divergente do da conexão → responde erro `id_host divergente`.
   - Falha ao persistir → responde erro `Falha ao persistir batch`.
4. Sucesso → responde `{"status": "sucesso", "id_host": ..., "quantidade": <n>}` (quantidade de métricas gravadas no lote).
5. No `finally`, remove a conexão do manager.

### 1.2 Gerenciador de conexões (NOVO — `app/services/websocket_manager.py`)

Classe `WebSocketManager` com dicionário `connections: dict[int, WebSocket]`:

- `connect(id_host, websocket)`: **fecha a conexão anterior do mesmo host antes de aceitar a nova** — corrige as sessões duplicadas mencionadas no commit `bb7bd2e`.
- `disconnect(id_host)`: remove a entrada (tolerante a ausência).
- Instância global `manager` compartilhada pelo router.

### 1.3 Persistência em lote (`app/crud/metricas.py`)

Nova função `create_metricas_batch(db, batch) -> int`:

- Converte cada item do lote em `Metrica` (sem `data_coleta` explícita — usa o default do modelo) e grava tudo com `db.add_all()` em um único commit.
- Retorna a quantidade de métricas gravadas.

---

## 2. Alterações em arquivos existentes

### 2.1 `app/main.py`

- Import e registro do novo router: `app.include_router(websocket.router)`.

### 2.2 `app/schemas.py`

- **`MacValidate`** movido para junto dos schemas de Host (mesma classe, apenas reposicionada no arquivo).
- Novos schemas para o lote:
  - `MetricaItemBatch`: `tipo_metrica` (enum), `valor` (float), `unidade` (enum).
  - `MetricaBatch`: `id_host` (inteiro > 0) + `metricas: list[MetricaItemBatch]` (mínimo 1 item).

### 2.3 `app/routers/hosts.py` — rota `/validar-mac`

- **Rota movida para ANTES de `/{id_host}`** — correção importante: declarada depois, `/validar-mac` era capturada pelo path `/{id_host}` e nunca executada.
- Assinatura alterada de `POST` com corpo (`schemas.MacValidate`) para **`GET` com query param** `mac_address: str`.
- Retorno ampliado de `{"id_host": ...}` para `id_host`, `nome`, `mac_address` e `ativo`.
- ⚠️ **Quebra de contrato:** clientes que usavam `POST /hosts/validar-mac` com JSON precisam migrar para `GET /hosts/validar-mac?mac_address=...`. A validação de tamanho (17 caracteres) do schema `MacValidate` deixou de ser aplicada nesta rota.

### 2.4 `app/crud/hosts.py` — `get_hosts`

- Reordenação da query: filtros (`where`) e `order_by` agora são aplicados **antes** de `offset`/`limit`. Corrige bug sutil: antes, o limite era aplicado à tabela inteira e só então filtrava/ordenava, o que podia devolver menos resultados do que o esperado e em ordem inconsistente entre páginas.

### 2.5 `app/services/agenteV0.2.py` — agente

- **Envio trocado de HTTP para WebSocket:**
  - Antes: 4 requisições `requests.post` individuais (uma por métrica), com contador de erros que abortava o agente após falhas consecutivas.
  - Agora: um único batch JSON `{"id_host": ..., "metricas": [...]}` enviado pela conexão; o agente **aguarda a resposta do servidor** e só considera enviado se `status == "sucesso"`.
  - O campo `id_host` não é mais repetido dentro de cada métrica.
- **Reconexão com backoff exponencial:** nova função `conectar_websocket(id_host)` — tenta reconectar dobrando o atraso (1s → 2s → 4s …), limitado a `BACKOFF_MAXIMO_SEGUNDOS = 30`.
- **Resiliência:** em vez de abortar (`sys.exit`) após N falhas, o agente agora fecha a conexão com problema, marca `conexao = None` e reconecta no próximo ciclo. O loop nunca mais encerra por erro de rede.
- URL do WebSocket derivada de `API_BASE_URL` (troca `http(s)://` → `ws(s)://` e remove o sufixo `/api/v1`), ex.: `ws://localhost:8000/ws/agente?id_host=<id>`.
- Imports limpos: removidos `getmac` e `uuid` (não usados); adicionado `websocket` (websocket-client).

### 2.6 `app/tasks.py`

- `data_coleta` agora usa `datetime.now(timezone.utc)` (UTC explícito) em vez de hora local.

### 2.7 `app/services/agente_config.json`

- Config local atualizada: `id_host` 21 → 19, `mac_address` e `interface` (`Ethernet` → `Wi-Fi`). Alteração de ambiente local, sem efeito no código.

### 2.8 `requirements.txt`

| Pacote | Versão | Motivo |
|---|---|---|
| `websockets` | 15.0.1 | Suporte WebSocket no servidor (FastAPI/uvicorn) |
| `websocket-client` | 1.8.0 | Cliente WebSocket usado pelo agente |
| `httpx` | 0.28.1 | Dependência de testes |

---

## 3. Fluxo após o merge

```
Agente (agenteV0.2.py)                        Backend (FastAPI)
──────────────────────                        ─────────────────
1. valida MAC   ── GET /hosts/validar-mac ──▶ busca host por MAC
2. coleta psutil (CPU/RAM/disco/processos)
3. conecta      ── ws://host/ws/agente?id_host=N ──▶ manager.connect()
                                                     (fecha sessão duplicada)
4. envia batch  ── {"id_host", "metricas":[...]} ──▶ valida MetricaBatch
                                                     create_metricas_batch()
5. recebe ack   ◀── {"status":"sucesso","quantidade":N} ──
6. dorme INTERVALO_SEGUNDOS (2s) e repete
   (falha de rede → backoff 1s..30s → reconecta)
```

---

## 4. Pontos de atenção

1. **Quebra de API:** `/hosts/validar-mac` agora é `GET` com query param (era `POST` com corpo). Verificar se o frontend e outros consumidores foram atualizados.
2. **Sem autenticação no WebSocket:** `/ws/agente` aceita qualquer conexão que informe um `id_host` válido — um cliente pode enviar métricas em nome de outro host.
3. **Conexões do manager sem health-check:** `WebSocketManager.connections` só é limpo no `disconnect`; não há ping/pong periódico para remover conexões zumbis de quedas abruptas.
4. **`datetime.now(timezone.utc)` apenas em `tasks.py`:** o novo caminho via `create_metricas_batch` não define `data_coleta` (depende do default do modelo — confirmar se o default do modelo também é UTC).
5. **Arquivos sem newline no final** (`main.py`, `websocket.py`, `websocket_manager.py`, `agente_config.json`) — pode gerar ruído em diffs futuros.
