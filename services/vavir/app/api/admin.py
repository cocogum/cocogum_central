"""
Endpoints administrativos para VAVIR
Solo accesibles con autenticación admin
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, timedelta
import structlog

from ..core.database import get_db
from ..core.security import verify_admin_token
from ..models import Transaction, Account, Discount, TransactionType, TransactionStatus
from ..schemas import TransactionResponse, AccountResponse

logger = structlog.get_logger()

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
async def get_system_stats(
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener estadísticas generales del sistema VAVIR"""
    try:
        # Estadísticas de cuentas
        total_accounts = db.query(Account).count()
        active_accounts = db.query(Account).filter(Account.is_active == True).count()
        
        # Estadísticas de transacciones
        total_transactions = db.query(Transaction).count()
        pending_transactions = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.PENDING
        ).count()
        completed_transactions = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.COMPLETED
        ).count()
        failed_transactions = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.FAILED
        ).count()
        
        # Volumen total
        total_volume = db.query(func.sum(Transaction.amount)).filter(
            Transaction.status == TransactionStatus.COMPLETED
        ).scalar() or 0.0
        
        # Transacciones últimas 24h
        last_24h = datetime.utcnow() - timedelta(hours=24)
        transactions_24h = db.query(Transaction).filter(
            Transaction.created_at >= last_24h
        ).count()
        
        volume_24h = db.query(func.sum(Transaction.amount)).filter(
            Transaction.created_at >= last_24h,
            Transaction.status == TransactionStatus.COMPLETED
        ).scalar() or 0.0
        
        # Descuentos activos
        active_discounts = db.query(Discount).filter(
            Discount.is_active == True
        ).count()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "accounts": {
                "total": total_accounts,
                "active": active_accounts,
                "inactive": total_accounts - active_accounts
            },
            "transactions": {
                "total": total_transactions,
                "pending": pending_transactions,
                "completed": completed_transactions,
                "failed": failed_transactions,
                "last_24h": transactions_24h
            },
            "volume": {
                "total": float(total_volume),
                "last_24h": float(volume_24h)
            },
            "discounts": {
                "active": active_discounts
            }
        }
        
    except Exception as e:
        logger.error("Error obteniendo estadísticas", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener estadísticas del sistema"
        )


@router.get("/transactions/recent")
async def get_recent_transactions(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener transacciones recientes"""
    try:
        transactions = db.query(Transaction).order_by(
            desc(Transaction.created_at)
        ).limit(limit).all()
        
        return [
            {
                "id": str(tx.id),
                "type": tx.type.value,
                "status": tx.status.value,
                "amount": float(tx.amount),
                "from_account_id": tx.from_account_id,
                "to_account_id": tx.to_account_id,
                "description": tx.description,
                "created_at": tx.created_at.isoformat(),
                "completed_at": tx.completed_at.isoformat() if tx.completed_at else None
            }
            for tx in transactions
        ]
        
    except Exception as e:
        logger.error("Error obteniendo transacciones recientes", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener transacciones"
        )


@router.get("/transactions/failed")
async def get_failed_transactions(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Obtener transacciones fallidas"""
    try:
        transactions = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.FAILED
        ).order_by(desc(Transaction.created_at)).limit(limit).all()
        
        return [
            {
                "id": str(tx.id),
                "type": tx.type.value,
                "amount": float(tx.amount),
                "from_account_id": tx.from_account_id,
                "to_account_id": tx.to_account_id,
                "description": tx.description,
                "error_message": tx.metadata.get("error") if tx.metadata else None,
                "created_at": tx.created_at.isoformat(),
                "failed_at": tx.updated_at.isoformat() if tx.updated_at else None
            }
            for tx in transactions
        ]
        
    except Exception as e:
        logger.error("Error obteniendo transacciones fallidas", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener transacciones fallidas"
        )


@router.post("/transactions/{transaction_id}/retry")
async def retry_transaction(
    transaction_id: str,
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Reintentar una transacción fallida"""
    try:
        from uuid import UUID
        tx = db.query(Transaction).filter(Transaction.id == UUID(transaction_id)).first()
        
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transacción no encontrada"
            )
        
        if tx.status != TransactionStatus.FAILED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo se pueden reintentar transacciones fallidas"
            )
        
        # Resetear estado
        tx.status = TransactionStatus.PENDING
        tx.metadata = tx.metadata or {}
        tx.metadata["retry_by_admin"] = _admin["username"]
        tx.metadata["retry_at"] = datetime.utcnow().isoformat()
        
        db.commit()
        
        logger.warning(
            "Transacción reintentada por admin",
            transaction_id=str(tx.id),
            admin=_admin["username"]
        )
        
        return {
            "success": True,
            "transaction_id": str(tx.id),
            "new_status": tx.status.value,
            "message": "Transacción puesta en cola para reintento"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error reintentando transacción", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al reintentar transacción"
        )


@router.post("/transactions/{transaction_id}/cancel")
async def cancel_transaction(
    transaction_id: str,
    notes: str = Query(..., min_length=10),
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Cancelar una transacción"""
    try:
        from uuid import UUID
        tx = db.query(Transaction).filter(Transaction.id == UUID(transaction_id)).first()
        
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transacción no encontrada"
            )
        
        if tx.status == TransactionStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cancelar una transacción completada"
            )
        
        # Cancelar
        tx.status = TransactionStatus.FAILED
        tx.metadata = tx.metadata or {}
        tx.metadata["cancelled_by_admin"] = _admin["username"]
        tx.metadata["cancellation_reason"] = notes
        tx.metadata["cancelled_at"] = datetime.utcnow().isoformat()
        
        db.commit()
        
        logger.critical(
            "Transacción cancelada por admin",
            transaction_id=str(tx.id),
            admin=_admin["username"],
            reason=notes
        )
        
        return {
            "success": True,
            "transaction_id": str(tx.id),
            "status": tx.status.value,
            "message": "Transacción cancelada exitosamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error cancelando transacción", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al cancelar transacción"
        )


@router.get("/accounts")
async def list_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Listar cuentas con filtros"""
    try:
        query = db.query(Account)
        
        if is_active is not None:
            query = query.filter(Account.is_active == is_active)
        
        total = query.count()
        accounts = query.offset(skip).limit(limit).all()
        
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "accounts": [
                {
                    "id": str(acc.id),
                    "affiliate_number": acc.affiliate_number,
                    "balance": float(acc.balance),
                    "is_active": acc.is_active,
                    "created_at": acc.created_at.isoformat(),
                    "last_transaction_at": acc.last_transaction_at.isoformat() if acc.last_transaction_at else None
                }
                for acc in accounts
            ]
        }
        
    except Exception as e:
        logger.error("Error listando cuentas", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar cuentas"
        )


@router.get("/health/detailed")
async def detailed_health_check(
    db: Session = Depends(get_db),
    _admin: dict = Depends(verify_admin_token)
):
    """Health check detallado del sistema"""
    try:
        # Verificar DB
        db.execute("SELECT 1")
        
        # Verificar últimas transacciones
        last_transaction = db.query(Transaction).order_by(
            desc(Transaction.created_at)
        ).first()
        
        # Verificar procesamiento
        pending_count = db.query(Transaction).filter(
            Transaction.status == TransactionStatus.PENDING
        ).count()
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": {
                "status": "connected",
                "last_transaction": last_transaction.created_at.isoformat() if last_transaction else None
            },
            "processing": {
                "pending_transactions": pending_count,
                "status": "normal" if pending_count < 100 else "high_load"
            }
        }
        
    except Exception as e:
        logger.error("Error en health check detallado", error=str(e))
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
