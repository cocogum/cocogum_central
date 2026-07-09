from sqlalchemy import Column, String, Boolean, DateTime, Integer, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

Base = declarative_base()

class UserType(str, enum.Enum):
    COUNTRY = "country"          # Usuario de país (Colombia, Brasil, Peru)
    SYSTEM = "system"            # Usuario del sistema
    SERVICE = "service"          # Servicio (para S2S)
    ADMIN = "admin"              # Administrador

class AuthUser(Base):
    """Usuarios del sistema de autenticación"""
    __tablename__ = "auth_users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    
    # Tipo y configuración
    user_type = Column(String(20), nullable=False, default=UserType.COUNTRY.value)
    country_code = Column(String(3), nullable=True, index=True)  # CO, BR, PE, etc.
    
    # Estado
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)
    
    # Seguridad
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    last_login = Column(DateTime(timezone=True), nullable=True)
    password_changed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Metadatos
    metadata_info = Column(JSONB, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relaciones
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index('ix_user_type_country', user_type, country_code),
        Index('ix_user_active_verified', is_active, is_verified),
    )

class UserSession(Base):
    """Sesiones activas de usuarios"""
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('auth_users.id'), nullable=False)
    
    # Token info
    jti = Column(String(100), unique=True, nullable=False, index=True)  # JWT ID
    token_type = Column(String(20), default='access')  # access, refresh
    
    # Información de la sesión
    ip_address = Column(String(45))
    user_agent = Column(Text)
    country = Column(String(2))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_used_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Estado
    is_revoked = Column(Boolean, default=False)
    
    # Relaciones
    user = relationship("AuthUser", back_populates="sessions")
    
    __table_args__ = (
        Index('ix_session_user_active', user_id, is_revoked),
        Index('ix_session_expires', expires_at),
    )

class ApiKey(Base):
    """API Keys para acceso por país"""
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('auth_users.id'), nullable=False)
    
    # Key info
    key_name = Column(String(100), nullable=False)
    key_hash = Column(String(255), nullable=False, unique=True, index=True)
    key_prefix = Column(String(20), nullable=False, index=True)  # Para identificación rápida
    
    # Permisos
    permissions = Column(JSONB, default=[])  # Lista de permisos
    rate_limit = Column(Integer, default=1000)  # Requests per hour
    
    # Restricciones
    allowed_ips = Column(JSONB, default=[])  # IPs permitidas
    allowed_domains = Column(JSONB, default=[])  # Dominios permitidos
    
    # Estado
    is_active = Column(Boolean, default=True)
    
    # Uso
    total_requests = Column(Integer, default=0)
    last_used_at = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True))
    
    # Relaciones
    user = relationship("AuthUser", back_populates="api_keys")
    
    __table_args__ = (
        Index('ix_apikey_user_active', user_id, is_active),
        Index('ix_apikey_prefix', key_prefix),
    )

class AuditLog(Base):
    """Log de auditoría para autenticación"""
    __tablename__ = "auth_audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Usuario y acción
    user_id = Column(UUID(as_uuid=True), ForeignKey('auth_users.id'), nullable=True)
    action = Column(String(50), nullable=False)  # LOGIN, LOGOUT, CREATE_USER, etc.
    
    # Contexto
    ip_address = Column(String(45))
    user_agent = Column(Text)
    country = Column(String(2))
    
    # Detalles
    details = Column(JSONB, default={})
    success = Column(Boolean, nullable=False)
    error_message = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('ix_audit_user_action', user_id, action),
        Index('ix_audit_date_success', created_at, success),
    )