import csv
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / 'datos'
OUTPUT_DIR = DATA_DIR / 'normalizados'
OUTPUT_DIR.mkdir(exist_ok=True)

MUNICIPIOS_SRC = DATA_DIR / 'municipioscolombia1.csv'
REGIONALES_SRC = DATA_DIR / 'regionalescolombia.csv'
DEPARTAMENTOS_NORMAL = OUTPUT_DIR / 'departamentos_normalizados.csv'
REGIONALES_NORMAL = OUTPUT_DIR / 'regionales_normalizados.csv'
REPORT_FILE = OUTPUT_DIR / 'normalization_report.txt'
JSON_AGG = OUTPUT_DIR / 'departamentos_municipios.json'

# Correcciones manuales de nombres de departamentos en regiones
DEPT_CORRECTIONS = {
    'BOGOTA DC': 'BOGOTA D.C.',
    'BOGOTA D.C': 'BOGOTA D.C.',
    'ATLANTICO': 'ATLANTICO',
    'BOLIVAR': 'BOLIVAR',
    'CESAR': 'CESAR',
    'CORDOBA': 'CORDOBA',
    'GUAJIRA': 'LA GUAJIRA',
    'LA GUAJIRA': 'LA GUAJIRA',
    'SAN ANDRES': 'SAN ANDRES',
    'CHOCO': 'CHOCO',
    'QUINDIO': 'QUINDIO',
    'NORTE DE SANTANDER': 'NORTE DE SANTANDER',
    'NARINO': 'NARIÑO',
    'NARIÑO': 'NARIÑO',
    'CAQUETA': 'CAQUETA',
    'GUAINIA': 'GUAINIA',
    'VAUPES': 'VAUPES',
    'VAUPEZ': 'VAUPES',
    'VALLE DEL CAUCA': 'VALLE DEL CAUCA',
}

# Para ascii / slug se podría luego añadir, ahora solo normalización pedida

def normalize_text(value: str) -> str:
    value = value.strip()
    # Reemplazar comas dobles o espacios extra
    while '  ' in value:
        value = value.replace('  ', ' ')
    # Normalizar unicode (mantener mayúsculas como fuente canonical es en mayúsculas)
    return value.upper()


def load_departments_from_municipios():
    departments = {}
    with MUNICIPIOS_SRC.open('r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            dept_code = row['Código Departamento'].strip()
            dept_name = normalize_text(row['Nombre Departamento'])
            # Ajuste: casos como NARIÑO viene ya con tilde, mantener
            departments[dept_code] = dept_name
    return departments


def write_departments_csv(departments: dict):
    with DEPARTAMENTOS_NORMAL.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(['CODIGO_DEPARTAMENTO', 'NOMBRE_DEPARTAMENTO'])
        for code in sorted(departments.keys()):
            writer.writerow([code, departments[code]])


def parse_regionales_line(line: str):
    parts = line.split(';')
    if len(parts) != 3:
        return None
    codigo = parts[0].strip()
    nombre = parts[1].strip()
    departamentos_raw = parts[2].strip()
    # Separar por coma
    lista = [d.strip() for d in departamentos_raw.split(',') if d.strip()]
    return codigo, nombre, lista


def normalize_departamento_nombre(name: str):
    key = normalize_text(name)
    # Reemplazar Ñ corrupta si aparece
    key = key.replace('Ã‘', 'Ñ').replace('ÑO', 'ÑO')
    if key in DEPT_CORRECTIONS:
        return DEPT_CORRECTIONS[key]
    return key


def normalize_regionales(departments_catalog: dict):
    regionales = []
    unknown = set()
    with REGIONALES_SRC.open('r', encoding='utf-8') as f:
        lines = f.readlines()
    header = lines[0]
    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        parsed = parse_regionales_line(line)
        if not parsed:
            continue
        codigo, nombre, dept_list = parsed
        dept_norm = []
        for d in dept_list:
            nd = normalize_departamento_nombre(d)
            dept_norm.append(nd)
            if nd not in departments_catalog.values():
                unknown.add(nd)
        regionales.append((codigo, nombre, dept_norm))
    return regionales, unknown


def write_regionales_csv(regionales):
    with REGIONALES_NORMAL.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(['CODIGO_REGIONAL', 'NOMBRE_REGIONAL', 'DEPARTAMENTOS_REGIONAL'])
        for codigo, nombre, deptos in regionales:
            writer.writerow([codigo, nombre, ', '.join(deptos)])


def main():
    departments = load_departments_from_municipios()
    write_departments_csv(departments)
    regionales, unknown = normalize_regionales(departments)
    write_regionales_csv(regionales)
    with REPORT_FILE.open('w', encoding='utf-8') as rf:
        rf.write('Total departamentos: %d\n' % len(departments))
        rf.write('Regional entries: %d\n' % len(regionales))
        if unknown:
            rf.write('Departamentos no encontrados en catálogo (revisar mapeo):\n')
            for u in sorted(unknown):
                rf.write(f' - {u}\n')
        else:
            rf.write('Todos los departamentos en regionales están en el catálogo.\n')
    print('Normalización completada. Archivos generados en', OUTPUT_DIR)

if __name__ == '__main__':
    main()
