# Pasos para Corregir la Arquitectura

## Problema Actual

Un colega configuró Nginx del sistema host para manejar ambos dominios, lo cual impide que los Traefik de Docker funcionen independientemente. Esto viola el principio de **7 contenedores independientes**.

## Causa Raíz

- Nginx del host ocupando puertos 80 y 443
- Traefik de Docker no puede iniciar
- Configuraciones mezcladas entre cocogum.org y cocogum.com.co

## Solución Implementada

### Arquitectura Correcta:

```
┌────────────────────────────────────────────────┐
│  Nginx Frontal (Host) - Puertos 80/443        │
│  Enruta por dominio a Traefik internos        │
└────────────┬───────────────────────────────────┘
             │
    ┌────────┴─────────┐
    │                  │
┌───▼──────────────┐ ┌─▼────────────────┐
│ cocogum_central  │ │ portal_colombia  │
│ Traefik: 8080    │ │ Traefik: 8180    │
│ HTTPS: 8443      │ │ HTTPS: 8543      │
│ App: 8100        │ │ App: 8000        │
└──────────────────┘ └──────────────────┘

... (5 portales más para Brasil, Ecuador, etc.)
```

### Puertos Asignados:

| Contenedor        | HTTP   | HTTPS  | App   |
|-------------------|--------|--------|-------|
| cocogum_central   | 8080   | 8443   | 8100  |
| portal_colombia   | 8180   | 8543   | 8000  |
| portal_brasil     | 8280   | 8643   | 8200  |
| portal_ecuador    | 8380   | 8743   | 8300  |
| portal_venezuela  | 8480   | 8843   | 8400  |
| portal_mexico     | 8580   | 8943   | 8500  |
| portal_peru       | 8680   | 9043   | 8600  |

## Pasos de Ejecución

### 1. Revisar Archivos Modificados

```bash
cd /home/cocogum_central/cocogum_central

# Ver cambios en docker-compose.yml de cocogum_central
git diff docker-compose.yml

# Ver cambios en docker-compose.yml de portal_colombia
git diff ../portal_colombia/docker-compose.yml
```

**Cambios principales:**
- ✅ Traefik de cocogum_central en puertos 8080/8443
- ✅ Traefik de portal_colombia añadido en puertos 8180/8543
- ✅ Nginx frontal configurado para enrutar correctamente

### 2. Ejecutar Script de Corrección

**⚠️ IMPORTANTE: Este script detendrá servicios temporalmente**

```bash
cd /home/cocogum_central/cocogum_central
sudo ./fix_architecture.sh
```

El script hará:
1. ✅ Detener Nginx del host
2. ✅ Detener contenedores Docker existentes
3. ✅ Verificar puertos disponibles
4. ✅ Instalar configuración Nginx frontal
5. ✅ Levantar cocogum_central con Traefik en 8080/8443
6. ✅ Levantar portal_colombia con Traefik en 8180/8543
7. ✅ Iniciar Nginx frontal
8. ✅ Verificar conectividad

### 3. Obtener Certificados SSL (Si no existen)

```bash
# Para cocogum.org
sudo certbot --nginx -d cocogum.org -d www.cocogum.org

# Para cocogum.com.co
sudo certbot --nginx -d cocogum.com.co -d www.cocogum.com.co \
  -d redcomunal.com -d www.redcomunal.com \
  -d redcomunal.com.co -d www.redcomunal.com.co
```

### 4. Verificar Funcionamiento

```bash
# Verificar contenedores corriendo
docker ps | grep -E "cocogum|portal|traefik"

# Verificar logs de cocogum_central
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml logs -f traefik

# Verificar logs de portal_colombia
docker compose -f /home/cocogum_central/portal_colombia/docker-compose.yml logs -f traefik_colombia

# Verificar logs de Nginx frontal
sudo tail -f /var/log/nginx/access.log

# Probar desde navegador
curl -I http://cocogum.org
curl -I http://cocogum.com.co
```

### 5. Verificar Health de Servicios

```bash
# cocogum_central
curl http://localhost:8080/
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml ps

# portal_colombia
curl http://localhost:8180/
docker compose -f /home/cocogum_central/portal_colombia/docker-compose.yml ps
```

## Troubleshooting

### Problema: Puerto ocupado

```bash
# Ver qué está usando el puerto
sudo netstat -tlnp | grep :8080

# Detener el proceso
sudo kill -9 <PID>
```

### Problema: Traefik no inicia

```bash
# Ver logs de Traefik
docker compose logs traefik

# Problemas comunes:
# 1. Puerto ocupado -> Verificar con netstat
# 2. Permisos en /var/run/docker.sock -> Verificar con ls -la
# 3. Red Docker no existe -> docker network create web
```

### Problema: Nginx frontal error

```bash
# Verificar configuración
sudo nginx -t

# Ver logs
sudo tail -f /var/log/nginx/error.log

# Recargar configuración
sudo nginx -s reload
```

### Problema: App no responde

```bash
# Verificar app de cocogum_central
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml logs app

# Reiniciar app
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml restart app

# Verificar base de datos
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml logs db
```

## Rollback (Si algo sale mal)

```bash
# Restaurar Nginx viejo
sudo systemctl stop nginx
sudo rm /etc/nginx/sites-enabled/proxy-cocogum.conf
sudo ln -s /etc/nginx/sites-available/cocogum.org /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/cocogum.com.co /etc/nginx/sites-enabled/
sudo systemctl start nginx

# Detener nuevos contenedores
docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml down
docker compose -f /home/cocogum_central/portal_colombia/docker-compose.yml down

# Restaurar docker-compose viejos desde backup
git checkout docker-compose.yml
```

## Próximos Pasos (Futuros Países)

1. **Copiar estructura** de portal_colombia
2. **Asignar puertos únicos** según tabla
3. **Actualizar** nginx-proxy-frontal.conf con nuevo dominio
4. **Obtener** certificados SSL con certbot
5. **Iniciar** contenedor: `docker compose up -d`

## Monitoreo Continuo

```bash
# Script para verificar salud de todos los contenedores
watch -n 5 'docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "cocogum|portal"'

# Ver uso de recursos
docker stats
```

## Checklist Post-Implementación

- [ ] Nginx frontal responde en puerto 80/443
- [ ] cocogum.org carga correctamente
- [ ] cocogum.com.co carga correctamente
- [ ] Certificados SSL funcionando
- [ ] Logs sin errores críticos
- [ ] Backup de configuraciones realizado
- [ ] Documentación actualizada
- [ ] Equipo notificado de cambios

## Contacto y Soporte

Si encuentras problemas, revisar:
1. `ARQUITECTURA_7_CONTAINERS.md` - Documentación detallada
2. Logs de servicios individuales
3. Configuración de Nginx frontal

**Recuerda**: Cada contenedor es independiente. Un problema en uno no debe afectar a los demás.
