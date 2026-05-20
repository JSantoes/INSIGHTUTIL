# Guia de Implementação — InsightUtil (Para Agente de IA)

> **Leia este guia inteiro antes de escrever qualquer código.**
> Este documento contém contexto, restrições, decisões de arquitetura e os
> arquivos completos que você deve criar ou modificar.

---

## 1. Contexto do Projeto

**InsightUtil** é um dashboard de monitoramento de infraestrutura de TI.

| Camada | Tecnologia |
|--------|------------|
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic |
| Banco | PostgreSQL 18 + extensão TimescaleDB 2.x |
| Frontend | Vue.js 3, Vite, JavaScript puro (sem TypeScript) |
| OS de dev | Windows (scripts PowerShell) |

O backend já está ~80% funcional. O banco de dados já existe com o schema
aplicado manualmente. Não há nenhuma migração Alembic aplicada até agora.

---

## 2. Regras Absolutas — O Que Você NÃO Deve Tocar

> Qualquer alteração nos itens abaixo pode quebrar o projeto. Não modifique,
> não renomeie, não mova.

```
❌ app/main.py
❌ app/tasks.py
❌ app/routers/system.py
❌ app/routers/metricas.py
❌ app/routers/hosts.py
❌ app/services/monitor.py
❌ app/crud/crud.py
❌ Tudo dentro de resources/ (frontend Vue.js)
❌ index.html
❌ vite.config.js
❌ package.json
❌ start-backend.ps1
❌ start-frontend.ps1
❌ start-all.ps1
```

---

## 3. Estrutura Atual do Projeto (Estado Real)

```
INSIGHTUTIL/
│
├── app/
│   ├── __init__.py
│   ├── main.py                   ← NÃO TOQUE
│   ├── tasks.py                  ← NÃO TOQUE
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── system.py             ← NÃO TOQUE
│   │   ├── metricas.py           ← NÃO TOQUE
│   │   └── hosts.py              ← NÃO TOQUE
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── monitor.py            ← NÃO TOQUE
│   │   └── database.py           ← ATUALIZAR (ver Tarefa 5)
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py            ← ATUALIZAR (ver Tarefa 2)
│   │
│   └── crud/
│       ├── __init__.py
│       └── crud.py               ← NÃO TOQUE
│
├── resources/                    ← NÃO TOQUE (frontend)
├── requirements.txt              ← ATUALIZAR (ver Tarefa 6)
└── ... (demais arquivos raiz)    ← NÃO TOQUE
```

---

## 4. Schema Real do Banco (Fonte da Verdade)

O banco já existe com este schema. **Não altere o banco.** Apenas escreva
código que reflita fielmente o que está aqui.

### 4.1 ENUMs PostgreSQL

```sql
-- Tipo de métrica coletada
CREATE TYPE public.tipo_metrica_enum AS ENUM (
    'cpu_uso', 'ram_uso', 'disco_uso',
    'rede_download', 'rede_upload', 'processos_total'
);

-- Unidade de medida
CREATE TYPE public.unidade_enum AS ENUM (
    'percentual', 'gb', 'mb', 'kbps', 'quantidade'
);

-- Nível de severidade do alerta
CREATE TYPE public.alerta_nivel_enum AS ENUM (
    'info', 'aviso', 'critico'
);

-- Status do alerta
CREATE TYPE public.alerta_status_enum AS ENUM (
    'ativo', 'resolvido', 'ignorado'
);
```

### 4.2 Tabelas

