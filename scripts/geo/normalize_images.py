#!/usr/bin/env python
"""Normaliza y optimiza imágenes de municipios.

Fases:
 1. Renombrado: Asegura patrón slug + numero (tunja0.jpg, tunja1.jpg ...).
 2. Conversión opcional a WebP (--convert-webp) con control de calidad y resize.
 3. Deduplicación opcional (--dedupe) eliminando imágenes idénticas (hash binario) y
    opcionalmente similares (--dedupe-perceptual) usando un aHash simple con umbral de
    distancia de Hamming configurable.

Características:
 - Dry-run por defecto (no muta el sistema de archivos).
 - Flag --apply para ejecutar renombres reales.
 - Reporte en CSV y JSON opcionales (--report-csv, --report-json) listando cambios.
 - Detección de colisiones: si el nombre destino existe, incrementa índice hasta hallar libre.
 - Ignora archivos que ya cumplen patrón ^slug[0-9]+\.(jpg|jpeg|png|webp)$.
 - Filtra extensiones soportadas (jpg, jpeg, png, webp).
 - Permite excluir archivos que contengan ciertas palabras clave (por defecto 'escudo', 'shield')
   porque suelen ser emblemas y no fotografías ordinarias.
 - Tolerancia a mayúsculas/minúsculas en nombres de carpetas y archivos.

Optimización WebP:
 - Reducción de tamaño usando Pillow (lossy/lossless configurable: calidad < 100 = lossy).
 - Parámetros: --webp-quality (default 82), --max-width/--max-height para escala conservando aspecto.
 - --delete-original tras conversión si se desea limpiar.

Deduplicación:
 - Hash exacto (sha256) para eliminación de duplicados binarios (primer archivo se conserva).
 - aHash 64 bits para similitud (requiere --dedupe-perceptual). El menor índice se conserva.
 - Reporta acciones de delete con reason 'duplicate_exact' o 'duplicate_perceptual'.

Futuras extensiones (no implementadas ahora, pero preparadas en diseño):
 - Reubicación a estructura destino unificada en media/.
 - Asociación a códigos DANE y registro en base de datos.
 - Clasificación por tipo (comercial, comunal, institucional, técnica).

Uso:
  python scripts/geo/normalize_images.py \
      --base-dir datos/regional_imagen \
      --canonical-csv datos/municipioscolombia1.csv \
      --apply --report-csv reporte_imagenes.csv --report-json reporte_imagenes.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import hashlib
from io import BytesIO
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import unicodedata


SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
EXCLUDED_KEYWORDS_DEFAULT = ["escudo", "shield", "coat", "arms", "bandera", "logo", "icon"]


@dataclass
class Municipality:
    dept_code: str
    dept_name: str
    code: str  # Código DANE municipio (5 dígitos)
    name: str
    slug: str


@dataclass
class ImageAction:
    kind: str  # rename | convert | delete
    municipality_code: str
    municipality_slug: str
    original_path: str
    new_path: Optional[str]
    applied: bool
    reason: str
    extra: Optional[dict] = None


def slugify(name: str) -> str:
    # Normaliza: quita tildes, convierte a ascii básico, elimina espacios y caracteres no alfanuméricos.
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_str = "".join(c for c in nfkd if not unicodedata.combining(c))
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "", ascii_str)
    return cleaned.lower()


def load_canonical(csv_path: Path) -> Dict[str, Municipality]:
    mapping: Dict[str, Municipality] = {}
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dept_code = row.get("Código Departamento") or row.get("Codigo Departamento") or row.get("DeptCode")
            muni_code = row.get("Código Municipio") or row.get("Codigo Municipio") or row.get("Municipio Codigo")
            dept_name = row.get("Nombre Departamento") or row.get("Departamento") or ""
            muni_name = row.get("Nombre Municipio") or row.get("Municipio") or ""
            if not dept_code or not muni_code:
                continue
            muni_code = muni_code.strip()
            muni_slug = slugify(muni_name)
            mapping[muni_slug] = Municipality(
                dept_code=dept_code.strip(),
                dept_name=dept_name.strip(),
                code=muni_code,
                name=muni_name.strip(),
                slug=muni_slug,
            )
    return mapping


def iter_municipality_dirs(base_dir: Path) -> List[Path]:
    # Busca directorios que aparentan ser carpetas de municipio (nivel más profundo antes de archivos de imagen)
    muni_dirs: List[Path] = []
    for path in base_dir.rglob("*"):
        if path.is_dir():
            # Heurística: si contiene al menos un archivo de imagen directamente, lo consideramos municipio
            has_image = any(p.is_file() and p.suffix.lower() in SUPPORTED_EXT for p in path.iterdir())
            if has_image:
                muni_dirs.append(path)
    return muni_dirs


def needs_rename(filename: str, slug: str) -> bool:
    # Aceptado: slug + numero + ext  (tunja0.jpg, tunja12.png)
    base, ext = filename.rsplit(".", 1)
    pattern = rf"^{re.escape(slug)}(\d+)$"
    return re.match(pattern, base) is None


def next_index(existing: List[str], slug: str) -> int:
    indices = []
    pattern = rf"^{re.escape(slug)}(\d+)$"
    for name in existing:
        if "." not in name:
            continue
        base = name.rsplit(".", 1)[0]
        m = re.match(pattern, base)
        if m:
            try:
                indices.append(int(m.group(1)))
            except ValueError:
                pass
    return 0 if not indices else max(indices) + 1


def normalize_images(
    base_dir: Path,
    canonical_map: Dict[str, Municipality],
    apply: bool = False,
    exclude_keywords: Optional[List[str]] = None,
) -> List[ImageAction]:
    actions: List[ImageAction] = []
    exclude_keywords = [k.lower() for k in (exclude_keywords or [])]

    muni_dirs = iter_municipality_dirs(base_dir)
    for mdir in muni_dirs:
        slug_dir = mdir.name.lower()
        muni = canonical_map.get(slug_dir)
        if not muni:
            # Intento adicional: quitar caracteres no alfanuméricos
            muni = canonical_map.get(slugify(slug_dir))
        if not muni:
            # No reconocido; ignorar.
            continue

        files = [p for p in mdir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXT]
        existing_names = [p.name for p in files]

        # Si existe slug.ext y no slug0.ext, renombra slug.ext -> slug0.ext
        for file in files:
            base = file.stem
            ext = file.suffix.lower()
            base_lower = base.lower()
            filename_lower = file.name.lower()

            if any(kw in filename_lower for kw in exclude_keywords):
                continue

            if needs_rename(file.name.lower(), muni.slug):
                # Calcular índice destino
                idx = next_index(existing_names, muni.slug)
                new_name = f"{muni.slug}{idx}{ext}"
                # Evitar colisión repetida (en caso improbable)
                while new_name in existing_names:
                    idx += 1
                    new_name = f"{muni.slug}{idx}{ext}"
                new_path = file.with_name(new_name)
                action = ImageAction(
                    kind="rename",
                    municipality_code=muni.code,
                    municipality_slug=muni.slug,
                    original_path=str(file),
                    new_path=str(new_path),
                    applied=False,
                    reason="irregular_name",
                    extra=None,
                )
                # Reservar el índice incluso en dry-run para evitar colisiones repetidas en el reporte
                existing_names.append(new_name)
                if apply:
                    # Rechequear colisión real en disco (puede diferir del listado previo por condiciones de carrera o archivos preexistentes)
                    if new_path.exists():
                        # Incrementar hasta encontrar libre
                        while new_path.exists():
                            idx += 1
                            new_name = f"{muni.slug}{idx}{ext}"
                            new_path = file.with_name(new_name)
                        action.new_path = str(new_path)
                    file.rename(new_path)
                    action.applied = True
                actions.append(action)
            # else: ya con formato correcto -> nada
    return actions


# --------------------------- Conversión a WebP ---------------------------------
try:
    from PIL import Image  # type: ignore
except Exception:  # pragma: no cover - si Pillow no está instalado
    Image = None  # type: ignore


def convert_to_webp(
    actions: List[ImageAction],
    apply: bool,
    quality: int,
    delete_original: bool,
    max_width: Optional[int],
    max_height: Optional[int],
) -> List[ImageAction]:
    if Image is None:
        print("ADVERTENCIA: Pillow no disponible, se omite conversión a WebP", file=sys.stderr)
        return []

    # Determinar archivos finales tras renombres (si renombre aplicado o no)
    affected_paths = set()
    for a in actions:
        if a.kind == "rename":
            affected_paths.add(a.new_path if (a.applied and a.new_path) else a.original_path)

    # También considerar archivos que no fueron renombrados
    # Filtramos por extensiones distintas de .webp
    conversion_actions: List[ImageAction] = []
    for path_str in list(affected_paths):
        if not path_str:
            continue
        p = Path(path_str)
        if p.suffix.lower() == ".webp":
            continue
        if p.suffix.lower() not in SUPPORTED_EXT:
            continue
        # Abrir y convertir
        try:
            with Image.open(p) as im:
                orig_mode = im.mode
                # Redimensionar si procede
                if (max_width or max_height):
                    im.thumbnail((max_width or im.width, max_height or im.height))
                # Convertir a RGB si está en modo paleta o LA etc.
                if im.mode not in ("RGB", "RGBA"):
                    im = im.convert("RGBA" if "A" in im.mode else "RGB")
                new_path = p.with_suffix(".webp")
                action = ImageAction(
                    kind="convert",
                    municipality_code="?",  # Se completará buscando en rename actions
                    municipality_slug="?",
                    original_path=str(p),
                    new_path=str(new_path),
                    applied=False,
                    reason="convert_webp",
                    extra={"quality": quality, "orig_mode": orig_mode},
                )
                # Recuperar slug y code si lo tenemos
                for r in actions:
                    if r.kind == "rename" and (r.new_path == str(p) or r.original_path == str(p)):
                        action.municipality_code = r.municipality_code
                        action.municipality_slug = r.municipality_slug
                        break
                if apply:
                    im.save(new_path, format="WEBP", quality=quality, method=6)
                    action.applied = True
                    if delete_original:
                        try:
                            p.unlink()
                        except OSError:
                            pass
                conversion_actions.append(action)
        except Exception as e:  # pragma: no cover
            print(f"Error convirtiendo {p}: {e}", file=sys.stderr)
            continue
    return conversion_actions


# --------------------------- Deduplicación --------------------------------------

def image_binary_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def image_ahash(path: Path, size: int = 8) -> Optional[int]:
    if Image is None:
        return None
    try:
        with Image.open(path) as im:
            im = im.convert('L').resize((size, size))
            pixels = list(im.getdata())
            avg = sum(pixels) / len(pixels)
            bits = 0
            for p in pixels:
                bits = (bits << 1) | (1 if p >= avg else 0)
            return bits
    except Exception:
        return None


def hamming_distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def dedupe_images(
    base_dir: Path,
    prior_actions: List[ImageAction],
    apply: bool,
    perceptual: bool,
    hamming_threshold: int,
) -> List[ImageAction]:
    # Construir mapping municipio_slug -> lista de archivos
    slug_files: Dict[str, List[Path]] = {}
    for a in prior_actions:
        if a.kind == "rename":
            final_path = a.new_path if (a.applied and a.new_path) else a.original_path
            if not final_path:
                continue
            slug_files.setdefault(a.municipality_slug, []).append(Path(final_path))
        elif a.kind == "convert":
            final_path = a.new_path if (a.applied and a.new_path) else a.original_path
            if final_path:
                slug_files.setdefault(a.municipality_slug, []).append(Path(final_path))

    delete_actions: List[ImageAction] = []
    for slug, files in slug_files.items():
        # Primero duplicados exactos
        seen_hash: Dict[str, Path] = {}
        for f in files:
            if not f.exists():
                continue
            bh = image_binary_hash(f)
            if bh in seen_hash:
                action = ImageAction(
                    kind="delete",
                    municipality_code="?",
                    municipality_slug=slug,
                    original_path=str(f),
                    new_path=None,
                    applied=False,
                    reason="duplicate_exact",
                    extra={"kept": str(seen_hash[bh])},
                )
                if apply:
                    try:
                        f.unlink()
                        action.applied = True
                    except OSError:
                        pass
                delete_actions.append(action)
            else:
                seen_hash[bh] = f

        if perceptual:
            # Recalcular lista (excluyendo ya borrados si apply)
            remaining = [p for p in files if p.exists()]
            phashes: List[tuple[Path, Optional[int]]] = [(p, image_ahash(p)) for p in remaining]
            kept: List[Path] = []
            for p, ph in phashes:
                if ph is None:
                    kept.append(p)
                    continue
                duplicate_of: Optional[Path] = None
                for kp in kept:
                    kph = image_ahash(kp)
                    if kph is None:
                        continue
                    if hamming_distance(ph, kph) <= hamming_threshold:
                        duplicate_of = kp
                        break
                if duplicate_of is None:
                    kept.append(p)
                else:
                    action = ImageAction(
                        kind="delete",
                        municipality_code="?",
                        municipality_slug=slug,
                        original_path=str(p),
                        new_path=None,
                        applied=False,
                        reason="duplicate_perceptual",
                        extra={"kept": str(duplicate_of), "hamming_threshold": hamming_threshold},
                    )
                    if apply:
                        try:
                            p.unlink()
                            action.applied = True
                        except OSError:
                            pass
                    delete_actions.append(action)
    return delete_actions


def write_reports(actions: List[ImageAction], csv_path: Optional[Path], json_path: Optional[Path]):
    if csv_path:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["kind", "municipality_code", "municipality_slug", "original_path", "new_path", "applied", "reason", "extra"])
            for a in actions:
                writer.writerow([a.kind, a.municipality_code, a.municipality_slug, a.original_path, a.new_path, a.applied, a.reason, json.dumps(a.extra, ensure_ascii=False) if a.extra else ""])
    if json_path:
        with json_path.open("w", encoding="utf-8") as f:
            json.dump([a.__dict__ for a in actions], f, ensure_ascii=False, indent=2)


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normaliza nombres de imágenes municipales a slugN.ext")
    parser.add_argument("--base-dir", required=True, help="Directorio raíz que contiene carpetas regionales/municipios")
    parser.add_argument("--canonical-csv", required=True, help="CSV canónico de municipios (municipioscolombia1.csv)")
    parser.add_argument("--apply", action="store_true", help="Ejecuta los renombres (por defecto solo dry-run)")
    parser.add_argument("--exclude-keywords", nargs="*", default=EXCLUDED_KEYWORDS_DEFAULT, help="Palabras clave para excluir (emblemas, etc.)")
    parser.add_argument("--report-csv", help="Ruta opcional para reporte CSV")
    parser.add_argument("--report-json", help="Ruta opcional para reporte JSON")
    parser.add_argument("--metrics-json", help="Ruta opcional para métricas de tamaños y conteos")
    # Conversión WebP
    parser.add_argument("--convert-webp", action="store_true", help="Convierte imágenes resultantes a WebP optimizado")
    parser.add_argument("--webp-quality", type=int, default=82, help="Calidad WebP (0-100, <100 = lossy)")
    parser.add_argument("--delete-original", action="store_true", help="Borra archivo original tras conversión a WebP")
    parser.add_argument("--max-width", type=int, help="Redimensiona si excede este ancho (mantiene aspecto)")
    parser.add_argument("--max-height", type=int, help="Redimensiona si excede esta altura (mantiene aspecto)")
    # Deduplicación
    parser.add_argument("--dedupe", action="store_true", help="Elimina duplicados exactos (hash binario)")
    parser.add_argument("--dedupe-perceptual", action="store_true", help="Activa deduplicación perceptual (aHash)")
    parser.add_argument("--dedupe-hamming-threshold", type=int, default=5, help="Umbral distancia Hamming para aHash (recomendado 5-10)")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    base_dir = Path(args.base_dir)
    if not base_dir.exists():
        print(f"ERROR: base-dir no existe: {base_dir}", file=sys.stderr)
        return 1
    canonical_csv = Path(args.canonical_csv)
    if not canonical_csv.exists():
        print(f"ERROR: canonical-csv no existe: {canonical_csv}", file=sys.stderr)
        return 1

    canonical_map = load_canonical(canonical_csv)
    # Métricas previas (antes de modificaciones) si se solicitan
    pre_metrics = {}
    if args.metrics_json:
        pre_metrics = directory_metrics(Path(args.base_dir))

    rename_actions = normalize_images(
        base_dir=base_dir,
        canonical_map=canonical_map,
        apply=args.apply,
        exclude_keywords=args.exclude_keywords,
    )
    all_actions: List[ImageAction] = list(rename_actions)

    if args.convert_webp:
        conv_actions = convert_to_webp(
            rename_actions,
            apply=args.apply,
            quality=args.webp_quality,
            delete_original=args.delete_original,
            max_width=args.max_width,
            max_height=args.max_height,
        )
        all_actions.extend(conv_actions)

    if args.dedupe:
        del_actions = dedupe_images(
            base_dir=base_dir,
            prior_actions=all_actions,
            apply=args.apply,
            perceptual=args.dedupe_perceptual,
            hamming_threshold=args.dedupe_hamming_threshold,
        )
        all_actions.extend(del_actions)

    write_reports(
        all_actions,
        csv_path=Path(args.report_csv) if args.report_csv else None,
        json_path=Path(args.report_json) if args.report_json else None,
    )

    total = len(all_actions)
    applied = sum(1 for a in all_actions if a.applied)
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] Acciones: {total} | Aplicadas: {applied}")
    if not args.apply:
        print("Ejecuta nuevamente con --apply para realizar los cambios.")

    # Métricas post (estado tras aplicar o simulado si dry-run)
    post_metrics = {}
    if args.metrics_json:
        post_metrics = directory_metrics(Path(args.base_dir))
        metrics_payload = {
            "mode": mode,
            "pre": pre_metrics,
            "post": post_metrics,
            "delta_bytes_original": (post_metrics.get("total_original_bytes",0) - pre_metrics.get("total_original_bytes",0)),
            "delta_bytes_webp": (post_metrics.get("total_webp_bytes",0) - pre_metrics.get("total_webp_bytes",0)),
            "potential_savings_drop_originals": post_metrics.get("total_original_bytes",0),
        }
        try:
            with open(args.metrics_json, "w", encoding="utf-8") as mf:
                json.dump(metrics_payload, mf, ensure_ascii=False, indent=2)
        except Exception as e:  # pragma: no cover
            print(f"Error escribiendo métricas: {e}", file=sys.stderr)
    return 0


 # --------------------------- Métricas de directorio ----------------------------

def directory_metrics(base_dir: Path) -> dict:
    """Recorre el árbol y calcula tamaños agregados por tipo de extensión."""
    total_original = 0
    total_webp = 0
    count_original = 0
    count_webp = 0
    for p in base_dir.rglob('*'):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if ext == '.webp':
            total_webp += size
            count_webp += 1
        elif ext in {'.jpg', '.jpeg', '.png'}:
            total_original += size
            count_original += 1
    return {
        "total_original_bytes": total_original,
        "total_webp_bytes": total_webp,
        "count_original": count_original,
        "count_webp": count_webp,
    }

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
