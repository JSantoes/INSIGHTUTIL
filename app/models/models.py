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
from sqlalchemy import PrimaryKeyConstraint  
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

class Organizacao(Base):
    """Organização / Instância (isolamento multi-tenant e tutela de hosts)."""

    __tablename__ = "organizacoes"

    id_org                = Column(Integer, primary_key=True, autoincrement=True)
    nome                  = Column(String(120), nullable=False)
    slug                  = Column(String(120), nullable=False, unique=True)
    enrollment_key_hash   = Column(String(64),  nullable=True, unique=True)
    enrollment_key_prefix = Column(String(16),  nullable=True)
    versao_app            = Column(String(30),  nullable=True, server_default=text("'1.0.0'"))
    origem_instalacao     = Column(String(60),  nullable=True, server_default=text("'web'"))
    ativo                 = Column(Boolean,     nullable=False, server_default=text("true"))
    criado_em             = Column(DateTime,    nullable=False, server_default=text("now()"))
    ultima_atividade      = Column(DateTime,    nullable=True)

    usuarios            = relationship("Usuario", back_populates="organizacao")
    setores             = relationship("Setor", back_populates="organizacao")
    hosts               = relationship("Host", back_populates="organizacao")
    dominios_bloqueados = relationship("DominioBloqueado", back_populates="organizacao")

    def __repr__(self):
        return f"<Organizacao id={self.id_org} slug={self.slug!r}>"


