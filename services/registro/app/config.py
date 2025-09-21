import os

INTERNAL_SHARED_TOKEN = os.getenv("INTERNAL_SHARED_TOKEN", "dev_internal_token")
REGISTRO_SHARED_TOKEN = os.getenv("REGISTRO_SHARED_TOKEN", "dev_registro_token")
CENTRAL_INTERNAL_ENDPOINT = os.getenv("CENTRAL_INTERNAL_ENDPOINT", "http://app_central:8000/api/internal/participants/")
