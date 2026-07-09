from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from decimal import Decimal
from datetime import datetime
from enum import Enum
import uuid

# Enums para consistencia con los modelos
class TransactionTypeEnum(str, Enum):
    DISCOUNT = "discount"
    CREDIT = "credit"
    TRANSFER = "transfer"
    REDEMPTION = "redemption"
    REFUND = "refund"
    ADJUSTMENT = "adjustment"

class TransactionStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVERSED = "reversed"

class AccountTypeEnum(str, Enum):
    PERSONAL = "personal"
    COMMUNITY = "community"
    BUSINESS = "business"
    SYSTEM = "system"

# Esquemas base
class VavirAccountBase(BaseModel):
    account_type: AccountTypeEnum
    holder_id: str = Field(..., min_length=1, max_length=50)
    holder_name: str = Field(..., min_length=1, max_length=200)
    holder_email: Optional[str] = Field(None, max_length=100)
    metadata_info: Optional[Dict[str, Any]] = Field(default_factory=dict)

class VavirAccountCreate(VavirAccountBase):
    initial_balance: Optional[Decimal] = Field(Decimal('0.00'), ge=0)

class VavirAccountResponse(VavirAccountBase):
    id: uuid.UUID
    account_number: str
    balance_vavir: Decimal
    balance_discount: Decimal
    balance_credit: Decimal
    is_active: bool
    is_verified: bool
    daily_limit: Decimal
    monthly_limit: Decimal
    created_at: datetime
    updated_at: Optional[datetime]
    last_transaction_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class VavirAccountSummary(BaseModel):
    """Resumen básico de cuenta para listados"""
    id: uuid.UUID
    account_number: str
    account_type: AccountTypeEnum
    holder_name: str
    balance_vavir: Decimal
    is_active: bool
    
    class Config:
        from_attributes = True

# Esquemas de transacciones
class TransactionBase(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=15, decimal_places=2)
    description: str = Field(..., min_length=1, max_length=500)
    reference_number: Optional[str] = Field(None, max_length=100)
    external_id: Optional[str] = Field(None, max_length=100)
    metadata_info: Optional[Dict[str, Any]] = Field(default_factory=dict)

class CreditTransactionRequest(TransactionBase):
    to_account_id: uuid.UUID

class DiscountTransactionRequest(TransactionBase):
    from_account_id: uuid.UUID
    discount_percentage: Decimal = Field(..., gt=0, le=100, max_digits=5, decimal_places=2)

class TransferTransactionRequest(TransactionBase):
    from_account_id: uuid.UUID
    to_account_id: uuid.UUID
    
    @validator('to_account_id')
    def accounts_must_be_different(cls, v, values):
        if 'from_account_id' in values and v == values['from_account_id']:
            raise ValueError('Las cuentas origen y destino deben ser diferentes')
        return v

class TransactionResponse(BaseModel):
    id: uuid.UUID
    transaction_number: str
    transaction_type: TransactionTypeEnum
    status: TransactionStatusEnum
    from_account_id: Optional[uuid.UUID]
    to_account_id: Optional[uuid.UUID]
    amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    description: str
    reference_number: Optional[str]
    external_id: Optional[str]
    metadata_info: Dict[str, Any]
    initiated_by: str
    authorized_by: Optional[str]
    processed_by: str
    created_at: datetime
    processed_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class TransactionSummary(BaseModel):
    """Resumen de transacción para listados"""
    id: uuid.UUID
    transaction_number: str
    transaction_type: TransactionTypeEnum
    status: TransactionStatusEnum
    amount: Decimal
    description: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Esquemas de descuentos
class DiscountBase(BaseModel):
    discount_percentage: Decimal = Field(..., gt=0, le=100, max_digits=5, decimal_places=2)
    max_discount_amount: Optional[Decimal] = Field(None, gt=0, max_digits=10, decimal_places=2)
    min_purchase_amount: Optional[Decimal] = Field(Decimal('0.00'), ge=0, max_digits=10, decimal_places=2)
    max_uses: Optional[int] = Field(1, gt=0)
    max_uses_per_user: Optional[int] = Field(1, gt=0)
    valid_until: Optional[datetime] = None
    is_transferable: bool = False
    applicable_categories: Optional[List[str]] = Field(default_factory=list)
    excluded_categories: Optional[List[str]] = Field(default_factory=list)
    geographical_restrictions: Optional[Dict[str, Any]] = Field(default_factory=dict)
    metadata_info: Optional[Dict[str, Any]] = Field(default_factory=dict)

class DiscountCreate(DiscountBase):
    account_id: uuid.UUID

class DiscountResponse(DiscountBase):
    id: uuid.UUID
    discount_code: str
    account_id: uuid.UUID
    current_uses: int
    is_active: bool
    valid_from: datetime
    created_at: datetime
    updated_at: Optional[datetime]
    last_used_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class DiscountUsageRequest(BaseModel):
    discount_code: str = Field(..., min_length=1, max_length=20)
    original_amount: Decimal = Field(..., gt=0, max_digits=15, decimal_places=2)
    transaction_reference: Optional[str] = Field(None, max_length=100)
    external_reference: Optional[str] = Field(None, max_length=100)
    metadata_info: Optional[Dict[str, Any]] = Field(default_factory=dict)

class DiscountUsageResponse(BaseModel):
    id: uuid.UUID
    discount_id: uuid.UUID
    used_by_account: uuid.UUID
    original_amount: Decimal
    discount_amount: Decimal
    final_amount: Decimal
    transaction_reference: Optional[str]
    external_reference: Optional[str]
    used_at: datetime
    
    class Config:
        from_attributes = True

# Esquemas de balance y resumen
class AccountBalance(BaseModel):
    account_id: uuid.UUID
    account_number: str
    balance_vavir: Decimal
    balance_discount: Decimal
    balance_credit: Decimal
    last_transaction_at: Optional[datetime]

class TransactionSummaryStats(BaseModel):
    """Estadísticas de transacciones"""
    total_transactions: int
    total_amount: Decimal
    completed_transactions: int
    pending_transactions: int
    failed_transactions: int
    last_transaction_date: Optional[datetime]

class AccountSummaryStats(BaseModel):
    """Estadísticas de cuenta"""
    account_id: uuid.UUID
    transaction_stats: TransactionSummaryStats
    discount_stats: Dict[str, Any]
    balance_history: List[Dict[str, Any]]

# Esquemas de respuesta genéricos
class OperationResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    size: int
    has_next: bool
    has_prev: bool

# Esquemas de autenticación
class TokenData(BaseModel):
    sub: str
    account_type: str
    exp: datetime

class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

# Backwards-compatible names used by admin routers.
AccountResponse = VavirAccountResponse