from pydantic import BaseModel, EmailStr
from typing import Optional

class RegistrationCreate(BaseModel):
    email: EmailStr
    nombre: str
    pais: Optional[str] = None

class RegistrationOut(BaseModel):
    id: str
    email: EmailStr
    nombre: str
    pais: Optional[str]
    state: str

class RegistrationApprove(BaseModel):
    approve: bool
    reason: Optional[str] = None
