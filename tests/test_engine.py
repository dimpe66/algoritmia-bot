from pathlib import Path

from src.expert_engine import ExpertEngine


ROOT = Path(__file__).resolve().parents[1]


def test_detects_socket_incompatibility():
    engine = ExpertEngine(ROOT / "data" / "components.json")
    selection = {
        "cpu": "ryzen_7_7700",
        "motherboard": "gigabyte_b760m",
    }

    checks = engine.compatibility_checks(selection)

    assert checks
    assert not all(check.ok for check in checks)


def test_recommends_compatible_gaming_build():
    engine = ExpertEngine(ROOT / "data" / "components.json")

    selection, message = engine.recommend_build("Gaming", 1500)

    assert selection, message
    assert engine.is_compatible(selection)
    assert engine.total_cost(selection) <= 1500


def test_assistant_reports_missing_components():
    engine = ExpertEngine(ROOT / "data" / "components.json")

    reply = engine.assistant_reply("Que componentes faltan?", {"cpu": "ryzen_5_5600"}, "Uso general", 0, 800)

    assert "Motherboard" in reply
