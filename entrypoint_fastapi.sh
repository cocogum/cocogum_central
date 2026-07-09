#!/usr/bin/env bash

# Salir inmediatamente si un comando falla o una variable no está definida
set -euo pipefail

# Como root, asegurarse de que el usuario appuser es dueño del directorio de la app
# (Esto es opcional para FastAPI si no escribe archivos, pero es una buena práctica)
echo "[fastapi-entrypoint] Verifying permissions..."
chown -R appuser:appuser /app

# Espera a que la base de datos esté lista antes de continuar
# Se ejecuta como 'appuser' para asegurar que la conexión funciona para él
echo "[fastapi-entrypoint] Waiting for database..."
su-exec appuser python - <<'PY'
import os, time, sys
try:
    import psycopg2
except ImportError:
    print('psycopg2 not installed inside image? aborting', file=sys.stderr)
    sys.exit(1)

host = os.getenv('POSTGRES_HOST','db')
port = int(os.getenv('POSTGRES_PORT','5432'))
user = os.getenv('POSTGRES_USER')
pwd = os.getenv('POSTGRES_PASSWORD')
db = os.getenv('POSTGRES_DB')
for attempt in range(30):
    try:
        psycopg2.connect(host=host, port=port, user=user, password=pwd, dbname=db).close()
        print('DB ready')
        break
    except Exception as e:
        print(f'DB not ready (attempt {attempt+1}/30): {e}')
        time.sleep(2)
else:
    print('Database not reachable after 30 attempts', file=sys.stderr)
    sys.exit(1)
PY

# Línea final: Inicia el servidor Uvicorn de forma segura como 'appuser'
echo "[fastapi-entrypoint] Iniciando FastAPI/Uvicorn as appuser..."
exec su-exec appuser uvicorn fastapi_app.main:app --host 0.0.0.0 --port 9000
