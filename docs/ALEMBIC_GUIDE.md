# 🗂️ Guia Completo do Alembic — InsightUtil

O **Alembic** gerencia o versionamento e as migrações do schema PostgreSQL + **TimescaleDB** do **InsightUtil**, mantendo o banco sincronizado com os modelos SQLAlchemy em `app/models/models.py`.

---

## 🚀 Início Rápido

### Opção 1: Script PowerShell (Recomendado)

```powershell
# Na raiz do projeto (aplica upgrade head por padrão)
.\run_alembic.ps1

# Ou passando outro comando Alembic:
.\run_alembic.ps1 "current"
.\run_alembic.ps1 "history"
```

O script `run_alembic.ps1`:
- Detecta automaticamente `venv` ou `.venv`
- Verifica se o Alembic está instalado
- Executa `alembic <comando>` com encoding UTF-8

### Opção 2: Comando Manual

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

---

## 📋 Histórico Atual de Migrações (`alembic/versions/`)

| Arquivo | Escopo Principal |
|---|---|
| `0001_baseline.py` | Schema inicial, ENUMs, hypertable `metricas` (TimescaleDB) e índices |
| `0002_add_default_timestamp_to_metricas_data_.py` | Default `now()` em `metricas.data_coleta` |
| `20260527_2fa619fe216a_add_table_refreshtokens.py` | Tabela `refresh_tokens` para rotação JWT |
| `20260603_add_mac_address_to_hosts.py` | Coluna `mac_address` única em `hosts` |
| `20261006_0004_add_setores.py` | Tabela `setores` e FK `hosts.id_setor` (`ON DELETE SET NULL`) |
| `20261016_0005_add_auth_constraints_and_agent_keys.py` | Constraints de autenticação e tabela `agent_keys` |
| `20261201_0006_add_setor_cidr_and_dominios_bloqueados.py` | `cidr_block`/`capacidade_hosts` em `setores` e tabela `dominios_bloqueados` |
| `20261202_0007_multi_tenant_oraculo_auditoria_lgpd.py` | Multi-tenancy (`organizacoes`), `logs_auditoria`, campos LGPD em `usuarios` e vínculos `id_org` |

---

## ⚙️ Como o `alembic/env.py` Funciona

1. **Carregamento de `.env`**: utiliza `app/core/runtime_paths.py` (`load_app_env()`), funcionando tanto em desenvolvimento quanto em instâncias instaladas via `InsightUtil-Setup.msi`.
2. **Normalização de Driver**: como o Alembic roda de forma síncrona, `env.py` converte automaticamente `DATABASE_URL` com `postgres://`, `postgresql://` ou `postgresql+asyncpg://` para `postgresql+psycopg2://`.
3. **Filtro TimescaleDB**: `include_object` ignora schemas e tabelas internas do TimescaleDB (`_timescaledb_catalog`, `_timescaledb_internal`, `_hyper_*`, etc.) durante `--autogenerate`.

---

## 🔧 Fluxo de Trabalho para Novas Migrações

### 1. Alterar o modelo em `app/models/models.py`
*(Caso adicione ou altere ENUMs, mantenha `app/models/enums.py` sincronizado com os tipos do PostgreSQL.)*

### 2. Gerar a migração
```powershell
alembic revision --autogenerate -m "descricao_da_mudanca"
```

### 3. Revisar o arquivo gerado em `alembic/versions/`
Verifique `upgrade()` e `downgrade()` antes de aplicar (especialmente alterações em ENUMs ou hypertables).

### 4. Aplicar no banco
```powershell
alembic upgrade head
```

---

## 📋 Comandos Principais

| Comando | Descrição |
|---|---|
| `alembic current` | Mostra a revisão atual aplicada no banco |
| `alembic history --verbose` | Lista histórico completo de revisões |
| `alembic upgrade head` | Aplica todas as migrações pendentes |
| `alembic upgrade +1` | Aplica apenas a próxima revisão |
| `alembic downgrade -1` | Reverte a última revisão |
| `alembic stamp head` | Marca o banco na revisão mais recente sem executar SQL |

---

## ⚠️ Solução de Problemas

- **Erro de conexão / `DatabaseError`**: confirme que o PostgreSQL está ativo, o banco existe e `DATABASE_URL` no `.env` está correta.
- **`No module named alembic`**: ative o ambiente virtual e execute `pip install -r requirements.txt`.
- **Em produção (Render / MSI)**: no Render (`render.yaml`) e no `InsightUtil-Setup.msi`, `alembic upgrade head` é executado automaticamente antes de iniciar o Uvicorn.
