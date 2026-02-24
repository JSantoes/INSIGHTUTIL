from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app import models, schemas
from app.database import get_db

router = APIRouter(
    prefix="/api/v1/hosts",
    tags=["Hosts"]
)

@router.post("/", response_model=schemas.HostResponse)
async def registrar_host(host: schemas.HostCreate, db: AsyncSession = Depends(get_db)):
    # Desempacota o JSON validado pelo schema e converte em um modelo do SQLAlchemy
    novo_host = models.Host(**host.model_dump())
    
    db.add(novo_host)
    await db.commit()
    await db.refresh(novo_host) # Atualiza o objeto com o id_host gerado pelo banco
    
    return novo_host