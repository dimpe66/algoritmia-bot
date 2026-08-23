"""La busqueda con poda tiene que dar exactamente el mismo resultado que la
fuerza bruta. Si no, el ahorro de tiempo no vale nada.

Estas pruebas respaldan el capitulo de complejidad del informe: la poda no
cambia el optimo, solo el camino para llegar.

La comparacion se hace sobre un catalogo recortado a 4 componentes por categoria
(65.536 combinaciones) para que el suite siga siendo rapido. La comparacion a
escala completa (4.500.000 combinaciones, ~20 s) corre con:

    RUN_SLOW_TESTS=1 python -m pytest tests/test_search.py
"""

import os
from pathlib import Path

import pytest

from src.expert_engine import CATEGORIES, ExpertEngine


ROOT = Path(__file__).resolve().parents[1]
SLOW = os.environ.get("RUN_SLOW_TESTS", "").lower() in {"1", "true", "si"}


def load_engine(per_category: int | None = None) -> ExpertEngine:
    subject = ExpertEngine(ROOT / "data" / "components.json")
    if per_category is not None:
        for category in CATEGORIES:
            subject.components[category] = subject.components[category][:per_category]
        subject.reindex()
    return subject


@pytest.fixture(scope="module")
def engine() -> ExpertEngine:
    return load_engine()


@pytest.fixture(scope="module")
def small_engine() -> ExpertEngine:
    return load_engine(per_category=4)


def test_dataset_has_the_planned_size(engine: ExpertEngine):
    sizes = {category: len(engine.components[category]) for category in CATEGORIES}

    assert sum(sizes.values()) >= 55, sizes
    assert all(count >= 5 for count in sizes.values()), sizes


def test_dataset_covers_the_cases_the_report_needs(engine: ExpertEngine):
    """El dataset tiene que traer incompatibilidades deliberadas, no solo volumen."""
    sockets = {item["socket"] for item in engine.components["cpu"]}
    ram_types = {item["ram_type"] for item in engine.components["motherboard"]}
    form_factors = {item["form_factor"] for item in engine.components["motherboard"]}
    psu_formats = {item["form_factor"] for item in engine.components["psu"]}
    connectors = {item["power_connector"] for item in engine.components["gpu"]}

    assert len(sockets) >= 4, sockets
    assert {"DDR4", "DDR5"} <= ram_types
    assert {"ATX", "mATX", "ITX"} <= form_factors
    assert {"ATX", "SFX"} <= psu_formats
    assert {"none", "8pin", "12vhpwr"} <= connectors

    # Una motherboard sin NVMe, para que el storage tenga con que chocar.
    assert any("NVMe" not in item["storage_interfaces"] for item in engine.components["motherboard"])
    # Un CPU que ningun cooler chico banca.
    assert any(item["tdp"] >= 250 for item in engine.components["cpu"])


@pytest.mark.parametrize("use_case", ["Gaming", "Edicion de video", "Estudio liviano", "Simulacion"])
@pytest.mark.parametrize("budget", [600, 1200, 2000])
def test_pruned_search_matches_brute_force(small_engine: ExpertEngine, use_case: str, budget: int):
    pruned, _ = small_engine.recommend_build(use_case, budget)
    brute, _ = small_engine.brute_force_build(use_case, budget)

    if not pruned or not brute:
        assert pruned == {} and brute == {}
        return

    assert small_engine.score_config(pruned, use_case) == small_engine.score_config(brute, use_case)
    assert small_engine.total_cost(pruned) <= budget
    assert small_engine.is_compatible(pruned)


@pytest.mark.skipif(not SLOW, reason="comparacion a escala completa; correr con RUN_SLOW_TESTS=1")
def test_pruned_search_matches_brute_force_at_full_scale(engine: ExpertEngine):
    pruned, _ = engine.recommend_build("Gaming", 1200)
    brute, _ = engine.brute_force_build("Gaming", 1200)

    assert engine.score_config(pruned, "Gaming") == engine.score_config(brute, "Gaming")


def test_pruning_explores_far_fewer_nodes(engine: ExpertEngine):
    stats = engine.search_configurations(engine.components, 1200)
    total_combinations = 1
    for category in CATEGORIES:
        total_combinations *= len(engine.components[category])

    # Medido: ~152.000 nodos sobre 4.500.000 combinaciones, un factor de ~29.
    assert stats["nodos"] < total_combinations / 10, (
        f"{stats['nodos']} nodos sobre {total_combinations} combinaciones"
    )
    assert stats["podados_reglas"] > 0
    assert stats["podados_presupuesto"] > 0


def test_adequacy_penalty_matches_the_detailed_checks(engine: ExpertEngine):
    """La version rapida usada en la busqueda no puede desviarse de la que se le
    muestra al usuario."""
    selections = [
        {"cpu": "i3_12100f", "ram": "patriot_8_ddr4", "storage": "crucial_p3_500gb"},
        {"cpu": "i9_13900k", "ram": "gskill_32_ddr5", "storage": "samsung_980_2tb", "gpu": "rtx_4090"},
        {"cpu": "ryzen_5_5600", "gpu": "gt_1030"},
        {},
    ]

    for use_case in ["Gaming", "Edicion de video", "Estudio liviano", "Programacion"]:
        for selection in selections:
            detailed = sum(80 for check in engine.adequacy(selection, use_case) if not check.ok)

            assert engine.adequacy_penalty(selection, use_case) == detailed, (use_case, selection)


def test_budget_pruning_reports_no_build_when_impossible(engine: ExpertEngine):
    selection, message = engine.recommend_build("Gaming", 50)

    assert selection == {}
    assert "No encontre" in message
