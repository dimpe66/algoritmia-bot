from pathlib import Path

from src.expert_engine import ExpertEngine


ROOT = Path(__file__).resolve().parents[1]


def engine() -> ExpertEngine:
    return ExpertEngine(ROOT / "data" / "components.json")


# --- Caso 2 del informe: socket incompatible --------------------------------

def test_detects_socket_incompatibility():
    selection = {"cpu": "ryzen_7_7700", "motherboard": "gigabyte_b760m"}

    checks = engine().compatibility_checks(selection)

    assert checks
    assert not all(check.ok for check in checks)


def test_recommends_compatible_gaming_build():
    selection, message = engine().recommend_build("Gaming", 1500)

    assert selection, message
    assert engine().is_compatible(selection)
    assert engine().total_cost(selection) <= 1500


def test_assistant_reports_missing_components():
    reply = engine().assistant_reply("Que componentes faltan?", {"cpu": "ryzen_5_5600"}, "Uso general", 0, 800)

    assert "Motherboard" in reply


# --- Caso 4 del informe: compatible pero no adecuada ------------------------

def test_adequacy_is_not_reported_as_incompatibility():
    """Una GT 1030 es compatible; simplemente no rinde para gaming.

    Los dos niveles se informan distinto porque en el informe son cosas distintas.
    """
    checks = engine().adequacy({"cpu": "ryzen_5_5600"}, "Gaming")

    assert checks
    assert all(check.kind == "adecuacion" for check in checks)
    assert not any("Incompatible" in check.message for check in checks)
    assert any(check.message.startswith("Poco adecuado") for check in checks)


def test_compatibility_checks_are_tagged_as_such():
    checks = engine().compatibility_checks({"cpu": "ryzen_7_7700", "motherboard": "msi_b650"})

    assert all(check.kind == "compatibilidad" for check in checks)


# --- La UI no se puede quedar sin opciones por una incompatibilidad ajena ----

def test_options_survive_an_unrelated_incompatibility():
    incompatible_pair = {"cpu": "ryzen_7_7700", "motherboard": "gigabyte_b760m"}

    options = engine().compatible_options("ram", incompatible_pair)

    assert options, "el par CPU/motherboard es invalido, pero la RAM DDR4 sigue siendo elegible"


def test_options_still_respect_the_relevant_rule():
    ddr5_board = {"motherboard": "msi_b650"}

    options = engine().compatible_options("ram", ddr5_board)

    assert options
    assert all(item["ram_type"] == "DDR5" for item in options)


# --- Caso 3 del informe: fuente insuficiente --------------------------------

def test_psu_is_validated_even_without_a_dedicated_gpu():
    weak_psu = {"cpu": "i7_13700", "psu": "evga_500w"}

    checks = engine().compatibility_checks(weak_psu)

    assert checks, "sin GPU la fuente igual tiene que validarse contra el consumo del CPU"


def test_psu_wattage_accounts_for_the_cpu():
    """La formula toma CPU + GPU; con un CPU de 125 W el margen cambia."""
    subject = engine()

    with_i7 = subject.required_wattage({"cpu": "i7_13700", "gpu": "rtx_4070_super"})
    with_i5 = subject.required_wattage({"cpu": "i5_12400f", "gpu": "rtx_4070_super"})

    assert with_i7 > with_i5
    assert with_i7 == 510
