#!/bin/bash

echo "🔄 Iniciando VAVIR Service..."

# Esperar a que PostgreSQL esté disponible
echo "⏳ Esperando PostgreSQL..."
while ! nc -z vavir-db 5432; do
  sleep 0.1
done
echo "✅ PostgreSQL disponible"

# Ejecutar migraciones
echo "📋 Ejecutando migraciones..."
cd /app && python -c "
from app.core.database import engine
from app.models import Base
Base.metadata.create_all(bind=engine)
print('✅ Tablas creadas/actualizadas')
"

# Iniciar servidor
echo "🚀 Iniciando servidor VAVIR en puerto 9001..."
uvicorn app.main:app --host 0.0.0.0 --port 9001 --reload