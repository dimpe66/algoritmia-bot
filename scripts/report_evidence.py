"""Datos estructurados de verificación utilizados por el informe técnico."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
import json
import platform
import re
from xml.etree import ElementTree

from src.expert_engine import CATEGORIES


def report_evidence(folder, engine, prolog_version):
    xml_path = folder / 'resultados_pruebas.xml'
    if not xml_path.exists():
        raise RuntimeError('Falta docs/resultados_pruebas.xml. Ejecutar pytest con --junitxml=docs/resultados_pruebas.xml.')
    root = ElementTree.parse(xml_path).getroot()
    suites = [root] if root.tag == 'testsuite' else root.findall('testsuite')
    cases = list(root.iter('testcase'))
    totals = {key:sum(int(s.get(key,'0')) for s in suites) for key in ('tests','errors','failures','skipped')}
    totals['passed'] = totals['tests'] - totals['errors'] - totals['failures'] - totals['skipped']
    totals['duration_seconds'] = round(sum(float(s.get('time','0')) for s in suites),2)
    totals['timestamp'] = suites[0].get('timestamp')
    full = [case for case in cases if case.get('name') == 'test_pruned_search_matches_brute_force_at_full_scale']
    totals['full_catalog_comparison'] = bool(full) and all(
        all(case.find(tag) is None for tag in ('failure','error','skipped')) for case in full
    )
    if len(cases) != totals['tests']:
        raise RuntimeError('El total declarado de pruebas no coincide con los casos del XML.')
    if totals['failures'] or totals['errors'] or totals['skipped'] or not totals['full_catalog_comparison']:
        raise RuntimeError('El informe requiere una suite completa aprobada, sin omisiones y con la comparación exhaustiva del catálogo.')
    counts = Counter(case.get('classname','').replace('.','/')+'.py' for case in cases)
    totals['files'] = dict(sorted(counts.items()))
    coverage = json.loads((folder/'catalog_coverage.json').read_text(encoding='utf8'))
    expected = {(cat,item['id']) for cat in CATEGORIES for item in engine.components[cat]}
    observed = {(row['category'],row['component_id']) for row in coverage['examples']}
    if expected != observed or coverage['covered'] != len(expected) or coverage['uncovered'] or coverage['missing_categories']:
        raise RuntimeError('La cobertura del catálogo no coincide con los componentes actuales. Ejecutar scripts/check_catalog.py.')
    for row in coverage['examples']:
        build = row['build']
        if engine.missing_categories(build) or build.get(row['category']) != row['component_id'] or not engine.is_compatible(build):
            raise RuntimeError('Armado testigo inválido para '+row['component_id'])
    captures = json.loads((folder/'capturas_informe.json').read_text(encoding='utf8'))
    for image in captures['images']:
        if not (folder/'assets'/image).exists():
            raise FileNotFoundError('Falta la captura del informe: '+image)
    three_source = (folder.parent/'web/vendor/three.module.js').read_text(encoding='utf8')
    revision = re.search(r"REVISION\s*=\s*['\"]([^'\"]+)",three_source).group(1)
    environment = {
        'Sistema operativo':platform.system()+' '+platform.release(),
        'Python':platform.python_version(),
        'SWI-Prolog':prolog_version,
        **{name:version(package) for name,package in [('PySwip','pyswip'),('Gradio','gradio'),('ReportLab','reportlab'),('Pytest','pytest'),('Playwright','playwright')]},
        'Three.js':'r'+revision+' (distribución local)',
    }
    evidence = dict(generated_at=datetime.now(timezone(timedelta(hours=-3))).isoformat(),
                    environment=environment, tests=totals, catalog=coverage,
                    captures=captures)
    (folder/'verificacion_informe.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return evidence
