from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime, timedelta
import uuid
import structlog
import httpx

from ..models import (
    VavirAccount, VavirTransaction, VavirDiscount, VavirDiscountUsage, VavirAuditLog,
    TransactionType, TransactionStatus, AccountType
)
from ..core.database import DatabaseTransaction
from ..core.config import settings
from .audit_service import AuditService

logger = structlog.get_logger()

class TransactionService:
    """Servicio principal para manejo de transacciones VAVIR"""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
        self.auth_service_url = getattr(settings, 'AUTH_SERVICE_URL', 'http://auth-service:9002')
    
    async def _verify_transaction_with_auth_service(
        self,
        numero_afiliado: str,
        transaction_id: str,
        amount: Decimal,
        transaction_type: str
    ) -> Dict[str, Any]:
        """Verificar transacción con Auth Service y municipio"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Paso 1: Obtener autorización de transacción
                auth_payload = {
                    "numero_afiliado": numero_afiliado,
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "transaction_type": transaction_type
                }
                
                auth_response = await client.post(
                    f"{self.auth_service_url}/api/v1/auth/transaction/authorize",
                    json=auth_payload,
                    headers={"Content-Type": "application/json"}
                )
                
                if auth_response.status_code != 200:
                    return {
                        "authorized": False,
                        "error": f"Auth Service rechazó: {auth_response.text}"
                    }
                
                auth_data = auth_response.json()
                
                # Paso 2: Verificar con municipio
                verification_payload = {
                    "numero_afiliado": numero_afiliado,
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "transaction_type": transaction_type,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                verification_response = await client.post(
                    f"{self.auth_service_url}/api/v1/auth/transaction/verify-municipal",
                    json=verification_payload,
                    headers={"Content-Type": "application/json"}
                )
                
                if verification_response.status_code != 200:
                    return {
                        "authorized": False,
                        "error": f"Verificación municipal falló: {verification_response.text}"
                    }
                
                verification_data = verification_response.json()
                
                if not verification_data.get("verified"):
                    return {
                        "authorized": False,
                        "error": verification_data.get("error", "Verificación municipal falló")
                    }
                
                return {
                    "authorized": True,
                    "auth_data": auth_data,
                    "verification_data": verification_data,
                    "transaction_token": auth_data.get("transaction_token"),
                    "cep_code": verification_data.get("cep_code")
                }
                
        except httpx.TimeoutException:
            logger.error("Timeout verificando con Auth Service", 
                        numero_afiliado=numero_afiliado,
                        transaction_id=transaction_id)
            return {
                "authorized": False,
                "error": "Timeout en verificación de autorización"
            }
        except Exception as e:
            logger.error("Error verificando con Auth Service", 
                        error=str(e),
                        numero_afiliado=numero_afiliado,
                        transaction_id=transaction_id)
            return {
                "authorized": False,
                "error": f"Error en verificación: {str(e)}"
            }
    
    async def _notify_transaction_completion(
        self,
        transaction: VavirTransaction,
        cep_code: str,
        numero_afiliado: str
    ):
        """Notificar completación de transacción al Auth Service y municipio"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                notification_payload = {
                    "numero_afiliado": numero_afiliado,
                    "transaction_id": str(transaction.id),
                    "status": transaction.status.value,
                    "final_amount": float(transaction.net_amount),
                    "vavir_transaction_id": transaction.transaction_number,
                    "completed_at": transaction.completed_at.isoformat() if transaction.completed_at else None
                }
                
                await client.post(
                    f"{self.auth_service_url}/api/v1/auth/transaction/notify-completion",
                    json=notification_payload,
                    headers={"Content-Type": "application/json"}
                )
                
                logger.info("Notificación de completación enviada",
                           transaction_id=str(transaction.id),
                           cep_code=cep_code)
                
        except Exception as e:
            logger.warning("Error enviando notificación de completación",
                          error=str(e),
                          transaction_id=str(transaction.id))
    
    async def create_account(
        self,
        holder_id: str,
        holder_name: str,
        account_type: AccountType,
        holder_email: Optional[str] = None,
        initial_balance: Decimal = Decimal('0.00'),
        metadata_info: Dict[str, Any] = None
    ) -> VavirAccount:
        """Crear nueva cuenta VAVIR"""
        
        # Generar número de cuenta único
        account_number = self._generate_account_number(account_type)
        
        # Verificar que no exista cuenta para este holder
        existing_account = self.db.query(VavirAccount).filter(
            VavirAccount.holder_id == holder_id,
            VavirAccount.account_type == account_type
        ).first()
        
        if existing_account:
            raise ValueError(f"Ya existe una cuenta {account_type.value} para el holder {holder_id}")
        
        account = VavirAccount(
            account_number=account_number,
            account_type=account_type,
            holder_id=holder_id,
            holder_name=holder_name,
            holder_email=holder_email,
            balance_vavir=initial_balance,
            metadata_info=metadata_info or {}
        )
        
        self.db.add(account)
        self.db.commit()
        self.db.refresh(account)
        
        # Auditoría
        await self.audit_service.log_event(
            event_type="CREATE",
            entity_type="ACCOUNT",
            entity_id=str(account.id),
            actor_id="system",
            actor_type="SYSTEM",
            new_values={
                "account_number": account_number,
                "holder_id": holder_id,
                "account_type": account_type.value,
                "initial_balance": float(initial_balance)
            },
            description=f"Cuenta VAVIR creada para {holder_name}"
        )
        
        logger.info("Nueva cuenta VAVIR creada", 
                   account_id=str(account.id),
                   holder_id=holder_id,
                   account_type=account_type.value)
        
        return account
    
    async def process_credit_transaction(
        self,
        to_account_id: uuid.UUID,
        amount: Decimal,
        description: str,
        numero_afiliado: str,  # OBLIGATORIO para verificación
        reference_number: Optional[str] = None,
        external_id: Optional[str] = None,
        initiated_by: str = "system"
    ) -> VavirTransaction:
        """Procesar transacción de acreditación CON VERIFICACIÓN OBLIGATORIA"""
        
        # Generar ID de transacción
        transaction_id = str(uuid.uuid4())
        
        # PASO 1: VERIFICACIÓN OBLIGATORIA CON AUTH SERVICE Y MUNICIPIO
        verification = await self._verify_transaction_with_auth_service(
            numero_afiliado=numero_afiliado,
            transaction_id=transaction_id,
            amount=amount,
            transaction_type="CREDIT"
        )
        
        if not verification["authorized"]:
            logger.error("Transacción de crédito no autorizada",
                        numero_afiliado=numero_afiliado,
                        error=verification["error"])
            raise ValueError(f"Transacción no autorizada: {verification['error']}")
        
        cep_code = verification["verification_data"]["cep_code"]
        
        with DatabaseTransaction() as db:
            # Verificar cuenta destino
            to_account = db.query(VavirAccount).filter(VavirAccount.id == to_account_id).first()
            if not to_account:
                raise ValueError("Cuenta destino no encontrada")
            
            if not to_account.is_active:
                raise ValueError("Cuenta destino inactiva")
            
            # Crear transacción con datos de verificación
            transaction = VavirTransaction(
                transaction_number=self._generate_transaction_number(),
                transaction_type=TransactionType.CREDIT,
                to_account_id=to_account_id,
                amount=amount,
                net_amount=amount,
                description=description,
                reference_number=reference_number,
                external_id=external_id,
                initiated_by=initiated_by,
                status=TransactionStatus.PROCESSING,
                metadata_info={
                    "numero_afiliado": numero_afiliado,
                    "cep_code": cep_code,
                    "auth_verification": verification["verification_data"],
                    "transaction_token": verification["transaction_token"]
                }
            )
            
            db.add(transaction)
            db.flush()  # Para obtener el ID
            
            try:
                # Actualizar balance
                to_account.balance_credit += amount
                to_account.balance_vavir += amount
                to_account.last_transaction_at = datetime.utcnow()
                
                # Completar transacción
                transaction.status = TransactionStatus.COMPLETED
                transaction.completed_at = datetime.utcnow()
                
                db.commit()
                
                # Notificar completación al municipio
                await self._notify_transaction_completion(
                    transaction=transaction,
                    cep_code=cep_code,
                    numero_afiliado=numero_afiliado
                )
                
                # Auditoría
                await self.audit_service.log_event(
                    event_type="CREDIT",
                    entity_type="TRANSACTION",
                    entity_id=str(transaction.id),
                    actor_id=initiated_by,
                    actor_type="USER",
                    new_values={
                        "amount": float(amount),
                        "to_account": str(to_account_id),
                        "new_balance": float(to_account.balance_vavir),
                        "numero_afiliado": numero_afiliado,
                        "cep_code": cep_code
                    },
                    description=f"Acreditación de {amount} VAVIR autorizada por municipio {cep_code}"
                )
                
                logger.info("Transacción de crédito completada CON VERIFICACIÓN",
                           transaction_id=str(transaction.id),
                           amount=float(amount),
                           to_account=str(to_account_id),
                           numero_afiliado=numero_afiliado,
                           cep_code=cep_code)
                
                return transaction
                
            except Exception as e:
                transaction.status = TransactionStatus.FAILED
                db.commit()
                logger.error("Error en transacción de crédito", 
                           transaction_id=str(transaction.id),
                           error=str(e))
                raise
    
    async def process_discount_transaction(
        self,
        from_account_id: uuid.UUID,
        amount: Decimal,
        discount_percentage: Decimal,
        description: str,
        reference_number: Optional[str] = None,
        initiated_by: str = "system"
    ) -> VavirTransaction:
        """Procesar transacción de descuento"""
        
        with DatabaseTransaction() as db:
            # Verificar cuenta origen
            from_account = db.query(VavirAccount).filter(VavirAccount.id == from_account_id).first()
            if not from_account:
                raise ValueError("Cuenta origen no encontrada")
            
            if not from_account.is_active:
                raise ValueError("Cuenta origen inactiva")
            
            # Calcular descuento
            discount_amount = amount * (discount_percentage / 100)
            
            # Verificar balance suficiente
            if from_account.balance_discount < discount_amount:
                raise ValueError("Balance de descuento insuficiente")
            
            # Crear transacción
            transaction = VavirTransaction(
                transaction_number=self._generate_transaction_number(),
                transaction_type=TransactionType.DISCOUNT,
                from_account_id=from_account_id,
                amount=discount_amount,
                net_amount=discount_amount,
                description=description,
                reference_number=reference_number,
                initiated_by=initiated_by,
                status=TransactionStatus.PROCESSING,
                metadata_info={
                    "original_amount": float(amount),
                    "discount_percentage": float(discount_percentage),
                    "final_amount": float(amount - discount_amount)
                }
            )
            
            db.add(transaction)
            db.flush()
            
            try:
                # Actualizar balance
                from_account.balance_discount -= discount_amount
                from_account.last_transaction_at = datetime.utcnow()
                
                # Completar transacción
                transaction.status = TransactionStatus.COMPLETED
                transaction.completed_at = datetime.utcnow()
                
                db.commit()
                
                # Auditoría
                await self.audit_service.log_event(
                    event_type="DISCOUNT",
                    entity_type="TRANSACTION",
                    entity_id=str(transaction.id),
                    actor_id=initiated_by,
                    actor_type="USER",
                    new_values={
                        "discount_amount": float(discount_amount),
                        "from_account": str(from_account_id),
                        "new_balance": float(from_account.balance_discount)
                    },
                    description=f"Descuento aplicado: {discount_percentage}%"
                )
                
                logger.info("Transacción de descuento completada",
                           transaction_id=str(transaction.id),
                           discount_amount=float(discount_amount),
                           from_account=str(from_account_id))
                
                return transaction
                
            except Exception as e:
                transaction.status = TransactionStatus.FAILED
                db.commit()
                logger.error("Error en transacción de descuento", 
                           transaction_id=str(transaction.id),
                           error=str(e))
                raise
    
    async def transfer_vavir(
        self,
        from_account_id: uuid.UUID,
        to_account_id: uuid.UUID,
        amount: Decimal,
        description: str,
        reference_number: Optional[str] = None,
        initiated_by: str = "system"
    ) -> VavirTransaction:
        """Transferir VAVIR entre cuentas"""
        
        with DatabaseTransaction() as db:
            # Verificar cuentas
            from_account = db.query(VavirAccount).filter(VavirAccount.id == from_account_id).first()
            to_account = db.query(VavirAccount).filter(VavirAccount.id == to_account_id).first()
            
            if not from_account or not to_account:
                raise ValueError("Una o ambas cuentas no encontradas")
            
            if not from_account.is_active or not to_account.is_active:
                raise ValueError("Una o ambas cuentas están inactivas")
            
            if from_account.balance_vavir < amount:
                raise ValueError("Balance insuficiente")
            
            # Crear transacción
            transaction = VavirTransaction(
                transaction_number=self._generate_transaction_number(),
                transaction_type=TransactionType.TRANSFER,
                from_account_id=from_account_id,
                to_account_id=to_account_id,
                amount=amount,
                net_amount=amount,
                description=description,
                reference_number=reference_number,
                initiated_by=initiated_by,
                status=TransactionStatus.PROCESSING
            )
            
            db.add(transaction)
            db.flush()
            
            try:
                # Actualizar balances
                from_account.balance_vavir -= amount
                to_account.balance_vavir += amount
                
                from_account.last_transaction_at = datetime.utcnow()
                to_account.last_transaction_at = datetime.utcnow()
                
                # Completar transacción
                transaction.status = TransactionStatus.COMPLETED
                transaction.completed_at = datetime.utcnow()
                
                db.commit()
                
                # Auditoría
                await self.audit_service.log_event(
                    event_type="TRANSFER",
                    entity_type="TRANSACTION",
                    entity_id=str(transaction.id),
                    actor_id=initiated_by,
                    actor_type="USER",
                    new_values={
                        "amount": float(amount),
                        "from_account": str(from_account_id),
                        "to_account": str(to_account_id),
                        "from_balance": float(from_account.balance_vavir),
                        "to_balance": float(to_account.balance_vavir)
                    },
                    description=f"Transferencia de {amount} VAVIR"
                )
                
                logger.info("Transferencia VAVIR completada",
                           transaction_id=str(transaction.id),
                           amount=float(amount),
                           from_account=str(from_account_id),
                           to_account=str(to_account_id))
                
                return transaction
                
            except Exception as e:
                transaction.status = TransactionStatus.FAILED
                db.commit()
                logger.error("Error en transferencia VAVIR", 
                           transaction_id=str(transaction.id),
                           error=str(e))
                raise
    
    def get_account_by_holder_id(self, holder_id: str, account_type: AccountType) -> Optional[VavirAccount]:
        """Obtener cuenta por ID del titular"""
        return self.db.query(VavirAccount).filter(
            VavirAccount.holder_id == holder_id,
            VavirAccount.account_type == account_type
        ).first()
    
    def get_transaction_history(
        self,
        account_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[VavirTransaction]:
        """Obtener historial de transacciones"""
        return self.db.query(VavirTransaction).filter(
            (VavirTransaction.from_account_id == account_id) |
            (VavirTransaction.to_account_id == account_id)
        ).order_by(VavirTransaction.created_at.desc()).offset(offset).limit(limit).all()
    
    def _generate_account_number(self, account_type: AccountType) -> str:
        """Generar número de cuenta único"""
        prefix_map = {
            AccountType.PERSONAL: "VP",
            AccountType.COMMUNITY: "VC",
            AccountType.BUSINESS: "VB",
            AccountType.SYSTEM: "VS"
        }
        
        prefix = prefix_map[account_type]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_part = str(uuid.uuid4()).replace('-', '')[:6].upper()
        
        return f"{prefix}{timestamp}{random_part}"
    
    def _generate_transaction_number(self) -> str:
        """Generar número de transacción único"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_part = str(uuid.uuid4()).replace('-', '')[:8].upper()
        return f"VT{timestamp}{random_part}"