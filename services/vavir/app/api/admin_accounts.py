"""
Endpoints de gestión de cuentas para administradores
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from uuid import UUID
import structlog

from ..core.database import get_db
from ..core.security import verify_admin_token
from ..models import Account, Transaction, TransactionStatus
from datetime import datetime

logger = structlog.get_logger()

router = APIRouter(prefix="/admin/accounts", tags=["Admin - Cuentas"])


class CreateAccountRequest(BaseModel):
    affiliate_number: str = Field(..., description="Número de afiliado (formato: CEP-AFFILIATE-CHECK)")
    initial_balance: Decimal = Field(default=0.0, ge=0, description="Balance inicial")
    is_active: bool = Field(default=True, description="Estado activo/inactivo")


class UpdateAccountRequest(BaseModel):
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class AdjustBalanceRequest(BaseModel):
    amount: Decimal = Field(..., description="Monto del ajuste (positivo o negativo)")
    reason: str = Field(..., min_length=10, description="Razón del ajuste")
    

class AccountDetailResponse(BaseModel):
    id: str
    affiliate_number: str
    balance: float
    is_active: bool
    created_at: datetime
    last_transaction_at: Optional[datetime]
    total_transactions: int
    total_inbound: float
    total_outbound: float


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_account(
    request: CreateAccountRequest,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """
    Crear nueva cuenta VAVIR para un afiliado
    
    Requiere autenticación de administrador
    """
    try:
        # Verificar que no exista
        existing = db.query(Account).filter(
            Account.affiliate_number == request.affiliate_number
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe una cuenta para el afiliado {request.affiliate_number}"
            )
        
        # Crear cuenta
        account = Account(
            affiliate_number=request.affiliate_number,
            balance=request.initial_balance,
            is_active=request.is_active
        )
        
        db.add(account)
        db.commit()
        db.refresh(account)
        
        logger.info(
            "Cuenta VAVIR creada",
            account_id=str(account.id),
            affiliate_number=request.affiliate_number,
            initial_balance=float(request.initial_balance),
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "account_id": str(account.id),
            "affiliate_number": account.affiliate_number,
            "balance": float(account.balance),
            "is_active": account.is_active,
            "created_at": account.created_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error creando cuenta", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear cuenta"
        )


@router.get("/{account_id}", response_model=AccountDetailResponse)
async def get_account_details(
    account_id: str,
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener detalles completos de una cuenta"""
    try:
        account = db.query(Account).filter(Account.id == UUID(account_id)).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cuenta no encontrada"
            )
        
        # Estadísticas de transacciones
        total_transactions = db.query(Transaction).filter(
            (Transaction.from_account_id == account.id) |
            (Transaction.to_account_id == account.id)
        ).count()
        
        total_inbound = db.query(func.sum(Transaction.amount)).filter(
            Transaction.to_account_id == account.id,
            Transaction.status == TransactionStatus.COMPLETED
        ).scalar() or 0.0
        
        total_outbound = db.query(func.sum(Transaction.amount)).filter(
            Transaction.from_account_id == account.id,
            Transaction.status == TransactionStatus.COMPLETED
        ).scalar() or 0.0
        
        return AccountDetailResponse(
            id=str(account.id),
            affiliate_number=account.affiliate_number,
            balance=float(account.balance),
            is_active=account.is_active,
            created_at=account.created_at,
            last_transaction_at=account.last_transaction_at,
            total_transactions=total_transactions,
            total_inbound=float(total_inbound),
            total_outbound=float(total_outbound)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error obteniendo detalles de cuenta", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener detalles de cuenta"
        )


@router.put("/{account_id}")
async def update_account(
    account_id: str,
    request: UpdateAccountRequest,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """Actualizar estado de una cuenta"""
    try:
        account = db.query(Account).filter(Account.id == UUID(account_id)).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cuenta no encontrada"
            )
        
        if request.is_active is not None:
            account.is_active = request.is_active
        
        db.commit()
        
        logger.warning(
            "Cuenta actualizada por admin",
            account_id=str(account.id),
            affiliate_number=account.affiliate_number,
            changes=request.dict(exclude_none=True),
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "account_id": str(account.id),
            "is_active": account.is_active
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error actualizando cuenta", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar cuenta"
        )


