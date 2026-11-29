from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, field_serializer
from datetime import datetime
from typing import Literal, Optional
from ipaddress import IPv4Address

from app.models.enums import (
    TipoMetricaEnum,
    UnidadeEnum,
    AlertaNivelEnum,
    AlertaStatusEnum,
)
# ==========================================
# SCHEMAS PARA SETORES
# ==========================================
class SetorCreate(BaseModel):
    nome: str = Field(..., min_length=1, max_length=100)
    descricao: Optional[str] = Field(None, max_length=255)

class SetorUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1, max_length=100)
    descricao: Optional[str] = Field(None, max_length=255)
    ativo: Optional[bool] = None

class SetorResponse(SetorCreate):
    id_setor: int
    ativo: bool
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)

class HostSetorUpdate(BaseModel):
    id_setor: Optional[int] = None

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
    mac_address: str = Field(..., max_length=17)

class MacValidate(BaseModel):
    mac_address: str = Field(..., max_length=17)

class HostResponse(HostCreate):
    id_host: int
    id_setor: Optional[int] = None
    criado_em: datetime
    ativo: bool
    mac_address: Optional[str]
    # Configuração crucial para o Pydantic entender os objetos do SQLAlchemy
    model_config = ConfigDict(from_attributes=True)

    @field_validator('ip', mode='before')
    @classmethod
    def coerce_ip_to_str(cls, value):
        """
        Converte IPv4Address (coluna INET do PostgreSQL) para string ANTES da
        validação. Sem isso, o Pydantic rejeita o objeto IPv4Address no campo
        `str`, gerando ResponseValidationError 500 no endpoint de hosts.
        """
        if isinstance(value, IPv4Address):
            return str(value)
        return value
    
    @field_serializer('ip')
    def serialize_ip(self, value):
        """Converte IPv4Address para string"""
        if isinstance(value, IPv4Address):
            return str(value)
        return value
    
class HostParcialResponse(BaseModel):
    id_host: int
    criado_em: datetime
    ativo: bool
    mac_address: Optional[str]

    # Configuração crucial para o Pydantic entender os objetos do SQLAlchemy
    model_config = ConfigDict(from_attributes=True)    
    
    @field_serializer('ip', check_fields=False)
    def serialize_ip(self, value):
        """Garante a saída em string no JSON final.""" 
        if isinstance(value, IPv4Address):
            return str(value)
        return value    

# ==========================================
# SCHEMAS PARA MÉTRICAS
# ==========================================
class MetricaCreate(BaseModel):
    id_host: int
    tipo_metrica: TipoMetricaEnum
    valor: float
    unidade: UnidadeEnum

class MetricaItemBatch(BaseModel):
    tipo_metrica: TipoMetricaEnum
    valor: float
    unidade: UnidadeEnum

class MetricaBatch(BaseModel):
    id_host: int = Field(..., gt=0)
    metricas: list[MetricaItemBatch] = Field(..., min_length=1)

class MetricaResponse(MetricaCreate):
    id_metrica: int
    data_coleta: datetime

    model_config = ConfigDict(from_attributes=True)

class MetricaSetorBucket(BaseModel):
    bucket: datetime
    tipo_metrica: TipoMetricaEnum
    media: float
    maximo: float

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
# ==========================================
# SCHEMAS PARA AUTENTICAÇÃO
# ==========================================
class UsuarioCreate(BaseModel):
    """Schema para registro de novo usuário."""
    nome: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    senha: str = Field(..., min_length=8, max_length=255)
    papel: str = Field(default="viewer", pattern="^(admin|analista|viewer)$")

    @field_validator("papel")
    @classmethod
    def papel_valido(cls, v: str) -> str:
        papeis_validos = {"admin", "analista", "viewer"}
        if v not in papeis_validos:
            raise ValueError(f"Papel inválido. Use: {', '.join(papeis_validos)}")
        return v


class UsuarioLogin(BaseModel):
    """Schema para login de usuário."""
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    """Schema para resposta de autenticação (login/refresh)."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Schema para renovação de access token."""
    refresh_token: str


class UsuarioOut(BaseModel):
    id_user: int
    nome: str
    email: str
    papel: str
    ativo: bool
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentKeyCreate(BaseModel):
    id_host: int


class AgentKeyOut(BaseModel):
    id: int
    id_host: int
    criado_em: datetime
    revogada: bool

    model_config = ConfigDict(from_attributes=True)


class AgentKeyCreated(AgentKeyOut):
    api_key: str


# ==========================================
# SCHEMAS PARA TOPOLOGIA / MAPA DE FLUXO
# ==========================================
class TopologiaMetricas(BaseModel):
    cpu_uso: float = 0.0
    ram_uso: float = 0.0
    disco_uso: float = 0.0
    processos_total: float = 0.0
    rede_download: float = 0.0
    rede_upload: float = 0.0


class TopologiaResumo(BaseModel):
    total_setores_ativos: int
    total_hosts: int
    enlaces_ativos: int
    hosts_online: int
    hosts_warning: int
    hosts_offline: int
    hosts_sem_dados: int
    trafego_download_total_kbps: float
    trafego_upload_total_kbps: float
    atualizado_em: datetime


class TopologiaNode(BaseModel):
    id: str
    tipo: Literal["core", "setor", "host"]
    label: str
    status: Literal["online", "warning", "offline", "sem_dados"]
    carga_principal: Optional[float] = None

    # Campos de setor (quando tipo == "setor")
    id_setor: Optional[int] = None
    descricao: Optional[str] = None
    ativo: Optional[bool] = None
    total_hosts: Optional[int] = None
    hosts_online: Optional[int] = None

    # Campos de host (quando tipo == "host")
    id_host: Optional[int] = None
    nome: Optional[str] = None
    ip: Optional[str] = None
    mac_address: Optional[str] = None
    sistema_operacional: Optional[str] = None
    cpu_modelo: Optional[str] = None
    cpu_nucleos: Optional[int] = None
    ram_total_gb: Optional[int] = None
    armazenamento_total_gb: Optional[int] = None
    gpu_modelo: Optional[str] = None
    ws_conectado: Optional[bool] = None
    connected_at: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    metricas: Optional[TopologiaMetricas] = None


class TopologiaEdge(BaseModel):
    id: str
    source: str
    target: str
    tipo: Literal["core_setor", "setor_host"]
    ativo: bool
    status: Literal["online", "warning", "offline", "sem_dados"]
    carga: Optional[float] = None
    download_kbps: float = 0.0
    upload_kbps: float = 0.0


class TopologiaResponse(BaseModel):
    resumo: TopologiaResumo
    nodes: list[TopologiaNode]
    edges: list[TopologiaEdge]