```sql
CREATE TABLE public.usuarios (
    id_user     integer PRIMARY KEY,
    nome        varchar(100) NOT NULL,
    email       varchar(120) NOT NULL UNIQUE,
    senha_hash  varchar(255) NOT NULL,
    papel       varchar(30)  NOT NULL
);

CREATE TABLE public.hosts (
    id_host                 integer PRIMARY KEY,
    nome                    varchar(100) NOT NULL,
    ip                      inet NOT NULL,
    sistema_operacional     varchar(100) NOT NULL,
    ram_total_gb            integer NOT NULL,
    cpu_modelo              varchar(100) NOT NULL,
    cpu_nucleos             integer NOT NULL,
    armazenamento_total_gb  integer NOT NULL,
    gpu_modelo              varchar(100),
    criado_em               timestamp DEFAULT now(),
    ativo                   boolean DEFAULT true
);

CREATE TABLE public.monitora (
    id_user                     integer REFERENCES usuarios ON DELETE CASCADE,
    id_host                     integer REFERENCES hosts    ON DELETE CASCADE,
    data_inicio_monitoramento   timestamp DEFAULT now(),
    PRIMARY KEY (id_user, id_host)
);

-- ⚠️ HYPERTABLE TimescaleDB — particionada por data_coleta
CREATE TABLE public.metricas (
    id_metrica  bigint PRIMARY KEY,   -- PK é APENAS id_metrica
    id_host     integer REFERENCES hosts ON DELETE CASCADE,
    tipo_metrica tipo_metrica_enum NOT NULL,
    valor       double precision NOT NULL,
    unidade     unidade_enum NOT NULL,
    data_coleta timestamp NOT NULL    -- coluna de partição do TimescaleDB
);

CREATE TABLE public.alertas (
    id_alerta     integer PRIMARY KEY,
    id_host       integer REFERENCES hosts ON DELETE CASCADE,
    tipo_metrica  tipo_metrica_enum NOT NULL,
    nivel         alerta_nivel_enum NOT NULL,
    descricao     varchar(255) NOT NULL,
    valor_disparo double precision,
    criado_em     timestamp DEFAULT now(),
    resolvido_em  timestamp,
    status        alerta_status_enum DEFAULT 'ativo'
);

CREATE TABLE public.alertas_usuarios (
    id_user             integer REFERENCES usuarios ON DELETE CASCADE,
    id_alerta           integer REFERENCES alertas  ON DELETE CASCADE,
    data_visualizacao   timestamp DEFAULT now(),
    status              varchar(20) DEFAULT 'nao_lido',
    PRIMARY KEY (id_user, id_alerta)
);
```

### 4.3 Índices

```sql
-- Performance em queries de série temporal
CREATE INDEX metricas_data_coleta_idx ON metricas (data_coleta DESC);

-- Performance em queries de alertas
CREATE INDEX idx_alertas_host   ON alertas (id_host);
CREATE INDEX idx_alertas_ativos ON alertas (status) WHERE status = 'ativo';
```

---

## 5. O Que Será Implementado (Visão Geral)

| # | Tarefa | Arquivo | Ação |
|---|--------|---------|------|
| 1 | ENUMs isolados | `app/models/enums.py` | **CRIAR** |
| 2 | Schemas Pydantic limpos | `app/models/schemas.py` | **ATUALIZAR** |
| 3 | Modelos SQLAlchemy corrigidos | `app/models/models.py` | **CRIAR/SUBSTITUIR** |
| 4 | Migração baseline Alembic | `alembic/versions/0001_baseline.py` + env | **CRIAR** |
| 5 | Database service atualizado | `app/services/database.py` | **ATUALIZAR** |
| 6 | Requirements atualizado | `requirements.txt` | **ATUALIZAR** |

---

## 6. Tarefas Detalhadas

---

### TAREFA 1 — Criar `app/models/enums.py`

**Por quê:** Os ENUMs são usados em dois lugares — modelos SQLAlchemy e schemas
Pydantic. Ter uma fonte única evita divergência e importação circular.

**Crie o arquivo** `app/models/enums.py` com este conteúdo exato:

```python
"""
InsightUtil — ENUMs

Fonte única de verdade para todos os tipos enumerados do projeto.
Os valores aqui devem ser IDÊNTICOS aos definidos no PostgreSQL.

Importado por:
- app/models/models.py  (SQLAlchemy: tipagem das colunas)
- app/models/schemas.py (Pydantic: validação de request/response)
"""

import enum


class TipoMetricaEnum(str, enum.Enum):
    cpu_uso         = "cpu_uso"
    ram_uso         = "ram_uso"
    disco_uso       = "disco_uso"
    rede_download   = "rede_download"
    rede_upload     = "rede_upload"
    processos_total = "processos_total"


class UnidadeEnum(str, enum.Enum):
    percentual  = "percentual"
    gb          = "gb"
    mb          = "mb"
    kbps        = "kbps"
    quantidade  = "quantidade"


class AlertaNivelEnum(str, enum.Enum):
    info   = "info"
    aviso  = "aviso"
    critico = "critico"


class AlertaStatusEnum(str, enum.Enum):
    ativo     = "ativo"
    resolvido = "resolvido"
    ignorado  = "ignorado"
```

