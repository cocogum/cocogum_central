from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import structlog
import time
import redis
from sqlalchemy import text

from .core.config import settings
from .core.database import SessionLocal
from .api import auth, admin

# Configurar logging estructurado
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestión del ciclo de vida de la aplicación"""
    logger.info("🔐 Iniciando COCOGUM Auth Service")
    
    # Verificar conexión a base de datos de COCOGUM Central
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        logger.info("✅ Conexión a DB COCOGUM Central exitosa")
    except Exception as e:
        logger.error("❌ Error conectando a DB COCOGUM Central", error=str(e))
        raise
    
    # Verificar conexión a Redis
    try:
        redis_client = redis.from_url(settings.REDIS_URL)
        redis_client.ping()
        logger.info("✅ Conexión a Redis exitosa")
    except Exception as e:
        logger.error("❌ Error conectando a Redis", error=str(e))
        raise
    
    yield
    
    logger.info("🛑 Cerrando COCOGUM Auth Service")

# Crear aplicación FastAPI
app = FastAPI(
    title="COCOGUM Auth Service",
    description="Servicio de autenticación para empresas EFAM/EMIL/EMPRODEM con verificación municipal",
    version="1.0.0",
    docs_url="/docs" if settings.LOG_LEVEL == "DEBUG" else None,
    redoc_url="/redoc" if settings.LOG_LEVEL == "DEBUG" else None,
    lifespan=lifespan
)

# Configurar CORS para comunicación interna
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:9001",  # VAVIR
        "http://vavir:9001",      # VAVIR interno
        "http://localhost:8100",  # COCOGUM Central
        "http://app:8100"         # COCOGUM Central interno
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Middleware de logging y timing
@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    
    # Log de request (sin exponer datos sensibles)
    logger.info("Auth API Request",
               method=request.method,
               path=request.url.path,
               client=request.client.host if request.client else None)
    
    response = await call_next(request)
    
    # Log de response
    process_time = time.time() - start_time
    logger.info("Auth API Response",
               method=request.method,
               path=request.url.path,
               status_code=response.status_code,
               process_time=f"{process_time:.4f}s")
    
    return response

# Manejo global de errores
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    logger.warning("ValueError en Auth API", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc), "error_type": "validation_error"}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error("Error interno en Auth API", 
                error=str(exc), 
                error_type=type(exc).__name__,
                path=request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Error interno del servidor", "error_type": "internal_error"}
    )

# Rutas de salud y estado
@app.get("/health")
async def health_check():
    """Endpoint de verificación de salud"""
    return {
        "status": "healthy",
        "service": "cocogum-auth-service",
        "version": "1.0.0",
        "timestamp": time.time()
    }

@app.get("/health/db")
async def database_health():
    """Verificación de salud de base de datos COCOGUM Central"""
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return {"status": "healthy", "database": "cocogum_central_connected"}
    except Exception as e:
        logger.error("Error de conexión a DB COCOGUM Central", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed"
        )

@app.get("/health/redis")
async def redis_health():
    """Verificación de salud de Redis"""
    try:
        redis_client = redis.from_url(settings.REDIS_URL)
        redis_client.ping()
        return {"status": "healthy", "redis": "connected"}
    except Exception as e:
        logger.error("Error de conexión a Redis", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Redis connection failed"
        )

@app.get("/")
async def root():
    """Endpoint raíz"""
    return {
        "service": "COCOGUM Auth Service",
        "status": "running",
        "message": "Servicio de autenticación empresarial con certificación CEP",
        "capabilities": [
            "Autenticación EFAM/EMIL/EMPRODEM",
            "Autorización de transacciones",
            "Verificación municipal máquina-máquina",
            "Validación códigos CEP"
        ]
    }

# Incluir routers de la API
app.include_router(auth.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=9002,
        reload=settings.LOG_LEVEL == "DEBUG"
    )