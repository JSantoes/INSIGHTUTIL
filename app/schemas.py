from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional
from enum import Enum

# ==========================================
# 1. ENUMS (Dicionários espelhando o banco)
# ==========================================
class TipoMetricaEnum(str, Enum):
    cpu_uso = 'cpu_uso'
    ram_uso = 'ram_uso'
    disco_uso = 'disco_uso'
    rede_download = 'rede_download'
    rede_upload = 'rede_upload'
    processos_total = 'processos_total'  # <-- Adicionado para o Cenário 1

class UnidadeEnum(str, Enum):
    percentual = 'percentual'
    gb = 'gb'
    mb = 'mb'
    kbps = 'kbps'
    quantidade = 'quantidade'            # <-- Adicionado para o Cenário 1

class AlertaNivelEnum(str, Enum):
    info = 'info'
    aviso = 'aviso'
    critico = 'critico'

class AlertaStatusEnum(str, Enum):
    ativo = 'ativo'
    resolvido = 'resolvido'
    ignorado = 'ignorado'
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
    tipo_metrica: TipoMetricaEnum
    valor: float
    unidade: UnidadeEnum

class MetricaResponse(MetricaCreate):
    id_metrica: int
    data_coleta: datetime

    model_config = ConfigDict(from_attributes=True)

# ==========================================
# 3. SCHEMAS: ALERTAS
# ==========================================
class AlertaCreate(BaseModel):
    id_host: int
    tipo_metrica: TipoMetricaEnum
    nivel: AlertaNivelEnum
    descricao: str = Field(..., max_length=255)
    
    # Optional pois nem todo alerta precisa de um valor exato de disparo
    valor_disparo: Optional[float] = None 
    
    # O padrão ao criar um novo alerta é sempre 'ativo'
    status: Optional[AlertaStatusEnum] = AlertaStatusEnum.ativo 

class AlertaResponse(AlertaCreate):
    id_alerta: int
    criado_em: datetime
    
    # Optional pois só será preenchido quando o alerta for resolvido
    resolvido_em: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)