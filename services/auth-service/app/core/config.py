import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # Conexión a la DB de COCOGUM Central (para certificación)
    COCOGUM_DATABASE_URL: str = os.getenv("COCOGUM_DATABASE_URL", "postgresql://cocogum:password@db:5432/central")
    
    # Redis para cache de tokens y sesiones
    REDIS_URL: str = "redis://redis:6379/2"
    
    # JWT para tokens de empresas (EFAM, EMIL, EMPRODEM)
    AUTH_JWT_SECRET: str = os.getenv("AUTH_JWT_SECRET", "auth-service-super-secret-2024")
    JWT_ALGORITHM: str = "HS256"
    
    # Configuración de tokens empresariales
    COMPANY_TOKEN_EXPIRE_HOURS: int = 24  # Tokens empresa duran 24h
    TRANSACTION_TOKEN_EXPIRE_MINUTES: int = 5  # Tokens transacción duran 5min
    
    # Configuración de verificación municipal
    MUNICIPAL_VERIFICATION_TIMEOUT: int = 30  # Timeout para verificación M2M
    MAX_VERIFICATION_RETRIES: int = 3
    
    # Configuración de auditoría
    AUDIT_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Lista de códigos CEP válidos (se puede cargar desde DB)
    VALID_CEP_CODES: str = os.getenv("VALID_CEP_CODES", "")
    
    # URLs base para comunicación con municipios
    MUNICIPAL_API_BASE: str = "https://api.municipio.{cep_code}.cocogum.org"
    
settings = Settings()