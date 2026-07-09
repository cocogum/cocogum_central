#!/usr/bin/env python
"""Genera un resumen agregado a partir de reporte_imagenes.csv (acciones de normalize_images).

Métricas producidas:
 - Totales por tipo de acción (rename/convert/delete) y applied flag.
 - Top N (default 15) municipios con mayor número de acciones.
 - Distribución de razones.
 - Conteo de duplicados exactos vs perceptuales.

Uso:
  python scripts/geo/summarize_image_report.py --csv reporte_imagenes.csv --top 20
"""
from __future__ import annotations
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True, help='Ruta al CSV de reporte de imágenes')
    ap.add_argument('--top', type=int, default=15, help='Número de municipios a listar')
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    p = Path(args.csv)
    if not p.exists():
        print(f'No existe CSV: {p}')
        return 1

    by_kind = Counter()
    by_reason = Counter()
    by_muni = Counter()
    applied_counts = Counter()
    duplicate_exact = 0
    duplicate_perc = 0

    with p.open('r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            kind = row['kind']
            reason = row['reason']
            muni_slug = row['municipality_slug']
            applied = row['applied'] == 'True'
            by_kind[kind] += 1
            by_reason[reason] += 1
            by_muni[muni_slug] += 1
            applied_counts[kind] += int(applied)
            if reason == 'duplicate_exact':
                duplicate_exact += 1
            elif reason == 'duplicate_perceptual':
                duplicate_perc += 1

    print('===== RESUMEN REPORTE IMÁGENES =====')
    print('\nTotales por tipo:')
    for k, v in by_kind.most_common():
        print(f'  {k:8s}: {v:6d} (applied={applied_counts[k]})')

    print('\nRazones:')
    for r, v in by_reason.most_common():
        print(f'  {r:18s}: {v:6d}')

    print(f'\nDuplicados exactos: {duplicate_exact}')
    print(f'Duplicados perceptuales: {duplicate_perc}')

    print(f'\nTop {args.top} municipios por acciones:')
    for muni, cnt in by_muni.most_common(args.top):
        print(f'  {muni:25s} {cnt:6d}')

    total = sum(by_kind.values())
    rename_pct = (by_kind.get('rename',0)/total*100) if total else 0
    print(f'\nPorcentaje acciones de rename: {rename_pct:.2f}% sobre {total} acciones')
    print('\n=====================================')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
