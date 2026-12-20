"""Comprueba que cada pieza del catálogo tenga un armado completo compatible.

No impone presupuesto ni adecuación al uso: mide cobertura de compatibilidad.
Guarda un armado testigo por pieza y lo contrasta con SWI-Prolog.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.expert_engine import CATEGORIES, ExpertEngine
from src.prolog_bridge import PrologBridge


class FoundBuild(Exception):
    def __init__(self, selection, cost):
        self.selection = selection
        self.cost = cost


def find_complete_build(engine, category, component):
    """Reutiliza la búsqueda del motor; alcanza con su primera solución."""
    pools = {**engine.components, category: [component]}

    def found(selection, cost):
        raise FoundBuild(selection, cost)

    try:
        engine.search_configurations(pools, max_budget=0, on_complete=found)
    except FoundBuild as result:
        return result.selection, result.cost
    return None, None


def catalog_coverage(engine):
    rows = []
    for category in CATEGORIES:
        for item in engine.components[category]:
            selection, cost = find_complete_build(engine, category, item)
            rows.append(dict(category=category, component_id=item['id'], model=item['model'],
                             build=selection, total_usd=cost))
    return rows


def main():
    engine = ExpertEngine(ROOT / 'data/components.json')
    rows = catalog_coverage(engine)
    missing_categories = [cat for cat in CATEGORIES if not engine.components.get(cat)]
    uncovered = [row for row in rows if not row['build']]
    with tempfile.TemporaryDirectory(prefix='catalog-prolog-') as folder:
        bridge = PrologBridge(engine, ROOT / 'prolog/knowledge_base.pl', Path(folder) / 'facts.pl')
        if not bridge.connect():
            raise RuntimeError('No se pudo verificar el catálogo con SWI-Prolog: ' + bridge.error)
        engine.attach_bridge(bridge)
        for row in rows:
            if row['build']:
                checks = engine.compatibility_checks(row['build'])
                if not engine.prolog_available:
                    raise RuntimeError('La verificación Prolog falló: ' + bridge.error)
                if not all(check.ok for check in checks):
                    raise AssertionError('Python y Prolog difieren para ' + row['component_id'])
    report = dict(components=len(rows), covered=len(rows)-len(uncovered),
                  missing_categories=missing_categories, uncovered=uncovered,
                  budget_limit=None, verified_with='Python y SWI-Prolog', examples=rows)
    output = ROOT / 'docs/catalog_coverage.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(f"Catálogo: {report['covered']}/{report['components']} componentes con al menos un armado completo compatible. Verificado con Python y SWI-Prolog, sin tope de presupuesto.")
    for category in CATEGORIES:
        group = [row for row in rows if row['category']==category]
        print(f"  {category}: {sum(bool(row['build']) for row in group)}/{len(group)}")
    if uncovered or missing_categories:
        raise SystemExit('Hay componentes o categorías sin cobertura. Ver docs/catalog_coverage.json.')
    print('Armados testigo: docs/catalog_coverage.json (sus costos no representan mínimos).')


if __name__ == '__main__':
    main()
