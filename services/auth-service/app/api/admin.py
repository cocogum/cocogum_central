from fastapi import APIRouter
from ..core.database import get_cep_codes_from_db

router = APIRouter(prefix="/admin", tags=["administration"])

@router.get("/cep-codes")
async def get_valid_cep_codes():
    """Obtener códigos CEP válidos desde la base de datos"""
    cep_codes = await get_cep_codes_from_db()
    return {
        "cep_codes": cep_codes,
        "total": len(cep_codes)
    }

@router.get("/system-status")
async def get_system_status():
    """Estado del sistema de autenticación"""
    return {
        "status": "operational",
        "service": "cocogum-auth-service",
        "version": "1.0.0",
        "capabilities": [
            "company_authentication",
            "transaction_authorization", 
            "municipal_verification",
            "cep_code_validation"
        ]
    }