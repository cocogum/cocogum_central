#!/usr/bin/env bash
# Unified entrypoint script (cleaned). Ensure LF line endings.
set -euo pipefail

echo "[entrypoint] Waiting for database..."
python - <<'PY'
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

echo "[entrypoint] Applying migrations..."
python manage.py migrate --noinput

echo "[entrypoint] init_core (secuencia IDs)..."
python manage.py init_core || true

echo "[entrypoint] init_governance (usuarios y roles)..."
DEFAULT_PASS="${GOVERNANCE_ADMIN_PASSWORD:-ChangeMe123!}"
python manage.py init_governance --password "$DEFAULT_PASS" || true

echo "[entrypoint] Collectstatic..."
python manage.py collectstatic --noinput || true

echo "[entrypoint] Iniciando Gunicorn..."
exec gunicorn central.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 90
