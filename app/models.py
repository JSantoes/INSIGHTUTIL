from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, BigInteger, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

# Importar os enums do schemas
from app.schemas import TipoMetricaEnum, UnidadeEnum, AlertaNivelEnum, AlertaStatusEnum

Base = declarative_base()

class Host(Base):
    __tablename__ = 'hosts'

    id_host = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False)
    ip = Column(INET, nullable=False)
    sistema_operacional = Column(String(100), nullable=False)
    ram_total_gb = Column(Integer, nullable=False)
    cpu_modelo = Column(String(100), nullable=False)
    cpu_nucleos = Column(Integer, nullable=False)
    armazenamento_total_gb = Column(Integer, nullable=False)
    gpu_modelo = Column(String(100))
    criado_em = Column(DateTime, default=datetime.utcnow)
    ativo = Column(Boolean, default=True)
    
    # Relacionamentos para facilitar buscas no SQLAlchemy
    metricas = relationship("Metrica", back_populates="host")
    alertas = relationship("Alerta", back_populates="host")

class Metrica(Base):
    __tablename__ = 'metricas'

    id_metrica = Column(BigInteger, primary_key=True, autoincrement=True)
    
    # AJUSTE 2: Devolvendo o CASCADE
    id_host = Column(Integer, ForeignKey('hosts.id_host', ondelete="CASCADE"), nullable=False)
    
    # AJUSTE 3: Informando o nome exato do ENUM no banco
    tipo_metrica = Column(Enum(TipoMetricaEnum, name="tipo_metrica_enum"), nullable=False)
    valor = Column(Float, nullable=False)
    unidade = Column(Enum(UnidadeEnum, name="unidade_enum"), nullable=False)
    
    # AJUSTE 1: Devolvendo o primary_key=True (Exigência do TimescaleDB)
    data_coleta = Column(DateTime, primary_key=True, default=datetime.utcnow)

    # Relacionamento reverso
    host = relationship("Host", back_populates="metricas")

class Alerta(Base):
    __tablename__ = 'alertas'

    id_alerta = Column(Integer, primary_key=True, autoincrement=True)
    
    # AJUSTE 2: Devolvendo o CASCADE
    id_host = Column(Integer, ForeignKey('hosts.id_host', ondelete="CASCADE"), nullable=False)
    
    # AJUSTE 3: Informando o nome exato do ENUM no banco
    tipo_metrica = Column(Enum(TipoMetricaEnum, name="tipo_metrica_enum"), nullable=False)
    nivel = Column(Enum(AlertaNivelEnum, name="alerta_nivel_enum"), nullable=False)
    descricao = Column(String(255), nullable=False)
    valor_disparo = Column(Float, nullable=True)
    status = Column(Enum(AlertaStatusEnum, name="alerta_status_enum"), default=AlertaStatusEnum.ativo, nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow)
    resolvido_em = Column(DateTime, nullable=True)

    # Relacionamento reverso
    host = relationship("Host", back_populates="alertas")