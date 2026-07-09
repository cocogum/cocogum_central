import httpx
import asyncio
from typing import Dict, Any, Optional
import structlog
from ..core.config import settings

logger = structlog.get_logger()

class MunicipalVerificationService:
    """Servicio para verificación máquina-máquina con municipios"""
    
    def __init__(self):
        self.timeout = settings.MUNICIPAL_VERIFICATION_TIMEOUT
        self.max_retries = settings.MAX_VERIFICATION_RETRIES
    
    def _get_municipal_api_url(self, cep_code: str) -> str:
        """Obtener URL de API del municipio basada en código CEP"""
        return settings.MUNICIPAL_API_BASE.format(cep_code=cep_code)
    
    async def verify_with_municipality(
        self,
        cep_code: str,
        numero_afiliado: str,
        transaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Verificar transacción con el municipio correspondiente"""
        
        municipal_url = self._get_municipal_api_url(cep_code)
        verification_endpoint = f"{municipal_url}/api/v1/verify-transaction"
        
        payload = {
            "numero_afiliado": numero_afiliado,
            "transaction_id": transaction_data.get("transaction_id"),
            "amount": transaction_data.get("amount"),
            "transaction_type": transaction_data.get("transaction_type"),
            "timestamp": transaction_data.get("timestamp"),
            "requester": "cocogum-auth-service"
        }
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    # Headers de autenticación M2M
                    headers = {
                        "Content-Type": "application/json",
                        "X-Cocogum-Auth": "municipal-verification",
                        "X-CEP-Code": cep_code
                    }
                    
                    response = await client.post(
                        verification_endpoint,
                        json=payload,
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        logger.info("Verificación municipal exitosa",
                                   cep_code=cep_code,
                                   numero_afiliado=numero_afiliado,
                                   transaction_id=transaction_data.get("transaction_id"))
                        
                        return {
                            "verified": True,
                            "municipality_response": result,
                            "cep_code": cep_code,
                            "verification_timestamp": result.get("timestamp"),
                            "municipal_authority": result.get("verified_by")
                        }
                    
                    elif response.status_code == 404:
                        # Afiliado no encontrado en el municipio
                        logger.warning("Afiliado no encontrado en municipio",
                                     cep_code=cep_code,
                                     numero_afiliado=numero_afiliado)
                        
                        return {
                            "verified": False,
                            "error": "Afiliado no registrado en el municipio",
                            "cep_code": cep_code
                        }
                    
                    elif response.status_code == 403:
                        # Transacción no autorizada por el municipio
                        logger.warning("Transacción no autorizada por municipio",
                                     cep_code=cep_code,
                                     numero_afiliado=numero_afiliado,
                                     reason=response.text)
                        
                        return {
                            "verified": False,
                            "error": "Transacción no autorizada por el municipio",
                            "municipality_reason": response.text,
                            "cep_code": cep_code
                        }
                    
                    else:
                        # Error temporal, reintentar
                        logger.warning("Error temporal en verificación municipal",
                                     cep_code=cep_code,
                                     status_code=response.status_code,
                                     attempt=attempt + 1)
                        
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(2 ** attempt)  # Backoff exponencial
                            continue
            
            except httpx.TimeoutException:
                logger.warning("Timeout en verificación municipal",
                             cep_code=cep_code,
                             attempt=attempt + 1)
                
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
            
            except httpx.RequestError as e:
                logger.error("Error de conexión con municipio",
                           cep_code=cep_code,
                           error=str(e),
                           attempt=attempt + 1)
                
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
            
            except Exception as e:
                logger.error("Error inesperado en verificación municipal",
                           cep_code=cep_code,
                           error=str(e))
                break
        
        # Si llegamos aquí, todos los intentos fallaron
        return {
            "verified": False,
            "error": "No se pudo verificar con el municipio después de múltiples intentos",
            "cep_code": cep_code,
            "attempts": self.max_retries
        }
    
    async def notify_transaction_completed(
        self,
        cep_code: str,
        transaction_data: Dict[str, Any],
        transaction_result: Dict[str, Any]
    ) -> bool:
        """Notificar al municipio que la transacción se completó"""
        
        municipal_url = self._get_municipal_api_url(cep_code)
        notification_endpoint = f"{municipal_url}/api/v1/transaction-completed"
        
        payload = {
            "transaction_id": transaction_data.get("transaction_id"),
            "numero_afiliado": transaction_data.get("numero_afiliado"),
            "final_status": transaction_result.get("status"),
            "final_amount": transaction_result.get("final_amount"),
            "vavir_transaction_id": transaction_result.get("vavir_transaction_id"),
            "completion_timestamp": transaction_result.get("completed_at"),
            "notifier": "cocogum-auth-service"
        }
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                headers = {
                    "Content-Type": "application/json",
                    "X-Cocogum-Auth": "transaction-notification",
                    "X-CEP-Code": cep_code
                }
                
                response = await client.post(
                    notification_endpoint,
                    json=payload,
                    headers=headers
                )
                
                if response.status_code == 200:
                    logger.info("Notificación municipal enviada",
                               cep_code=cep_code,
                               transaction_id=transaction_data.get("transaction_id"))
                    return True
                else:
                    logger.warning("Error en notificación municipal",
                                 cep_code=cep_code,
                                 status_code=response.status_code)
                    return False
        
        except Exception as e:
            logger.error("Error enviando notificación municipal",
                       cep_code=cep_code,
                       error=str(e))
            return False
    
    async def get_municipal_balance(
        self,
        cep_code: str,
        numero_afiliado: str
    ) -> Dict[str, Any]:
        """Consultar balance del afiliado en el municipio"""
        
        municipal_url = self._get_municipal_api_url(cep_code)
        balance_endpoint = f"{municipal_url}/api/v1/affiliate-balance/{numero_afiliado}"
        
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                headers = {
                    "X-Cocogum-Auth": "balance-inquiry",
                    "X-CEP-Code": cep_code
                }
                
                response = await client.get(balance_endpoint, headers=headers)
                
                if response.status_code == 200:
                    balance_data = response.json()
                    
                    logger.info("Balance municipal consultado",
                               cep_code=cep_code,
                               numero_afiliado=numero_afiliado)
                    
                    return {
                        "success": True,
                        "balance_info": balance_data,
                        "cep_code": cep_code
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Error consultando balance: {response.status_code}",
                        "cep_code": cep_code
                    }
        
        except Exception as e:
            logger.error("Error consultando balance municipal",
                       cep_code=cep_code,
                       error=str(e))
            return {
                "success": False,
                "error": str(e),
                "cep_code": cep_code
            }

# Instancia global del servicio
municipal_verification = MunicipalVerificationService()