**Notas importantes:**
- Herdar de `(str, enum.Enum)` — não apenas `enum.Enum`. Isso permite que o
  Pydantic serialize os valores como string JSON e que o SQLAlchemy compare
  corretamente com os valores do banco.
- Os valores string devem ser **exatamente iguais** aos do `CREATE TYPE` no PostgreSQL.

---

### TAREFA 2 — Atualizar `app/models/schemas.py`

**Por quê:** O arquivo atual define os ENUMs diretamente. Eles precisam ser
removidos daqui e importados do `enums.py`. Os schemas Pydantic existentes
devem ser **preservados integralmente**.

**Instruções:**

1. Abra `app/models/schemas.py`.
2. Localize as definições dos 4 ENUMs (`TipoMetricaEnum`, `UnidadeEnum`,
   `AlertaNivelEnum`, `AlertaStatusEnum`).
3. **Remova** as definições locais desses ENUMs.
4. **Adicione** no topo do arquivo (após os imports existentes):
   ```python
   from app.models.enums import (
       TipoMetricaEnum,
       UnidadeEnum,
       AlertaNivelEnum,
       AlertaStatusEnum,
   )
   ```
5. **Não altere** nenhum outro código do arquivo — schemas Pydantic, funções,
   outros imports — apenas essa troca de definição por importação.

**Validação:** Após a mudança, `from app.models.schemas import TipoMetricaEnum`
deve continuar funcionando normalmente (reexportação via import).

---

### TAREFA 3 — Criar `app/models/models.py`

**Por quê:** O arquivo atual do usuário tem 7 problemas que causarão bugs em
produção. Veja a lista de correções abaixo antes de escrever o código.

#### Correções aplicadas em relação ao código original do usuário:

| # | Problema | Código original | Código correto |
|---|----------|-----------------|----------------|
| 1 | `data_coleta` com `primary_key=True` incorreto | `Column(DateTime, primary_key=True)` | `Column(DateTime, nullable=False)` |
| 2 | `datetime.utcnow` deprecated no Python 3.12+ | `default=datetime.utcnow` | `server_default=text("now()")` |
| 3 | `Float` ≠ `double precision` do PostgreSQL | `Column(Float)` | `Column(Double)` |
| 4 | API legada do SQLAlchemy 1.x | `declarative_base()` | `class Base(DeclarativeBase)` |
| 5 | ENUMs sem `create_type=False` | `Enum(TipoMetricaEnum, name="...")` | `Enum(..., create_type=False)` |
| 6 | Modelos faltando | Sem `Usuario`, `Monitora`, `AlertaUsuario` | Todos os 6 modelos presentes |
| 7 | Sem cascade ORM nos relacionamentos | `relationship("X")` | `relationship("X", cascade="all, delete-orphan")` |

**Detalhe crítico sobre o item 1 (TimescaleDB + PK):**
O comentário no código original dizia "Exigência do TimescaleDB". Isso está
**errado**. O que o TimescaleDB exige é que a coluna de partição (`data_coleta`)
esteja incluída em qualquer constraint UNIQUE ou PRIMARY KEY composta — mas o
schema real do banco mostra `PRIMARY KEY (id_metrica)` apenas. Adicionar
`primary_key=True` em `data_coleta` faz o SQLAlchemy entender PK composta
`(id_metrica, data_coleta)`, divergindo do banco e quebrando queries de ORM.

**Detalhe sobre o item 5 (`create_type=False`):**
Os ENUMs já existem no PostgreSQL (criados pelo schema). Se `create_type` não
for `False`, o SQLAlchemy tentará recriar os types em certas operações de
metadados (como `Base.metadata.create_all()`), lançando erro de conflito.

**Crie o arquivo** `app/models/models.py` com este conteúdo:

