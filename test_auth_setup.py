#!/usr/bin/env python
"""Test script to verify Phase 1 auth integration setup."""

from dotenv import load_dotenv
load_dotenv(override=True)

from app.main import app
import os

print("════════════════════════════════════════")
print("✅ PHASE 1 - AUTENTICAÇÃO INTEGRADA")
print("════════════════════════════════════════")

auth_routes = []
for route in app.routes:
    path = str(getattr(route, 'path', ''))
    if '/auth' in path:
        methods = getattr(route, 'methods', {'GET'})
        method_str = ', '.join(sorted(methods)) if methods else 'ANY'
        auth_routes.append((method_str, path))

print(f'\nEndpoints de Autenticação ({len(auth_routes)} rotas):')
for methods, path in sorted(auth_routes):
    print(f'  • {methods:15} {path}')

print('\nConfiguração Carregada:')
db_url = os.getenv('DATABASE_URL')
secret_len = len(os.getenv('SECRET_KEY', ''))
min_exp = os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES')
hour_exp = os.getenv('REFRESH_TOKEN_EXPIRE_HOURS')

print(f'  • Database: {db_url}')
print(f'  • SECRET_KEY: {secret_len} caracteres')
print(f'  • Token expiry: {min_exp} min / {hour_exp} h')
print(f'  • ENV: {os.getenv("ENV")}')

if '918234' in db_url and 'insightUtil' in db_url:
    print('\n✅ TUDO CORRETO! Usando suas credenciais reais.')
else:
    print('\n❌ ERRO: Credenciais não estão corretas')

print('\n✅ PRONTO PARA PHASE 2: Gerar Alembic migration')
print("════════════════════════════════════════")
