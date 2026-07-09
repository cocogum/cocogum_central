# Arquitectura de 7 Contenedores Independientes

## Diseño General

7 stacks Docker completamente independientes:
1. **cocogum_central** (cocogum.org)
2. **portal_colombia** (cocogum.com.co)
3. **portal_brasil** (cocogum.com.br)
4. **portal_ecuador** (cocogum.com.ec)
5. **portal_venezuela** (cocogum.com.ve)
6. **portal_mexico** (cocogum.com.mx)
7. **portal_peru** (cocogum.com.pe)

## Asignación de Puertos

Cada stack tiene su propio Traefik en puertos únicos:

| Stack              | Dominio           | Traefik HTTP | Traefik HTTPS | App Port |
|--------------------|-------------------|--------------|---------------|----------|
| cocogum_central    | cocogum.org       | 8080         | 8443          | 8100     |
| portal_colombia    | cocogum.com.co    | 8180         | 8543          | 8000     |
| portal_brasil      | cocogum.com.br    | 8280         | 8643          | 8200     |
| portal_ecuador     | cocogum.com.ec    | 8380         | 8743          | 8300     |
| portal_venezuela   | cocogum.com.ve    | 8480         | 8843          | 8400     |
| portal_mexico      | cocogum.com.mx    | 8580         | 8943          | 8500     |
| portal_peru        | cocogum.com.pe    | 8680         | 9043          | 8600     |

## Nginx Frontal (Proxy Reverso)

Un Nginx del sistema (host) en puertos 80/443 que enruta a los Traefik internos:

```nginx
# /etc/nginx/sites-available/proxy-frontal.conf

# COCOGUM Central
server {
    listen 80;
    listen 443 ssl http2;
    server_name cocogum.org www.cocogum.org;
    
    ssl_certificate /etc/letsencrypt/live/cocogum.org/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/cocogum.org/privkey.pem;
    
    location / {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Portal Colombia
server {
    listen 80;
    listen 443 ssl http2;
    server_name cocogum.com.co www.cocogum.com.co;
    
    ssl_certificate /etc/letsencrypt/live/cocogum.com.co/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/cocogum.com.co/privkey.pem;
    
    location / {
        proxy_pass http://localhost:8180;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# ... (Repetir para cada país con su puerto correspondiente)
```

## Estructura de Directorios

```
/home/cocogum_central/
├── cocogum_central/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── .env
│   └── ...
├── portal_colombia/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── .env
│   └── ...
├── portal_brasil/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── .env
│   └── ...
├── portal_ecuador/
│   ├── docker-compose.yml
│   └── ...
├── portal_venezuela/
│   └── ...
├── portal_mexico/
│   └── ...
└── portal_peru/
    └── ...
```

## Redes Docker

Cada stack tiene sus propias redes internas:

- `cocogum_central_internal` - Red interna de cocogum_central
- `cocogum_central_web` - Red para Traefik de cocogum_central
- `portal_colombia_internal` - Red interna de portal_colombia
- `portal_colombia_web` - Red para Traefik de portal_colombia
- ... (igual para cada país)

**NO hay redes compartidas** - cada stack es completamente independiente.

## Ventajas de esta Arquitectura

1. ✅ **Aislamiento total**: Un problema en un portal no afecta a los demás
2. ✅ **Escalabilidad**: Cada portal puede escalar independientemente
3. ✅ **Mantenimiento**: Se puede actualizar un portal sin tocar los otros
4. ✅ **Seguridad**: Breach en un contenedor no compromete los demás
5. ✅ **Flexibilidad**: Cada país puede tener configuraciones específicas

## Desventajas y Soluciones

❌ **Problema**: Complejidad de gestión de 7 stacks
✅ **Solución**: Scripts de automatización para deploy/backup/monitoring

❌ **Problema**: Múltiples certificados SSL
✅ **Solución**: Certbot centralizado en Nginx frontal

❌ **Problema**: Consumo de recursos (7 Traefik + 7 Apps)
✅ **Solución**: Monitoreo y límites de recursos por contenedor

## Comandos de Gestión

### Iniciar todos los stacks:
```bash
cd /home/cocogum_central/cocogum_central && docker compose up -d
cd /home/cocogum_central/portal_colombia && docker compose up -d
cd /home/cocogum_central/portal_brasil && docker compose up -d
# ... etc
```

### Ver estado de todos:
```bash
for dir in cocogum_central portal_*; do
    echo "=== $dir ==="
    cd /home/cocogum_central/$dir && docker compose ps
done
```

### Backup de todos:
```bash
for dir in cocogum_central portal_*; do
    cd /home/cocogum_central/$dir
    docker compose exec -T db pg_dump -U postgres > backup_$(date +%Y%m%d).sql
done
```

## Próximos Pasos

1. ✅ Corregir docker-compose.yml de cada stack con puertos únicos
2. ✅ Configurar Nginx frontal en host
3. ✅ Obtener certificados SSL para cada dominio
4. ✅ Crear scripts de automatización
5. ✅ Configurar monitoreo centralizado
