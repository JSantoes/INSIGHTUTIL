from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.crud import hosts as crud_hosts
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/hosts", tags=["Hosts"])

@router.get("/validar-mac")
async def validar_mac(mac_address: str, db: AsyncSession = Depends(get_db)):
    host = await crud_hosts.get_host_by_mac(db, mac_address)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    return {"id_host": host.id_host}

@router.post("/registrar")
async def registrar_host(host_data: schemas.HostCreate, db: AsyncSession = Depends(get_db)):
    try:
        host_existente = await crud_hosts.get_host_by_mac(db, host_data.mac_address)
        if host_existente:
            return {"mensagem": "Host já conhecido", "id_host": host_existente.id_host}

        novo_host = await crud_hosts.create_host(db, host_data)
        return {"mensagem": "Host registado com sucesso", "id_host": novo_host.id_host}

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao registar host: {str(e)}")


@router.post("/", response_model=schemas.HostResponse)
async def criar_host(host: schemas.HostCreate, db: AsyncSession = Depends(get_db)):
    try:
        host_existente = await crud_hosts.get_host_by_mac(db, host.mac_address)
        if host_existente:
            return host_existente

        return await crud_hosts.create_host(db, host)

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao criar host: {str(e)}")
    
