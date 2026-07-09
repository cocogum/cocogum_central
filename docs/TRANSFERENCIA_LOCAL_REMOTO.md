# Transferencia local a remoto

Este flujo evita subir datos locales, entornos virtuales, logs, media, estaticos generados o compose de desarrollo al servidor remoto.

## 1. Validar el estado local

```powershell
git status --short --untracked-files=all
git ls-files testenv
```

`git ls-files testenv` debe devolver vacio. Si aparece contenido, no publicar hasta sacarlo del indice.

## 2. Levantar servicios locales

Central:

```powershell
docker compose -f docker-compose.local.yml up -d --build
```

VAVIR privado:

```powershell
docker compose -f docker-compose.vavir.local.yml up -d --build
```

## 3. Verificar en navegador local

- Django Central: http://localhost:8000/
- FastAPI Central: http://localhost:9000/docs

VAVIR y Auth Service no tienen puerto publico local. Se validan desde Docker:

```powershell
docker compose -f docker-compose.vavir.local.yml exec auth-service curl -f http://localhost:9002/health
docker compose -f docker-compose.vavir.local.yml exec vavir curl -f http://localhost:9001/health
```

## 4. Revisar que Git no lleve basura

Antes de transferir:

```powershell
git status --short --untracked-files=all
git status --short --ignored docker-compose.local.yml docker-compose.vavir.local.yml testenv .env media staticfiles logs letsencrypt
```

No deben subirse:

- `.env` ni variantes locales.
- `docker-compose.local.yml` ni `docker-compose.*.local.yml`.
- `testenv/`, `.venv/`, `venv/`, `env/`, `ENV/`.
- `media/`, `staticfiles/`, `logs/`, `letsencrypt/`.
- Dumps o paquetes temporales como `*.tar.gz`, `*.zip`, `*.sql` si contienen datos vivos.

## 5. Transferir codigo al remoto

Ruta remota actual:

```text
cocogum_central:/home/cocogum_central/cocogum_central
```

Forma preferida: publicar solo cambios revisados por Git.

```powershell
git diff --name-status
git status --short
```

En el remoto, preservar siempre `.env` y volumenes Docker. No reemplazar secretos de produccion con archivos locales.

## 6. Datos de base de datos

Los datos no deben viajar mezclados con Git. Si se requiere transferir datos, hacerlo con dump versionado por fecha fuera del repo:

```powershell
docker compose -f docker-compose.local.yml exec db pg_dump -U $env:POSTGRES_USER -d $env:POSTGRES_DB -Fc > backup-central-YYYYMMDD.dump
```

Subir el dump por canal controlado y restaurarlo manualmente en una ventana acordada. No commitear dumps.

## 7. Despues de subir

En remoto:

```bash
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
docker compose -f docker-compose.vavir.yml build
docker compose -f docker-compose.vavir.yml up -d
```

Luego validar healthchecks, TLS, logs y rutas publicas antes de cerrar la ventana de despliegue.