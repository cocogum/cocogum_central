from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from jwt.exceptions import PyJWTError as JWTError
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import hashlib
import hmac
import redis
import json
import structlog

from .config import settings
from .database import verify_company_in_cocogum_db, verify_transaction_authority

logger = structlog.get_logger()
security = HTTPBearer()

# Conexión a Redis para cache
redis_client = redis.from_url(settings.REDIS_URL)

class AuthService:
    """Servicio de autenticación para empresas EFAM/EMIL/EMPRODEM"""
    
    @staticmethod
    def create_company_token(
        company_id: str,
        company_type: str,
        cep_code: str,
        company_name: str,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Crear token JWT para empresa certificada"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=settings.COMPANY_TOKEN_EXPIRE_HOURS)
        
        payload = {
            "sub": company_id,
            "company_type": company_type,
            "cep_code": cep_code,
            "company_name": company_name,
            "exp": expire,
            "iat": datetime.utcnow(),
            "iss": "cocogum-auth-service",
            "aud": "vavir-system"
        }
        
        token = jwt.encode(payload, settings.AUTH_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        # Cache en Redis para revocación rápida
        redis_client.setex(
            f"company_token:{company_id}",
            int(expires_delta.total_seconds()) if expires_delta else settings.COMPANY_TOKEN_EXPIRE_HOURS * 3600,
            json.dumps(payload)
        )
        
        logger.info("Token empresa creado",
                   company_id=company_id,
                   company_type=company_type,
                   cep_code=cep_code)
        
        return token
    
    @staticmethod
    def create_transaction_token(
        numero_afiliado: str,
        transaction_id: str,
        amount: float,
        transaction_type: str,
        authorized_by: dict
    ) -> str:
        """Crear token específico para una transacción"""
        expire = datetime.utcnow() + timedelta(minutes=settings.TRANSACTION_TOKEN_EXPIRE_MINUTES)
        
        payload = {
            "sub": numero_afiliado,
            "transaction_id": transaction_id,
            "amount": amount,
            "transaction_type": transaction_type,
            "cep_code": authorized_by.get("cep_code"),
            "authorized_by": authorized_by.get("afiliado_id"),
            "exp": expire,
            "iat": datetime.utcnow(),
            "iss": "cocogum-auth-service",
            "aud": "vavir-transaction"
        }
        
        token = jwt.encode(payload, settings.AUTH_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        # Cache específico para transacción
        redis_client.setex(
            f"transaction_token:{transaction_id}",
            settings.TRANSACTION_TOKEN_EXPIRE_MINUTES * 60,
            json.dumps(payload)
        )
        
        logger.info("Token transacción creado",
                   numero_afiliado=numero_afiliado,
                   transaction_id=transaction_id,
                   amount=amount,
                   cep_code=authorized_by.get("cep_code"))
        
        return token
    
    @staticmethod
    def verify_token(token: str) -> Dict[str, Any]:
        """Verificar y decodificar token JWT"""
        try:
            payload = jwt.decode(token, settings.AUTH_JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            
            # Verificar si el token está en cache (no revocado)
            if payload.get("aud") == "vavir-system":
                cached = redis_client.get(f"company_token:{payload.get('sub')}")
            elif payload.get("aud") == "vavir-transaction":
                cached = redis_client.get(f"transaction_token:{payload.get('transaction_id')}")
            else:
                raise JWTError("Audiencia de token no válida")
            
            if not cached:
                raise JWTError("Token no válido o expirado")
            
            return payload
            
        except JWTError as e:
            logger.warning("Token inválido", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token inválido: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    @staticmethod
    def revoke_token(token_key: str):
        """Revocar token (eliminar de cache)"""
        redis_client.delete(token_key)
        logger.info("Token revocado", token_key=token_key)
    
    @staticmethod
    async def authenticate_company(company_id: str, company_type: str) -> dict:
        """Autenticar empresa y generar token"""
        # Verificar empresa en DB de COCOGUM Central
        verification = await verify_company_in_cocogum_db(company_id, company_type)
        
        if not verification["valid"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=verification["error"]
            )
        
        # Crear token de empresa
        token = AuthService.create_company_token(
            company_id=verification["company_id"],
            company_type=company_type,
            cep_code=verification["cep_code"],
            company_name=verification["company_name"]
        )
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.COMPANY_TOKEN_EXPIRE_HOURS * 3600,
            "company_info": verification
        }
    
    @staticmethod  
    async def authorize_transaction(
        numero_afiliado: str,
        transaction_id: str,
        amount: float,
        transaction_type: str
    ) -> dict:
        """Autorizar transacción específica"""
        # Verificar autoridad del afiliado
        authorization = await verify_transaction_authority(
            numero_afiliado, amount, transaction_type
        )
        
        if not authorization["authorized"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=authorization["error"]
            )
        
        # Crear token específico para la transacción
        transaction_token = AuthService.create_transaction_token(
            numero_afiliado=numero_afiliado,
            transaction_id=transaction_id,
            amount=amount,
            transaction_type=transaction_type,
            authorized_by=authorization
        )
        
        return {
            "transaction_token": transaction_token,
            "token_type": "bearer",
            "expires_in": settings.TRANSACTION_TOKEN_EXPIRE_MINUTES * 60,
            "authorization_info": authorization
        }

# Dependency para autenticación de empresa
async def authenticate_company_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Verificar token de empresa"""
    payload = AuthService.verify_token(credentials.credentials)
    
    if payload.get("aud") != "vavir-system":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token no válido para este servicio"
        )
    
    return payload

# Dependency para autenticación de transacción
async def authenticate_transaction_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Verificar token de transacción"""
    payload = AuthService.verify_token(credentials.credentials)
    
    if payload.get("aud") != "vavir-transaction":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token no válido para transacciones"
        )
    
    return payload