```python
"""
InsightUtil — Modelos SQLAlchemy (ORM)

Representa fielmente o schema do banco PostgreSQL + TimescaleDB.
NÃO use este arquivo para validação de API — use app/models/schemas.py.

Notas sobre tipos especiais:
- hosts.ip         : tipo INET nativo do PostgreSQL
- metricas         : TimescaleDB hypertable (particionada por data_coleta)
- metricas.valor   : Double (double precision) — não Float
- todos os ENUMs   : create_type=False (já existem no banco)
"""

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Double,
    Enum,
    ForeignKey,
    Integer,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import DeclarativeBase, relationship


# ---------------------------------------------------------------------------
# ENUMs — importados de enums.py (fonte única de verdade)
# ---------------------------------------------------------------------------
from app.models.enums import (
    AlertaNivelEnum,
    AlertaStatusEnum,
    TipoMetricaEnum,
    UnidadeEnum,
)


# ---------------------------------------------------------------------------
# Base declarativa (SQLAlchemy 2.0)
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Helpers de ENUM para reutilização
# Sempre com create_type=False — os types já existem no PostgreSQL
# ---------------------------------------------------------------------------

def _pg_enum(enum_class, name):
    return Enum(enum_class, name=name, create_type=False)


# ===========================================================================
# MODELOS
# ===========================================================================

class Usuario(Base):
    __tablename__ = "usuarios"

    id_user    = Column(Integer, primary_key=True, autoincrement=True)
    nome       = Column(String(100), nullable=False)
    email      = Column(String(120), nullable=False, unique=True)
    senha_hash = Column(String(255), nullable=False)
    papel      = Column(String(30),  nullable=False)

    monitora          = relationship("Monitora",       back_populates="usuario",
                                     cascade="all, delete-orphan")
    alertas_usuarios  = relationship("AlertaUsuario",  back_populates="usuario",
                                     cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Usuario id={self.id_user} email={self.email!r}>"


class Host(Base):
    __tablename__ = "hosts"

    id_host                = Column(Integer, primary_key=True, autoincrement=True)
    nome                   = Column(String(100), nullable=False)
    ip                     = Column(INET,        nullable=False)
    sistema_operacional    = Column(String(100), nullable=False)
    ram_total_gb           = Column(Integer,     nullable=False)
    cpu_modelo             = Column(String(100), nullable=False)
    cpu_nucleos            = Column(Integer,     nullable=False)
    armazenamento_total_gb = Column(Integer,     nullable=False)
    gpu_modelo             = Column(String(100), nullable=True)
    criado_em              = Column(DateTime,    nullable=False,
                                    server_default=text("now()"))
    ativo                  = Column(Boolean,     nullable=False,
                                    server_default=text("true"))

    metricas         = relationship("Metrica",       back_populates="host",
                                    cascade="all, delete-orphan")
    alertas          = relationship("Alerta",        back_populates="host",
                                    cascade="all, delete-orphan")
    monitora         = relationship("Monitora",      back_populates="host",
                                    cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Host id={self.id_host} nome={self.nome!r} ip={self.ip!r}>"


class Monitora(Base):
    """Associação N:N entre usuários e hosts monitorados."""

    __tablename__ = "monitora"

    id_user                   = Column(Integer,
                                       ForeignKey("usuarios.id_user", ondelete="CASCADE"),
                                       primary_key=True)
    id_host                   = Column(Integer,
                                       ForeignKey("hosts.id_host", ondelete="CASCADE"),
                                       primary_key=True)
    data_inicio_monitoramento = Column(DateTime, nullable=False,
                                       server_default=text("now()"))

    usuario = relationship("Usuario", back_populates="monitora")
    host    = relationship("Host",    back_populates="monitora")

    def __repr__(self):
        return f"<Monitora user={self.id_user} host={self.id_host}>"


class Metrica(Base):
    """
    Série temporal de métricas.

    ⚠️  Esta tabela é uma TimescaleDB HYPERTABLE particionada por data_coleta.
    - O PRIMARY KEY do banco é apenas (id_metrica)
    - data_coleta NÃO é PK — é a coluna de partição do TimescaleDB
    - A conversão para hypertable é feita na migração Alembic via op.execute()
    """

    __tablename__ = "metricas"

    id_metrica   = Column(BigInteger, primary_key=True, autoincrement=True)
    id_host      = Column(Integer,
                          ForeignKey("hosts.id_host", ondelete="CASCADE"),
                          nullable=False)
    tipo_metrica = Column(_pg_enum(TipoMetricaEnum, "tipo_metrica_enum"),
                          nullable=False)
    valor        = Column(Double,   nullable=False)   # double precision
    unidade      = Column(_pg_enum(UnidadeEnum, "unidade_enum"),
                          nullable=False)
    data_coleta  = Column(DateTime, nullable=False)   # partição TimescaleDB — NÃO é PK

    host = relationship("Host", back_populates="metricas")

    def __repr__(self):
        return (f"<Metrica id={self.id_metrica} host={self.id_host} "
                f"tipo={self.tipo_metrica!r} valor={self.valor}>")


class Alerta(Base):
    __tablename__ = "alertas"

    id_alerta    = Column(Integer, primary_key=True, autoincrement=True)
    id_host      = Column(Integer,
                          ForeignKey("hosts.id_host", ondelete="CASCADE"),
                          nullable=False)
    tipo_metrica = Column(_pg_enum(TipoMetricaEnum, "tipo_metrica_enum"),
                          nullable=False)
    nivel        = Column(_pg_enum(AlertaNivelEnum, "alerta_nivel_enum"),
                          nullable=False)
    descricao    = Column(String(255), nullable=False)
    valor_disparo = Column(Double,  nullable=True)
    criado_em    = Column(DateTime, nullable=False, server_default=text("now()"))
    resolvido_em = Column(DateTime, nullable=True)
    status       = Column(_pg_enum(AlertaStatusEnum, "alerta_status_enum"),
                          nullable=False,
                          server_default=text("'ativo'"))

    host             = relationship("Host",         back_populates="alertas")
    alertas_usuarios = relationship("AlertaUsuario", back_populates="alerta",
                                    cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Alerta id={self.id_alerta} nivel={self.nivel!r} status={self.status!r}>"


class AlertaUsuario(Base):
    """Associação N:N entre alertas e usuários (controle de leitura)."""

    __tablename__ = "alertas_usuarios"

    id_user           = Column(Integer,
                               ForeignKey("usuarios.id_user", ondelete="CASCADE"),
                               primary_key=True)
    id_alerta         = Column(Integer,
                               ForeignKey("alertas.id_alerta", ondelete="CASCADE"),
                               primary_key=True)
    data_visualizacao = Column(DateTime, nullable=False,
                               server_default=text("now()"))
    status            = Column(String(20), nullable=False,
                               server_default=text("'nao_lido'"))

    usuario = relationship("Usuario", back_populates="alertas_usuarios")
    alerta  = relationship("Alerta",  back_populates="alertas_usuarios")

    def __repr__(self):
        return (f"<AlertaUsuario user={self.id_user} "
                f"alerta={self.id_alerta} status={self.status!r}>")
```

