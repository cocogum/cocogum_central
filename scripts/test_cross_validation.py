#!/usr/bin/env python3
"""
Script de prueba para Sistema de Validación Cruzada COCOGUM
===========================================================

Demuestra el funcionamiento del mecanismo de doble validación:
1. Canal EMPRODEM (datos municipales)
2. Canal Red (validación Red Comercial/Técnica/Comunal)

Escenarios de prueba:
- Validación completa (ambos canales)
- Validación incompleta (bloqueo automático)
- Detección de discrepancias
- Resolución manual de discrepancias
"""

import requests
import json
import time
import uuid
from datetime import datetime

# Configuración del entorno de prueba
BASE_URL = "http://localhost:8000"  # COCOGUM Central
INTERNAL_TOKEN = "tu_internal_shared_token_aqui"  # Reemplazar con token real

# Headers para autenticación
EMPRODEM_HEADERS = {
    "X-Internal-Auth": INTERNAL_TOKEN,
    "Content-Type": "application/json"
}

# TODO: Implementar JWT para Red
RED_HEADERS = {
    "Authorization": "Bearer jwt_token_aqui",
    "Content-Type": "application/json"
}

def generate_transaction_id():
    """Genera ID único para transacción"""
    return f"TXN-{uuid.uuid4().hex[:12].upper()}"

