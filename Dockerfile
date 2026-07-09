# Usa una imagen base oficial y ligera de Python sobre Alpine Linux
FROM python:3.13.5-alpine3.22

# Evita que Python escriba archivos .pyc y asegura que la salida no se almacene en búfer
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# ...existing code...
RUN apk add --no-cache curl
# ...existing code...

# Instala las dependencias del sistema y su-exec para seguridad
RUN apk add --no-cache gcc musl-dev postgresql-dev bash su-exec

# Copia solo el archivo de requerimientos primero para aprovechar la caché de Docker
COPY requirements.txt .

# Instala las librerías de Python
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Crea un usuario y grupo sin privilegios
RUN adduser -D appuser

# Copia todo el código fuente desde el contexto de construcción al contenedor
COPY . .

# Dale permisos de ejecución al entrypoint
RUN chmod +x /app/entrypoint.sh

# Expone el puerto en el que correrá Gunicorn
EXPOSE 8000

# El entrypoint se encargará de iniciar la aplicación
ENTRYPOINT ["/app/entrypoint.sh"]