class Usuario(Base):
    __tablename__ = "usuarios"

    id_user             = Column(Integer, primary_key=True, autoincrement=True)
    id_org              = Column(Integer, ForeignKey("organizacoes.id_org", ondelete="SET NULL"), nullable=True)
    nome                = Column(String(100), nullable=False)
    email               = Column(String(120), nullable=False, unique=True)
    senha_hash          = Column(String(255), nullable=False)
    papel               = Column(String(30),  nullable=False)
    ativo               = Column(Boolean,     nullable=False, server_default=text("true"))
    criado_em           = Column(DateTime,    nullable=False, server_default=text("now()"))
    consentimento_lgpd  = Column(Boolean,     nullable=False, server_default=text("false"))
    consentimento_lgpd_em = Column(DateTime,  nullable=True)
    versao_termos       = Column(String(20),  nullable=True)
    anonimizado_em      = Column(DateTime,    nullable=True)

    organizacao       = relationship("Organizacao",    back_populates="usuarios")
    monitora          = relationship("Monitora",       back_populates="usuario",
                                     cascade="all, delete-orphan")
    alertas_usuarios  = relationship("AlertaUsuario",  back_populates="usuario",
                                     cascade="all, delete-orphan")
    refresh_tokens    = relationship("RefreshToken",   back_populates="usuario",
                                     cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Usuario id={self.id_user} email={self.email!r} papel={self.papel!r}>"


class Setor(Base):
    __tablename__ = "setores"

    id_setor         = Column(Integer, primary_key=True, autoincrement=True)
    id_org           = Column(Integer, ForeignKey("organizacoes.id_org", ondelete="SET NULL"), nullable=True)
    nome             = Column(String(100), nullable=False)
    descricao        = Column(String(255), nullable=True)
    cidr_block       = Column(String(43),  nullable=True)
    capacidade_hosts = Column(Integer,     nullable=True)
    ativo            = Column(Boolean, nullable=False, server_default=text("true"))
    criado_em        = Column(DateTime, nullable=False, server_default=text("now()"))

    organizacao         = relationship("Organizacao", back_populates="setores")
    hosts               = relationship("Host", back_populates="setor")
    dominios_bloqueados = relationship("DominioBloqueado", back_populates="setor")


class Host(Base):
    __tablename__ = "hosts"

    id_host                = Column(Integer, primary_key=True, autoincrement=True)
    id_org                 = Column(Integer, ForeignKey("organizacoes.id_org", ondelete="SET NULL"), nullable=True)
    owner_user_id          = Column(Integer, ForeignKey("usuarios.id_user", ondelete="SET NULL"), nullable=True)
    id_setor               = Column(Integer, ForeignKey("setores.id_setor", ondelete="SET NULL"), nullable=True)
    nome                   = Column(String(100), nullable=False)
    ip                     = Column(INET,        nullable=False)
    sistema_operacional    = Column(String(100), nullable=False)
    ram_total_gb           = Column(Integer,     nullable=False)
    cpu_modelo             = Column(String(100), nullable=False)
    cpu_nucleos            = Column(Integer,     nullable=False)
    armazenamento_total_gb = Column(Integer,     nullable=False)
    gpu_modelo             = Column(String(100), nullable=True)
    mac_address            = Column(String(17),  nullable=False, unique=True)
    criado_em              = Column(DateTime,    nullable=False,
                                    server_default=text("now()"))
    ativo                  = Column(Boolean,     nullable=False,
                                    server_default=text("true"))

    organizacao      = relationship("Organizacao",   back_populates="hosts")
    setor            = relationship("Setor",         back_populates="hosts")
    metricas         = relationship("Metrica",       back_populates="host",
                                    cascade="all, delete-orphan")
    alertas          = relationship("Alerta",        back_populates="host",
                                    cascade="all, delete-orphan")
    monitora         = relationship("Monitora",      back_populates="host",
                                    cascade="all, delete-orphan")
    agent_keys       = relationship("AgentKey",      back_populates="host",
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
    - PK composta: (id_metrica, id_host, tipo_metrica, data_coleta)
    - A conversão para hypertable é feita na migração Alembic via op.execute()
    - Índices gerenciados pela migration 0001 via raw SQL (CREATE INDEX IF NOT EXISTS)
    """
    __tablename__ = "metricas"
    __table_args__ = (
        PrimaryKeyConstraint(
            "id_metrica", "id_host", "tipo_metrica", "data_coleta",
            name="metricas_pkey"
        ),
    )

    id_metrica   = Column(BigInteger, autoincrement=True)
    id_host      = Column(Integer,
                          ForeignKey("hosts.id_host", ondelete="CASCADE"),
                          nullable=False)
    tipo_metrica = Column(_pg_enum(TipoMetricaEnum, "tipo_metrica_enum"),
                          nullable=False)
    valor        = Column(Double, nullable=False)
    unidade      = Column(_pg_enum(UnidadeEnum, "unidade_enum"),
                          nullable=False)
    data_coleta  = Column(DateTime, nullable=False,
                          server_default=text("now()"))

    host = relationship("Host", back_populates="metricas")

    def __repr__(self):
        return (f"<Metrica id={self.id_metrica} host={self.id_host} "
                f"tipo={self.tipo_metrica!r} valor={self.valor}>")

class Alerta(Base):
    __tablename__ = "alertas"
    # Índices gerenciados pela migration 0001 via raw SQL (CREATE INDEX IF NOT EXISTS)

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


class RefreshToken(Base):
    """
    Tokens de refresh para renovação de access tokens.
    Suporta rotação: tokens revogados não podem ser reutilizados.
    """
    __tablename__ = "refresh_tokens"

    id        = Column(Integer,     primary_key=True, autoincrement=True)
    id_user   = Column(Integer,
                       ForeignKey("usuarios.id_user", ondelete="CASCADE"),
                       nullable=False)
    token     = Column(String(500), nullable=False, unique=True)
    expira_em = Column(DateTime,    nullable=False)
    criado_em = Column(DateTime,    nullable=False, server_default=text("now()"))
    revogado  = Column(Boolean,     nullable=False, server_default=text("false"))

    usuario = relationship("Usuario", back_populates="refresh_tokens")

    def __repr__(self):
        return f"<RefreshToken id={self.id} user={self.id_user} revogado={self.revogado}>"


class AgentKey(Base):
    __tablename__ = "agent_keys"

    id        = Column(Integer,    primary_key=True, autoincrement=True)
    id_host   = Column(Integer,
                       ForeignKey("hosts.id_host", ondelete="CASCADE"),
                       nullable=False)
    key_hash  = Column(String(64), nullable=False, unique=True)
    criado_em = Column(DateTime,   nullable=False, server_default=text("now()"))
    revogada  = Column(Boolean,    nullable=False, server_default=text("false"))

    host = relationship("Host", back_populates="agent_keys")

    def __repr__(self):
        return f"<AgentKey id={self.id} host={self.id_host} revogada={self.revogada}>"


class DominioBloqueado(Base):
    """Domínios bloqueados pela política de rede (global ou por setor)."""

    __tablename__ = "dominios_bloqueados"

    id_dominio = Column(Integer, primary_key=True, autoincrement=True)
    id_org     = Column(Integer, ForeignKey("organizacoes.id_org", ondelete="SET NULL"), nullable=True)
    dominio    = Column(String(255), nullable=False)
    motivo     = Column(String(255), nullable=True)
    id_setor   = Column(Integer, ForeignKey("setores.id_setor", ondelete="SET NULL"), nullable=True)
    ativo      = Column(Boolean, nullable=False, server_default=text("true"))
    criado_em  = Column(DateTime, nullable=False, server_default=text("now()"))
    criado_por = Column(Integer, ForeignKey("usuarios.id_user", ondelete="SET NULL"), nullable=True)

    organizacao = relationship("Organizacao", back_populates="dominios_bloqueados")
    setor       = relationship("Setor", back_populates="dominios_bloqueados")

    def __repr__(self):
        return f"<DominioBloqueado id={self.id_dominio} dominio={self.dominio!r} ativo={self.ativo}>"


class AuditLog(Base):
    """Trilha de auditoria de segurança e conformidade LGPD (OWASP A09 / Art. 37 LGPD)."""

    __tablename__ = "logs_auditoria"

    id_log    = Column(BigInteger, primary_key=True, autoincrement=True)
    id_org    = Column(Integer, ForeignKey("organizacoes.id_org", ondelete="SET NULL"), nullable=True)
    id_user   = Column(Integer, ForeignKey("usuarios.id_user", ondelete="SET NULL"), nullable=True)
    acao      = Column(String(80),  nullable=False)
    recurso   = Column(String(120), nullable=True)
    detalhes  = Column(String(500), nullable=True)
    ip_origem = Column(String(64),  nullable=True)
    criado_em = Column(DateTime,    nullable=False, server_default=text("now()"))

    def __repr__(self):
        return f"<AuditLog id={self.id_log} acao={self.acao!r} user={self.id_user}>"

