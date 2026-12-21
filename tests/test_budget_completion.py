"""Cota de costo minimo para completar una PC.

En el modo experto se puede elegir pieza por pieza. Sin esta cota, el sistema
dejaba gastar casi todo el presupuesto en las primeras piezas y recien avisaba
cuando ya no habia forma de completar la PC dentro del tope.

La cota es la misma idea que la poda por costo de la busqueda: lo ya gastado
mas, por cada categoria que falta, la pieza mas barata compatible con lo
elegido. Nunca sobreestima el costo real, asi que no marca como imposible algo
que si se puede completar.
"""
from itertools import product
from pathlib import Path
import random

import pytest

from src.expert_engine import CATEGORIES, ExpertEngine

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def engine():
    return ExpertEngine(ROOT / "data/components.json")


def by_model(engine, category, text):
    return next(item["id"] for item in engine.components[category] if text in item["model"])


def blank():
    return {category: None for category in CATEGORIES}


def cheapest_real_completion(engine, selection):
    """Fuerza bruta: la PC completa compatible mas barata que extiende la seleccion."""
    missing = [c for c in CATEGORIES if not selection.get(c)]
    best = None
    for combo in product(*(engine.components[c] for c in missing)):
        candidate = dict(selection)
        for category, item in zip(missing, combo):
            candidate[category] = item["id"]
        if engine.is_compatible(candidate, use_prolog=False):
            cost = engine.total_cost(candidate)
            best = cost if best is None else min(best, cost)
    return best


def test_reported_case_cannot_be_completed_within_budget(engine):
    # Gaming, tope USD 1.500: i9-13900K ($530) + RTX 4070 Ti Super ($790) = $1.320.
    # Ninguna PC compatible con esas dos piezas cuesta menos de $1.744.
    selection = blank()
    selection["cpu"] = by_model(engine, "cpu", "13900K")
    selection["gpu"] = by_model(engine, "gpu", "4070 Ti")
    assert engine.total_cost(selection) == 1320
    assert engine.min_completion_cost(selection) > 1500
    assert engine.completion_shortfall(selection, 1500) > 0


def test_dead_end_by_compatibility_is_detected(engine):
    # i9-13900K + RTX 4090 requieren 940 W y la fuente mas potente da 850 W:
    # la PC no se puede terminar, cueste lo que cueste.
    selection = blank()
    selection["cpu"] = by_model(engine, "cpu", "13900K")
    selection["gpu"] = by_model(engine, "gpu", "4090")
    assert engine.min_completion_cost(selection) is None
    assert engine.blocked_category(selection) == "psu"
    assert cheapest_real_completion(engine, selection) is None


def test_completable_selection_has_no_blocked_category(engine):
    selection = blank()
    selection["cpu"] = by_model(engine, "cpu", "Ryzen 7 7700")
    assert engine.blocked_category(selection) is None


def test_empty_selection_bound_is_sum_of_cheapest_per_category(engine):
    expected = sum(min(item["price"] for item in engine.components[c]) for c in CATEGORIES)
    assert engine.min_completion_cost(blank()) == expected


def test_complete_selection_bound_is_its_total(engine):
    selection = {c: min(engine.components[c], key=lambda i: i["price"])["id"] for c in CATEGORIES}
    assert engine.min_completion_cost(selection) == engine.total_cost(selection)


def test_no_shortfall_without_budget_cap(engine):
    selection = blank()
    selection["gpu"] = by_model(engine, "gpu", "4090")
    assert engine.completion_shortfall(selection, 0) == 0


def test_affordable_partial_selection_has_no_shortfall(engine):
    selection = blank()
    selection["cpu"] = by_model(engine, "cpu", "Ryzen 7 7700")
    assert engine.completion_shortfall(selection, 1500) == 0


@pytest.mark.parametrize("seed", range(8))
def test_bound_never_exceeds_the_real_cheapest_completion(engine, seed):
    # Con dos categorias libres la fuerza bruta es barata y sirve de referencia.
    rng = random.Random(seed)
    for _ in range(40):
        selection = {c: rng.choice(engine.components[c])["id"] for c in CATEGORIES}
        for category in rng.sample(CATEGORIES, 2):
            selection[category] = None
        real = cheapest_real_completion(engine, selection)
        bound = engine.min_completion_cost(selection)
        if real is not None:
            assert bound is not None and bound <= real
