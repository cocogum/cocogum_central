from sqlalchemy import Column, String, Decimal, DateTime, Integer, Boolean, Text, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()

class Municipality(Base):
    """Modelo para municipios con información de contabilidad VAVIR"""
    __tablename__ = "municipalities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cep_code = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    department = Column(String(255), nullable=False)
    country = Column(String(10), nullable=False)
    
    # Información de contacto para verificación M2M
    api_endpoint = Column(String(500))  # https://api.municipio.{cep}.cocogum.org
    contact_email = Column(String(255))
    phone = Column(String(50))
    
    # Estado del municipio
    is_active = Column(Boolean, default=True)
    verification_enabled = Column(Boolean, default=True)
    
    # Balance total del municipio
    total_vavir_balance = Column(Decimal(15, 2), default=0.00)
    total_affiliates = Column(Integer, default=0)
    
    # Configuración de límites
    daily_transaction_limit = Column(Decimal(15, 2))
    monthly_transaction_limit = Column(Decimal(15, 2))
    max_affiliates = Column(Integer)
    
    # Auditoria
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    affiliates = relationship("Affiliate", back_populates="municipality")
    transactions = relationship("VavirTransaction", back_populates="municipality")
    accounting_entries = relationship("MunicipalAccountingEntry", back_populates="municipality")
    
    def __repr__(self):
        return f"<Municipality(cep={self.cep_code}, name={self.name})>"


class Affiliate(Base):
    """Modelo para afiliados por municipio"""
    __tablename__ = "affiliates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    numero_afiliado = Column(String(50), unique=True, nullable=False, index=True)
    
    # Información básica
    full_name = Column(String(255), nullable=False)
    document_type = Column(String(10))  # CC, TI, CE, etc.
    document_number = Column(String(50))
    email = Column(String(255))
    phone = Column(String(50))
    
    # Relación con municipio (extraída del número de afiliado)
    municipality_id = Column(UUID(as_uuid=True), ForeignKey("municipalities.id"), nullable=False)
    cep_code = Column(String(10), nullable=False, index=True)  # Redundante para consultas rápidas
    
    # Estado del afiliado
    is_active = Column(Boolean, default=True)
    verification_status = Column(String(20), default="pending")  # pending, verified, rejected
    
    # Balance VAVIR del afiliado
    vavir_balance = Column(Decimal(15, 2), default=0.00)
    
    # Información de empresa (si aplica)
    company_id = Column(String(100))  # ID en sistema COCOGUM Central
    company_type = Column(String(20))  # EFAM, EMIL, EMPRODEM
    
    # Límites personalizados
    daily_limit = Column(Decimal(15, 2))
    monthly_limit = Column(Decimal(15, 2))
    
    # Auditoria
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_transaction_at = Column(DateTime)
    
    # Relaciones
    municipality = relationship("Municipality", back_populates="affiliates")
    transactions_from = relationship("VavirTransaction", foreign_keys="VavirTransaction.from_affiliate_id", back_populates="from_affiliate")
    transactions_to = relationship("VavirTransaction", foreign_keys="VavirTransaction.to_affiliate_id", back_populates="to_affiliate")
    
    def __repr__(self):
        return f"<Affiliate(numero={self.numero_afiliado}, cep={self.cep_code})>"


