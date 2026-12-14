# 🧪 Guia de Testes e Validação — InsightUtil

Este roteiro cobre a validação ponta a ponta do Backend, Agente, Banco de Dados e Frontend SPA.

---

## 1. Verificar Saúde do Backend

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/health" -Method GET
```
**Esperado:**
```json
{
  "status": "ok",
  "version": "1.0.0"
}
```

---

## 2. Criar Organização / Login (`POST /auth/signup-instancia` e `POST /auth/login`)

```powershell
$signupBody = @{
    nome_organizacao = "Lab Teste"
    nome = "Admin Teste"
    email = "admin.teste@insightutil.local"
    senha = "SenhaForte123"
    consentimento_lgpd = $true
} | ConvertTo-Json

$authResp = Invoke-RestMethod -Uri "http://localhost:8000/auth/signup-instancia" `
    -Method POST `
    -ContentType "application/json" `
    -Body $signupBody

$token = $authResp.access_token
$enrollmentKey = $authResp.enrollment_key
```

---

## 3. Registrar Host e Emitir `X-Agent-Key`

```powershell
$hostData = @{
    nome = "PC-Teste"
    ip = "192.168.10.50"
    sistema_operacional = "Windows 11"
    ram_total_gb = 16
    cpu_modelo = "Intel Core i7"
    cpu_nucleos = 8
    armazenamento_total_gb = 512
    gpu_modelo = "NVIDIA RTX 3060"
    mac_address = "AA:BB:CC:DD:EE:01"
} | ConvertTo-Json

$regResp = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/hosts/registrar" `
    -Method POST `
    -Headers @{ "X-Admin-Bootstrap-Key" = $enrollmentKey } `
    -ContentType "application/json" `
    -Body $hostData

$idHost = $regResp.id_host

# Emitir chave do agente para esse host
$keyResp = Invoke-RestMethod -Uri "http://localhost:8000/auth/agent-key" `
    -Method POST `
    -Headers @{ "X-Admin-Bootstrap-Key" = $enrollmentKey } `
    -ContentType "application/json" `
    -Body (@{ id_host = $idHost } | ConvertTo-Json)

$agentKey = $keyResp.api_key
```

---

## 4. Enviar Métrica e Consultar Resultados

```powershell
# Enviar métrica HTTP (também pode ser enviada em lote via WS /ws/agente)
$metricaData = @{
    id_host = $idHost
    tipo_metrica = "cpu_uso"
    valor = 45.2
    unidade = "percentual"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/metricas/" `
    -Method POST `
    -Headers @{ "X-Agent-Key" = $agentKey } `
    -ContentType "application/json" `
    -Body $metricaData

# Consultar últimas métricas autenticadas como usuário
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/metricas/ultimas/$idHost" `
    -Method GET `
    -Headers @{ "Authorization" = "Bearer $token" }

# Consultar Topologia
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/hosts/topologia" `
    -Method GET `
    -Headers @{ "Authorization" = "Bearer $token" }
```

---

## 5. Checklist de Validação no Frontend (`http://localhost:3000`)

- [ ] **Login / Cadastro**: aba *Criar Conta Admin* valida força da senha e aceite LGPD; login redireciona para `/`.
- [ ] **Monitoramento**: lista os hosts da organização, exibe CPU, RAM, Disco, Processos e Rede e atualiza no intervalo configurado.
- [ ] **Mapa de Fluxo (Topologia)**: renderiza `INSIGHTUTIL-CORE` -> Setores -> Hosts com estado de enlace WebSocket.
- [ ] **Relatórios**: carrega abas *Infraestrutura*, *Rede & Quedas* e *Setores* para os períodos (`1h`, `6h`, `24h`, `7d`, `30d`).
- [ ] **Alertas**: sino da TopBar exibe não lidos; página de Alertas permite filtrar e alterar status (`resolvido`, `ignorado`).
- [ ] **Configurações**:
  - [ ] Criação de Setor com calculadora CIDR e sincronização automática de hosts.
  - [ ] Cadastro/remoção de Domínios Bloqueados.
  - [ ] Gestão de Equipe e rotação de Chave de Vínculo (`enrollment_key`).
  - [ ] Exportação de dados LGPD (`/api/v1/lgpd/meus-dados`) e trilha de auditoria.

---

## 6. Solução de Problemas Comuns

| Problema | Causa Provável | Solução |
|---|---|---|
| **Backend não inicia** | PostgreSQL parado ou `DATABASE_URL` inválida no `.env` | Verifique o serviço PostgreSQL e teste a URL no `.env`. |
| **401 em `/hosts/registrar`** | `X-Admin-Bootstrap-Key` ausente ou inválida | Use a `enrollment_key` da organização ou `AGENT_BOOTSTRAP_KEY` do `.env`. |
| **429 Too Many Requests** | `RateLimitMiddleware` atingido (25/min em auth, 360/min em API) | Aguarde o cabeçalho `Retry-After` segundos. |
| **Frontend sem dados** | Proxy Vite ou URL da API incorreta em Configurações | Deixe a *URL da API* vazia em dev (para usar o proxy `/api` do Vite) e confirme o backend na porta `8000`. |
| **Logs de execução** | Precisa inspecionar erros de inicialização | Consulte `logs\YYYY-MM-DD\backend.log`, `frontend.log` e `agente.log`. |
