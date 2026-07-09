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

# Copiar requirements e instalar dependencias Python
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Crear usuario no root
RUN adduser -D authservice

# Copiar código de la aplicación
COPY app/ ./app/
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh

# Cambiar permisos
RUN chown -R authservice:authservice /app
USER authservice

EXPOSE 9002

CMD ["./entrypoint.sh"]