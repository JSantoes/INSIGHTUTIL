# 🗂️ Guia Completo do Alembic

## O que é Alembic?

Alembic é uma ferramenta de migração de banco de dados para SQLAlchemy. Ela permite:
- ✅ Versionar mudanças no esquema do banco de dados
- ✅ Aplicar/reverter migrações automaticamente
- ✅ Manter o banco de dados sincronizado com os modelos Python

---

## 🚀 Início Rápido

### Opção 1: Usar o Script (Recomendado)

```powershell
# Na raiz do projeto
.\run_alembic.ps1
```

### Opção 2: Comando Manual

```powershell
# Ativar ambiente virtual
.\venv\Scripts\Activate.ps1

# Aplicar migrações
alembic upgrade head
```

---

## 📋 Comandos Alembic Principais

### Aplicar Migrações

```powershell
# Aplicar todas as migrações pendentes
alembic upgrade head

# Aplicar uma migração específica
alembic upgrade +2
```

### Reverter Migrações

```powershell
# Reverter última migração
alembic downgrade -1

# Reverter para uma versão específica
alembic downgrade ae1027a6acf
```

### Visualizar Status

```powershell
# Ver versão atual do banco
alembic current

# Ver histórico de migrações
alembic history

# Ver histórico em formato detalhado
alembic history --verbose
```

### Gerar Novas Migrações

```powershell
# Gerar migração automática baseada em mudanças nos modelos
alembic revision --autogenerate -m "Descrição da mudança"

# Gerar migração manual (para lógica customizada)
alembic revision -m "Descrição da mudança"
```

---

## 📁 Estrutura de Pastas

```
alembic/
├── versions/                    # Arquivos de migração versionados
│   ├── 0001_baseline.py
│   ├── 0002_add_metricas_table.py
│   └── ...
├── env.py                       # Configuração de ambiente
├── script.py.mako               # Template para gerar migrações
└── alembic.ini                  # Configurações principais
```

---

## 🔧 Fluxo de Trabalho Típico

### 1. Modificar um Modelo

Arquivo: `app/models.py`

```python
class Metricas(Base):
    __tablename__ = "metricas"
    
    id = Column(UUID, primary_key=True)
    host = Column(String, primary_key=True)
    valor = Column(Float)  # ← NOVO CAMPO
    timestamp = Column(DateTime, primary_key=True)
```

### 2. Gerar Migração

```powershell
alembic revision --autogenerate -m "Adicionar campo valor na tabela metricas"
```

### 3. Revisar Migração

Arquivo gerado: `alembic/versions/0003_adicionar_campo_valor.py`

```python
def upgrade() -> None:
    op.add_column('metricas', sa.Column('valor', sa.Float(), nullable=True))

def downgrade() -> None:
    op.drop_column('metricas', 'valor')
```

### 4. Aplicar Migração

```powershell
alembic upgrade head
```

---

## ⚠️ Solução de Problemas

### Erro: "No module named alembic"

**Causa:** Alembic não está instalado no ambiente virtual.

**Solução:**
```powershell
pip install -r requirements.txt
```

### Erro: "sqlalchemy.exc.DatabaseError"

**Causa:** Banco de dados não está acessível.

**Solução:**
```powershell
# Verificar .env
cat .env

# Verificar conexão PostgreSQL
# Certifique-se que PostgreSQL está rodando
```

### Erro: "No changes in schema detected"

**Causa:** Alembic não encontrou mudanças nos modelos.

**Solução:**
```powershell
# Verifique se o arquivo foi salvo
# Gere uma migração vazia se necessário
alembic revision -m "Descrição da mudança"

# Edite manualmente o arquivo gerado em alembic/versions/
```

### Conflito de Migrações

**Causa:** Duas migrações foram geradas simultaneamente.

**Solução:**
1. Identifique as migrações conflitantes em `alembic/versions/`
2. Merge manualmente ou delete uma delas
3. Execute: `alembic upgrade head`

---

## 📚 Boas Práticas

### ✅ Recomendado

- ✅ Sempre usar `--autogenerate` para mudanças simples
- ✅ Revisar migrações geradas antes de aplicar
- ✅ Usar mensagens descritivas (`-m "Descrição clara"`)
- ✅ Testar migrações em um banco de dados de desenvolvimento
- ✅ Commit de migrações no Git junto com o código

### ❌ Não Recomendado

- ❌ Não editar migrações já aplicadas
- ❌ Não deletar arquivos de migração
- ❌ Não pular versões ao fazer downgrade
- ❌ Não modificar diretamente o banco sem migração

---

## 🔐 Configuração de Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto:

```env
DATABASE_URL=URL conexão
```

**Importante:**
- O usuário deve ter permissões para criar/modificar tabelas
- O banco de dados deve existir previamente
- Para desenvolvimento, pode usar `postgres:postgres` como credenciais padrão

---

## 📖 Referências

- [Documentação Oficial Alembic](https://alembic.sqlalchemy.org/)
- [SQLAlchemy Models](https://docs.sqlalchemy.org/en/20/)
- [Guia PostgreSQL](https://www.postgresql.org/docs/)

---

## 💡 Dicas Rápidas

| Comando | Descrição |
|---------|-----------|
| `alembic current` | Ver versão atual |
| `alembic history` | Ver histórico completo |
| `alembic upgrade +1` | Aplicar próxima migração |
| `alembic downgrade -1` | Reverter última migração |
| `alembic stamp head` | Marcar como atualizado sem aplicar |

---
**Precisa de ajuda?** Consulte este guia ou execute `alembic --help`
