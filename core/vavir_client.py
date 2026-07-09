import httpx
import asyncio
from typing import Dict, Any, Optional, List
import uuid
from decimal import Decimal
import structlog
from django.conf import settings

from .jwt_utils import create_service_jwt

logger = structlog.get_logger()

class VavirClient:
    """Cliente para comunicación con el servicio VAVIR 2.0"""
    
    def __init__(self):
        # VAVIR 2.0 usa dominio público con SSL
        self.base_url = getattr(settings, 'VAVIR_API_URL', 'https://vavir.cocogum.org')
        self.timeout = 30.0
        # Para desarrollo local sin SSL
        self.verify_ssl = getattr(settings, 'VAVIR_VERIFY_SSL', True)
        
    def _get_headers(self) -> Dict[str, str]:
        """Obtener headers para autenticación M2M con JWT"""
        token = create_service_jwt(
            'cocogum-central',
            extra_claims={'scope': 'full', 'service': 'cocogum'}
        )
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Realizar petición HTTP a VAVIR 2.0"""
        # VAVIR 2.0 usa rutas directas sin /api/v1 prefix
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, 
                verify=self.verify_ssl
            ) as client:
                if method.upper() == 'GET':
                    response = await client.get(url, headers=headers)
                elif method.upper() == 'POST':
                    response = await client.post(url, json=data, headers=headers)
                elif method.upper() == 'PUT':
                    response = await client.put(url, json=data, headers=headers)
                else:
                    raise ValueError(f"Método HTTP no soportado: {method}")
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            logger.error("Error HTTP en VAVIR", 
                        status_code=e.response.status_code,
                        response_text=e.response.text,
                        endpoint=endpoint)
            raise Exception(f"Error VAVIR {e.response.status_code}: {e.response.text}")
        except httpx.RequestError as e:
            logger.error("Error de conexión con VAVIR", error=str(e), endpoint=endpoint)
            raise Exception(f"Error de conexión con VAVIR: {str(e)}")
        except Exception as e:
            logger.error("Error inesperado en VAVIR", error=str(e), endpoint=endpoint)
            raise Exception(f"Error inesperado en VAVIR: {str(e)}")
    
    # GESTIÓN DE BILLETERAS - VAVIR 2.0
    async def get_wallet(self, numero_afiliado: str) -> Dict[str, Any]:
        """Obtener billetera por número de afiliado (CEP-EMIL-SEC)"""
        result = await self._make_request("GET", f"/wallet/{numero_afiliado}")
        logger.info("Billetera consultada", 
                   numero_afiliado=numero_afiliado,
                   balance_vavir=result.get('balance_vavir'))
        return result
    
    async def create_account(
        self,
        numero_afiliado: str,
        nombre_afiliado: str,
        empresa_cep: str,
        email: Optional[str] = None,
        initial_balance_vavir: Decimal = Decimal('0.00'),
        metadata_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Crear nueva cuenta VAVIR 2.0
        numero_afiliado formato: CEP-EMIL-SEC (ej: 760033-0001-0123)
        empresa_cep: Código empresa (ej: 760033)
        """
        # NOTA: VAVIR 2.0 no tiene endpoint público para crear usuarios
        # Los usuarios se crean directamente en la BD de VAVIR
        # Este método queda para retrocompatibilidad
        logger.warning("create_account llamado pero VAVIR 2.0 no tiene este endpoint",
                      numero_afiliado=numero_afiliado)
        
        return {
            "status": "pending",
            "message": "Usuario debe crearse directamente en VAVIR DB",
            "numero_afiliado": numero_afiliado
        }
    
    async def get_account_by_holder(
        self, 
        numero_afiliado: str, 
        account_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Obtener cuenta por número afiliado - usa get_wallet"""
        return await self.get_wallet(numero_afiliado)
    
    # TRANSACCIONES M2M - VAVIR 2.0
    async def credit_account(
        self,
        cocogum_transaction_id: str,
        vendedor_afiliado: str,
        monto_cop: Decimal,
        comprador_nombre: str,
        comprador_id: str,
        concepto: str
    ) -> Dict[str, Any]:
        """
        Acreditar VAVIR a vendedor después de pago verificado
        ENDPOINT: POST /m2m/acreditar
        """
        data = {
            "cocogum_transaction_id": cocogum_transaction_id,
            "vendedor_afiliado": vendedor_afiliado,
            "monto_cop": float(monto_cop),
            "comprador_nombre": comprador_nombre,
            "comprador_id": comprador_id,
            "concepto": concepto
        }
        
        result = await self._make_request("POST", "/m2m/acreditar", data)
        logger.info("Acreditación VAVIR procesada",
                   vendedor=vendedor_afiliado,
                   monto_cop=float(monto_cop),
                   vavir_acreditado=result.get('vavir_acreditado'),
                   transaction_id=result.get('vavir_transaction_id'))
        return result
    
    async def process_payment(
        self,
        comprador_afiliado: str,
        vendedor_afiliado: str,
        monto_vavir: Decimal,
        concepto: str
    ) -> Dict[str, Any]:
        """
        Procesar pago con VAVIR (comprador paga a vendedor)
        ENDPOINT: POST /m2m/pagar
        """
        data = {
            "comprador_afiliado": comprador_afiliado,
            "vendedor_afiliado": vendedor_afiliado,
            "monto_vavir": float(monto_vavir),
            "concepto": concepto
        }
        
        result = await self._make_request("POST", "/m2m/pagar", data)
        logger.info("Pago VAVIR procesado",
                   comprador=comprador_afiliado,
                   vendedor=vendedor_afiliado,
                   monto_vavir=float(monto_vavir),
                   transaction_id=result.get('vavir_transaction_id'))
        return result
    
    async def process_discount(
        self,
        account_id: uuid.UUID,
        amount: Decimal,
        discount_percentage: Decimal,
        description: str,
        reference_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Procesar descuento VAVIR (método legacy, deprecated)
        VAVIR 2.0 maneja descuentos de forma diferente
        """
        logger.warning("process_discount llamado pero VAVIR 2.0 no tiene este endpoint",
                      account_id=str(account_id))
        raise NotImplementedError("Los descuentos se manejan en checkout, no en VAVIR directamente")
    
    async def transfer_vavir(
        self,
        comprador_afiliado: str,
        vendedor_afiliado: str,
        monto_vavir: Decimal,
        concepto: str
    ) -> Dict[str, Any]:
        """
        Transferir VAVIR entre afiliados - usa process_payment
        """
        return await self.process_payment(
            comprador_afiliado, 
            vendedor_afiliado, 
            monto_vavir, 
            concepto
        )
    
    async def get_transaction(self, transaction_id: uuid.UUID) -> Dict[str, Any]:
        """
        Obtener detalles de transacción
        VAVIR 2.0 no expone este endpoint públicamente
        """
        logger.warning("get_transaction llamado pero VAVIR 2.0 no expone transacciones individuales")
        raise NotImplementedError("VAVIR 2.0 no expone endpoint de transacciones individuales")
    
    async def cancel_transaction(self, transaction_id: uuid.UUID) -> Dict[str, Any]:
        """
        Cancelar transacción
        VAVIR 2.0 no permite cancelaciones post-facto (solo fraud blocking)
        """
        logger.warning("cancel_transaction llamado pero VAVIR 2.0 no permite cancelaciones")
        raise NotImplementedError("VAVIR 2.0 no permite cancelar transacciones completadas")
    
    # SALUD Y ESTADO
    async def health_check(self) -> Dict[str, Any]:
        """Verificar salud del servicio VAVIR 2.0"""
        try:
            async with httpx.AsyncClient(timeout=5.0, verify=self.verify_ssl) as client:
                response = await client.get(f"{self.base_url}/health")
                response.raise_for_status()
                result = response.json()
                logger.info("VAVIR health check OK", status=result.get('status'))
                return result
        except Exception as e:
            logger.error("VAVIR no disponible", error=str(e), base_url=self.base_url)
            return {"status": "unhealthy", "error": str(e)}

# Instancia global del cliente
vavir_client = VavirClient()

# Funciones helper para uso directo con VAVIR 2.0
async def get_vavir_wallet(numero_afiliado: str):
    """Helper: Consultar billetera VAVIR"""
    return await vavir_client.get_wallet(numero_afiliado)

async def credit_vavir_from_payment(
    cocogum_tx_id: str,
    vendedor_afiliado: str, 
    monto_cop: Decimal, 
    comprador_nombre: str,
    comprador_id: str,
    concepto: str
):
    """Helper: Acreditar VAVIR después de verificar pago en pesos"""
    return await vavir_client.credit_account(
        cocogum_tx_id, 
        vendedor_afiliado, 
        monto_cop, 
        comprador_nombre, 
        comprador_id, 
        concepto
    )

async def process_vavir_payment(
    comprador_afiliado: str,
    vendedor_afiliado: str,
    monto_vavir: Decimal,
    concepto: str
):
    """Helper: Procesar pago con VAVIR"""
    return await vavir_client.process_payment(
        comprador_afiliado,
        vendedor_afiliado,
        monto_vavir,
        concepto
    )

async def check_vavir_health():
    """Helper: Verificar salud de VAVIR"""
    return await vavir_client.health_check()