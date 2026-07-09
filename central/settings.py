from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# Seguridad básica
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-default-key-for-dev-local')
DEBUG = os.getenv('DEBUG', 'False') == 'True'

# Hosts permitidos: desde .env (ALLOWED_HOSTS) o lista segura por defecto
_allowed_hosts_str = os.getenv('ALLOWED_HOSTS', '').strip()
_default_public_hosts = [
    '167.86.87.60',
    'localhost',
    '127.0.0.1',
    'cocogum.org',
]
if _allowed_hosts_str:
    _env_hosts = [h.strip() for h in _allowed_hosts_str.split(',') if h.strip()]
else:
    _env_hosts = _default_public_hosts

_local_hosts = ['localhost', '127.0.0.1', '[::1]']
ALLOWED_HOSTS = list(dict.fromkeys(_env_hosts + _local_hosts))

# Confiar en Traefik (proxy) para esquema/host
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# CSRF Trusted Origins - dominios específicos para evitar errores CSRF
CSRF_TRUSTED_ORIGINS = [
    'https://cocogum.org',
    'https://www.cocogum.org',
    'http://cocogum.org',
    'http://www.cocogum.org',
    'https://167.86.87.60',
    'http://167.86.87.60',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]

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
    'vavir',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # sirve estáticos en app si hace falta
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.AuthAuditMiddleware',  # Auditoría de autenticación
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'central.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],  # asegúrate de tener templates/home.html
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

# Base de datos con dj_database_url (DATABASE_URL en .env)
DATABASES = {
    'default': dj_database_url.config(default=os.getenv('DATABASE_URL'))
}

# Internacionalización
LANGUAGE_CODE = 'es'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Archivos estáticos y media
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# DRF básico (opcional)
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
}

# JWT (si aplica en tu proyecto)
SERVICE_JWT_SECRET = os.getenv('SERVICE_JWT_SECRET')
SERVICE_JWT_ALG = os.getenv('SERVICE_JWT_ALG', 'HS256')
SERVICE_JWT_TTL_SECONDS = int(os.getenv('SERVICE_JWT_TTL_SECONDS', '300'))
SERVICE_JWT_AUDIENCE = os.getenv('SERVICE_JWT_AUDIENCE', 'cocogum-central')
SERVICE_JWT_ISSUER = os.getenv('SERVICE_JWT_ISSUER', 'cocogum-central')

# ==========================================
# VAVIR - Configuración Microservicio
# ==========================================
# URL interna del servicio VAVIR (FastAPI)
VAVIR_API_URL = os.getenv('VAVIR_API_URL', 'http://vavir:9001')

# Credenciales admin para autenticación backend-only
# NUNCA exponer estas credenciales en frontend/JavaScript
VAVIR_ADMIN_USER = os.getenv('VAVIR_ADMIN_USER', 'admin_vavir')
VAVIR_ADMIN_PASSWORD = os.getenv('VAVIR_ADMIN_PASSWORD')  # Requerido en producción

if not VAVIR_ADMIN_PASSWORD and not DEBUG:
    raise ValueError("VAVIR_ADMIN_PASSWORD debe configurarse en producción")

# ==========================================
# Autenticación y Redirecciones
# ==========================================
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
