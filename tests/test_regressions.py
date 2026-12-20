from pathlib import Path

import pytest

from src.expert_engine import CATEGORIES, ExpertEngine
from src.formal_models import SocketTuringMachine, run_complexity_experiment
from src.prolog_bridge import PrologBridge

ROOT = Path(__file__).resolve().parents[1]


def engine():
    return ExpertEngine(ROOT / 'data/components.json')


@pytest.mark.parametrize('category', CATEGORIES)
def test_empty_required_category_never_produces_a_partial_recommendation(category):
    subject = engine()
    subject.components[category] = []
    subject.reindex()
    selection, message = subject.recommend_build('Gaming', 1500)
    assert selection == {}
    assert 'catálogo' in message
    assert subject.search_configurations(subject.components, 1500)['completas'] == 0


def test_failed_prolog_query_switches_to_visible_python_fallback():
    class BrokenBridge:
        available = True
        error = ''

        def query(self, _goal):
            raise RuntimeError('interpreter stopped')

    subject = engine()
    bridge = BrokenBridge()
    subject.attach_bridge(bridge)
    assert subject.is_compatible({'cpu':'ryzen_7_7700', 'motherboard':'msi_b650'})
    assert subject.reasoner == 'Python'
    assert not subject.prolog_available
    assert 'interpreter stopped' in bridge.error


def test_experiment_compares_the_objective_and_supports_unlimited_budget():
    subject = engine()
    results = run_complexity_experiment(subject, 'Gaming', 0, 2)
    for row in results:
        assert row['mismo_resultado'] == 'si'
        assert row['objetivo_con_poda'] == row['objetivo_sin_poda']
    assert results[-1]['validas'] > 0


def test_feasible_negative_objective_is_still_a_recommendation(monkeypatch):
    subject = engine()
    subject.components = {c: items[:2] for c,items in subject.components.items()}
    subject.reindex()
    monkeypatch.setattr(subject, 'objective', lambda selection, use: -1000.)
    pruned, _ = subject.recommend_build('Gaming', 1500)
    brute, _ = subject.brute_force_build('Gaming', 1500)
    assert pruned and brute
    assert not subject.missing_categories(pruned)


@pytest.mark.parametrize('word', ['a_b#a_b', 'a##a', 'a·#a·'])
def test_turing_rejects_reserved_symbols_and_extra_separators(word):
    accepted, trace = SocketTuringMachine().run(word)
    assert not accepted
    assert 'inválida' in trace[0]


def test_real_prolog_returns_multiple_solutions_and_false(tmp_path):
    subject = engine()
    bridge = PrologBridge(subject, ROOT/'prolog/knowledge_base.pl', tmp_path/'facts.pl')
    if not bridge.connect():
        pytest.skip(bridge.error)
    answers = bridge.query("compatible_cpu_mb('ryzen_7_7700', MB)")
    assert {'MB':'msi_b650'} in answers
    assert len(answers) > 1
    assert bridge.query("compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m')") == []
