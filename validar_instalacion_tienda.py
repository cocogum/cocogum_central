#!/usr/bin/env python3
"""
Script de verificación post-instalación
Tienda Virtual VAVIR - COCOGUM Central

Ejecutar después de completar la instalación para verificar que todo funciona.
"""

import os
import sys
import json
import requests
from datetime import datetime

# Colores para terminal
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}❌ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ️  {msg}{Colors.END}")

def print_header(msg):
    print(f"\n{Colors.BLUE}{'='*70}")
    print(f"  {msg}")
    print(f"{'='*70}{Colors.END}\n")

class TiendaValidator:
    def __init__(self, portal_path):
        self.portal_path = portal_path
        self.errors = []
        self.warnings = []
        self.success_count = 0
        self.total_tests = 0
        
        # Cargar configuración
        self.load_config()
    
    def load_config(self):
        """Cargar configuración desde .env y config.json"""
        env_path = os.path.join(self.portal_path, '.env')
        config_path = os.path.join(self.portal_path, 'config', 'vavir-config.json')
        
        self.config = {}
        
        # Cargar .env
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        self.config[key] = value
        
        # Cargar config.json
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                json_config = json.load(f)
                self.config.update(json_config)
    
    def test_files_exist(self):
        """Verificar que todos los archivos necesarios existen"""
        print_header("TEST 1: Verificación de Archivos")
        
        required_files = [
            'tienda/__init__.py',
            'tienda/models.py',
            'tienda/views.py',
            'tienda/urls.py',
            'tienda/admin.py',
            'tienda/apps.py',
            'templates/tienda/index.html',
            'static/tienda/js/vavir-gateway.js',
            'config/vavir-config.json',
            '.env',
        ]
        
        for file_path in required_files:
            full_path = os.path.join(self.portal_path, file_path)
            self.total_tests += 1
            
            if os.path.exists(full_path):
                print_success(f"Archivo encontrado: {file_path}")
                self.success_count += 1
            else:
                print_error(f"Archivo faltante: {file_path}")
                self.errors.append(f"Archivo faltante: {file_path}")
    
    def test_configuration(self):
        """Verificar configuración"""
        print_header("TEST 2: Verificación de Configuración")
        
        required_vars = [
            'COCOGUM_CENTRAL_URL',
            'COCOGUM_AUTH_TOKEN',
            'PORTAL_CEP_CODE',
            'PORTAL_NAME',
        ]
        
        for var in required_vars:
            self.total_tests += 1
            
            if var in self.config and self.config[var]:
                print_success(f"Variable configurada: {var}")
                self.success_count += 1
            else:
                print_error(f"Variable faltante: {var}")
                self.errors.append(f"Variable faltante: {var}")
    
    def test_connectivity(self):
        """Probar conectividad con COCOGUM Central"""
        print_header("TEST 3: Conectividad con COCOGUM Central")
        
        base_url = self.config.get('COCOGUM_CENTRAL_URL', 'https://central.cocogum.org')
        auth_token = self.config.get('COCOGUM_AUTH_TOKEN', '')
        portal_name = self.config.get('PORTAL_NAME', 'unknown')
        
        if not auth_token:
            print_error("Token de autenticación no configurado")
            self.errors.append("Token de autenticación no configurado")
            return
        
        self.total_tests += 1
        
        try:
            response = requests.post(
                f"{base_url}/api/internal/ping/",
                headers={
                    'X-Auth-Token': auth_token,
                    'X-Request-Source': f'{portal_name}-validator',
                },
                timeout=10
            )
            
            if response.status_code == 200:
                print_success(f"Conectividad OK - HTTP {response.status_code}")
                self.success_count += 1
                
                # Mostrar tiempo de respuesta
                print_info(f"Tiempo de respuesta: {response.elapsed.total_seconds():.2f}s")
            else:
                print_error(f"Conectividad FAILED - HTTP {response.status_code}")
                self.errors.append(f"HTTP {response.status_code} - {response.text}")
                
        except requests.exceptions.Timeout:
            print_error("Timeout al conectar con COCOGUM Central")
            self.errors.append("Timeout de conexión")
        except requests.exceptions.ConnectionError:
            print_error("No se pudo conectar con COCOGUM Central")
            self.errors.append("Error de conexión")
        except Exception as e:
            print_error(f"Error inesperado: {str(e)}")
            self.errors.append(str(e))
    
    def test_cep_validation(self):
        """Probar validación de código CEP"""
        print_header("TEST 4: Validación de Código CEP")
        
        cep_code = self.config.get('PORTAL_CEP_CODE', '')
        
        self.total_tests += 1
        
        if len(cep_code) == 5 and cep_code.isdigit():
            print_success(f"Código CEP válido: {cep_code}")
            self.success_count += 1
        else:
            print_error(f"Código CEP inválido: {cep_code} (debe ser 5 dígitos)")
            self.errors.append("Código CEP inválido")
    
    def test_django_integration(self):
        """Verificar integración con Django"""
        print_header("TEST 5: Integración Django")
        
        # Verificar si manage.py existe
        manage_py = os.path.join(self.portal_path, 'manage.py')
        
        self.total_tests += 1
        
        if os.path.exists(manage_py):
            print_success("manage.py encontrado")
            self.success_count += 1
            
            # Intentar ejecutar check de Django
            import subprocess
            try:
                result = subprocess.run(
                    [sys.executable, manage_py, 'check', '--deploy'],
                    cwd=self.portal_path,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    print_success("Django check passed")
                else:
                    print_warning("Django check tiene warnings (revisar output)")
                    self.warnings.append("Django check warnings")
                    
            except subprocess.TimeoutExpired:
                print_warning("Django check timeout")
                self.warnings.append("Django check timeout")
            except Exception as e:
                print_warning(f"No se pudo ejecutar Django check: {e}")
                self.warnings.append("Django check no ejecutado")
        else:
            print_error("manage.py no encontrado")
            self.errors.append("manage.py no encontrado")
    
    def test_database_migrations(self):
        """Verificar estado de migraciones"""
        print_header("TEST 6: Migraciones de Base de Datos")
        
        migrations_dir = os.path.join(self.portal_path, 'tienda', 'migrations')
        
        self.total_tests += 1
        
        if os.path.exists(migrations_dir):
            migration_files = [f for f in os.listdir(migrations_dir) 
                             if f.endswith('.py') and f != '__init__.py']
            
            if len(migration_files) > 0:
                print_success(f"Migraciones encontradas: {len(migration_files)}")
                self.success_count += 1
                
                for mig in migration_files[:5]:  # Mostrar primeras 5
                    print_info(f"  - {mig}")
            else:
                print_warning("No se encontraron archivos de migración")
                print_info("Ejecuta: python manage.py makemigrations tienda")
                self.warnings.append("Migraciones no generadas")
        else:
            print_error("Directorio de migraciones no encontrado")
            self.errors.append("Directorio de migraciones no existe")
    
    def test_static_files(self):
        """Verificar archivos estáticos"""
        print_header("TEST 7: Archivos Estáticos")
        
        static_files = [
            'static/tienda/js/vavir-gateway.js',
            'static/tienda/js/business-accreditation-api.js',
        ]
        
        for file_path in static_files:
            full_path = os.path.join(self.portal_path, file_path)
            self.total_tests += 1
            
            if os.path.exists(full_path):
                # Verificar que el archivo contiene configuración correcta
                with open(full_path, 'r') as f:
                    content = f.read()
                    
                    if 'COCOGUM' in content or 'VAVIR' in content:
                        print_success(f"Archivo estático OK: {file_path}")
                        self.success_count += 1
                    else:
                        print_warning(f"Archivo estático puede estar vacío: {file_path}")
                        self.warnings.append(f"Revisar contenido: {file_path}")
            else:
                print_error(f"Archivo estático faltante: {file_path}")
                self.errors.append(f"Archivo estático faltante: {file_path}")
    
    def test_media_directories(self):
        """Verificar directorios de media"""
        print_header("TEST 8: Directorios de Media")
        
        media_dirs = [
            'media/productos',
            'media/acreditacion/cedulas',
            'media/acreditacion/rut',
            'media/acreditacion/camara',
        ]
        
        for dir_path in media_dirs:
            full_path = os.path.join(self.portal_path, dir_path)
            self.total_tests += 1
            
            if os.path.exists(full_path):
                print_success(f"Directorio media OK: {dir_path}")
                self.success_count += 1
            else:
                print_warning(f"Directorio media no existe: {dir_path}")
                self.warnings.append(f"Crear directorio: {dir_path}")
    
    def generate_report(self):
        """Generar reporte final"""
        print_header("REPORTE FINAL")
        
        success_rate = (self.success_count / self.total_tests * 100) if self.total_tests > 0 else 0
        
        print(f"Tests ejecutados: {self.total_tests}")
        print(f"Tests exitosos: {Colors.GREEN}{self.success_count}{Colors.END}")
        print(f"Errores: {Colors.RED}{len(self.errors)}{Colors.END}")
        print(f"Warnings: {Colors.YELLOW}{len(self.warnings)}{Colors.END}")
        print(f"Tasa de éxito: {Colors.GREEN if success_rate >= 80 else Colors.YELLOW}{success_rate:.1f}%{Colors.END}")
        
        if self.errors:
            print(f"\n{Colors.RED}❌ ERRORES ENCONTRADOS:{Colors.END}")
            for i, error in enumerate(self.errors, 1):
                print(f"  {i}. {error}")
        
        if self.warnings:
            print(f"\n{Colors.YELLOW}⚠️  WARNINGS:{Colors.END}")
            for i, warning in enumerate(self.warnings, 1):
                print(f"  {i}. {warning}")
        
        if not self.errors:
            print(f"\n{Colors.GREEN}{'='*70}")
            print(f"  ✅ ¡INSTALACIÓN COMPLETADA EXITOSAMENTE!")
            print(f"{'='*70}{Colors.END}")
            print("\nPróximos pasos:")
            print("1. Ejecutar migraciones: python manage.py migrate")
            print("2. Crear superusuario: python manage.py createsuperuser")
            print("3. Cargar productos en el admin")
            print("4. Probar la tienda en /tienda/")
        else:
            print(f"\n{Colors.RED}{'='*70}")
            print(f"  ❌ INSTALACIÓN INCOMPLETA")
            print(f"{'='*70}{Colors.END}")
            print("\nPor favor revisa los errores arriba y corrígelos.")
        
        # Guardar reporte en archivo
        report_path = os.path.join(self.portal_path, 'validacion_tienda_report.txt')
        with open(report_path, 'w') as f:
            f.write(f"Reporte de Validación - Tienda Virtual VAVIR\n")
            f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Portal: {self.config.get('PORTAL_NAME', 'N/A')}\n")
            f.write(f"\n{'='*70}\n")
            f.write(f"Tests ejecutados: {self.total_tests}\n")
            f.write(f"Tests exitosos: {self.success_count}\n")
            f.write(f"Errores: {len(self.errors)}\n")
            f.write(f"Warnings: {len(self.warnings)}\n")
            f.write(f"Tasa de éxito: {success_rate:.1f}%\n")
            
            if self.errors:
                f.write(f"\nERRORES:\n")
                for i, error in enumerate(self.errors, 1):
                    f.write(f"  {i}. {error}\n")
            
            if self.warnings:
                f.write(f"\nWARNINGS:\n")
                for i, warning in enumerate(self.warnings, 1):
                    f.write(f"  {i}. {warning}\n")
        
        print(f"\n{Colors.BLUE}Reporte guardado en: {report_path}{Colors.END}")

def main():
    print(f"{Colors.BLUE}")
    print("╔════════════════════════════════════════════════════════════════╗")
    print("║       VALIDADOR POST-INSTALACIÓN - TIENDA VIRTUAL VAVIR       ║")
    print("║                    COCOGUM Central                             ║")
    print("╚════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.END}")
    
    # Detectar ruta del portal
    if len(sys.argv) > 1:
        portal_path = sys.argv[1]
    else:
        portal_path = os.getcwd()
    
    print(f"\nRuta del portal: {portal_path}\n")
    
    if not os.path.exists(portal_path):
        print_error(f"El directorio {portal_path} no existe")
        sys.exit(1)
    
    # Crear validador y ejecutar tests
    validator = TiendaValidator(portal_path)
    
    validator.test_files_exist()
    validator.test_configuration()
    validator.test_connectivity()
    validator.test_cep_validation()
    validator.test_django_integration()
    validator.test_database_migrations()
    validator.test_static_files()
    validator.test_media_directories()
    
    # Generar reporte
    validator.generate_report()
    
    # Exit code basado en errores
    sys.exit(1 if validator.errors else 0)

if __name__ == '__main__':
    main()
