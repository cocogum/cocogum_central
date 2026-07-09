## Despliegue Producción (cocogum.com.co con Traefik)

### 1. DNS y prerrequisitos
- Registros A/AAAA apuntando `cocogum.com.co` y `www.cocogum.com.co` al servidor.
- Puertos 80 y 443 abiertos.
- Docker y Docker Compose instalados.

### 2. Retirar nginx (si está corriendo)
```
sudo systemctl stop nginx || true
sudo systemctl disable nginx || true
```

### 3. Preparar variables
```
cp .env.production.example .env.production
vim .env.production  # Editar SECRET_KEY y passwords
python -c "import secrets;print(secrets.token_urlsafe(64))"  # Generar SECRET_KEY
```

### 4. Construir e iniciar
```
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

### 5. Verificar certificados
```
docker logs traefik | grep -i acme
```

### 6. Crear superusuario
```
docker compose -f docker-compose.prod.yml exec app_central python manage.py createsuperuser
```

### 7. Comprobaciones
1. https://cocogum.com.co responde 200.
2. /admin/ accesible vía TLS.
3. /geo/version/ devuelve versión dataset.

### 8. Actualizar despliegue
```
git pull
docker compose -f docker-compose.prod.yml build app_central
docker compose -f docker-compose.prod.yml up -d app_central
```

### 9. Logs
```
docker compose -f docker-compose.prod.yml logs -f app_central
docker compose -f docker-compose.prod.yml logs -f traefik
```

### 10. Limpieza
```
docker image prune -f
```

### Seguridad
- DEBUG=False
- Revisar SECRET_KEY privada
- Volumen traefik_letsencrypt persistente para renovaciones
