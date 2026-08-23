"""Verifica que el motor Python y la base Prolog digan lo mismo.

El motor Python existe para que la demo funcione en cualquier maquina, pero la
fuente de verdad conceptual del TP es `prolog/knowledge_base.pl`. Si los dos se
separan, el sistema experto deja de serlo. Estas pruebas son las que sostienen
la afirmacion de que son equivalentes.

Se saltean solas si SWI-Prolog o PySwip no estan disponibles.
"""

from itertools import product
from pathlib import Path
from random import Random

import pytest

from src.expert_engine import CATEGORIES, ExpertEngine
from src.prolog_bridge import PrologBridge


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_SIZE = 200


def random_selections(subject: ExpertEngine, seed: int, size: int = SAMPLE_SIZE) -> list[dict[str, str]]:
    """Configuraciones completas al azar, sin construir el producto cartesiano.

    Con 57 componentes el espacio tiene 4.500.000 combinaciones: materializarlo
    para tomar una muestra gastaria cientos de megas para nada.
    """
    rng = Random(seed)
    return [
        {category: rng.choice(subject.components[category])["id"] for category in CATEGORIES}
        for _ in range(size)
    ]


@pytest.fixture(scope="module")
def engine() -> ExpertEngine:
    return ExpertEngine(ROOT / "data" / "components.json")


@pytest.fixture(scope="module")
def bridge(engine: ExpertEngine) -> PrologBridge:
    connection = PrologBridge(
        engine,
        ROOT / "prolog" / "knowledge_base.pl",
        ROOT / "prolog" / "generated_facts.pl",
    )
    if not connection.connect():
        pytest.skip(f"SWI-Prolog / PySwip no disponible: {connection.error}")
    return connection


def test_required_wattage_matches_prolog(engine: ExpertEngine, bridge: PrologBridge):
    for cpu, gpu in product(engine.components["cpu"], engine.components["gpu"]):
        expected = engine.required_wattage({"cpu": cpu["id"], "gpu": gpu["id"]})

        answers = bridge.query(f"potencia_requerida('{cpu['id']}', '{gpu['id']}', W)")

        assert answers, f"Prolog no resolvio potencia_requerida para {cpu['id']} + {gpu['id']}"
        assert answers[0]["W"] == expected, (
            f"{cpu['id']} + {gpu['id']}: Python dice {expected} W y Prolog {answers[0]['W']} W"
        )


def test_full_configuration_verdicts_match(engine: ExpertEngine, bridge: PrologBridge):
    disagreements = []
    for selection in random_selections(engine, seed=0):
        python_says = engine.is_compatible(selection)

        goal = "configuracion_valida({})".format(
            ", ".join(f"'{selection[category]}'" for category in
                      ["cpu", "motherboard", "ram", "gpu", "storage", "psu", "case", "cooler"])
        )
        prolog_says = bool(bridge.query(goal))

        if python_says != prolog_says:
            disagreements.append((selection, python_says, prolog_says))

    assert not disagreements, (
        f"{len(disagreements)} de {SAMPLE_SIZE} configuraciones discrepan. "
        f"Primera: {disagreements[0]}"
    )


def test_prolog_infers_socket_compatibility(bridge: PrologBridge):
    """La inferencia que justifica usar Prolog: la compatibilidad no esta escrita
    en ningun hecho, se deduce de que los sockets unifican."""
    compatible = bridge.query("compatible_cpu_mb('ryzen_7_7700', MB)")
    boards = {answer["MB"] for answer in compatible}

    assert "msi_b650" in boards
    assert "gigabyte_b760m" not in boards

def test_checks_routed_through_prolog_agree_with_python(bridge: PrologBridge):
    """Con el bridge conectado cada regla la decide Prolog, no Python.

    Este es el camino que usa la interfaz. Verifica que enchufar Prolog no cambie
    ningun veredicto, incluyendo las selecciones parciales que aparecen mientras
    el usuario todavia esta configurando.
    """
    subject = ExpertEngine(ROOT / "data" / "components.json")
    assert subject.reasoner == "Python"

    partial_categories = ["cpu", "motherboard", "psu", "case"]
    disagreements = []

    for full in random_selections(subject, seed=1):
        partial = {category: full[category] for category in partial_categories}

        for selection in (full, partial):
            subject.attach_bridge(None)
            python_verdicts = [check.ok for check in subject.compatibility_checks(selection)]

            subject.attach_bridge(bridge)
            assert subject.reasoner == "Prolog"
            prolog_verdicts = [check.ok for check in subject.compatibility_checks(selection)]

            if python_verdicts != prolog_verdicts:
                disagreements.append((selection, python_verdicts, prolog_verdicts))

    assert not disagreements, f"{len(disagreements)} discrepancias. Primera: {disagreements[0]}"


def test_every_rule_carries_a_prolog_goal():
    """Cada check de compatibilidad tiene que saber con que meta se decide."""
    subject = ExpertEngine(ROOT / "data" / "components.json")
    complete = {
        "cpu": "ryzen_7_7700", "motherboard": "msi_b650", "ram": "kingston_16_ddr5",
        "gpu": "rtx_4060", "storage": "kingston_nv2_1tb", "psu": "corsair_650w",
        "case": "nzxt_h5_flow", "cooler": "hyper_212",
    }

    checks = subject.compatibility_checks(complete)

    # Son 10 en Python: potencia y conector de la fuente van separados.
    # En Prolog, configuracion_valida/8 las agrupa en compatible_cpu_gpu_psu/3.
    assert len(checks) == 10, "faltan reglas en la validacion de una config completa"
    assert all(check.goal for check in checks)
    assert all(check.goal.endswith(")") for check in checks)


def test_psu_goal_uses_none_for_missing_components(bridge: PrologBridge):
    """Sin CPU ni GPU elegidos, Prolog igual tiene que poder decidir la fuente."""
    subject = ExpertEngine(ROOT / "data" / "components.json", bridge=bridge)

    checks = subject.compatibility_checks({"psu": "evga_500w"})

    assert len(checks) == 1
    assert "none" in checks[0].goal
    assert checks[0].ok, "500 W alcanzan para el consumo base"
