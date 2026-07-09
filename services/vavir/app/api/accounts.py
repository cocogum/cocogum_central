from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from ..core.database import get_db
from ..core.security import get_current_active_user, verify_internal_auth
from ..models import VavirAccount, AccountType
from ..services.transaction_service import TransactionService
from ..schemas import (
    VavirAccountCreate, VavirAccountResponse, VavirAccountSummary,
    AccountBalance, OperationResponse
)

router = APIRouter(prefix="/accounts", tags=["accounts"])

@router.post("/", response_model=VavirAccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    account_data: VavirAccountCreate,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Crear nueva cuenta VAVIR (solo acceso interno)"""
    try:
        transaction_service = TransactionService(db)
        account = await transaction_service.create_account(
            holder_id=account_data.holder_id,
            holder_name=account_data.holder_name,
            account_type=account_data.account_type,
            holder_email=account_data.holder_email,
            initial_balance=account_data.initial_balance,
            metadata_info=account_data.metadata_info
        )
        return account
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                          detail="Error interno al crear cuenta")

@router.get("/me", response_model=VavirAccountResponse)
async def get_my_account(
    current_user: VavirAccount = Depends(get_current_active_user)
):
    """Obtener información de mi cuenta"""
    return current_user

@router.get("/{account_id}", response_model=VavirAccountResponse)
async def get_account(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Obtener información de cuenta específica (solo acceso interno)"""
    account = db.query(VavirAccount).filter(VavirAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, 
                          detail="Cuenta no encontrada")
    return account

@router.get("/holder/{holder_id}", response_model=List[VavirAccountSummary])
async def get_accounts_by_holder(
    holder_id: str,
    account_type: Optional[AccountType] = Query(None),
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Obtener cuentas por holder ID (solo acceso interno)"""
    query = db.query(VavirAccount).filter(VavirAccount.holder_id == holder_id)
    
    if account_type:
        query = query.filter(VavirAccount.account_type == account_type)
    
    accounts = query.all()
    return accounts

@router.get("/me/balance", response_model=AccountBalance)
async def get_my_balance(
    current_user: VavirAccount = Depends(get_current_active_user)
):
    """Obtener balance de mi cuenta"""
    return AccountBalance(
        account_id=current_user.id,
        account_number=current_user.account_number,
        balance_vavir=current_user.balance_vavir,
        balance_discount=current_user.balance_discount,
        balance_credit=current_user.balance_credit,
        last_transaction_at=current_user.last_transaction_at
    )

@router.put("/{account_id}/activate", response_model=OperationResponse)
async def activate_account(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Activar cuenta (solo acceso interno)"""
    account = db.query(VavirAccount).filter(VavirAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, 
                          detail="Cuenta no encontrada")
    
    account.is_active = True
    db.commit()
    
    return OperationResponse(
        success=True,
        message="Cuenta activada exitosamente"
    )

@router.put("/{account_id}/deactivate", response_model=OperationResponse)
async def deactivate_account(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Desactivar cuenta (solo acceso interno)"""
    account = db.query(VavirAccount).filter(VavirAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, 
                          detail="Cuenta no encontrada")
    
    account.is_active = False
    db.commit()
    
    return OperationResponse(
        success=True,
        message="Cuenta desactivada exitosamente"
    )

@router.put("/{account_id}/verify", response_model=OperationResponse)
async def verify_account(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Verificar cuenta (solo acceso interno)"""
    account = db.query(VavirAccount).filter(VavirAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, 
                          detail="Cuenta no encontrada")
    
    account.is_verified = True
    db.commit()
    
    return OperationResponse(
        success=True,
        message="Cuenta verificada exitosamente"
    )