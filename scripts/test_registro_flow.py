import os
import requests

REGISTRO_BASE = os.getenv('REGISTRO_BASE', 'http://localhost:8080')
CENTRAL_BASE = os.getenv('CENTRAL_BASE', 'http://localhost:8000')
REGISTRO_TOKEN = os.getenv('REGISTRO_SHARED_TOKEN', 'dev_registro_token')
INTERNAL_TOKEN = os.getenv('INTERNAL_SHARED_TOKEN', 'dev_internal_token')

def main():
    # 1. Crear registro
    r = requests.post(f"{REGISTRO_BASE}/registrations/", json={
        'email': 'test_user@example.com',
        'nombre': 'Usuario Test',
        'pais': 'CO'
    }, headers={'X-Registro-Token': REGISTRO_TOKEN})
    print('create status', r.status_code, r.text)
    data = r.json()
    reg_id = data['id']

    # 2. Submit
    r = requests.post(f"{REGISTRO_BASE}/registrations/{reg_id}/submit", headers={'X-Registro-Token': REGISTRO_TOKEN})
    print('submit status', r.status_code, r.text)

    # 3. Review approve
    r = requests.post(f"{REGISTRO_BASE}/registrations/{reg_id}/review", json={'approve': True}, headers={'X-Internal-Auth': INTERNAL_TOKEN})
    print('review status', r.status_code, r.text)

if __name__ == '__main__':
    main()
