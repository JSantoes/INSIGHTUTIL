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

## Teste 2: Verificar Frontend

1. Abra `http://localhost:3000` no navegador
2. Verifique se a página carrega
3. Verifique se os dados aparecem nos cards
4. Teste a navegação entre seções:
   - Monitoramento
   - Relatórios
   - Alertas
   - Configurações

## Teste 3: Atualização Automática

1. Na seção "Monitoramento"
2. Verifique se o botão "Auto Refresh" está ativo
3. Observe se os valores são atualizados a cada 3 segundos

## Teste 4: Configurações

1. Vá para "Configurações"
2. Altere o intervalo de atualização
3. Clique em "Salvar Configurações"
4. Volte para "Monitoramento"
5. Verifique se o intervalo mudou

## Checklist de Funcionalidades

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
```

### Problema: Frontend mostra valores em 0

**Solução:**
1. Verificar se o backend está rodando
2. Verificar console do navegador (F12)
3. Verificar se a URL da API está correta em Configurações

### Problema: CORS Error

**Solução:**
Verificar se o `app/main.py` tem a configuração CORS correta.

### Problema: Módulo não encontrado

**Solução Frontend:**
```powershell
npm install
```

**Solução Backend:**
```powershell
pip install -r requirements.txt
```

---

## 🎉 Tudo Funcionando?

Se todos os testes passaram, seu sistema InsightUtil está pronto para uso!

**Próximos passos:**
1. Explorar todas as funcionalidades
2. Personalizar as configurações
3. Adicionar novos recursos conforme necessário
