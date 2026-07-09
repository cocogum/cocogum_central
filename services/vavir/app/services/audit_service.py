from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
import structlog

from ..models import VavirAuditLog

logger = structlog.get_logger()

class AuditService:
    """Servicio de auditoría para VAVIR"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def log_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: str,
        actor_id: str,
        actor_type: str,
        old_values: Dict[str, Any] = None,
        new_values: Dict[str, Any] = None,
        context: Dict[str, Any] = None,
        description: str = None,
        actor_ip: str = None,
        transaction_id: uuid.UUID = None
    ) -> VavirAuditLog:
        """Registrar evento de auditoría"""
        
        audit_log = VavirAuditLog(
            transaction_id=transaction_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_type=actor_type,
            actor_id=actor_id,
            actor_ip=actor_ip,
            old_values=old_values or {},
            new_values=new_values or {},
            context=context or {},
            description=description
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        logger.info("Evento de auditoría registrado",
                   audit_id=str(audit_log.id),
                   event_type=event_type,
                   entity_type=entity_type,
                   entity_id=entity_id,
                   actor_id=actor_id)
        
        return audit_log
    
    def get_entity_audit_trail(
        self,
        entity_type: str,
        entity_id: str,
        limit: int = 100,
        offset: int = 0
    ):
        """Obtener trail de auditoría de una entidad"""
        return self.db.query(VavirAuditLog).filter(
            VavirAuditLog.entity_type == entity_type,
            VavirAuditLog.entity_id == entity_id
        ).order_by(VavirAuditLog.created_at.desc()).offset(offset).limit(limit).all()
    
    def get_actor_activity(
        self,
        actor_id: str,
        actor_type: str = None,
        limit: int = 100,
        offset: int = 0
    ):
        """Obtener actividad de un actor"""
        query = self.db.query(VavirAuditLog).filter(VavirAuditLog.actor_id == actor_id)
        
        if actor_type:
            query = query.filter(VavirAuditLog.actor_type == actor_type)
        
        return query.order_by(VavirAuditLog.created_at.desc()).offset(offset).limit(limit).all()