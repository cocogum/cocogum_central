# Configuración DNS para VAVIR en Contabo

## Subdominio a configurar: `vavir.cocogum.org`

### Pasos en el Panel de DNS de Contabo:

1. **Acceder al Panel de Control de Contabo**
   - Ir a: https://my.contabo.com
   - Iniciar sesión con tus credenciales
   - Navegar a "DNS Management" o "Administración de DNS"

2. **Seleccionar el dominio `cocogum.org`**
   - Buscar en la lista de dominios
   - Click en "Manage" o "Administrar"

3. **Agregar nuevo registro tipo A**
   - Click en "Add Record" o "Agregar Registro"
   - Configurar los siguientes campos:

   ```
   Tipo: A
   Nombre/Host: vavir
   Valor/IP: 167.86.87.60  (IP de tu servidor)
   TTL: 3600 (o el predeterminado)
   ```

4. **Guardar los cambios**
   - Click en "Save" o "Guardar"
   - Esperar propagación DNS (puede tomar 5-60 minutos)

## Verificación DNS

Después de agregar el registro, verificar con estos comandos:

```bash
# Verificar que el DNS esté propagado
dig vavir.cocogum.org

# O usando nslookup
nslookup vavir.cocogum.org

# Debería responder con la IP: 167.86.87.60
```

## Configuración en el Servidor

Una vez que el DNS esté propagado:

1. **Levantar el stack VAVIR:**
   ```bash
   cd /home/cocogum_central/cocogum_central
   docker-compose -f docker-compose.vavir.yml up -d
   ```

2. **Verificar que los contenedores estén corriendo:**
   ```bash
   docker-compose -f docker-compose.vavir.yml ps
   ```

3. **Ver logs en tiempo real:**
   ```bash
   docker-compose -f docker-compose.vavir.yml logs -f traefik-vavir vavir-gateway
   ```

4. **Verificar el certificado SSL:**
   - Traefik obtendrá automáticamente un certificado de Let's Encrypt
   - Los logs mostrarán el proceso de obtención del certificado
   - Una vez obtenido, el sitio será accesible vía HTTPS

## URLs de Acceso

Una vez configurado todo:

- **HTTP:** http://vavir.cocogum.org:9080 (redirige a HTTPS)
- **HTTPS:** https://vavir.cocogum.org:9443
- **Auth Service:** https://vavir.cocogum.org:9443/auth
- **VAVIR API:** https://vavir.cocogum.org:9443/api
- **Health Check:** https://vavir.cocogum.org:9443/health

## Arquitectura VAVIR Independiente

```
Internet
  │
  └─→ DNS: vavir.cocogum.org → 167.86.87.60
        │
        └─→ Traefik VAVIR (puertos 9080/9443)
              │
              ├─→ VAVIR Gateway (Nginx)
              │     │
              │     ├─→ Auth Service (puerto 9002)
              │     │     └─→ Verificación CEP con municipios
              │     │
              │     └─→ VAVIR Service (puerto 9001)
              │           └─→ Gestión Valores Virtuales
              │
              ├─→ VAVIR DB (PostgreSQL independiente)
              └─→ Redis (cache)
```

## Variables de Entorno Necesarias

Asegúrate de tener configuradas estas variables en tu `.env`:

```bash
# VAVIR Database
VAVIR_DB_PASSWORD=<contraseña_segura>

# VAVIR JWT
VAVIR_JWT_SECRET=<token_128_caracteres>

# Auth Service
AUTH_JWT_SECRET=<token_128_caracteres>

# Certificados SSL
ACME_EMAIL=admin@cocogum.org

# Acceso a DB COCOGUM Central (solo lectura para certificación)
COCOGUM_DB_PASSWORD=<contraseña_cocogum_db>
```

## Troubleshooting

### El DNS no resuelve
- Esperar hasta 60 minutos para propagación completa
- Verificar que la IP sea correcta: 167.86.87.60
- Usar `dig @8.8.8.8 vavir.cocogum.org` para forzar consulta a Google DNS

### Traefik no obtiene certificado
- Verificar que el puerto 80 esté accesible desde internet
- Verificar logs: `docker-compose -f docker-compose.vavir.yml logs traefik-vavir | grep -i acme`
- Asegurarse que el DNS ya esté propagado antes de levantar Traefik

### Error 502 Bad Gateway
- Verificar que los servicios internos estén corriendo
- Revisar logs de nginx: `docker-compose -f docker-compose.vavir.yml logs vavir-gateway`
- Verificar conectividad entre servicios

## Seguridad

- ✅ VAVIR DB completamente independiente de COCOGUM Central
- ✅ Auth Service verifica CEP con municipios (M2M)
- ✅ Certificados SSL automáticos con Let's Encrypt
- ✅ Rate limiting en API Gateway
- ✅ Todas las comunicaciones cifradas (HTTPS)
- ✅ Redis para cache de verificaciones

## Monitoreo

- **Prometheus:** http://<servidor-ip>:9090
- **Health checks:** https://vavir.cocogum.org:9443/health

---

**Última actualización:** 2 de noviembre de 2025
