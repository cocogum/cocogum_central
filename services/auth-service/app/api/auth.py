from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any, Optional
import uuid
from datetime import datetime

from ..core.security import AuthService, authenticate_company_token
from ..services.municipal_verification import municipal_verification

router = APIRouter(prefix="/auth", tags=["authentication"])

class CompanyAuthRequest(BaseModel):
    company_id: str
    company_type: str  # EFAM, EMIL, EMPRODEM
    
class TransactionAuthRequest(BaseModel):
    numero_afiliado: str
    amount: float
    transaction_type: str
    transaction_id: Optional[str] = None
    
class TransactionVerificationRequest(BaseModel):
    numero_afiliado: str
    transaction_id: str
    amount: float
    transaction_type: str
    timestamp: Optional[datetime] = None

@router.post("/company/login")
async def company_login(auth_request: CompanyAuthRequest):
    """Autenticar empresa EFAM/EMIL/EMPRODEM y obtener token"""
    try:
        result = await AuthService.authenticate_company(
            auth_request.company_id,
            auth_request.company_type
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en autenticación: {str(e)}"
        )

@router.post("/transaction/authorize")
async def authorize_transaction(
    auth_request: TransactionAuthRequest,
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Autorizar transacción específica y generar token de transacción"""
    try:
        # Generar ID de transacción si no se proporciona
        transaction_id = auth_request.transaction_id or str(uuid.uuid4())
        
        result = await AuthService.authorize_transaction(
            numero_afiliado=auth_request.numero_afiliado,
            transaction_id=transaction_id,
            amount=auth_request.amount,
            transaction_type=auth_request.transaction_type
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en autorización: {str(e)}"
        )

@router.post("/transaction/verify-municipal")
async def verify_transaction_with_municipality(
    verification_request: TransactionVerificationRequest,
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Verificar transacción con el municipio correspondiente (M2M)"""
    try:
        # Extraer código CEP del número de afiliado
        cep_code = verification_request.numero_afiliado[:5]
        
        transaction_data = {
            "transaction_id": verification_request.transaction_id,
            "amount": verification_request.amount,
            "transaction_type": verification_request.transaction_type,
            "timestamp": verification_request.timestamp or datetime.utcnow()
        }
        
        result = await municipal_verification.verify_with_municipality(
            cep_code=cep_code,
            numero_afiliado=verification_request.numero_afiliado,
            transaction_data=transaction_data
        )
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en verificación municipal: {str(e)}"
        )

@router.get("/affiliate/{numero_afiliado}/balance")
async def get_affiliate_municipal_balance(
    numero_afiliado: str,
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Consultar balance del afiliado en su municipio"""
    try:
        cep_code = numero_afiliado[:5]
        
        result = await municipal_verification.get_municipal_balance(
            cep_code=cep_code,
            numero_afiliado=numero_afiliado
        )
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error consultando balance: {str(e)}"
        )

@router.post("/transaction/notify-completion")
async def notify_transaction_completion(
    notification_data: dict,
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Notificar al municipio que una transacción se completó"""
    try:
        numero_afiliado = notification_data.get("numero_afiliado")
        cep_code = numero_afiliado[:5] if numero_afiliado else None
        
        if not cep_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Número de afiliado requerido"
            )
        
        transaction_data = {
            "transaction_id": notification_data.get("transaction_id"),
            "numero_afiliado": numero_afiliado
        }
        
        transaction_result = {
            "status": notification_data.get("status"),
            "final_amount": notification_data.get("final_amount"),
            "vavir_transaction_id": notification_data.get("vavir_transaction_id"),
            "completed_at": notification_data.get("completed_at")
        }
        
        success = await municipal_verification.notify_transaction_completed(
            cep_code=cep_code,
            transaction_data=transaction_data,
            transaction_result=transaction_result
        )
        
        return {
            "success": success,
            "message": "Notificación enviada" if success else "Error en notificación"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en notificación: {str(e)}"
        )

@router.get("/company/info")
async def get_company_info(
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Obtener información de la empresa autenticada"""
    return {
        "company_id": company_token.get("sub"),
        "company_type": company_token.get("company_type"),
        "company_name": company_token.get("company_name"),
        "cep_code": company_token.get("cep_code"),
        "token_expires": company_token.get("exp"),
        "issued_at": company_token.get("iat")
    }

@router.post("/token/revoke")
async def revoke_token(
    company_token: Dict[str, Any] = Depends(authenticate_company_token)
):
    """Revocar token actual"""
    try:
        company_id = company_token.get("sub")
        AuthService.revoke_token(f"company_token:{company_id}")
        
        return {"message": "Token revocado exitosamente"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error revocando token: {str(e)}"
        )