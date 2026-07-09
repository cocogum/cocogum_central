FROM python:3.14-alpine

WORKDIR /app

# Instalar dependencias del sistema
RUN apk add --no-cache \
    gcc \
    musl-dev \
    postgresql-dev \
    bash \
    curl \
    redis

# Copiar requirements e instalar dependencias
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Crear usuario no root
RUN adduser -D authuser

# Copiar código de la aplicación
COPY . .
RUN chmod +x entrypoint.sh

# Cambiar permisos
RUN chown -R authuser:authuser /app
USER authuser

EXPOSE 8000

CMD ["./entrypoint.sh"]