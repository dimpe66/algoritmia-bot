from pathlib import Path

import pytest

from scripts.check_catalog import find_complete_build
from src.expert_engine import CATEGORIES, ExpertEngine

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ExpertEngine(ROOT / 'data/components.json')
COMPONENTS = [(cat, item) for cat in CATEGORIES for item in CATALOG.components[cat]]


@pytest.mark.parametrize('category,item', COMPONENTS, ids=[item['id'] for _,item in COMPONENTS])
def test_every_catalog_component_can_belong_to_a_complete_pc(category,item):
    selection, cost = find_complete_build(CATALOG, category, item)
    assert selection is not None, f"No hay armado completo para {category}: {item['model']}"
    assert set(selection) == set(CATEGORIES)
    assert all(CATALOG.by_id(cat, selection[cat]) for cat in CATEGORIES)
    assert selection[category] == item['id']
    assert cost == CATALOG.total_cost(selection)
    assert CATALOG.is_compatible(selection)
