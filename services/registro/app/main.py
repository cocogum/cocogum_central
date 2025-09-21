from fastapi import FastAPI, Depends, HTTPException, Header
from sqlmodel import Session, select
from .db import init_db, get_session
from . import config
from .models import Registration, RegistrationState
from .schemas import RegistrationCreate, RegistrationOut, RegistrationApprove
import httpx
from datetime import datetime

app = FastAPI(title="Servicio Registro", version="0.1.0")

@app.on_event("startup")
def startup():
    init_db()

def require_registro_token(x_registro_token: str = Header(None)):
    if x_registro_token != config.REGISTRO_SHARED_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid registro token")

def require_internal_token(x_internal_auth: str = Header(None)):
    if x_internal_auth != config.INTERNAL_SHARED_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid internal token")

@app.post("/registrations/", response_model=RegistrationOut, dependencies=[Depends(require_registro_token)])
def create_registration(payload: RegistrationCreate, session: Session = Depends(get_session)):
    # Check duplicates
    existing = session.exec(select(Registration).where(Registration.email == payload.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email ya registrado")
    reg = Registration(email=payload.email, nombre=payload.nombre, pais=payload.pais)
    session.add(reg)
    session.commit()
    session.refresh(reg)
    return RegistrationOut(**reg.dict())

@app.get("/registrations/{reg_id}", response_model=RegistrationOut, dependencies=[Depends(require_registro_token)])
def get_registration(reg_id: str, session: Session = Depends(get_session)):
    reg = session.get(Registration, reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail="No encontrado")
    return RegistrationOut(**reg.dict())

@app.post("/registrations/{reg_id}/submit", response_model=RegistrationOut, dependencies=[Depends(require_registro_token)])
def submit_registration(reg_id: str, session: Session = Depends(get_session)):
    reg = session.get(Registration, reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail="No encontrado")
    if reg.state != RegistrationState.DRAFT:
        raise HTTPException(status_code=400, detail="Estado inválido")
    reg.state = RegistrationState.SUBMITTED
    reg.updated_at = datetime.utcnow()
    session.add(reg)
    session.commit()
    session.refresh(reg)
    return RegistrationOut(**reg.dict())

@app.post("/registrations/{reg_id}/review", response_model=RegistrationOut, dependencies=[Depends(require_internal_token)])
def review_registration(reg_id: str, payload: RegistrationApprove, session: Session = Depends(get_session)):
    reg = session.get(Registration, reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail="No encontrado")
    if reg.state != RegistrationState.SUBMITTED:
        raise HTTPException(status_code=400, detail="Estado inválido para revisión")
    if payload.approve:
        # Call central to create participant
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.post(
                    config.CENTRAL_INTERNAL_ENDPOINT,
                    json={"email": reg.email, "nombre": reg.nombre, "pais": reg.pais},
                    headers={"X-Internal-Auth": config.INTERNAL_SHARED_TOKEN},
                )
                if r.status_code >= 300:
                    raise HTTPException(status_code=502, detail=f"Central error: {r.text}")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Error comunicando con central: {e}")
        reg.state = RegistrationState.APPROVED
        reg.approved_at = datetime.utcnow()
    else:
        reg.state = RegistrationState.REJECTED
        reg.rejected_reason = payload.reason or "Sin motivo"
    reg.updated_at = datetime.utcnow()
    session.add(reg)
    session.commit()
    session.refresh(reg)
    return RegistrationOut(**reg.dict())