---

### TAREFA 4 — Criar sistema Alembic

Crie os seguintes arquivos **na raiz do projeto** (mesmo nível de `app/`).

#### 4.1 — `alembic.ini`

```ini
# InsightUtil — Alembic Configuration

[alembic]
script_location = alembic
file_template = %%(year)d%%(month).2d%%(day).2d_%%(rev)s_%%(slug)s
output_encoding = utf-8

# URL padrão (sobrescrita pela variável DATABASE_URL no env.py)
sqlalchemy.url = postgresql+psycopg2://postgres:postgres@localhost:5432/insightutil

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

#### 4.2 — `alembic/env.py`

```python
"""
InsightUtil — Alembic Environment

Suporte a:
- TimescaleDB: garante extensão antes de qualquer migração
- DATABASE_URL via variável de ambiente
- Autogenerate via modelos SQLAlchemy
- Filtragem de tabelas internas do TimescaleDB
"""

import os
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool, text

# Adiciona raiz do projeto ao path para importar os modelos
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models.models import Base  # noqa: E402

config = context.config

# Permite sobrescrever a URL pelo ambiente (dev/homolog/prod)
if os.getenv("DATABASE_URL"):
    config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Prefixos de tabelas internas do TimescaleDB — ignoradas pelo autogenerate
