from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import uuid

from ..core.database import get_db
from ..core.security import get_current_active_user, verify_internal_auth
from ..models import VavirDiscount, VavirDiscountUsage
from ..services.discount_service import DiscountService
from ..schemas import (
    DiscountCreate, DiscountResponse, DiscountUsageRequest, DiscountUsageResponse,
    OperationResponse
)

router = APIRouter(prefix="/discounts", tags=["discounts"])

@router.post("/", response_model=DiscountResponse, status_code=status.HTTP_201_CREATED)
async def create_discount(
    discount_data: DiscountCreate,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Crear nuevo descuento VAVIR (solo acceso interno)"""
    try:
        discount_service = DiscountService(db)
        discount = await discount_service.create_discount(discount_data)
        return discount
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Error interno al crear descuento")

@router.post("/use", response_model=DiscountUsageResponse, status_code=status.HTTP_201_CREATED)
async def use_discount(
    usage_data: DiscountUsageRequest,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Usar descuento VAVIR"""
    try:
        discount_service = DiscountService(db)
        usage = await discount_service.use_discount(
            discount_code=usage_data.discount_code,
            used_by_account=current_user.id,
            original_amount=usage_data.original_amount,
            transaction_reference=usage_data.transaction_reference,
            external_reference=usage_data.external_reference,
            metadata_info=usage_data.metadata_info
        )
        return usage
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Error interno al usar descuento")

@router.get("/validate/{discount_code}")
async def validate_discount(
    discount_code: str,
    db: Session = Depends(get_db)
):
    """Validar código de descuento"""
    discount_service = DiscountService(db)
    validation = await discount_service.validate_discount_code(discount_code)
    return validation

@router.get("/me", response_model=List[DiscountResponse])
async def get_my_discounts(
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Obtener mis descuentos"""
    discounts = db.query(VavirDiscount).filter(
        VavirDiscount.account_id == current_user.id,
        VavirDiscount.is_active == True
    ).all()
    return discounts

@router.get("/{discount_id}", response_model=DiscountResponse)
async def get_discount(
    discount_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Obtener detalles de descuento específico (solo acceso interno)"""
    discount = db.query(VavirDiscount).filter(VavirDiscount.id == discount_id).first()
    if not discount:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                          detail="Descuento no encontrado")
    return discount