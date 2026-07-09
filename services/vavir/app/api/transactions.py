from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import uuid

from ..core.database import get_db
from ..core.security import get_current_active_user, verify_internal_auth
from ..models import VavirTransaction, TransactionType, TransactionStatus
from ..services.transaction_service import TransactionService
from ..schemas import (
    CreditTransactionRequest, DiscountTransactionRequest, TransferTransactionRequest,
    TransactionResponse, TransactionSummary, OperationResponse
)

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("/credit", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def process_credit(
    transaction_data: CreditTransactionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Procesar transacción de acreditación VAVIR (solo acceso interno)"""
    try:
        transaction_service = TransactionService(db)
        transaction = await transaction_service.process_credit_transaction(
            to_account_id=transaction_data.to_account_id,
            amount=transaction_data.amount,
            description=transaction_data.description,
            reference_number=transaction_data.reference_number,
            external_id=transaction_data.external_id,
            initiated_by="api-internal"
        )
        return transaction
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Error interno al procesar acreditación")

@router.post("/discount", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def process_discount(
    transaction_data: DiscountTransactionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Procesar transacción de descuento VAVIR (solo acceso interno)"""
    try:
        transaction_service = TransactionService(db)
        transaction = await transaction_service.process_discount_transaction(
            from_account_id=transaction_data.from_account_id,
            amount=transaction_data.amount,
            discount_percentage=transaction_data.discount_percentage,
            description=transaction_data.description,
            reference_number=transaction_data.reference_number,
            initiated_by="api-internal"
        )
        return transaction
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Error interno al procesar descuento")

@router.post("/transfer", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def process_transfer(
    transaction_data: TransferTransactionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Procesar transferencia VAVIR (solo acceso interno)"""
    try:
        transaction_service = TransactionService(db)
        transaction = await transaction_service.transfer_vavir(
            from_account_id=transaction_data.from_account_id,
            to_account_id=transaction_data.to_account_id,
            amount=transaction_data.amount,
            description=transaction_data.description,
            reference_number=transaction_data.reference_number,
            initiated_by="api-internal"
        )
        return transaction
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Error interno al procesar transferencia")

@router.get("/me", response_model=List[TransactionSummary])
async def get_my_transactions(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Obtener mis transacciones"""
    transaction_service = TransactionService(db)
    transactions = transaction_service.get_transaction_history(
        account_id=current_user.id,
        limit=limit,
        offset=offset
    )
    return transactions

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Obtener detalles de transacción específica (solo acceso interno)"""
    transaction = db.query(VavirTransaction).filter(VavirTransaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                          detail="Transacción no encontrada")
    return transaction

@router.get("/account/{account_id}", response_model=List[TransactionSummary])
async def get_account_transactions(
    account_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Obtener transacciones de cuenta específica (solo acceso interno)"""
    transaction_service = TransactionService(db)
    transactions = transaction_service.get_transaction_history(
        account_id=account_id,
        limit=limit,
        offset=offset
    )
    return transactions

@router.put("/{transaction_id}/cancel", response_model=OperationResponse)
async def cancel_transaction(
    transaction_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_internal_auth)  # Solo acceso interno
):
    """Cancelar transacción (solo acceso interno)"""
    transaction = db.query(VavirTransaction).filter(VavirTransaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                          detail="Transacción no encontrada")
    
    if transaction.status not in [TransactionStatus.PENDING, TransactionStatus.PROCESSING]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                          detail="Solo se pueden cancelar transacciones pendientes o en proceso")
    
    transaction.status = TransactionStatus.CANCELLED
    db.commit()
    
    return OperationResponse(
        success=True,
        message="Transacción cancelada exitosamente"
    )