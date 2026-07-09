from sqlalchemy import Column, String, Float, DateTime, Boolean, Text, ForeignKey, Integer, Enum as SQLEnum, Index, DECIMAL
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import uuid
import enum
from datetime import datetime
from typing import Optional

class TransactionType(enum.Enum):
    """Tipos de transacciones VAVIR"""
    DISCOUNT = "discount"           # Descuento aplicado
    CREDIT = "credit"              # Acreditación recibida
    TRANSFER = "transfer"          # Transferencia entre cuentas
    REDEMPTION = "redemption"      # Canje de valores
    REFUND = "refund"              # Reembolso
    ADJUSTMENT = "adjustment"      # Ajuste administrativo

class TransactionStatus(enum.Enum):
    """Estados de transacciones"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVERSED = "reversed"

class AccountType(enum.Enum):
    """Tipos de cuentas VAVIR"""
    PERSONAL = "personal"          # Cuenta personal individual
    COMMUNITY = "community"        # Cuenta comunitaria
    BUSINESS = "business"          # Cuenta empresarial
    SYSTEM = "system"              # Cuenta del sistema

class VavirAccount(Base):
    """Cuentas de Valores Virtuales"""
    __tablename__ = "vavir_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_number = Column(String(20), unique=True, nullable=False, index=True)
    account_type = Column(SQLEnum(AccountType), nullable=False)
    
    # Información del titular
    holder_id = Column(String(50), nullable=False, index=True)  # ID desde COCOGUM Central
    holder_name = Column(String(200), nullable=False)
    holder_email = Column(String(100), nullable=True)
    
    # Balances
    balance_vavir = Column(DECIMAL(15, 2), default=0.00, nullable=False)
    balance_discount = Column(DECIMAL(15, 2), default=0.00, nullable=False)
    balance_credit = Column(DECIMAL(15, 2), default=0.00, nullable=False)
    
    # Estado y configuración
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    daily_limit = Column(DECIMAL(10, 2), default=10000.00)
    monthly_limit = Column(DECIMAL(12, 2), default=100000.00)
    
    # Metadatos
    metadata_info = Column(JSONB, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_transaction_at = Column(DateTime(timezone=True))
    
    # Relaciones
    transactions_from = relationship("VavirTransaction", foreign_keys="VavirTransaction.from_account_id", back_populates="from_account")
    transactions_to = relationship("VavirTransaction", foreign_keys="VavirTransaction.to_account_id", back_populates="to_account")
    discounts = relationship("VavirDiscount", back_populates="account")
    
    # Índices compuestos
    __table_args__ = (
        Index('ix_account_holder_type', holder_id, account_type),
        Index('ix_account_active_balance', is_active, balance_vavir),
    )

class VavirTransaction(Base):
    """Transacciones de Valores Virtuales"""
    __tablename__ = "vavir_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_number = Column(String(30), unique=True, nullable=False, index=True)
    
    # Tipo y estado
    transaction_type = Column(SQLEnum(TransactionType), nullable=False)
    status = Column(SQLEnum(TransactionStatus), default=TransactionStatus.PENDING, nullable=False)
    
    # Cuentas involucradas
    from_account_id = Column(UUID(as_uuid=True), ForeignKey('vavir_accounts.id'), nullable=True)
    to_account_id = Column(UUID(as_uuid=True), ForeignKey('vavir_accounts.id'), nullable=True)
    
    # Montos
    amount = Column(DECIMAL(15, 2), nullable=False)
    fee_amount = Column(DECIMAL(10, 2), default=0.00)
    net_amount = Column(DECIMAL(15, 2), nullable=False)
    
    # Información adicional
    description = Column(Text)
    reference_number = Column(String(100))  # Referencia externa
    external_id = Column(String(100))       # ID desde sistema externo
    
    # Metadatos de la transacción
    metadata_info = Column(JSONB, default={})
    
    # Información de auditoría
    initiated_by = Column(String(100))      # Usuario/sistema que inició
    authorized_by = Column(String(100))     # Usuario que autorizó (si aplica)
    processed_by = Column(String(50), default='system')
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    processed_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relaciones
    from_account = relationship("VavirAccount", foreign_keys=[from_account_id], back_populates="transactions_from")
    to_account = relationship("VavirAccount", foreign_keys=[to_account_id], back_populates="transactions_to")
    audit_logs = relationship("VavirAuditLog", back_populates="transaction")
    
    # Índices para optimizar consultas
    __table_args__ = (
        Index('ix_transaction_type_status', transaction_type, status),
        Index('ix_transaction_accounts', from_account_id, to_account_id),
        Index('ix_transaction_date_type', created_at, transaction_type),
        Index('ix_transaction_external', external_id, reference_number),
    )

class VavirDiscount(Base):
    """Descuentos VAVIR aplicables"""
    __tablename__ = "vavir_discounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    discount_code = Column(String(20), unique=True, nullable=False, index=True)
    
    # Propietario del descuento
    account_id = Column(UUID(as_uuid=True), ForeignKey('vavir_accounts.id'), nullable=False)
    
    # Configuración del descuento
    discount_percentage = Column(DECIMAL(5, 2), nullable=False)  # Hasta 999.99%
    max_discount_amount = Column(DECIMAL(10, 2))                # Límite máximo
    min_purchase_amount = Column(DECIMAL(10, 2), default=0.00)  # Compra mínima
    
    # Uso del descuento
    max_uses = Column(Integer, default=1)
    current_uses = Column(Integer, default=0)
    max_uses_per_user = Column(Integer, default=1)
    
    # Validez temporal
    valid_from = Column(DateTime(timezone=True), server_default=func.now())
    valid_until = Column(DateTime(timezone=True))
    
    # Estado
    is_active = Column(Boolean, default=True)
    is_transferable = Column(Boolean, default=False)
    
    # Restricciones
    applicable_categories = Column(JSONB, default=[])  # Categorías donde aplica
    excluded_categories = Column(JSONB, default=[])    # Categorías excluidas
    geographical_restrictions = Column(JSONB, default={})
    
    # Metadatos
    metadata_info = Column(JSONB, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_used_at = Column(DateTime(timezone=True))
    
    # Relaciones
    account = relationship("VavirAccount", back_populates="discounts")
    usage_logs = relationship("VavirDiscountUsage", back_populates="discount")
    
    __table_args__ = (
        Index('ix_discount_valid_active', valid_from, valid_until, is_active),
        Index('ix_discount_account_active', account_id, is_active),
    )

class VavirDiscountUsage(Base):
    """Registro de uso de descuentos"""
    __tablename__ = "vavir_discount_usage"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Descuento utilizado
    discount_id = Column(UUID(as_uuid=True), ForeignKey('vavir_discounts.id'), nullable=False)
    
    # Usuario que lo utilizó
    used_by_account = Column(UUID(as_uuid=True), ForeignKey('vavir_accounts.id'), nullable=False)
    
    # Detalles del uso
    original_amount = Column(DECIMAL(15, 2), nullable=False)
    discount_amount = Column(DECIMAL(15, 2), nullable=False)
    final_amount = Column(DECIMAL(15, 2), nullable=False)
    
    # Referencia de la compra/transacción
    transaction_reference = Column(String(100))
    external_reference = Column(String(100))
    
    # Metadatos del uso
    metadata_info = Column(JSONB, default={})
    
    # Timestamp
    used_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relaciones
    discount = relationship("VavirDiscount", back_populates="usage_logs")
    account = relationship("VavirAccount")

class VavirAuditLog(Base):
    """Logs de auditoría para todas las operaciones VAVIR"""
    __tablename__ = "vavir_audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Referencia a la transacción (opcional)
    transaction_id = Column(UUID(as_uuid=True), ForeignKey('vavir_transactions.id'), nullable=True)
    
    # Información del evento
    event_type = Column(String(50), nullable=False)    # CREATE, UPDATE, DELETE, etc.
    entity_type = Column(String(50), nullable=False)   # ACCOUNT, TRANSACTION, DISCOUNT
    entity_id = Column(String(100), nullable=False)    # ID de la entidad afectada
    
    # Información del actor
    actor_type = Column(String(30), nullable=False)    # USER, SYSTEM, API
    actor_id = Column(String(100), nullable=False)     # ID del actor
    actor_ip = Column(String(45))                      # IP address
    
    # Cambios realizados
    old_values = Column(JSONB, default={})
    new_values = Column(JSONB, default={})
    
    # Contexto adicional
    context = Column(JSONB, default={})
    description = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relaciones
    transaction = relationship("VavirTransaction", back_populates="audit_logs")
    
    __table_args__ = (
        Index('ix_audit_entity', entity_type, entity_id),
        Index('ix_audit_actor', actor_type, actor_id),
        Index('ix_audit_date_event', created_at, event_type),
    )

# Backwards-compatible names used by admin routers.
Account = VavirAccount
Transaction = VavirTransaction
Discount = VavirDiscount