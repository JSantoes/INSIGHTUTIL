# Script de Teste - InsightUtil

## Teste 1: Verificar Backend

Abra o PowerShell e execute:

```powershell
# Teste se a API está respondendo
Invoke-WebRequest -Uri "http://localhost:8000/cpu" -Method GET
Invoke-WebRequest -Uri "http://localhost:8000/memory" -Method GET
Invoke-WebRequest -Uri "http://localhost:8000/disk" -Method GET
Invoke-WebRequest -Uri "http://localhost:8000/network" -Method GET
Invoke-WebRequest -Uri "http://localhost:8000/process_count" -Method GET
```

## Teste 2: Endpoints de Hosts

Registra um novo host no sistema:

```powershell
# Registrar novo host (sem duplicatas)
$hostData = @{
    nome = "PC-Teste"
    ip = "192.168.1.100"
    sistema_operacional = "Windows 11"
    ram_total_gb = 16
    cpu_modelo = "Intel i7-10700K"
    cpu_nucleos = 8
    armazenamento_total_gb = 500
    gpu_modelo = "NVIDIA RTX 2080"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/api/v1/hosts/registrar" `
    -Method POST `
    -Headers @{"Content-Type" = "application/json"} `
    -Body $hostData
```

**Response esperado:**
```json
{
  "mensagem": "Host registado com sucesso",
  "id_host": 1
}
```

## Teste 3: Endpoints de Métricas

### 3.1 Criar métrica

```powershell
$metricaData = @{
    id_host = 1
    tipo_metrica = "cpu"
    valor = 45.2
    unidade = "percent"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/api/v1/metricas/" `
    -Method POST `
    -Headers @{"Content-Type" = "application/json"} `
    -Body $metricaData
```

**Response esperado:**
```json
{
  "status": "sucesso",
  "mensagem": "Métrica enfileirada para gravação segura."
}
```

### 3.2 Listar todas as métricas

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/metricas/?skip=0&limit=100" `
    -Method GET
```

### 3.3 Listar métricas de um host específico

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/metricas/host/1?skip=0&limit=100" `
    -Method GET
```

## Teste 4: Verificar Frontend

1. Abra `http://localhost:3000` no navegador
2. Verifique se a página carrega
3. Verifique se os dados aparecem nos cards
4. Teste a navegação entre seções:
   - Monitoramento
   - Relatórios
   - Alertas
   - Configurações

## Teste 5: Atualização Automática

1. Na seção "Monitoramento"
2. Verifique se o botão "Auto Refresh" está ativo
3. Observe se os valores são atualizados a cada 3 segundos

## Teste 6: Configurações

1. Vá para "Configurações"
2. Altere o intervalo de atualização
3. Clique em "Salvar Configurações"
4. Volte para "Monitoramento"
5. Verifique se o intervalo mudou

## Checklist de Funcionalidades

### Backend - Endpoints de Sistema - ANTIGO
- [ ] GET `/cpu` retorna dados de CPU
- [ ] GET `/memory` retorna dados de memória
- [ ] GET `/disk` retorna dados de disco
- [ ] GET `/network` retorna dados de rede
- [ ] GET `/process_count` retorna contagem de processos

### Backend - Endpoints de Hosts
- [ ] POST `/api/v1/hosts/registrar` registra novo host
- [ ] POST `/api/v1/hosts/registrar` retorna host existente se já houver
- [ ] POST `/api/v1/hosts/` cria host com resposta completa

### Backend - Endpoints de Métricas
- [ ] POST `/api/v1/metricas/` enfileira métrica com sucesso
- [ ] GET `/api/v1/metricas/` lista métricas com paginação
- [ ] GET `/api/v1/metricas/host/{id}` lista métricas por host

### Frontend
- [ ] Backend iniciado corretamente
- [ ] Frontend iniciado corretamente
- [ ] Dados de CPU aparecem
- [ ] Dados de Memória aparecem
- [ ] Dados de Disco aparecem
- [ ] Dados de Rede aparecem
- [ ] Contagem de processos aparece
- [ ] Navegação entre seções funciona
- [ ] Auto-refresh funciona
- [ ] Configurações são salvas
- [ ] Alertas aparecem
- [ ] Relatórios aparecem

## Estrutura Esperada no Navegador

```
┌─────────────────────────────────────────┐
│  [Logo] InsightUtil    [Status] [User]  │ ← TopBar
├──────────┬──────────────────────────────┤
│ Sidebar  │  Conteúdo Principal          │
│          │                              │
│ • Mon.   │  ┌────┐ ┌────┐ ┌────┐       │
│ • Rel.   │  │CPU │ │RAM │ │Net │       │
│ • Aler.  │  └────┘ └────┘ └────┘       │
│ • Conf.  │                              │
│          │  [Detalhes de CPU]           │
│          │  [Detalhes de Memória]       │
│          │  [Discos]                    │
└──────────┴──────────────────────────────┘
```

## Solução de Problemas Comuns

### Problema: Backend não inicia

**Solução:**
```powershell
# Verificar se o psutil está instalado
pip list | Select-String "psutil"

# Se não estiver, instalar
pip install psutil

# Verificar se FastAPI está instalado
pip list | Select-String "FastAPI"

# Reinstalar todas as dependências
pip install -r requirements.txt
```

### Problema: Banco de dados não conecta

**Solução:**
1. Verificar se PostgreSQL está rodando
2. Verificar credenciais em `.env`
3. Verificar se o banco existe
4. Checar logs em terminal

### Problema: Frontend mostra valores em 0

**Solução:**
1. Verificar se o backend está rodando
2. Verificar console do navegador (F12)
3. Verificar se a URL da API está correta em Configurações
4. Checar se há erros CORS

### Problema: CORS Error

**Solução:**
Verificar se o `app/main.py` tem a configuração CORS correta para `localhost:3000`.

### Problema: Módulo não encontrado (Python)

**Solução Frontend:**
```powershell
npm install
```

**Solução Backend:**
```powershell
pip install -r requirements.txt
```

### Problema: Port 8000 ou 3000 já em uso

**Solução:**
```powershell
# Encontrar processo usando a porta
netstat -ano | findstr ":8000"

# Matar o processo (ex: PID 1234)
taskkill /PID 1234 /F

# Ou alterar porta em start-backend.ps1 ou start-frontend.ps1
```

---

## 🎉 Tudo Funcionando?

Se todos os testes passaram, seu sistema InsightUtil está pronto para uso!

**Próximos passos:**
1. Explorar todas as funcionalidades
2. Personalizar as configurações
3. Adicionar novos recursos conforme necessário
4. Configurar alertas personalizados
5. Analisar histórico de métricas
