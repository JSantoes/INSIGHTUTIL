import asyncio
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from sqlalchemy import insert, select

from app.core.security import hash_password
from app.models.models import Usuario
from app.services.database import AsyncSessionLocal, engine


async def main() -> None:
    load_dotenv()

    email = os.getenv("ADMIN_EMAIL", "").strip()
    senha = os.getenv("ADMIN_SENHA", "").strip()
    nome = os.getenv("ADMIN_NOME", "Administrador").strip() or "Administrador"

    if not email:
        email = input("Email do admin: ").strip()
    if not senha:
        senha = getpass.getpass("Senha do admin: ").strip()

    if not email or not senha:
        raise ValueError("ADMIN_EMAIL e ADMIN_SENHA são obrigatórios.")

    async with AsyncSessionLocal() as db:
        existente = await db.execute(select(Usuario).where(Usuario.email == email))
        usuario = existente.scalar_one_or_none()
        if usuario is not None:
            print(f"Usuário já existe com email {email} (id_user={usuario.id_user}).")
            return

        stmt = (
            insert(Usuario)
            .values(
                nome=nome,
                email=email,
                senha_hash=hash_password(senha),
                papel="admin",
                ativo=True,
            )
            .returning(Usuario.id_user)
        )
        resultado = await db.execute(stmt)
        id_user = resultado.scalar_one()
        await db.commit()
        print(f"Admin criado com sucesso (id_user={id_user}).")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

