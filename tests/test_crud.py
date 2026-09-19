"""Alta, edicion y baja de componentes.

El motivo de estas pruebas: hasta que se agrego el esquema, `upsert_component`
solo exigia id y model. Un componente guardado desde la interfaz sin `socket` o
sin `brand` hacia estallar con KeyError la validacion de compatibilidad, la
exportacion a Prolog y la busqueda de configuraciones. El catalogo es editable
por el usuario, asi que validarlo es parte del sistema, no un lujo.
"""

import json
import shutil
from pathlib import Path

import pytest

from src.expert_engine import CATEGORIES, COMPONENT_SCHEMA, ExpertEngine
from src.prolog_bridge import export_facts


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def engine(tmp_path: Path) -> ExpertEngine:
    """Motor sobre una copia del catalogo: las pruebas escriben en disco."""
    destino = tmp_path / "components.json"
    shutil.copy(ROOT / "data" / "components.json", destino)
    return ExpertEngine(destino)


def cpu_valido(**overrides) -> dict:
    base = {
        "id": "cpu_de_prueba", "brand": "AMD", "model": "Ryzen de prueba", "price": "200",
        "socket": "AM5", "cores": "8", "threads": "16", "tdp": "65", "score": "150",
        "gaming_score": "140", "productivity_score": "155", "integrated_gpu": "si",
    }
    base.update(overrides)
    return base


# --- el esquema describe el catalogo real ----------------------------------

def test_schema_matches_the_dataset(engine: ExpertEngine):
    for category in CATEGORIES:
        del_esquema = {field for field, *_ in COMPONENT_SCHEMA[category]}
        del_dato = set(engine.components[category][0].keys())

        assert del_esquema == del_dato, category


# --- validacion del formulario ----------------------------------------------

def test_rejects_a_component_with_missing_fields(engine: ExpertEngine):
    component, errors = engine.parse_component("cpu", {"id": "trucho", "model": "CPU Trucho"})

    assert component is None
    assert len(errors) >= 8
    assert any("Socket" in error for error in errors)


def test_rejects_text_where_a_number_is_expected(engine: ExpertEngine):
    component, errors = engine.parse_component("cpu", cpu_valido(tdp="sesenta y cinco"))

    assert component is None
    assert any("TDP" in error and "entero" in error for error in errors)


def test_rejects_negative_numbers(engine: ExpertEngine):
    component, errors = engine.parse_component("cpu", cpu_valido(price="-50"))

    assert component is None
    assert any("negativo" in error for error in errors)


def test_rejects_an_id_that_is_not_a_clean_prolog_atom(engine: ExpertEngine):
    component, errors = engine.parse_component("cpu", cpu_valido(id="CPU Trucho!"))

    assert component is None
    assert any("ID" in error for error in errors)


def test_parses_lists_from_comma_separated_text(engine: ExpertEngine):
    raw = {
        "id": "gabinete_prueba", "brand": "Marca", "model": "Gabinete de prueba", "price": "80",
        "supported_motherboards": "ATX, mATX , ITX", "max_gpu_length_mm": "350",
        "max_cooler_height_mm": "160", "psu_form_factors": "ATX",
    }

    component, errors = engine.parse_component("case", raw)

    assert not errors
    assert component["supported_motherboards"] == ["ATX", "mATX", "ITX"]
    assert component["psu_form_factors"] == ["ATX"]


@pytest.mark.parametrize("texto,esperado", [("si", True), ("SI", True), ("true", True), ("1", True),
                                            ("no", False), ("false", False), ("0", False)])
def test_parses_booleans(engine: ExpertEngine, texto: str, esperado: bool):
    component, errors = engine.parse_component("cpu", cpu_valido(integrated_gpu=texto))

    assert not errors
    assert component["integrated_gpu"] is esperado


def test_types_are_real_numbers_not_strings(engine: ExpertEngine):
    component, _ = engine.parse_component("cpu", cpu_valido())

    assert isinstance(component["price"], int)
    assert isinstance(component["cores"], int)


# --- el bug original ---------------------------------------------------------

def test_incomplete_component_can_no_longer_be_saved(engine: ExpertEngine):
    ok, message = engine.upsert_component("cpu", {"id": "trucho", "model": "CPU Trucho"})

    assert not ok
    assert engine.by_id("cpu", "trucho") is None
    assert "Falta" in message


def test_a_saved_component_does_not_break_the_rest_of_the_system(engine: ExpertEngine, tmp_path: Path):
    """Regresion: antes, guardar y despues usar el componente reventaba con KeyError."""
    component, errors = engine.parse_component("cpu", cpu_valido())
    assert not errors
    ok, _ = engine.upsert_component("cpu", component)
    assert ok

    seleccion = {"cpu": "cpu_de_prueba", "motherboard": "msi_b650"}
    checks = engine.compatibility_checks(seleccion)
    assert checks and all(check.ok for check in checks)

    export_facts(engine, tmp_path / "hechos.pl")

    build, _ = engine.recommend_build("Gaming", 1500)
    assert build


# --- alta, edicion y baja ----------------------------------------------------

def test_saving_twice_updates_instead_of_duplicating(engine: ExpertEngine):
    component, _ = engine.parse_component("cpu", cpu_valido())
    engine.upsert_component("cpu", component)
    antes = len(engine.components["cpu"])

    modificado, _ = engine.parse_component("cpu", cpu_valido(price="999"))
    ok, message = engine.upsert_component("cpu", modificado)

    assert ok
    assert "Actualizado" in message
    assert len(engine.components["cpu"]) == antes
    assert engine.by_id("cpu", "cpu_de_prueba")["price"] == 999


def test_changes_survive_on_disk(engine: ExpertEngine):
    component, _ = engine.parse_component("cpu", cpu_valido())
    engine.upsert_component("cpu", component)

    guardado = json.loads(engine.data_path.read_text(encoding="utf-8"))

    assert any(item["id"] == "cpu_de_prueba" for item in guardado["cpu"])


def test_delete_reports_what_happened(engine: ExpertEngine):
    ok, message = engine.delete_component("cpu", "ryzen_7_7700")

    assert ok
    assert engine.by_id("cpu", "ryzen_7_7700") is None
    assert "Quedan" in message


def test_delete_of_a_missing_id_fails_clearly(engine: ExpertEngine):
    ok, message = engine.delete_component("cpu", "no_existe")

    assert not ok
    assert "no_existe" in message


def test_emptying_a_category_warns(engine: ExpertEngine):
    for item in list(engine.components["cooler"]):
        ok, message = engine.delete_component("cooler", item["id"])
        assert ok

    assert engine.components["cooler"] == []
    assert "sin componentes" in message
