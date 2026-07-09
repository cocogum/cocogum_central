# Plan de Mitigación de Alertas

Mapa de alertas de `python manage.py check --deploy` y controles adicionales aplicados.

## 1. SECRET_KEY
- Riesgo: Sesiones y firmas predecibles.
- Mitigación: Variable `DJANGO_SECRET_KEY` obligatoria en producción. Validación en `central/settings.py` que lanza `RuntimeError` si está en producción con clave insegura.
- Estado: COMPLETADO.

## 2. DEBUG
- Riesgo: Fuga de información sensible en errores.
- Mitigación: `DJANGO_DEBUG=False` en `.env.production.example`. Revisar antes de desplegar.
- Estado: APLICAR EN CADA DEPLOY.

## 3. HTTPS Forzado
- Riesgo: Tráfico plano susceptible a MITM.
- Mitigación: `FORCE_HTTPS=True` + Traefik con certificados Let's Encrypt.
- Estado: CONFIGURADO.

## 4. HSTS
- Riesgo: Downgrade attacks / first visit insegura.
- Mitigación: `ENABLE_HSTS=True` con 2 años + preload + includeSubDomains cuando el dominio esté estable.
- Estado: LISTO (activar sólo en dominio definitivo).

## 5. Secure / Samesite Cookies
- Riesgo: Robo de sesión y CSRF.
- Mitigación: `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SESSION_COOKIE_SAMESITE='Lax'`, `CSRF_COOKIE_SAMESITE='Lax'` al forzar HTTPS.
- Estado: CONFIGURADO.

## 6. Cookie HttpOnly
- Riesgo: Exposición a XSS.
- Mitigación: `SESSION_COOKIE_HTTPONLY=True`.
- Estado: CONFIGURADO.

## 7. CSRF_COOKIE_HTTPONLY
- Nota: Se mantiene `False` para compatibilidad formularios; si se migra a API + token se puede poner `True`.

## 8. Content Type Sniffing
- Riesgo: Interpretación errónea de tipos (X-Content-Type-Options: nosniff).
- Mitigación: `SECURE_CONTENT_TYPE_NOSNIFF=True` + Traefik header.
- Estado: CONFIGURADO.

## 9. Referrer Policy
- Riesgo: Fuga de URLs internas en cabecera Referer.
- Mitigación: `SECURE_REFERRER_POLICY='strict-origin-when-cross-origin'`.
- Estado: CONFIGURADO.

## 10. X-Frame-Options
- Riesgo: Clickjacking.
- Mitigación: `X_FRAME_OPTIONS='DENY'`.
- Estado: CONFIGURADO.

## 11. XSS Protection Header
- Riesgo: Algunos navegadores antiguos.
- Mitigación: `SECURE_BROWSER_XSS_FILTER=True` (legacy) + sanitización estándar.
- Estado: CONFIGURADO.

## 12. Permissions Policy (Futuro)
- Riesgo: Acceso innecesario a APIs del navegador.
- Mitigación: Definir cabecera en Traefik (`traefik.http.middlewares.sec-headers.headers.permissionsPolicy=...`).
- Estado: PENDIENTE.

## 13. Limitar ALLOWED_HOSTS
- Riesgo: Host header poisoning.
- Mitigación: `.env` define dominios explícitos.
- Estado: CONFIGURADO.

## 14. Exposición de Archivos Estáticos
- Riesgo: Cache incorrecta / falta integridad.
- Mitigación: WhiteNoise `CompressedManifestStaticFilesStorage` (hash en nombres).
- Estado: CONFIGURADO.

## 15. Logging/Auditoría
- Riesgo: Falta de trazabilidad.
- Mitigación: Acciones admin instrumentadas (ver `adminsite/actions.py`). Futuro: middleware de auditoría.
- Estado: PARCIAL.

## Próximos pasos sugeridos
- Añadir Permissions-Policy.
- Implementar rotación programada de tokens internos.
- Centralizar configuración de cabeceras en Traefik con una sola middleware reutilizable.
- Añadir escaneo SAST (Bandit) y dependencia (pip-audit) al CI.
