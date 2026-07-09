import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # Base de datos de autenticación
    DATABASE_URL: str = "postgresql://auth_user:auth_pass@auth-db:5432/auth_db"
    
    # JWT para tokens
    JWT_SECRET: str = os.getenv("AUTH_JWT_SECRET", "auth-super-secret-key")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_EXPIRE_DAYS: int = 7
    
    # Redis para cache y sesiones
    REDIS_URL: str = "redis://:redis_pass@vavir-redis:6379/0"
    
    # API Keys para países
    API_KEY_SALT: str = os.getenv("AUTH_API_KEY_SALT", "default-salt")
    
    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 3600
    
    # Configuración de logging
    LOG_LEVEL: str = "INFO"
    
    # Configuración de seguridad
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_REQUIRE_SPECIAL: bool = True
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 30
    
    # Configuración por país
    COLOMBIA_ENABLED: bool = True
    BRASIL_ENABLED: bool = True
    PERU_ENABLED: bool = True
    
settings = Settings()