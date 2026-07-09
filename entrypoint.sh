#!/bin/sh

set -e

echo "[entrypoint] Setting permissions for static and media volumes..."
chown -R appuser:appuser /app/staticfiles /app/media

echo "[entrypoint] Switching to user 'appuser' to run application..."

echo "[entrypoint] Waiting for database..."
su-exec appuser python - <<'PY'
import os, sys, time
try:
    import psycopg2
except ImportError:
    print('psycopg2 not installed inside image? aborting', file=sys.stderr)
    sys.exit(1)

host = os.getenv('POSTGRES_HOST', 'db')
port = int(os.getenv('POSTGRES_PORT', '5432'))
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
su-exec appuser python manage.py migrate --no-input

echo "[entrypoint] Collectstatic..."
su-exec appuser python manage.py collectstatic --no-input --clear

echo "[entrypoint] Iniciando Gunicorn as appuser..."
exec su-exec appuser gunicorn central.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --timeout 120 \
    --worker-class sync \
    --max-requests 1000 \
    --max-requests-jitter 50
