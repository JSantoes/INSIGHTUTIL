#!/usr/bin/env python3
"""
InsightUtil — Criação Interativa de Usuário Super Admin

Uso:
    .\\create-admin.ps1
    ou:
    venv\\Scripts\\python.exe scripts\\create_admin.py

Solicita interativamente:
    - Nome completo
    - E-mail
    - Senha (mínimo 8 caracteres)
    - Confirmação da senha

Cria um usuário com papel='admin' e ativo=True na tabela `usuarios`.
"""

import argparse
import asyncio
import getpass
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import insert, select

from app.core.security import hash_password
from app.models.models import Usuario
from app.services.database import AsyncSessionLocal, engine

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email)) and len(email) <= 120


def coletar_dados_interativos() -> tuple[str, str, str]:
    print("==========================================")
    print("  InsightUtil - Criar Usuário Super Admin ")
    print("==========================================\n")

    # 1. Nome
    while True:
        nome = input("Nome completo: ").strip()
        if not nome:
            print("  [ERRO] O nome é obrigatório.\n")
            continue
        if len(nome) > 100:
            print("  [ERRO] O nome deve ter no máximo 100 caracteres.\n")
            continue
        break

    # 2. E-mail
    while True:
        email = input("E-mail: ").strip().lower()
        if not email:
            print("  [ERRO] O e-mail é obrigatório.\n")
            continue
        if not validar_email(email):
            print("  [ERRO] Informe um e-mail válido (ex.: admin@empresa.com).\n")
            continue
        break

    # 3. Senha e confirmação
    while True:
        senha = getpass.getpass("Senha (mínimo 8 caracteres): ")
        if len(senha) < 8:
            print("  [ERRO] A senha deve ter no mínimo 8 caracteres.\n")
            continue
        if len(senha) > 255:
            print("  [ERRO] A senha deve ter no máximo 255 caracteres.\n")
            continue

        confirmacao = getpass.getpass("Confirme a senha: ")
        if senha != confirmacao:
            print("  [ERRO] As senhas não coincidem. Tente novamente.\n")
            continue
        break

    return nome, email, senha


def coletar_dados_env() -> tuple[str, str, str]:
    nome = os.getenv("ADMIN_NOME", "").strip()
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    senha = os.getenv("ADMIN_SENHA", "")

    if not nome or not email or not senha:
        raise ValueError(
            "Para usar --from-env, defina ADMIN_NOME, ADMIN_EMAIL e ADMIN_SENHA no ambiente."
        )
    if not validar_email(email):
        raise ValueError(f"E-mail inválido em ADMIN_EMAIL: {email}")
    if len(senha) < 8:
        raise ValueError("ADMIN_SENHA deve ter no mínimo 8 caracteres.")

    return nome, email, senha


async def criar_super_admin(nome: str, email: str, senha: str) -> int:
    try:
        async with AsyncSessionLocal() as db:
            existente = await db.execute(select(Usuario).where(Usuario.email == email))
            usuario = existente.scalar_one_or_none()
            if usuario is not None:
                print(
                    f"\n[AVISO] Já existe um usuário cadastrado com o e-mail '{email}' "
                    f"(id_user={usuario.id_user}, nome='{usuario.nome}', papel='{usuario.papel}', ativo={usuario.ativo})."
                )
                return 1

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

            print("\n==========================================")
            print("  Super Admin criado com sucesso!         ")
            print("==========================================")
            print(f"  ID     : {id_user}")
            print(f"  Nome   : {nome}")
            print(f"  E-mail : {email}")
            print("  Papel  : admin")
            print("  Status : ativo")
            print("==========================================\n")
            return 0
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cria um usuário Super Admin (papel='admin') no InsightUtil."
    )
    parser.add_argument(
        "--from-env",
        action="store_true",
        help="Lê ADMIN_NOME, ADMIN_EMAIL e ADMIN_SENHA das variáveis de ambiente.",
    )
    args = parser.parse_args()

    try:
        if args.from_env:
            nome, email, senha = coletar_dados_env()
        else:
            nome, email, senha = coletar_dados_interativos()

        codigo_saida = asyncio.run(criar_super_admin(nome, email, senha))
        sys.exit(codigo_saida)
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
        sys.exit(130)
    except Exception as exc:
        print(f"\n[ERRO] Falha ao criar usuário Super Admin: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
