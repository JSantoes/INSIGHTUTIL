from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app import schemas
from app.core.dependencies import get_current_user, require_papel
from app.crud import setores as crud_setores
from app.models.models import Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/setores", tags=["Setores"])

@router.get("/", response_model=List[schemas.SetorResponse])
async def listar_setores(
    ativo: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await crud_setores.get_setores(db, ativo=ativo, skip=skip, limit=limit)

@router.get("/{id_setor}", response_model=schemas.SetorResponse)
async def obter_setor(
    id_setor: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    return setor

@router.post("/", response_model=schemas.SetorResponse, status_code=201)
async def criar_setor(
    dados: schemas.SetorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    existente = await crud_setores.get_setor_by_nome(db, dados.nome)
    if existente:
        raise HTTPException(status_code=409, detail="Nome de setor já existe")
    
    return await crud_setores.create_setor(db, dados)

@router.put("/{id_setor}", response_model=schemas.SetorResponse)
async def atualizar_setor(
    id_setor: int,
    dados: schemas.SetorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    
    if dados.nome and dados.nome != setor.nome:
        existente = await crud_setores.get_setor_by_nome(db, dados.nome)
        if existente:
            raise HTTPException(status_code=409, detail="Nome de setor já existe em outro setor")
            
    if dados.ativo is False and setor.ativo is True:
        # Check se tem hosts associados
        qtd_hosts = await crud_setores.contar_hosts_ativos(db, id_setor)
        if qtd_hosts > 0:
            raise HTTPException(status_code=409, detail="Não é possível inativar setor com hosts vinculados")
            
    return await crud_setores.update_setor(db, setor, dados)

