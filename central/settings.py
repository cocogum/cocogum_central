import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'dev-insecure-secret')
DEBUG = os.getenv('DJANGO_DEBUG', 'True') == 'True'
# Advertir si se está usando la clave insegura en un entorno no debug
if not DEBUG and SECRET_KEY == 'dev-insecure-secret':
    raise RuntimeError("SECRET_KEY insegura: define DJANGO_SECRET_KEY en el entorno de producción")
ALLOWED_HOSTS = [h.strip() for h in os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if h.strip()]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'core',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'central.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'central.wsgi.application'

DB_ENGINE = os.getenv('DB_ENGINE', 'postgresql')
if DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('POSTGRES_DB', 'cocogum'),
            'USER': os.getenv('POSTGRES_USER', 'cocogum'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', 'cocogum'),
            'HOST': os.getenv('POSTGRES_HOST', 'db'),
            'PORT': os.getenv('POSTGRES_PORT', '5432'),
        }
    }

LANGUAGE_CODE = 'es'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
}

INTERNAL_SHARED_TOKEN = os.getenv('INTERNAL_SHARED_TOKEN', 'dev_internal_token')

# --- Configuración JWT service-to-service ---
SERVICE_JWT_SECRET = os.getenv('SERVICE_JWT_SECRET', 'dev_service_jwt_secret')
SERVICE_JWT_ALG = os.getenv('SERVICE_JWT_ALG', 'HS256')
SERVICE_JWT_TTL_SECONDS = int(os.getenv('SERVICE_JWT_TTL_SECONDS', '300'))  # 5 minutos default
SERVICE_JWT_AUDIENCE = os.getenv('SERVICE_JWT_AUDIENCE', 'cocogum-central')
SERVICE_JWT_ISSUER = os.getenv('SERVICE_JWT_ISSUER', 'cocogum-central')

# --- Seguridad / endurecimiento en producción ---
FORCE_HTTPS = os.getenv('FORCE_HTTPS', 'True') == 'True'
ENABLE_HSTS = os.getenv('ENABLE_HSTS', 'True') == 'True'

if FORCE_HTTPS and not DEBUG:
    # Indica a Django que confíe en el encabezado X-Forwarded-Proto (Traefik)
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # SameSite Lax para proteger CSRF pero permitir navegación básica
    CSRF_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SAMESITE = 'Lax'
    SECURE_SSL_REDIRECT = True
    # Cookies solo accesibles vía HTTP (mitiga XSS para sesión)
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = False  # Mantener False para formularios clásicos; True si se usa rotación manual vía JS

    # Cabeceras adicionales endurecimiento
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
    X_FRAME_OPTIONS = 'DENY'
    SECURE_BROWSER_XSS_FILTER = True  # Django <=4 lo ignoraba; mantenido por claridad, Traefik añade similar

    if ENABLE_HSTS:
        # 2 años (en segundos) + includeSubDomains
        SECURE_HSTS_SECONDS = 63072000
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True

# CSRF_TRUSTED_ORIGINS dinámico: construir a partir de hosts con esquema https
_csrf_hosts = []
for host in ALLOWED_HOSTS:
    if host and host not in ('localhost', '127.0.0.1'):
        _csrf_hosts.append(f"https://{host}")
CSRF_TRUSTED_ORIGINS = _csrf_hosts

# Política simple de permisos (cuando se sirvan recursos incrustados, considerar Helmet a nivel proxy)
# Ejemplo futuro: PERMISSIONS_POLICY = { 'geolocation': '()' }