@router.post("/{account_id}/adjust-balance")
async def adjust_balance(
    account_id: str,
    request: AdjustBalanceRequest,
    db: Session = Depends(get_db),
    admin: dict = Depends(verify_admin_token)
):
    """
    Ajustar balance de cuenta manualmente
    
    ATENCIÓN: Esta es una operación crítica que debe ser auditada
    """
    try:
        account = db.query(Account).filter(Account.id == UUID(account_id)).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cuenta no encontrada"
            )
        
        # Calcular nuevo balance
        new_balance = account.balance + request.amount
        
        if new_balance < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El ajuste resultaría en balance negativo: {new_balance}"
            )
        
        old_balance = account.balance
        account.balance = new_balance
        
        # Crear registro de transacción de ajuste
        from ..models import TransactionType
        adjustment_tx = Transaction(
            type=TransactionType.ADJUSTMENT,
            from_account_id=None if request.amount > 0 else account.id,
            to_account_id=account.id if request.amount > 0 else None,
            amount=abs(request.amount),
            description=f"Ajuste manual: {request.reason}",
            status=TransactionStatus.COMPLETED,
            metadata={
                "admin": admin.get("sub"),
                "reason": request.reason,
                "old_balance": float(old_balance),
                "new_balance": float(new_balance),
                "adjustment_type": "credit" if request.amount > 0 else "debit"
            }
        )
        
        db.add(adjustment_tx)
        db.commit()
        
        logger.critical(
            "AJUSTE MANUAL DE BALANCE",
            account_id=str(account.id),
            affiliate_number=account.affiliate_number,
            old_balance=float(old_balance),
            new_balance=float(new_balance),
            amount=float(request.amount),
            reason=request.reason,
            admin=admin.get("sub")
        )
        
        return {
            "success": True,
            "account_id": str(account.id),
            "old_balance": float(old_balance),
            "new_balance": float(new_balance),
            "adjustment_amount": float(request.amount),
            "transaction_id": str(adjustment_tx.id)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Error ajustando balance", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al ajustar balance"
        )


@router.get("/{account_id}/transactions")
async def get_account_transactions(
    account_id: str,
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener historial de transacciones de una cuenta"""
    try:
        account = db.query(Account).filter(Account.id == UUID(account_id)).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cuenta no encontrada"
            )
        
        transactions = db.query(Transaction).filter(
            (Transaction.from_account_id == account.id) |
            (Transaction.to_account_id == account.id)
        ).order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()
        
        return {
            "account_id": str(account.id),
            "affiliate_number": account.affiliate_number,
            "current_balance": float(account.balance),
            "transactions": [
                {
                    "id": str(tx.id),
                    "type": tx.type.value,
                    "status": tx.status.value,
                    "amount": float(tx.amount),
                    "direction": "inbound" if tx.to_account_id == account.id else "outbound",
                    "description": tx.description,
                    "created_at": tx.created_at.isoformat(),
                    "completed_at": tx.completed_at.isoformat() if tx.completed_at else None
                }
                for tx in transactions
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error obteniendo transacciones de cuenta", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener transacciones"
        )


@router.get("/search/by-affiliate")
async def search_by_affiliate(
    affiliate_number: str = Query(..., min_length=5),
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Buscar cuenta por número de afiliado"""
    try:
        account = db.query(Account).filter(
            Account.affiliate_number == affiliate_number
        ).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró cuenta para afiliado {affiliate_number}"
            )
        
        return {
            "id": str(account.id),
            "affiliate_number": account.affiliate_number,
            "balance": float(account.balance),
            "is_active": account.is_active,
            "created_at": account.created_at.isoformat(),
            "last_transaction_at": account.last_transaction_at.isoformat() if account.last_transaction_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error buscando cuenta", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al buscar cuenta"
        )
