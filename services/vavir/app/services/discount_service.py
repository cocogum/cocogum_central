from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from decimal import Decimal
from datetime import datetime, timedelta
import uuid
import string
import random
import structlog

from ..models import VavirDiscount, VavirDiscountUsage, VavirAccount
from ..core.database import DatabaseTransaction
from ..schemas import DiscountCreate
from .audit_service import AuditService

logger = structlog.get_logger()

class DiscountService:
    """Servicio para manejo de descuentos VAVIR"""
    
    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
    
    async def create_discount(self, discount_data: DiscountCreate) -> VavirDiscount:
        """Crear nuevo descuento"""
        
        # Verificar que la cuenta existe
        account = self.db.query(VavirAccount).filter(VavirAccount.id == discount_data.account_id).first()
        if not account:
            raise ValueError("Cuenta no encontrada")
        
        if not account.is_active:
            raise ValueError("Cuenta inactiva")
        
        # Generar código único
        discount_code = self._generate_discount_code()
        
        # Configurar fecha de expiración si no se proporciona
        valid_until = discount_data.valid_until
        if not valid_until:
            valid_until = datetime.utcnow() + timedelta(days=30)  # 30 días por defecto
        
        discount = VavirDiscount(
            discount_code=discount_code,
            account_id=discount_data.account_id,
            discount_percentage=discount_data.discount_percentage,
            max_discount_amount=discount_data.max_discount_amount,
            min_purchase_amount=discount_data.min_purchase_amount,
            max_uses=discount_data.max_uses,
            max_uses_per_user=discount_data.max_uses_per_user,
            valid_until=valid_until,
            is_transferable=discount_data.is_transferable,
            applicable_categories=discount_data.applicable_categories,
            excluded_categories=discount_data.excluded_categories,
            geographical_restrictions=discount_data.geographical_restrictions,
            metadata_info=discount_data.metadata_info or {}
        )
        
        self.db.add(discount)
        self.db.commit()
        self.db.refresh(discount)
        
        # Auditoría
        await self.audit_service.log_event(
            event_type="CREATE",
            entity_type="DISCOUNT",
            entity_id=str(discount.id),
            actor_id=str(discount_data.account_id),
            actor_type="USER",
            new_values={
                "discount_code": discount_code,
                "discount_percentage": float(discount_data.discount_percentage),
                "max_uses": discount_data.max_uses
            },
            description=f"Descuento creado: {discount_data.discount_percentage}%"
        )
        
        logger.info("Descuento VAVIR creado",
                   discount_id=str(discount.id),
                   discount_code=discount_code,
                   percentage=float(discount_data.discount_percentage))
        
        return discount
    
    async def validate_discount_code(self, discount_code: str) -> Dict[str, Any]:
        """Validar código de descuento"""
        
        discount = self.db.query(VavirDiscount).filter(
            VavirDiscount.discount_code == discount_code
        ).first()
        
        if not discount:
            return {
                "valid": False,
                "error": "Código de descuento no encontrado"
            }
        
        # Verificar si está activo
        if not discount.is_active:
            return {
                "valid": False,
                "error": "Código de descuento inactivo"
            }
        
        # Verificar fecha de validez
        now = datetime.utcnow()
        if discount.valid_from > now:
            return {
                "valid": False,
                "error": "Código de descuento aún no válido"
            }
        
        if discount.valid_until and discount.valid_until < now:
            return {
                "valid": False,
                "error": "Código de descuento expirado"
            }
        
        # Verificar usos máximos
        if discount.max_uses and discount.current_uses >= discount.max_uses:
            return {
                "valid": False,
                "error": "Código de descuento agotado"
            }
        
        return {
            "valid": True,
            "discount_id": str(discount.id),
            "discount_percentage": float(discount.discount_percentage),
            "max_discount_amount": float(discount.max_discount_amount) if discount.max_discount_amount else None,
            "min_purchase_amount": float(discount.min_purchase_amount),
            "remaining_uses": discount.max_uses - discount.current_uses if discount.max_uses else None
        }
    
    async def use_discount(
        self,
        discount_code: str,
        used_by_account: uuid.UUID,
        original_amount: Decimal,
        transaction_reference: Optional[str] = None,
        external_reference: Optional[str] = None,
        metadata_info: Dict[str, Any] = None
    ) -> VavirDiscountUsage:
        """Usar descuento"""
        
        with DatabaseTransaction() as db:
            # Validar descuento
            validation = await self.validate_discount_code(discount_code)
            if not validation["valid"]:
                raise ValueError(validation["error"])
            
            discount = db.query(VavirDiscount).filter(
                VavirDiscount.discount_code == discount_code
            ).first()
            
            # Verificar cuenta usuario
            user_account = db.query(VavirAccount).filter(VavirAccount.id == used_by_account).first()
            if not user_account or not user_account.is_active:
                raise ValueError("Cuenta de usuario inválida")
            
            # Verificar mínimo de compra
            if original_amount < discount.min_purchase_amount:
                raise ValueError(f"Monto mínimo requerido: {discount.min_purchase_amount}")
            
            # Verificar usos por usuario
            if discount.max_uses_per_user:
                user_uses = db.query(VavirDiscountUsage).filter(
                    VavirDiscountUsage.discount_id == discount.id,
                    VavirDiscountUsage.used_by_account == used_by_account
                ).count()
                
                if user_uses >= discount.max_uses_per_user:
                    raise ValueError("Límite de usos por usuario alcanzado")
            
            # Calcular descuento
            discount_amount = original_amount * (discount.discount_percentage / 100)
            
            # Aplicar límite máximo si existe
            if discount.max_discount_amount and discount_amount > discount.max_discount_amount:
                discount_amount = discount.max_discount_amount
            
            final_amount = original_amount - discount_amount
            
            # Crear registro de uso
            usage = VavirDiscountUsage(
                discount_id=discount.id,
                used_by_account=used_by_account,
                original_amount=original_amount,
                discount_amount=discount_amount,
                final_amount=final_amount,
                transaction_reference=transaction_reference,
                external_reference=external_reference,
                metadata_info=metadata_info or {}
            )
            
            db.add(usage)
            
            # Actualizar contador de usos
            discount.current_uses += 1
            discount.last_used_at = datetime.utcnow()
            
            db.commit()
            db.refresh(usage)
            
            # Auditoría
            await self.audit_service.log_event(
                event_type="USE",
                entity_type="DISCOUNT",
                entity_id=str(discount.id),
                actor_id=str(used_by_account),
                actor_type="USER",
                new_values={
                    "original_amount": float(original_amount),
                    "discount_amount": float(discount_amount),
                    "final_amount": float(final_amount),
                    "current_uses": discount.current_uses
                },
                description=f"Descuento usado: {discount.discount_percentage}%"
            )
            
            logger.info("Descuento VAVIR usado",
                       usage_id=str(usage.id),
                       discount_code=discount_code,
                       discount_amount=float(discount_amount),
                       user_account=str(used_by_account))
            
            return usage
    
    def _generate_discount_code(self) -> str:
        """Generar código de descuento único"""
        while True:
            # Generar código alfanumérico de 8 caracteres
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            
            # Verificar que sea único
            existing = self.db.query(VavirDiscount).filter(VavirDiscount.discount_code == code).first()
            if not existing:
                return code