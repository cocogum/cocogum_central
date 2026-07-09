from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import structlog
import time

from .core.config import settings
from .core.database import engine
from .models import Base
from .api import accounts, transactions, discounts, admin, auth_admin, admin_accounts, admin_payments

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
    logger.info("🚀 Iniciando VAVIR Service")
    
    # Crear tablas en la base de datos
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Tablas de base de datos inicializadas")
    except Exception as e:
        logger.error("❌ Error al inicializar base de datos", error=str(e))
        raise
    
    yield
    
    logger.info("🛑 Cerrando VAVIR Service")

# Crear aplicación FastAPI
app = FastAPI(
    title="VAVIR - Valores Virtuales",
    description="Microservicio para manejo de Valores Virtuales COCOGUM",
    version="1.0.0",
    docs_url="/docs",  # Habilitado siempre (requiere auth admin)
    redoc_url="/redoc",  # Habilitado siempre (requiere auth admin)
    lifespan=lifespan
)

# Configurar CORS para comunicación interna
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8100", "http://app:8100"],  # Solo COCOGUM Central
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Middleware de logging y timing
@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    
    # Log de request
    logger.info("API Request",
               method=request.method,
               url=str(request.url),
               client=request.client.host if request.client else None)
    
    response = await call_next(request)
    
    # Log de response
    process_time = time.time() - start_time
    logger.info("API Response",
               method=request.method,
               url=str(request.url),
               status_code=response.status_code,
               process_time=f"{process_time:.4f}s")
    
    return response

# Manejo global de errores
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    logger.warning("ValueError en API", error=str(exc), url=str(request.url))
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc), "error_type": "validation_error"}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error("Error interno en API", 
                error=str(exc), 
                error_type=type(exc).__name__,
                url=str(request.url))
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
        "service": "vavir",
        "version": "1.0.0",
        "timestamp": time.time()
    }

@app.get("/health/db")
async def database_health():
    """Verificación de salud de base de datos"""
    try:
        from .core.database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error("Error de conexión a base de datos", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed"
        )

@app.get("/")
async def root():
    """Endpoint raíz (invisible para público)"""
    return {
        "service": "VAVIR - Valores Virtuales",
        "status": "running",
        "message": "Sistema de transacciones VAVIR operativo"
    }

# Incluir routers de la API
app.include_router(auth_admin.router, prefix="/api/v1")  # Autenticación admin
app.include_router(admin.router, prefix="/api/v1")  # Monitoreo admin
app.include_router(admin_accounts.router, prefix="/api/v1")  # Gestión de cuentas admin
app.include_router(admin_payments.router, prefix="/api/v1")  # Pagos y transferencias admin
app.include_router(accounts.router, prefix="/api/v1")
app.include_router(transactions.router, prefix="/api/v1")  
app.include_router(discounts.router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=9001,
        reload=settings.LOG_LEVEL == "DEBUG"
    )