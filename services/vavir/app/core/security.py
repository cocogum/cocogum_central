from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from jwt.exceptions import PyJWTError as JWTError
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import hashlib
import hmac
import os

from .config import settings
from .database import get_db
from ..models import VavirAccount

security = HTTPBearer()

# Credenciales de administrador (configurables por entorno)
ADMIN_USERNAME = os.getenv("VAVIR_ADMIN_USER", "admin_vavir")
ADMIN_PASSWORD_HASH = os.getenv(
    "VAVIR_ADMIN_PASSWORD_HASH",
    hashlib.sha256("changeme_vavir_2025".encode()).hexdigest()  # CAMBIAR EN PRODUCCIÓN
)

class SecurityManager:
    """Manejo centralizado de seguridad para VAVIR"""
    
    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Crear token JWT para acceso a VAVIR"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Dict[str, Any]:
        """Verificar y decodificar token JWT"""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    @staticmethod
    def verify_internal_token(token: str) -> bool:
        """Verificar token compartido interno"""
        if not settings.INTERNAL_SHARED_TOKEN:
            return False
        return hmac.compare_digest(settings.INTERNAL_SHARED_TOKEN, token)
    
    @staticmethod
    def hash_sensitive_data(data: str) -> str:
        """Hash para datos sensibles"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def create_admin_token(username: str, password: str) -> str:
        """Crear token JWT para administrador"""
        # Verificar credenciales (comparación en tiempo constante)
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        username_ok = hmac.compare_digest(username, ADMIN_USERNAME)
        password_ok = hmac.compare_digest(password_hash, ADMIN_PASSWORD_HASH)
        
        if not (username_ok and password_ok):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales de administrador inválidas"
            )
        
        # Token con duración de 8 horas
        payload = {
            "sub": username,
            "role": "admin",
            "exp": datetime.utcnow() + timedelta(hours=8),
            "iat": datetime.utcnow(),
            "type": "admin_access"
        }
        
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    
    @staticmethod
    def verify_admin_token(token: str) -> Dict[str, Any]:
        """Verificar token de administrador"""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            
            if payload.get("role") != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Se requieren permisos de administrador"
                )
            
            return payload
            
        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token de administrador inválido: {str(e)}"
            )

# Dependencias de autenticación
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> VavirAccount:
    """Obtener usuario actual desde token JWT"""
    try:
        payload = SecurityManager.verify_token(credentials.credentials)
        account_id: str = payload.get("sub")
        if account_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido"
        )
    
    account = db.query(VavirAccount).filter(VavirAccount.id == account_id).first()
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cuenta no encontrada"
        )
    
    if not account.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cuenta inactiva"
        )
    
    return account

async def verify_internal_auth(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> bool:
    """Verificar autenticación interna (S2S)"""
    if not SecurityManager.verify_internal_token(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token interno inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return True

async def verify_admin_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Verificar token de administrador para endpoints admin"""
    try:
        payload = SecurityManager.verify_admin_token(credentials.credentials)
        return payload
    except HTTPException:
        raise

async def get_current_active_user(
    current_user: VavirAccount = Depends(get_current_user)
) -> VavirAccount:
    """Obtener usuario activo actual"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cuenta inactiva"
        )
    return current_user

# Decorador para endpoints que requieren verificación adicional
def require_verification(func):
    """Decorador para endpoints que requieren cuenta verificada"""
    async def wrapper(*args, **kwargs):
        current_user = kwargs.get('current_user')
        if current_user and not current_user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cuenta no verificada"
            )
        return await func(*args, **kwargs)
    return wrapper