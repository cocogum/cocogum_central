FROM python:3.13.5-alpine3.22
ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1
WORKDIR /app

RUN apk add --no-cache libpq gcc musl-dev postgresql-dev bash

COPY requirements.txt .
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY . .

# Asegurar permisos de ejecución del entrypoint
RUN chmod +x /app/entrypoint.sh \
	&& adduser -D appuser \
	&& chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

