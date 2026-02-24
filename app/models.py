from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, BigInteger, ForeignKey
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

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
    
    # Relacionamento para facilitar buscas no SQLAlchemy
    metricas = relationship("Metrica", back_populates="host")

class Metrica(Base):
    __tablename__ = 'metricas'

    id_metrica = Column(BigInteger, primary_key=True, autoincrement=True)
    id_host = Column(Integer, ForeignKey('hosts.id_host'), nullable=False)
    tipo_metrica = Column(String(50), nullable=False)
    valor = Column(Float, nullable=False)
    unidade = Column(String(10), nullable=False)
    data_coleta = Column(DateTime, default=datetime.utcnow)

    # Relacionamento reverso
    host = relationship("Host", back_populates="metricas")