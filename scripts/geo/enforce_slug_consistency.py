#!/usr/bin/env python
"""Enforce slug consistency for municipality image files.

Objetivo: Asegurar que cada archivo de imagen dentro de una carpeta de municipio
comience exactamente con el slug canónico (en minúsculas y sin tildes) derivado
del nombre oficial en `municipioscolombia1.csv`.

Acciones realizadas:
 - Detectar archivos cuyo prefijo (antes del índice numérico o de la extensión)
   no coincide exactamente con el slug de la carpeta.
 - Corregir diferencias de mayúsculas/minúsculas (Baraya2.webp -> baraya2.webp).
 - Corregir variantes tipográficas donde slugify(prefijo) == slug carpeta
   (sanjosedelgiaviare4.jpg -> sanjosedelguaviare4.jpg).
 - Si el archivo no contiene índice se le asigna uno (0 o siguiente libre) usando
   la misma lógica que el normalizador previo.

Limitaciones:
 - No intenta resolver ambigüedades de slug duplicado entre distintos departamentos.
 - Asume que la estructura de carpetas ya está razonablemente limpia.

Uso:
  python scripts/geo/enforce_slug_consistency.py \
      --base-dir datos/regional_imagen \
      --canonical-csv datos/municipioscolombia1.csv \
      --report report_slug_enforce.csv \
      [--apply]
"""

from __future__ import annotations
import argparse
import csv
import re
import unicodedata
from pathlib import Path
from typing import Dict, List
import sys

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def slugify(name: str) -> str:
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_str = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^0-9a-zA-Z]+", "", ascii_str).lower()


def load_canonical(csv_path: Path) -> Dict[str, str]:
    slug_map: Dict[str, str] = {}
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            muni_name = row.get("Nombre Municipio") or row.get("Municipio") or ""
            if not muni_name:
                continue
            slug = slugify(muni_name)
            slug_map[slug] = muni_name
    return slug_map


def next_index(existing_slugs: List[str], slug: str) -> int:
    pattern = re.compile(rf"^{re.escape(slug)}(\d+)$")
    indices = []
    for base in existing_slugs:
        m = pattern.match(base)
        if m:
            try:
                indices.append(int(m.group(1)))
            except ValueError:
                pass
    return 0 if not indices else max(indices) + 1


def enforce(base_dir: Path, slug_map: Dict[str, str], apply: bool) -> List[dict]:
    actions: List[dict] = []
    for mdir in base_dir.rglob('*'):
        if not mdir.is_dir():
            continue
        slug_dir = mdir.name.lower()
        if slug_dir not in slug_map:
            continue  # carpeta que no coincide con un municipio canónico
        files = [p for p in mdir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXT]
        existing_bases = [p.stem.lower() for p in files]
        for file in files:
            ext = file.suffix
            base = file.stem
            base_lower = base.lower()

            # Si ya cumple slug + indiceN o slug + nada (gestionar luego) simplemente continuar
            if base_lower == slug_dir or base_lower.startswith(slug_dir):
                # Verificar diferencia de case exactamente
                if base != base_lower:
                    # Renombrar a lower-case completo
                    new_name = base_lower + ext.lower()
                    new_path = file.with_name(new_name)
                    action = {
                        "type": "rename_case",
                        "dir_slug": slug_dir,
                        "original": str(file),
                        "new": str(new_path),
                        "applied": False,
                    }
                    if apply:
                        if new_path.exists():
                            # Evitar colisión simple añadiendo sufijo _lc
                            new_path = file.with_name(base_lower + "_lc" + ext.lower())
                            action["new"] = str(new_path)
                        file.rename(new_path)
                        action["applied"] = True
                    actions.append(action)
                continue

            # Intentar slugificar la parte inicial antes de posibles dígitos
            m = re.match(r"([a-zA-Z0-9_\-]+?)(\d+)?$", base_lower)
            if m:
                candidate_slug = slugify(m.group(1))
                if candidate_slug == slug_dir:
                    # Reconstruir índice si existe
                    idx_part = m.group(2)
                    if idx_part is not None:
                        new_base = f"{slug_dir}{idx_part}"
                    else:
                        # Asignar índice correcto
                        idx = next_index(existing_bases, slug_dir)
                        new_base = f"{slug_dir}{idx}"
                    new_name = new_base + ext.lower()
                    new_path = file.with_name(new_name)
                    action = {
                        "type": "rename_slug_fix",
                        "dir_slug": slug_dir,
                        "original": str(file),
                        "new": str(new_path),
                        "applied": False,
                    }
                    if apply:
                        # Ajustar colisión si ya existe
                        i = 1
                        while new_path.exists():
                            i += 1
                            new_base_alt = f"{slug_dir}{i}"
                            new_path = file.with_name(new_base_alt + ext.lower())
                            action["new"] = str(new_path)
                        file.rename(new_path)
                        action["applied"] = True
                        existing_bases.append(new_path.stem.lower())
                    actions.append(action)
    return actions


def parse_args():
    ap = argparse.ArgumentParser(description="Enforce slug consistency for municipality images")
    ap.add_argument("--base-dir", required=True)
    ap.add_argument("--canonical-csv", required=True)
    ap.add_argument("--report", help="CSV de acciones", default="slug_enforce_report.csv")
    ap.add_argument("--apply", action="store_true")
    return ap.parse_args()


def write_report(path: Path, actions: List[dict]):
    import csv
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["type", "dir_slug", "original", "new", "applied"])
        for a in actions:
            writer.writerow([a["type"], a["dir_slug"], a["original"], a["new"], a["applied"]])


def main():
    args = parse_args()
    base = Path(args.base_dir)
    if not base.exists():
        print(f"Base dir no existe: {base}", file=sys.stderr)
        return 1
    slug_map = load_canonical(Path(args.canonical_csv))
    actions = enforce(base, slug_map, apply=args.apply)
    write_report(Path(args.report), actions)
    total = len(actions)
    applied = sum(1 for a in actions if a["applied"])
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] Acciones: {total} | Aplicadas: {applied}")
    if not args.apply:
        print("Ejecuta nuevamente con --apply para realizar los cambios.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
