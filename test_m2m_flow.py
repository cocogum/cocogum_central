#!/usr/bin/env python3
"""
Test end-to-end del flujo M2M: Portal → COCOGUM → VAVIR

ESCENARIO:
1. Cliente compra pan por ₡25,000 en portal Colombia
2. Portal verifica pago con banco Nu Colombia
3. Portal notifica a COCOGUM Central (POST /api/m2m/notificar-pago/)
4. COCOGUM valida y llama a VAVIR (POST /m2m/acreditar)
5. VAVIR acredita 5 VAVIR al panadero
6. Verificar que saldo del panadero aumentó de 100 a 105 VAVIR
"""

import os
import sys
import django

# Configurar Django antes de importar
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'central.settings')
django.setup()

import requests
from decimal import Decimal
from core.jwt_utils import create_service_jwt

# Configuración
COCOGUM_API_URL = "http://localhost:8000/api"  # COCOGUM Central
VAVIR_API_URL = "https://vavir.cocogum.org"  # VAVIR 2.0

# Datos de prueba
VENDEDOR_AFILIADO = "760033-0001-0001"  # Panadero
MONTO_COP = 25000.00  # Compra de pan
COMPRADOR_NOMBRE = "Juan Pérez"
COMPRADOR_ID = "CC-12345678"
CONCEPTO = "Compra de 5 panes artesanales"

def step(num, description):
    """Mostrar paso del flujo"""
    print(f"\n{'='*70}")
    print(f"PASO {num}: {description}")
    print('='*70)

def test_m2m_flow():
    """Ejecutar test completo del flujo M2M"""
    
    print("\n" + "🧪 "*35)
    print("TEST END-TO-END: PORTAL → COCOGUM → VAVIR")
    print("🧪 "*35)
    
    # PASO 1: Consultar saldo inicial del panadero en VAVIR
    step(1, "Consultar saldo inicial del panadero en VAVIR")
    
    jwt_token = create_service_jwt('test-client', extra_claims={'scope': 'read'})
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(
            f"{VAVIR_API_URL}/wallet/{VENDEDOR_AFILIADO}",
            headers=headers,
            verify=False  # SSL self-signed en desarrollo
        )
        response.raise_for_status()
        wallet_antes = response.json()
        
        print(f"✅ Saldo inicial panadero:")
        print(f"   Número afiliado: {wallet_antes['numero_afiliado']}")
        print(f"   Balance VAVIR: {wallet_antes['balance_vavir']}")
        print(f"   Balance COP equivalente: ₡{wallet_antes['balance_cop_equivalente']:,.0f}")
        
        saldo_inicial_vavir = float(wallet_antes['balance_vavir'])
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error consultando billetera inicial: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        sys.exit(1)
    
    # PASO 2: Portal notifica pago a COCOGUM Central
    step(2, "Portal Colombia notifica pago verificado a COCOGUM Central")
    
    cocogum_tx_id = "CO-TEST-20250110-001"
    payload = {
        "cocogum_transaction_id": cocogum_tx_id,
        "vendedor_afiliado": VENDEDOR_AFILIADO,
        "monto_cop": MONTO_COP,
        "comprador_nombre": COMPRADOR_NOMBRE,
        "comprador_id": COMPRADOR_ID,
        "concepto": CONCEPTO,
        "banco_referencia": "Nu-TEST-20250110-ABCD",
        "pais_origen": "CO"
    }
    
    print(f"📤 Enviando notificación a COCOGUM:")
    print(f"   TX ID: {cocogum_tx_id}")
    print(f"   Vendedor: {VENDEDOR_AFILIADO}")
    print(f"   Monto: ₡{MONTO_COP:,.0f}")
    print(f"   Comprador: {COMPRADOR_NOMBRE} ({COMPRADOR_ID})")
    
    try:
        response = requests.post(
            f"{COCOGUM_API_URL}/m2m/notificar-pago/",
            json=payload,
            headers=headers
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"\n✅ COCOGUM procesó notificación:")
        print(f"   Status: {result['status']}")
        print(f"   VAVIR TX ID: {result['vavir_transaction_id']}")
        print(f"   VAVIR acreditado: {result['vavir_acreditado']}")
        print(f"   Saldo nuevo: {result['saldo_nuevo_vavir']} VAVIR")
        print(f"   Equivalente: ₡{result['equivalente_cop']:,.0f}")
        
        vavir_acreditado = float(result['vavir_acreditado'])
        saldo_nuevo_vavir = float(result['saldo_nuevo_vavir'])
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error notificando a COCOGUM: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        sys.exit(1)
    
    # PASO 3: Verificar saldo final en VAVIR
    step(3, "Verificar saldo actualizado en VAVIR")
    
    try:
        response = requests.get(
            f"{VAVIR_API_URL}/wallet/{VENDEDOR_AFILIADO}",
            headers=headers,
            verify=False
        )
        response.raise_for_status()
        wallet_despues = response.json()
        
        print(f"✅ Saldo final panadero:")
        print(f"   Balance VAVIR: {wallet_despues['balance_vavir']}")
        print(f"   Balance COP equivalente: ₡{wallet_despues['balance_cop_equivalente']:,.0f}")
        
        saldo_final_vavir = float(wallet_despues['balance_vavir'])
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error consultando billetera final: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        sys.exit(1)
    
    # PASO 4: Validar resultados
    step(4, "Validar resultados del flujo completo")
    
    vavir_esperado = MONTO_COP / 5000.0  # 1 VAVIR = ₡5,000
    saldo_esperado = saldo_inicial_vavir + vavir_esperado
    
    print(f"📊 VALIDACIÓN:")
    print(f"   Saldo inicial: {saldo_inicial_vavir} VAVIR")
    print(f"   Monto pagado: ₡{MONTO_COP:,.0f}")
    print(f"   VAVIR esperado: {vavir_esperado} VAVIR")
    print(f"   Saldo esperado: {saldo_esperado} VAVIR")
    print(f"   VAVIR acreditado: {vavir_acreditado} VAVIR")
    print(f"   Saldo final: {saldo_final_vavir} VAVIR")
    
    if abs(saldo_final_vavir - saldo_esperado) < 0.01:
        print(f"\n✅ TEST EXITOSO")
        print(f"   El saldo se actualizó correctamente de {saldo_inicial_vavir} a {saldo_final_vavir} VAVIR")
        print(f"   Incremento: +{vavir_acreditado} VAVIR (₡{MONTO_COP:,.0f})")
    else:
        print(f"\n❌ TEST FALLIDO")
        print(f"   Saldo esperado: {saldo_esperado} VAVIR")
        print(f"   Saldo obtenido: {saldo_final_vavir} VAVIR")
        print(f"   Diferencia: {saldo_final_vavir - saldo_esperado} VAVIR")
        sys.exit(1)
    
    print("\n" + "🎉 "*35)
    print("FLUJO M2M COMPLETADO EXITOSAMENTE")
    print("🎉 "*35 + "\n")


if __name__ == "__main__":
    try:
        test_m2m_flow()
    except KeyboardInterrupt:
        print("\n\n❌ Test interrumpido por usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
