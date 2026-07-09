from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
import uuid

class RegistrationState(str):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class Registration(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex, primary_key=True, index=True)
    email: str
    nombre: str
    pais: Optional[str] = None
    state: str = Field(default=RegistrationState.DRAFT, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    approved_at: Optional[datetime] = None
    rejected_reason: Optional[str] = None

    def to_payload(self):
        return {
            "email": self.email,
            "nombre": self.nombre,
            "pais": self.pais,
        }
