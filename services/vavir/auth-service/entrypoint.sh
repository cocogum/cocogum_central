#!/bin/bash

echo "🔐 Iniciando Auth Service..."

# Esperar PostgreSQL
echo "⏳ Esperando PostgreSQL..."
while ! nc -z auth-db 5432; do
  sleep 0.1
done
echo "✅ PostgreSQL disponible"

# Ejecutar migraciones
echo "📋 Ejecutando migraciones..."
cd /app && python -c "
from database import engine
from models import Base
Base.metadata.create_all(bind=engine)
print('✅ Tablas de autenticación creadas')
"

# Crear usuario administrador por defecto
echo "👤 Creando usuario administrador..."
python -c "
import asyncio
from services.auth_service import AuthService
from database import SessionLocal

async def create_admin():
    db = SessionLocal()
    auth_service = AuthService(db)
    try:
        admin = await auth_service.create_system_user(
            'admin', 
            'admin@vavir.cocogum.org', 
            'admin123!',
            is_superuser=True
        )
        print(f'✅ Admin creado: {admin.username}')
    except Exception as e:
        print(f'ℹ️  Admin ya existe o error: {e}')
    finally:
        db.close()

asyncio.run(create_admin())
"

# Iniciar servidor
echo "🚀 Iniciando Auth Service en puerto 8000..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload