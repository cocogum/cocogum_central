#!/bin/bash

echo "🔐 Iniciando Auth Service..."

# Esperar a que PostgreSQL de COCOGUM Central esté disponible
echo "⏳ Esperando PostgreSQL de COCOGUM Central..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "✅ PostgreSQL COCOGUM disponible"

# Esperar a Redis
echo "⏳ Esperando Redis..."
while ! nc -z redis 6379; do
  sleep 0.1
done
echo "✅ Redis disponible"

# Iniciar servidor
echo "🚀 Iniciando Auth Service en puerto 9002..."
uvicorn app.main:app --host 0.0.0.0 --port 9002 --reload