TIMESCALE_IGNORE_SCHEMAS = {"_timescaledb_catalog", "_timescaledb_internal"}
TIMESCALE_IGNORE_PREFIXES = ("_hyper_", "_compressed_hypertable_", "_dist_hyper_")


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "schema" and name in TIMESCALE_IGNORE_SCHEMAS:
        return False
    if type_ == "table":
        schema = getattr(object, "schema", None)
        if schema in TIMESCALE_IGNORE_SCHEMAS:
            return False
        if any(name.startswith(p) for p in TIMESCALE_IGNORE_PREFIXES):
            return False
    return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        # Garante que TimescaleDB existe antes de qualquer migração
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE"))
        connection.commit()

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

#### 4.3 — `alembic/script.py.mako`

```
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

#### 4.4 — `alembic/versions/0001_baseline.py`

> **ATENÇÃO:** Esta migração representa o estado atual do banco.
> - Para **novos ambientes** (banco zerado): `alembic upgrade head` cria tudo.
> - Para o **ambiente existente** (banco já tem o schema): `alembic stamp 0001`
>   (registra a migração como aplicada sem executar DDL).

```python
"""Schema baseline InsightUtil v0.0.1

Representa o schema completo já existente no banco de produção/dev.

Para ambientes que já têm o schema aplicado:
    alembic stamp 0001

Para novos ambientes (banco zerado):
    alembic upgrade head

Revision ID: 0001
Revises: —
Create Date: 2026-05-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import INET
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # ------------------------------------------------------------------
    # Extensão TimescaleDB
    # ------------------------------------------------------------------
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")

    # ------------------------------------------------------------------
    # ENUMs PostgreSQL
    # Ordem: criar antes das tabelas que os usam
    # ------------------------------------------------------------------
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.tipo_metrica_enum AS ENUM (
                'cpu_uso','ram_uso','disco_uso',
                'rede_download','rede_upload','processos_total'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.unidade_enum AS ENUM (
                'percentual','gb','mb','kbps','quantidade'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.alerta_nivel_enum AS ENUM (
                'info','aviso','critico'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.alerta_status_enum AS ENUM (
                'ativo','resolvido','ignorado'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    # ------------------------------------------------------------------
    # Tabelas (ordem respeitando FKs)
    # ------------------------------------------------------------------

    op.create_table("usuarios",
        sa.Column("id_user",    sa.Integer(),     primary_key=True, autoincrement=True),
        sa.Column("nome",       sa.String(100),   nullable=False),
        sa.Column("email",      sa.String(120),   nullable=False),
        sa.Column("senha_hash", sa.String(255),   nullable=False),
        sa.Column("papel",      sa.String(30),    nullable=False),
        sa.UniqueConstraint("email", name="usuarios_email_key"),
        sa.PrimaryKeyConstraint("id_user", name="usuarios_pkey"),
        if_exists="skip",
    )

    op.create_table("hosts",
        sa.Column("id_host",                sa.Integer(),    primary_key=True, autoincrement=True),
        sa.Column("nome",                   sa.String(100),  nullable=False),
        sa.Column("ip",                     INET(),          nullable=False),
        sa.Column("sistema_operacional",    sa.String(100),  nullable=False),
        sa.Column("ram_total_gb",           sa.Integer(),    nullable=False),
        sa.Column("cpu_modelo",             sa.String(100),  nullable=False),
        sa.Column("cpu_nucleos",            sa.Integer(),    nullable=False),
        sa.Column("armazenamento_total_gb", sa.Integer(),    nullable=False),
        sa.Column("gpu_modelo",             sa.String(100),  nullable=True),
        sa.Column("criado_em",              sa.DateTime(),   nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("ativo",                  sa.Boolean(),    nullable=False,
                  server_default=sa.text("true")),
        sa.PrimaryKeyConstraint("id_host", name="hosts_pkey"),
        if_exists="skip",
    )

    op.create_table("monitora",
        sa.Column("id_user",  sa.Integer(), nullable=False),
        sa.Column("id_host",  sa.Integer(), nullable=False),
        sa.Column("data_inicio_monitoramento", sa.DateTime(), nullable=False,
                  server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_user"], ["usuarios.id_user"],
                                name="monitora_id_user_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="monitora_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_user", "id_host", name="monitora_pkey"),
        if_exists="skip",
    )

    op.create_table("metricas",
        sa.Column("id_metrica",   sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_host",      sa.Integer(),    nullable=False),
        sa.Column("tipo_metrica", sa.Enum("cpu_uso","ram_uso","disco_uso",
                                          "rede_download","rede_upload","processos_total",
                                          name="tipo_metrica_enum", create_type=False),
                  nullable=False),
        sa.Column("valor",        sa.Double(),     nullable=False),
        sa.Column("unidade",      sa.Enum("percentual","gb","mb","kbps","quantidade",
                                          name="unidade_enum", create_type=False),
                  nullable=False),
        sa.Column("data_coleta",  sa.DateTime(),   nullable=False),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="metricas_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_metrica", name="metricas_pkey"),
        if_exists="skip",
    )

    op.create_table("alertas",
        sa.Column("id_alerta",     sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_host",       sa.Integer(), nullable=False),
        sa.Column("tipo_metrica",  sa.Enum("cpu_uso","ram_uso","disco_uso",
                                           "rede_download","rede_upload","processos_total",
                                           name="tipo_metrica_enum", create_type=False),
                  nullable=False),
        sa.Column("nivel",         sa.Enum("info","aviso","critico",
                                           name="alerta_nivel_enum", create_type=False),
                  nullable=False),
        sa.Column("descricao",     sa.String(255), nullable=False),
        sa.Column("valor_disparo", sa.Double(),    nullable=True),
        sa.Column("criado_em",     sa.DateTime(),  nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("resolvido_em",  sa.DateTime(),  nullable=True),
        sa.Column("status",        sa.Enum("ativo","resolvido","ignorado",
                                           name="alerta_status_enum", create_type=False),
                  nullable=False,
                  server_default=sa.text("'ativo'")),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="alertas_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_alerta", name="alertas_pkey"),
        if_exists="skip",
    )

    op.create_table("alertas_usuarios",
        sa.Column("id_user",           sa.Integer(),  nullable=False),
        sa.Column("id_alerta",         sa.Integer(),  nullable=False),
        sa.Column("data_visualizacao", sa.DateTime(), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("status",            sa.String(20), nullable=False,
                  server_default=sa.text("'nao_lido'")),
        sa.ForeignKeyConstraint(["id_user"],  ["usuarios.id_user"],
                                name="alertas_usuarios_id_user_fkey",  ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_alerta"], ["alertas.id_alerta"],
                                name="alertas_usuarios_id_alerta_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_user", "id_alerta", name="alertas_usuarios_pkey"),
        if_exists="skip",
    )

    # ------------------------------------------------------------------
    # TimescaleDB — hypertable + compressão + política
    # ------------------------------------------------------------------
    op.execute("""
        SELECT create_hypertable(
            'metricas', 'data_coleta',
            chunk_time_interval => INTERVAL '7 days',
            if_not_exists => TRUE
        )
    """)

    op.execute("""
        ALTER TABLE metricas SET (
            timescaledb.compress,
            timescaledb.compress_segmentby = 'id_host',
            timescaledb.compress_orderby   = 'data_coleta DESC'
        )
    """)

    op.execute("""
        SELECT add_compression_policy(
            'metricas',
            INTERVAL '7 days',
            if_not_exists => TRUE
        )
    """)

    # ------------------------------------------------------------------
    # Índices
    # ------------------------------------------------------------------
    op.execute("CREATE INDEX IF NOT EXISTS metricas_data_coleta_idx ON metricas (data_coleta DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_alertas_host   ON alertas (id_host)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_alertas_ativos ON alertas (status) WHERE status = 'ativo'")


def downgrade() -> None:
    op.execute("SELECT remove_compression_policy('metricas', if_not_exists => TRUE)")
    op.drop_table("alertas_usuarios")
    op.drop_table("alertas")
    op.drop_table("metricas")
    op.drop_table("monitora")
    op.drop_table("hosts")
    op.drop_table("usuarios")
    op.execute("DROP TYPE IF EXISTS alerta_status_enum")
    op.execute("DROP TYPE IF EXISTS alerta_nivel_enum")
    op.execute("DROP TYPE IF EXISTS unidade_enum")
    op.execute("DROP TYPE IF EXISTS tipo_metrica_enum")
```

---

### TAREFA 5 — Atualizar `app/services/database.py`

**Substitua o conteúdo** pelo seguinte. Este arquivo gerencia engine, sessões
e health check. O `get_db()` é injetado via `Depends()` nos routers.

```python
"""
InsightUtil — Serviço de Banco de Dados

