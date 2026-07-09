from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from .config import settings
import logging

# Configurar logging para SQLAlchemy
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)

# Conexión a la DB de COCOGUM Central (solo lectura para certificación)
engine = create_engine(
    settings.COCOGUM_DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    echo=settings.LOG_LEVEL == "DEBUG"
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency para obtener sesión de DB
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Funciones helper para consultas directas
async def verify_company_in_cocogum_db(company_id: str, company_type: str) -> dict:
    """Verificar empresa en DB de COCOGUM Central"""
    with SessionLocal() as db:
        try:
            # Consulta directa a las tablas de COCOGUM Central
            if company_type == "EFAM":
                query = text("""
                    SELECT p.id, p.numero_afiliado, p.nombre, p.activo,
                           SUBSTRING(p.numero_afiliado FROM 1 FOR 5) as codigo_cep
                    FROM core_participant p 
                    WHERE p.id = :company_id AND p.activo = true
                """)
            elif company_type == "EMIL":
                query = text("""
                    SELECT c.id, c.nombre, c.activo, c.municipio_codigo as codigo_cep
                    FROM core_community c 
                    WHERE c.id = :company_id AND c.activo = true
                """)
            elif company_type == "EMPRODEM":
                query = text("""
                    SELECT m.id, m.nombre, m.activo, m.codigo_cep
                    FROM core_municipality m 
                    WHERE m.id = :company_id AND m.activo = true
                """)
            else:
                return {"valid": False, "error": "Tipo de empresa no válido"}
            
            result = db.execute(query, {"company_id": company_id}).fetchone()
            
            if result:
                return {
                    "valid": True,
                    "company_id": str(result.id),
                    "company_name": result.nombre if hasattr(result, 'nombre') else result.numero_afiliado,
                    "cep_code": result.codigo_cep,
                    "company_type": company_type
                }
            else:
                return {"valid": False, "error": "Empresa no encontrada o inactiva"}
                
        except Exception as e:
            logging.error(f"Error verificando empresa: {e}")
            return {"valid": False, "error": "Error de base de datos"}

async def get_cep_codes_from_db() -> list:
    """Obtener códigos CEP válidos desde la DB"""
    with SessionLocal() as db:
        try:
            query = text("""
                SELECT DISTINCT codigo_cep 
                FROM core_municipality 
                WHERE activo = true
            """)
            result = db.execute(query).fetchall()
            return [row.codigo_cep for row in result]
        except Exception as e:
            logging.error(f"Error obteniendo códigos CEP: {e}")
            return []

async def verify_transaction_authority(
    numero_afiliado: str, 
    transaction_amount: float, 
    transaction_type: str
) -> dict:
    """Verificar autoridad para realizar transacción basada en número de afiliado"""
    with SessionLocal() as db:
        try:
            # Extraer código CEP del número de afiliado
            cep_code = numero_afiliado[:5]
            
            # Verificar participante y sus límites
            query = text("""
                SELECT p.id, p.numero_afiliado, p.nombre, p.activo,
                       p.limite_transacciones_diario, p.limite_transacciones_mensual,
                       SUBSTRING(p.numero_afiliado FROM 1 FOR 5) as codigo_cep
                FROM core_participant p 
                WHERE p.numero_afiliado = :numero_afiliado AND p.activo = true
            """)
            
            result = db.execute(query, {"numero_afiliado": numero_afiliado}).fetchone()
            
            if not result:
                return {"authorized": False, "error": "Afiliado no encontrado o inactivo"}
            
            # Verificar límites (si existen)
            if result.limite_transacciones_diario and transaction_amount > result.limite_transacciones_diario:
                return {"authorized": False, "error": "Excede límite diario"}
            
            return {
                "authorized": True,
                "afiliado_id": str(result.id),
                "numero_afiliado": result.numero_afiliado,
                "nombre": result.nombre,
                "cep_code": result.codigo_cep,
                "transaction_limit_daily": result.limite_transacciones_diario,
                "transaction_limit_monthly": result.limite_transacciones_mensual
            }
            
        except Exception as e:
            logging.error(f"Error verificando autoridad de transacción: {e}")
            return {"authorized": False, "error": "Error de verificación"}