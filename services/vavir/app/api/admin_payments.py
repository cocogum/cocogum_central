"""
Endpoints para procesamiento de pagos y transferencias (Admin)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from decimal import Decimal
from uuid import UUID
import structlog

from ..core.database import get_db
from ..core.security import verify_admin_token
from ..models import Account, Transaction, TransactionType, TransactionStatus
from datetime import datetime

logger = structlog.get_logger()

router = APIRouter(prefix="/admin/payments", tags=["Admin - Pagos"])


class CreatePaymentRequest(BaseModel):
    from_affiliate: str = Field(..., description="Número de afiliado origen")
    to_affiliate: str = Field(..., description="Número de afiliado destino")
    amount: Decimal = Field(..., gt=0, description="Monto a transferir")
    description: str = Field(..., min_length=5, description="Descripción del pago")
    payment_type: str = Field(default="transfer", description="Tipo de pago")


class ProcessPaymentRequest(BaseModel):
    transaction_id: str
    action: str = Field(..., description="approve o reject")
    notes: str = Field(default="", description="Notas del admin")


@router.post("/create-transfer")
async def create_transfer(
    request: CreatePaymentRequest,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """
    Crear transferencia entre cuentas
    
    El admin puede forzar transferencias incluso si hay saldos insuficientes
    """
    try:
        # Buscar cuentas
        from_account = db.query(Account).filter(
            Account.affiliate_number == request.from_affiliate
        ).first()
        
        to_account = db.query(Account).filter(
            Account.affiliate_number == request.to_affiliate
        ).first()
        
        if not from_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cuenta origen no encontrada: {request.from_affiliate}"
            )
        
        if not to_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cuenta destino no encontrada: {request.to_affiliate}"
            )
        
        # Verificar que ambas cuentas estén activas
        if not from_account.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cuenta origen está inactiva"
            )
        
        if not to_account.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cuenta destino está inactiva"
            )
        
        # Verificar saldo (advertencia si es negativo pero permitir)
        will_be_negative = from_account.balance < request.amount
        
        # Crear transacción
        transaction = Transaction(
            type=TransactionType.TRANSFER if request.payment_type == "transfer" else TransactionType.PAYMENT,
            from_account_id=from_account.id,
            to_account_id=to_account.id,
            amount=request.amount,
            description=request.description,
            status=TransactionStatus.PENDING,
            metadata={
                "created_by_admin": admin.get("sub"),
                "admin_created": True,
                "forced_negative": will_be_negative
            }
        )
        
        db.add(transaction)
        db.flush()  # Obtener ID sin commit
        
        # Ejecutar transferencia
        from_account.balance -= request.amount
        to_account.balance += request.amount
        from_account.last_transaction_at = datetime.utcnow()
        to_account.last_transaction_at = datetime.utcnow()
        
        transaction.status = TransactionStatus.COMPLETED
        transaction.completed_at = datetime.utcnow()
        
        db.commit()
        
        logger.warning(
            "Transferencia creada por admin",
            transaction_id=str(transaction.id),
            from_affiliate=request.from_affiliate,
            to_affiliate=request.to_affiliate,
            amount=float(request.amount),
            will_be_negative=will_be_negative,
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "transaction_id": str(transaction.id),
            "from_account": {
                "affiliate": from_account.affiliate_number,
                "new_balance": float(from_account.balance)
            },
            "to_account": {
                "affiliate": to_account.affiliate_number,
                "new_balance": float(to_account.balance)
            },
            "amount": float(request.amount),
            "status": transaction.status.value,
            "warning": "Balance negativo resultante" if will_be_negative else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error creando transferencia", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear transferencia: {str(e)}"
        )


@router.post("/bulk-payment")
async def bulk_payment(
    from_affiliate: str,
    recipients: list[dict],
    description: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """
    Pago masivo desde una cuenta a múltiples destinatarios
    
    recipients formato: [{"affiliate": "xxx", "amount": 100.0}, ...]
    """
    try:
        from_account = db.query(Account).filter(
            Account.affiliate_number == from_affiliate
        ).first()
        
        if not from_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cuenta origen no encontrada: {from_affiliate}"
            )
        
        if not from_account.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cuenta origen está inactiva"
            )
        
        # Calcular total
        total_amount = sum(Decimal(str(r["amount"])) for r in recipients)
        
        # Verificar saldo
        if from_account.balance < total_amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Saldo insuficiente. Requerido: {total_amount}, Disponible: {from_account.balance}"
            )
        
        transactions_created = []
        
        for recipient in recipients:
            to_account = db.query(Account).filter(
                Account.affiliate_number == recipient["affiliate"]
            ).first()
            
            if not to_account:
                logger.warning(
                    "Cuenta destino no encontrada en pago masivo",
                    affiliate=recipient["affiliate"]
                )
                continue
            
            if not to_account.is_active:
                logger.warning(
                    "Cuenta destino inactiva en pago masivo",
                    affiliate=recipient["affiliate"]
                )
                continue
            
            amount = Decimal(str(recipient["amount"]))
            
            # Crear transacción
            transaction = Transaction(
                type=TransactionType.PAYMENT,
                from_account_id=from_account.id,
                to_account_id=to_account.id,
                amount=amount,
                description=f"{description} - Pago masivo",
                status=TransactionStatus.COMPLETED,
                completed_at=datetime.utcnow(),
                metadata={
                    "created_by_admin": admin.get("sub"),
                    "bulk_payment": True
                }
            )
            
            # Ejecutar transferencia
            from_account.balance -= amount
            to_account.balance += amount
            to_account.last_transaction_at = datetime.utcnow()
            
            db.add(transaction)
            transactions_created.append({
                "transaction_id": str(transaction.id),
                "to_affiliate": to_account.affiliate_number,
                "amount": float(amount)
            })
        
        from_account.last_transaction_at = datetime.utcnow()
        db.commit()
        
        logger.warning(
            "Pago masivo procesado",
            from_affiliate=from_affiliate,
            total_recipients=len(recipients),
            successful_payments=len(transactions_created),
            total_amount=float(total_amount),
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "from_account": from_account.affiliate_number,
            "new_balance": float(from_account.balance),
            "total_amount": float(total_amount),
            "recipients_processed": len(transactions_created),
            "transactions": transactions_created
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error en pago masivo", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en pago masivo: {str(e)}"
        )


@router.post("/reverse-transaction")
async def reverse_transaction(
    transaction_id: str,
    reason: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """
    Reversar una transacción completada
    
    ATENCIÓN: Operación crítica que debe ser auditada
    """
    try:
        transaction = db.query(Transaction).filter(
            Transaction.id == UUID(transaction_id)
        ).first()
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transacción no encontrada"
            )
        
        if transaction.status != TransactionStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo se pueden reversar transacciones completadas"
            )
        
        # Obtener cuentas involucradas
        from_account = db.query(Account).filter(Account.id == transaction.from_account_id).first()
        to_account = db.query(Account).filter(Account.id == transaction.to_account_id).first()
        
        if not from_account or not to_account:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cuentas de la transacción no encontradas"
            )
        
        # Crear transacción de reverso
        reverse_tx = Transaction(
            type=TransactionType.ADJUSTMENT,
            from_account_id=to_account.id,  # Invertido
            to_account_id=from_account.id,  # Invertido
            amount=transaction.amount,
            description=f"REVERSO: {transaction.description} - Razón: {reason}",
            status=TransactionStatus.COMPLETED,
            completed_at=datetime.utcnow(),
            metadata={
                "reversed_by_admin": admin.get("sub"),
                "original_transaction_id": str(transaction.id),
                "reversal_reason": reason,
                "is_reversal": True
            }
        )
        
        # Ejecutar reverso
        from_account.balance += transaction.amount  # Devolver al origen
        to_account.balance -= transaction.amount    # Quitar del destino
        
        db.add(reverse_tx)
        transaction.metadata = transaction.metadata or {}
        transaction.metadata["reversed"] = True
        transaction.metadata["reversed_by"] = admin.get("sub")
        transaction.metadata["reversal_transaction_id"] = str(reverse_tx.id)
        
        db.commit()
        
        logger.critical(
            "TRANSACCIÓN REVERSADA",
            original_transaction_id=str(transaction.id),
            reversal_transaction_id=str(reverse_tx.id),
            amount=float(transaction.amount),
            reason=reason,
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "original_transaction_id": str(transaction.id),
            "reversal_transaction_id": str(reverse_tx.id),
            "amount_reversed": float(transaction.amount),
            "from_account_new_balance": float(from_account.balance),
            "to_account_new_balance": float(to_account.balance)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error reversando transacción", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al reversar transacción: {str(e)}"
        )


@router.get("/pending")
async def get_pending_payments(
    limit: int = 50,
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener pagos pendientes de aprobación"""
    try:
        pending = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.PENDING
        ).order_by(Transaction.created_at.desc()).limit(limit).all()
        
        return {
            "total_pending": len(pending),
            "transactions": [
                {
                    "id": str(tx.id),
                    "type": tx.type.value,
                    "amount": float(tx.amount),
                    "from_account_id": str(tx.from_account_id) if tx.from_account_id else None,
                    "to_account_id": str(tx.to_account_id) if tx.to_account_id else None,
                    "description": tx.description,
                    "created_at": tx.created_at.isoformat(),
                    "metadata": tx.metadata
                }
                for tx in pending
            ]
        }
        
    except Exception as e:
        logger.error("Error obteniendo pagos pendientes", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener pagos pendientes"
        )
