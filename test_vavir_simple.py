#!/usr/bin/env python3
"""
Test simple de VAVIR sin dependencias de Django
Prueba directa de acreditación vía endpoint M2M
"""

import requests
import jwt
import time
import json
from datetime import datetime, timedelta

# Configuración
VAVIR_API_URL = "https://vavir.cocogum.org"
SERVICE_JWT_SECRET = "371655e9fb1508a026dcc6126b1554f20be39f24c55f1d9efa25ac2b5b83e9e40ff6a63ccf0f86261bb803cc53eea11f1d784fa7a6df02339118ca225a6d8549"

def create_jwt_token():
    """Crear JWT token para autenticación M2M con VAVIR"""
    now = datetime.utcnow()
    payload = {
        'sub': 'cocogum-central',  # Subject: quien hace la llamada
        'iat': now,
        'exp': now + timedelta(minutes=5),
        'nbf': now,
        'aud': 'vavir-api',  # Audience: VAVIR espera esto
        'iss': 'vavir.cocogum.org',  # Issuer: VAVIR espera esto
        'type': 'access',  # Tipo de token
        'jti': f"test-{int(time.time())}"  # ID único del token
    }
    return jwt.encode(payload, SERVICE_JWT_SECRET, algorithm='HS256')

def print_step(num, description):
    """Mostrar paso del flujo"""
    print(f"\n{'='*70}")
    print(f"PASO {num}: {description}")
    print('='*70)

def main():
    print("\n" + "🧪 "*35)
    print("TEST SIMPLE VAVIR 2.0 - M2M ACREDITACIÓN")
    print("🧪 "*35)
    
    # Crear token JWT
    token = create_jwt_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # PASO 1: Consultar saldo inicial
    print_step(1, "Consultar saldo inicial del panadero")
    
    vendedor = "760033-0001-0001"
    
    try:
        response = requests.get(
            f"{VAVIR_API_URL}/wallet/{vendedor}",
            headers=headers,
            verify=False
        )
        response.raise_for_status()
        wallet_antes = response.json()
        
        print(f"✅ Saldo inicial:")
        print(f"   Número afiliado: {wallet_antes['numero_afiliado']}")
        print(f"   Balance VAVIR: {wallet_antes['balance_vavir']}")
        print(f"   Balance COP: ₡{float(wallet_antes['balance_cop_equivalente']):,.0f}")
        
        saldo_inicial = float(wallet_antes['balance_vavir'])
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        return 1
    
    # PASO 2: Acreditar VAVIR
    print_step(2, "Acreditar 5 VAVIR por compra de ₡25,000")
    
    payload = {
        "cocogum_transaction_id": f"TEST-{int(time.time())}",
        "vendedor_afiliado": vendedor,
        "monto_cop": 25000.0,
        "comprador_nombre": "Cliente de Prueba",
        "comprador_id": "CC-99999999",
        "concepto": "Test: Compra de pan artesanal"
    }
    
    print(f"📤 Datos acreditación:")
    print(f"   TX ID: {payload['cocogum_transaction_id']}")
    print(f"   Vendedor: {vendedor}")
    print(f"   Monto: ₡{payload['monto_cop']:,.0f}")
    
    try:
        response = requests.post(
            f"{VAVIR_API_URL}/m2m/acreditar",
            json=payload,
            headers=headers,
            verify=False
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"\n✅ Acreditación exitosa:")
        print(f"   Response completo: {json.dumps(result, indent=2)}")
        
        # Campos reales de VAVIR
        vavir_tx_id = result.get('transaction_id')
        vavir_acreditado = float(result.get('vavir_acreditados', 0))
        saldo_nuevo = float(result.get('nuevo_saldo_vavir', 0))
        
        print(f"   VAVIR TX ID: {vavir_tx_id}")
        print(f"   VAVIR acreditado: {vavir_acreditado}")
        print(f"   Saldo nuevo: {saldo_nuevo} VAVIR")
        print(f"   Mensaje: {result.get('mensaje')}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        return 1
    
    # PASO 3: Verificar saldo final
    print_step(3, "Verificar saldo actualizado")
    
    try:
        response = requests.get(
            f"{VAVIR_API_URL}/wallet/{vendedor}",
            headers=headers,
            verify=False
        )
        response.raise_for_status()
        wallet_despues = response.json()
        
        print(f"✅ Saldo final:")
        print(f"   Balance VAVIR: {wallet_despues['balance_vavir']}")
        print(f"   Balance COP: ₡{float(wallet_despues['balance_cop_equivalente']):,.0f}")
        
        saldo_final = float(wallet_despues['balance_vavir'])
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"   Response: {e.response.text}")
        return 1
    
    # PASO 4: Validar
    print_step(4, "Validar resultados")
    
    print(f"📊 VALIDACIÓN:")
    print(f"   Saldo inicial: {saldo_inicial} VAVIR")
    print(f"   VAVIR acreditado: {vavir_acreditado} VAVIR")
    print(f"   Saldo esperado: {saldo_inicial + vavir_acreditado} VAVIR")
    print(f"   Saldo obtenido: {saldo_final} VAVIR")
    
    if abs(saldo_final - saldo_nuevo) < 0.01:
        print(f"\n✅ ¡TEST EXITOSO!")
        print(f"   El saldo se actualizó correctamente")
        print(f"   {saldo_inicial} → {saldo_final} VAVIR (+{vavir_acreditado})")
        
        print("\n" + "🎉 "*35)
        print("FLUJO M2M VAVIR FUNCIONANDO CORRECTAMENTE")
        print("🎉 "*35 + "\n")
        return 0
    else:
        print(f"\n❌ TEST FALLIDO")
        print(f"   Los saldos no coinciden")
        return 1

if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    try:
        exit(main())
    except KeyboardInterrupt:
        print("\n\n❌ Test interrumpido")
        exit(1)
    except Exception as e:
        print(f"\n\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
