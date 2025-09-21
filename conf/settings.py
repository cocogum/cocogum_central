import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv(os.path.join(Path(__file__).resolve().parent.parent, '.env'))

BASE_DIR = Path(__file__).resolve().parent.parent
# Asegurar que el directorio 'packages' (para apps reutilizables como cocogum_geo) esté en sys.path
PACKAGES_DIR = BASE_DIR / 'packages'
if PACKAGES_DIR.exists():
    # Add base packages dir
    if str(PACKAGES_DIR) not in sys.path:
        sys.path.insert(0, str(PACKAGES_DIR))
    # Add each subproject root (for src-style nested package layout)
    for child in PACKAGES_DIR.iterdir():
        if child.is_dir():
            candidate = child / child.name / '__init__.py'
            if candidate.exists():
                child_path = str(child)
                if child_path not in sys.path:
                    sys.path.insert(0, child_path)

SECRET_KEY = os.getenv('SECRET_KEY', 'cocogum_default_secret_key')
DEBUG = os.getenv('DEBUG', 'True') == 'True'
# ALLOWED_HOSTS se obtiene de variable de entorno (coma separada). Ej:
# ALLOWED_HOSTS=cocogum.com.co,www.cocogum.com.co,167.86.87.60
_allowed = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1')
ALLOWED_HOSTS = [h.strip() for h in _allowed.split(',') if h.strip()]

# Permitir fallback a SQLite en desarrollo rápido (por ejemplo, si Postgres no está levantado todavía)
USE_SQLITE = os.getenv('USE_SQLITE', '0') == '1'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'cocogum_geo',  # app geo extraída a paquete reusable (mantiene label 'geo')
    'api',
    'core',  # modelos base (Participant, EmpresaBase, GlobalIdSequence)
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

ROOT_URLCONF = 'conf.urls'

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

WSGI_APPLICATION = 'conf.wsgi.application'

if USE_SQLITE:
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
            'NAME': os.getenv('POSTGRES_DB', 'central_db'),
            'USER': os.getenv('POSTGRES_USER', 'central_user'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', 'central_pass'),
            'HOST': os.getenv('POSTGRES_HOST', os.getenv('DB_HOST', 'localhost')),
            'PORT': os.getenv('POSTGRES_PORT', os.getenv('DB_PORT', '5432')),
        }
    }

LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = False  # Traefik maneja redirección

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
}
# Token compartido para comunicación interna (registro -> central)
INTERNAL_SHARED_TOKEN = os.getenv('INTERNAL_SHARED_TOKEN', 'dev_internal_token')

# Cache (Redis opcional). Si REDIS_HOST definido, activamos cache default.
REDIS_HOST = os.getenv('REDIS_HOST')
if REDIS_HOST:
    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': f"redis://{REDIS_HOST}:6379/0",
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            },
            'KEY_PREFIX': 'cocogum'
        }
    }
    SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
    SESSION_CACHE_ALIAS = 'default'
