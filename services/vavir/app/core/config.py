import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # Base de datos VAVIR independiente
    DATABASE_URL: str = "postgresql://vavir:vavir_secure_pass@vavir-db:5432/vavir_db"
    
    # JWT para comunicación con COCOGUM Central
    JWT_SECRET_KEY: str = os.getenv("VAVIR_JWT_SECRET", "vavir-super-secret-key-2024")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 30
    
    # Token compartido interno para autenticación S2S
    INTERNAL_SHARED_TOKEN: str = os.getenv("INTERNAL_SHARED_TOKEN", "")
    
    # URL del Auth Service (OBLIGATORIO para todas las transacciones)
    AUTH_SERVICE_URL: str = os.getenv("AUTH_SERVICE_URL", "http://auth-service:9002")
    
    # Redis para cache y sesiones
    REDIS_URL: str = "redis://redis:6379/1"
    
    # Configuración de auditoría
    AUDIT_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Límites de transacciones
    MAX_TRANSACTION_AMOUNT: float = 1000000.0
    MIN_TRANSACTION_AMOUNT: float = 0.01
    
    # Configuración de descuentos
    MAX_DISCOUNT_PERCENTAGE: float = 50.0
    DEFAULT_DISCOUNT_EXPIRY_DAYS: int = 30
    
settings = Settings()