class VavirTransaction(Base):
    """Modelo para transacciones VAVIR con contabilidad municipal"""
    __tablename__ = "vavir_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Tipo de transacción
    transaction_type = Column(String(20), nullable=False)  # CREDIT, DEBIT, TRANSFER, DISCOUNT
    amount = Column(Decimal(15, 2), nullable=False)
    description = Column(Text)
    
    # Afiliados involucrados
    from_affiliate_id = Column(UUID(as_uuid=True), ForeignKey("affiliates.id"))
    to_affiliate_id = Column(UUID(as_uuid=True), ForeignKey("affiliates.id"))
    
    # Municipio de la transacción (siempre del afiliado principal)
    municipality_id = Column(UUID(as_uuid=True), ForeignKey("municipalities.id"), nullable=False)
    cep_code = Column(String(10), nullable=False, index=True)
    
    # Estado de la transacción
    status = Column(String(20), default="pending")  # pending, completed, failed, cancelled
    
    # Información de autorización
    auth_token = Column(String(500))  # Token usado para autorizar la transacción
    company_id = Column(String(100))  # Empresa que autorizó la transacción
    authorized_by = Column(String(255))  # Usuario o sistema que autorizó
    
    # Información de verificación municipal
    municipal_verification_status = Column(String(20))  # verified, failed, timeout
    municipal_response = Column(Text)  # Respuesta del municipio
    verification_timestamp = Column(DateTime)
    
    # Balances antes y después (para auditoria)
    from_balance_before = Column(Decimal(15, 2))
    from_balance_after = Column(Decimal(15, 2))
    to_balance_before = Column(Decimal(15, 2))
    to_balance_after = Column(Decimal(15, 2))
    
    # Auditoria temporal
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    failed_at = Column(DateTime)
    
    # Información adicional
    metadata = Column(Text)  # JSON con información adicional
    
    # Relaciones
    municipality = relationship("Municipality", back_populates="transactions")
    from_affiliate = relationship("Affiliate", foreign_keys=[from_affiliate_id], back_populates="transactions_from")
    to_affiliate = relationship("Affiliate", foreign_keys=[to_affiliate_id], back_populates="transactions_to")
    
    # Indices para consultas eficientes
    __table_args__ = (
        Index('idx_transactions_municipality_date', 'municipality_id', 'created_at'),
        Index('idx_transactions_cep_date', 'cep_code', 'created_at'),
        Index('idx_transactions_status', 'status'),
        Index('idx_transactions_type_date', 'transaction_type', 'created_at'),
    )
    
    def __repr__(self):
        return f"<VavirTransaction(id={self.transaction_id}, type={self.transaction_type}, amount={self.amount})>"


class MunicipalAccountingEntry(Base):
    """Entradas contables por municipio para auditoria y balance"""
    __tablename__ = "municipal_accounting_entries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entry_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Municipio
    municipality_id = Column(UUID(as_uuid=True), ForeignKey("municipalities.id"), nullable=False)
    cep_code = Column(String(10), nullable=False, index=True)
    
    # Información contable
    entry_type = Column(String(20), nullable=False)  # DEBIT, CREDIT, ADJUSTMENT, RECONCILIATION
    amount = Column(Decimal(15, 2), nullable=False)
    description = Column(Text, nullable=False)
    
    # Referencia a transacción (si aplica)
    transaction_id = Column(UUID(as_uuid=True), ForeignKey("vavir_transactions.id"))
    
    # Balance antes y después
    balance_before = Column(Decimal(15, 2), nullable=False)
    balance_after = Column(Decimal(15, 2), nullable=False)
    
    # Auditoria
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(255))  # Sistema o usuario que creó la entrada
    
    # Información adicional
    metadata = Column(Text)  # JSON con información adicional
    
    # Relaciones
    municipality = relationship("Municipality", back_populates="accounting_entries")
    
    # Indices
    __table_args__ = (
        Index('idx_accounting_municipality_date', 'municipality_id', 'created_at'),
        Index('idx_accounting_cep_date', 'cep_code', 'created_at'),
        Index('idx_accounting_type', 'entry_type'),
    )
    
    def __repr__(self):
        return f"<AccountingEntry(id={self.entry_id}, type={self.entry_type}, amount={self.amount})>"


class DailyMunicipalSummary(Base):
    """Resumen diario por municipio para reportes rápidos"""
    __tablename__ = "daily_municipal_summaries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Municipio y fecha
    municipality_id = Column(UUID(as_uuid=True), ForeignKey("municipalities.id"), nullable=False)
    cep_code = Column(String(10), nullable=False, index=True)
    summary_date = Column(DateTime, nullable=False, index=True)
    
    # Estadísticas del día
    total_transactions = Column(Integer, default=0)
    total_credits = Column(Decimal(15, 2), default=0.00)
    total_debits = Column(Decimal(15, 2), default=0.00)
    total_transfers = Column(Decimal(15, 2), default=0.00)
    
    # Balance al final del día
    closing_balance = Column(Decimal(15, 2), nullable=False)
    active_affiliates = Column(Integer, default=0)
    
    # Transacciones por tipo
    credit_count = Column(Integer, default=0)
    debit_count = Column(Integer, default=0)
    transfer_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    
    # Verificaciones municipales
    municipal_verifications_successful = Column(Integer, default=0)
    municipal_verifications_failed = Column(Integer, default=0)
    municipal_verifications_timeout = Column(Integer, default=0)
    
    # Auditoria
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indices únicos
    __table_args__ = (
        Index('idx_summary_municipality_date', 'municipality_id', 'summary_date', unique=True),
        Index('idx_summary_cep_date', 'cep_code', 'summary_date'),
    )
    
    def __repr__(self):
        return f"<DailySummary(cep={self.cep_code}, date={self.summary_date}, balance={self.closing_balance})>"