Gerencia a engine SQLAlchemy e ciclo de vida das sessões.
DATABASE_URL tem prioridade sobre o valor padrão definido aqui.
"""

import os
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/insightutil",
)

engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependência FastAPI. Uso: db: Session = Depends(get_db)"""
    db: Session = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def get_db_context():
    """Context manager para uso em scripts e tasks fora dos routers."""
    db: Session = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_db_connection() -> bool:
    """Health check — usado em GET /health."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
```

---

### TAREFA 6 — Atualizar `requirements.txt`

**Adicione** as dependências faltantes. Preserve todas as que já existem.
O arquivo final deve conter pelo menos:

```
fastapi
uvicorn
psutil
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.0
alembic>=1.13.0
```

Se o arquivo já tiver versões fixadas para fastapi/uvicorn/psutil, mantenha-as
e apenas adicione as 3 linhas novas.

---

## 7. Estrutura Final Após Implementação

```
INSIGHTUTIL/
│
├── app/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── enums.py        ← NOVO
│   │   ├── models.py       ← NOVO (substituiu o rascunho)
│   │   └── schemas.py      ← ATUALIZADO (ENUMs agora importados)
│   │
│   └── services/
│       └── database.py     ← ATUALIZADO
│
├── alembic/                ← NOVO
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_baseline.py
│
├── alembic.ini             ← NOVO
└── requirements.txt        ← ATUALIZADO
```

---

## 8. Validação — Checklist Após Implementação

Execute cada item na ordem. Todos devem passar antes de considerar concluído.

```bash
# 1. Sintaxe Python (rode na raiz do projeto)
python -m py_compile app/models/enums.py
python -m py_compile app/models/models.py
python -m py_compile app/services/database.py
python -m py_compile alembic/env.py
python -m py_compile alembic/versions/0001_baseline.py

# 2. Imports funcionando
python -c "from app.models.enums import TipoMetricaEnum; print('ENUMs OK')"
python -c "from app.models.models import Base, Host, Metrica; print('Models OK')"

# 3. Alembic reconhece a migração
alembic history
# Deve mostrar: 0001 -> (head), Schema baseline InsightUtil v0.0.1

# 4a. Para banco EXISTENTE (seu ambiente atual)
alembic stamp 0001
alembic current
# Deve mostrar: 0001 (head)

# 4b. Para banco ZERADO (dev front-end — banco novo)
# alembic upgrade head
```

---

## 9. Perguntas Frequentes para o Agente

**P: Posso renomear `app/models/schemas.py` para `app/models/pydantic_schemas.py`?**
R: Não. Pode haver imports em outros arquivos que não foram listados aqui.
Altere apenas o conteúdo, não o nome.

**P: O `alembic/script.py.mako` parece diferente — é Python?**
R: Não é Python puro, é um template Mako. Copie exatamente como está, incluindo
os `${...}` — eles são processados pelo Alembic em tempo de execução.

**P: Devo rodar `alembic upgrade head` no ambiente do usuário?**
R: Não. Apenas crie os arquivos. O usuário roda `alembic stamp 0001` porque o
banco já tem o schema. `alembic upgrade head` é para ambientes novos.

**P: Posso adicionar imports em `app/routers/metricas.py` para usar os novos models?**
R: Não está no escopo deste guia. Somente os arquivos listados na seção 5 devem
ser criados ou modificados.
```
