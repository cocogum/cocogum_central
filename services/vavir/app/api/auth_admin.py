"""
Endpoints de autenticación para administradores
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
import structlog

from ..core.security import SecurityManager

logger = structlog.get_logger()

router = APIRouter(prefix="/auth", tags=["Autenticación Admin"])


class AdminLoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 28800  # 8 horas en segundos


@router.post("/admin/login", response_model=TokenResponse)
async def admin_login(credentials: AdminLoginRequest):
    """
    Login de administrador para acceso al panel VAVIR
    
    Retorna un token JWT válido por 8 horas
    """
    try:
        token = SecurityManager.create_admin_token(
            credentials.username,
            credentials.password
        )
        
        logger.info(
            "Admin login exitoso",
            username=credentials.username
        )
        
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=28800
        )
        
    except HTTPException:
        logger.warning(
            "Intento de login admin fallido",
            username=credentials.username
        )
        raise
    except Exception as e:
        logger.error("Error en login admin", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno en autenticación"
        )


@router.post("/admin/verify")
async def verify_admin_token(token: str):
    """Verificar validez de token admin"""
    try:
        payload = SecurityManager.verify_admin_token(token)
        return {
            "valid": True,
            "username": payload.get("sub"),
            "role": payload.get("role"),
            "expires_at": payload.get("exp")
        }
    except HTTPException:
        return {
            "valid": False,
            "error": "Token inválido o expirado"
        }
