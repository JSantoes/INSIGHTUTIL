from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional

# ==========================================
# SCHEMAS PARA HOSTS
# ==========================================
class HostCreate(BaseModel):
    nome: str = Field(..., max_length=100)
    ip: str # O Pydantic valida a string; o SQLAlchemy converte para INET
    sistema_operacional: str = Field(..., max_length=100)
    ram_total_gb: int
    cpu_modelo: str = Field(..., max_length=100)
    cpu_nucleos: int
    armazenamento_total_gb: int
    gpu_modelo: Optional[str] = Field(None, max_length=100)

class HostResponse(HostCreate):
    id_host: int
    criado_em: datetime
    ativo: bool

    # Configuração crucial para o Pydantic entender os objetos do SQLAlchemy
    model_config = ConfigDict(from_attributes=True)
class HostParcialResponse(BaseModel):
    id_host: int
    criado_em: datetime
    ativo: bool
    

    # Configuração crucial para o Pydantic entender os objetos do SQLAlchemy
    model_config = ConfigDict(from_attributes=True)    

# ==========================================
# SCHEMAS PARA MÉTRICAS
# ==========================================
class MetricaCreate(BaseModel):
    id_host: int
    tipo_metrica: str = Field(..., max_length=50)
    valor: float
    unidade: str = Field(..., max_length=10)

class MetricaResponse(MetricaCreate):
    id_metrica: int
    data_coleta: datetime

    model_config = ConfigDict(from_attributes=True)