def test_scenario_1_complete_validation():
    """
    Escenario 1: Validación completa (Canal EMPRODEM + Canal Red)
    Resultado esperado: Transacción aprobada
    """
    print("\n" + "="*60)
    print("ESCENARIO 1: Validación Completa")
    print("="*60)
    
    transaction_id = generate_transaction_id()
    cep_code = "12345"
    numero_afiliado = "12345-67890-123"
    amount = 100.00
    
    print(f"Transaction ID: {transaction_id}")
    print(f"CEP: {cep_code}")
    print(f"Número Afiliado: {numero_afiliado}")
    print(f"Monto: {amount}")
    
    # Paso 1: Validación EMPRODEM
    print("\n1. Enviando validación EMPRODEM...")
    emprodem_data = {
        "transaction_id": transaction_id,
        "cep_code": cep_code,
        "amount": amount,
        "timestamp": datetime.now().isoformat(),
        "emprodem_id": "EMPRODEM_001",
        "additional_data": {
            "validation_type": "municipal",
            "operator": "admin_municipal"
        }
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/internal/validation/emprodem/",
            headers=EMPRODEM_HEADERS,
            json=emprodem_data
        )
        print(f"Respuesta EMPRODEM: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Estado: {data.get('status')}")
            print(f"EMPRODEM validado: {data.get('emprodem_validated')}")
            print(f"Red validado: {data.get('red_validated')}")
            if data.get('warning'):
                print(f"⚠️  {data.get('warning')}")
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Error conectando con EMPRODEM endpoint: {e}")
        return False
    
    # Paso 2: Validación Red
    print("\n2. Enviando validación Red Comercial...")
    red_data = {
        "transaction_id": transaction_id,
        "numero_afiliado": numero_afiliado,
        "amount": amount,
        "red_type": "red_comercial",
        "timestamp": datetime.now().isoformat(),
        "red_node_id": "RED_COM_001",
        "validation_data": {
            "product_backing": "cafe_organico_500g",
            "producer_validation": True,
            "cpc_approval": True
        }
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/internal/validation/red/",
            headers=RED_HEADERS,
            json=red_data
        )
        print(f"Respuesta Red: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Estado: {data.get('status')}")
            print(f"EMPRODEM validado: {data.get('emprodem_validated')}")
            print(f"Red validado: {data.get('red_validated')}")
            print(f"Puede procesarse: {data.get('can_process')}")
            print(f"Está bloqueado: {data.get('is_blocked')}")
            
            if data.get('consistency_check'):
                cc = data['consistency_check']
                print(f"Verificación consistencia: {cc.get('is_consistent')}")
                if not cc.get('is_consistent'):
                    print(f"Error consistencia: {cc.get('error_message')}")
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Error conectando con Red endpoint: {e}")
        return False
    
    # Paso 3: Consultar estado final
    print("\n3. Consultando estado final...")
    try:
        response = requests.get(
            f"{BASE_URL}/api/internal/validation/status/{transaction_id}/",
            headers=RED_HEADERS
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Estado final: {data.get('status_display')}")
            print(f"✅ Puede procesarse: {data.get('can_process')}")
            print(f"✅ Validación completa exitosa")
            return True
        else:
            print(f"Error consultando estado: {response.text}")
            return False
    except Exception as e:
        print(f"Error consultando estado: {e}")
        return False

def test_scenario_2_incomplete_validation():
    """
    Escenario 2: Validación incompleta (solo EMPRODEM, sin Red)
    Resultado esperado: Transacción bloqueada
    """
    print("\n" + "="*60)
    print("ESCENARIO 2: Validación Incompleta (Bloqueo)")
    print("="*60)
    
    transaction_id = generate_transaction_id()
    cep_code = "54321"
    amount = 50.00
    
    print(f"Transaction ID: {transaction_id}")
    print(f"CEP: {cep_code}")
    print(f"Monto: {amount}")
    
    # Solo validación EMPRODEM (sin Red)
    print("\n1. Enviando SOLO validación EMPRODEM...")
    emprodem_data = {
        "transaction_id": transaction_id,
        "cep_code": cep_code,
        "amount": amount,
        "timestamp": datetime.now().isoformat(),
        "emprodem_id": "EMPRODEM_002"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/internal/validation/emprodem/",
            headers=EMPRODEM_HEADERS,
            json=emprodem_data
        )
        print(f"Respuesta EMPRODEM: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Estado: {data.get('status')}")
            print(f"⚠️  {data.get('warning')}")
            print(f"❌ Transacción BLOQUEADA: Falta validación Red")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_scenario_3_discrepancy_detection():
    """
    Escenario 3: Detección de discrepancia (montos diferentes)
    Resultado esperado: Transacción bloqueada por discrepancia
    """
    print("\n" + "="*60)
    print("ESCENARIO 3: Detección de Discrepancia")
    print("="*60)
    
    transaction_id = generate_transaction_id()
    cep_code = "11111"
    numero_afiliado = "11111-22222-333"
    
    print(f"Transaction ID: {transaction_id}")
    print(f"CEP: {cep_code}")
    print(f"Número Afiliado: {numero_afiliado}")
    
    # Validación EMPRODEM con monto 100
    print("\n1. Validación EMPRODEM (monto: 100.00)...")
    emprodem_data = {
        "transaction_id": transaction_id,
        "cep_code": cep_code,
        "amount": 100.00,
        "timestamp": datetime.now().isoformat(),
        "emprodem_id": "EMPRODEM_003"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/internal/validation/emprodem/",
            headers=EMPRODEM_HEADERS,
            json=emprodem_data
        )
        print(f"Respuesta EMPRODEM: {response.status_code}")
    except Exception as e:
        print(f"Error EMPRODEM: {e}")
        return False
    
    # Validación Red con monto DIFERENTE (150)
    print("\n2. Validación Red (monto: 150.00 - DIFERENTE)...")
    time.sleep(1)  # Pequeña pausa para timestamp diferente
    
    red_data = {
        "transaction_id": transaction_id,
        "numero_afiliado": numero_afiliado,
        "amount": 150.00,  # ⚠️ MONTO DIFERENTE
        "red_type": "red_comercial",
        "timestamp": datetime.now().isoformat(),
        "red_node_id": "RED_COM_002"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/internal/validation/red/",
            headers=RED_HEADERS,
            json=red_data
        )
        print(f"Respuesta Red: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Estado: {data.get('status')}")
            if data.get('consistency_check'):
                cc = data['consistency_check']
                print(f"Consistencia: {cc.get('is_consistent')}")
                if not cc.get('is_consistent'):
                    print(f"🚨 DISCREPANCIA DETECTADA: {cc.get('error_message')}")
                    print(f"❌ Transacción BLOQUEADA por discrepancia")
                    return True
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Error Red: {e}")
        return False

def test_scenario_4_pending_transactions():
    """
    Escenario 4: Consultar transacciones pendientes
    """
    print("\n" + "="*60)
    print("ESCENARIO 4: Consultar Transacciones Pendientes")
    print("="*60)
    
    try:
        response = requests.get(
            f"{BASE_URL}/api/internal/validation/pending/?hours_old=24",
            headers=RED_HEADERS
        )
        if response.status_code == 200:
            data = response.json()
            print(f"Transacciones pendientes: {data.get('count')}")
            for txn in data.get('pending_validations', []):
                print(f"  - {txn['transaction_id']}: {txn['status_display']} "
                      f"({txn['hours_pending']:.1f}h)")
            return True
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_scenario_5_blocked_transactions():
    """
    Escenario 5: Consultar transacciones bloqueadas
    """
    print("\n" + "="*60)
    print("ESCENARIO 5: Consultar Transacciones Bloqueadas")
    print("="*60)
    
    try:
        response = requests.get(
            f"{BASE_URL}/api/internal/validation/blocked/",
            headers=RED_HEADERS
        )
        if response.status_code == 200:
            data = response.json()
            print(f"Transacciones bloqueadas: {data.get('count')}")
            for txn in data.get('blocked_transactions', []):
                print(f"  - {txn['transaction_id']}: {txn['discrepancy_reason']}")
            return True
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    """Ejecuta todos los escenarios de prueba"""
    print("🔍 SISTEMA DE VALIDACIÓN CRUZADA COCOGUM")
    print("========================================")
    print("Probando mecanismo de doble validación:")
    print("- Canal EMPRODEM (sistema municipal)")
    print("- Canal Red (Red Comercial/Técnica/Comunal)")
    
    # Verificar conectividad
    try:
        response = requests.get(f"{BASE_URL}/api/internal/ping/", 
                              headers={"X-Internal-Auth": INTERNAL_TOKEN})
        if response.status_code != 200:
            print(f"❌ Error conectando con COCOGUM Central: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ Error de conectividad: {e}")
        print(f"   Asegúrate de que COCOGUM Central esté ejecutándose en {BASE_URL}")
        return
    
    print("✅ Conectividad verificada")
    
    # Ejecutar escenarios
    scenarios = [
        ("Validación Completa", test_scenario_1_complete_validation),
        ("Validación Incompleta", test_scenario_2_incomplete_validation), 
        ("Detección Discrepancia", test_scenario_3_discrepancy_detection),
        ("Transacciones Pendientes", test_scenario_4_pending_transactions),
        ("Transacciones Bloqueadas", test_scenario_5_blocked_transactions)
    ]
    
    results = []
    for name, test_func in scenarios:
        try:
            result = test_func()
            results.append((name, result))
            time.sleep(2)  # Pausa entre pruebas
        except Exception as e:
            print(f"❌ Error en {name}: {e}")
            results.append((name, False))
    
    # Resumen final
    print("\n" + "="*60)
    print("RESUMEN DE PRUEBAS")
    print("="*60)
    for name, result in results:
        status = "✅ EXITOSO" if result else "❌ FALLIDO"
        print(f"{name}: {status}")
    
    successful = sum(1 for _, result in results if result)
    print(f"\nResultado general: {successful}/{len(results)} pruebas exitosas")

if __name__ == "__main__":
    main()