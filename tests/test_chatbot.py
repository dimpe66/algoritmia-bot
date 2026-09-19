"""El asistente conversacional.

Un reconocedor de intenciones por palabras clave es fragil por naturaleza: basta
que alguien lo diga distinto para que falle. Por eso cada intencion se prueba con
varias formas de preguntar lo mismo, y no con la frase exacta con la que se
escribieron las palabras clave.
"""

from pathlib import Path

import pytest

from src.chatbot import (
    INTENTS, Chatbot, attribute_goal, find_attribute, find_category,
    find_filter, find_use_case, normalize,
)
from src.expert_engine import ExpertEngine


ROOT = Path(__file__).resolve().parents[1]

COMPLETA_CON_PROBLEMA = {
    "cpu": "ryzen_7_7700", "motherboard": "msi_b650", "ram": "kingston_16_ddr4",
    "gpu": "gt_1030", "storage": "kingston_nv2_1tb", "psu": "corsair_650w",
    "case": "nzxt_h5_flow", "cooler": "hyper_212",
}
RECIEN_EMPEZADA = {"cpu": "ryzen_7_7700"}


@pytest.fixture
def bot() -> Chatbot:
    """Uno nuevo por prueba: el bot recuerda la intencion del turno anterior."""
    return Chatbot(ExpertEngine(ROOT / "data" / "components.json"))


# --- Etapa 1: normalizacion --------------------------------------------------

@pytest.mark.parametrize("entrada,esperado", [
    ("¿Por qué?", "por que"),
    ("CUÁNTO   sale", "cuanto sale"),
    ("Está bien así...", "esta bien asi"),
    ("", ""),
])
def test_normalize(entrada: str, esperado: str):
    assert normalize(entrada) == esperado


# --- Etapa 3: entidades ------------------------------------------------------

@pytest.mark.parametrize("texto,esperado", [
    ("la placa de video", "gpu"),
    ("esa grafica", "gpu"),
    ("la memoria ram", "ram"),
    ("el procesador", "cpu"),
    ("la placa madre", "motherboard"),
    ("la fuente", "psu"),
    ("el gabinete", "case"),
    ("el disipador", "cooler"),
    ("el disco", "storage"),
    ("algo cualquiera", None),
])
def test_finds_the_category_the_question_is_about(texto: str, esperado):
    assert find_category(normalize(texto)) == esperado


@pytest.mark.parametrize("texto,esperado", [
    ("para jugar", "Gaming"),
    ("para edicion de video", "Edicion de video"),
    ("para programar", "Programacion"),
    ("para modelado 3d", "CAD / modelado 3D"),
    ("nada en particular", None),
])
def test_finds_the_use_case(texto: str, esperado):
    assert find_use_case(normalize(texto)) == esperado


def test_edition_of_video_is_not_read_as_a_graphics_card():
    """'video' solo era demasiado ambiguo: 'edicion de video' activaba GPU."""
    texto = normalize("esta PC sirve para edicion de video?")

    assert find_use_case(texto) == "Edicion de video"
    assert find_category(texto) is None


# --- Etapa 2: intenciones ----------------------------------------------------

@pytest.mark.parametrize("pregunta,esperada", [
    # componentes faltantes
    ("Que componentes me faltan?", "componentes_faltantes"),
    ("que me falta para terminar", "componentes_faltantes"),
    ("la configuracion esta incompleta?", "componentes_faltantes"),
    # proximo paso
    ("Que componente deberia elegir ahora?", "proximo_paso"),
    ("que elijo ahora", "proximo_paso"),
    ("por donde sigo", "proximo_paso"),
    ("cual es el proximo paso", "proximo_paso"),
    # presupuesto
    ("Estoy excediendo el presupuesto?", "estado_presupuesto"),
    ("cuanto sale todo esto", "estado_presupuesto"),
    ("me estoy yendo de plata?", "estado_presupuesto"),
    # validar
    ("La configuracion es valida?", "validar_configuracion"),
    ("esto va a funcionar?", "validar_configuracion"),
    ("hay problemas con lo que arme?", "validar_configuracion"),
    # incompatibilidad
    ("Por que esta RAM no es compatible?", "explicar_incompatibilidad"),
    ("por que no me deja elegir esa fuente", "explicar_incompatibilidad"),
    ("cual es el motivo de la incompatibilidad", "explicar_incompatibilidad"),
    # adecuacion
    ("Esta PC sirve para edicion de video?", "evaluar_adecuacion"),
    ("alcanza para jugar?", "evaluar_adecuacion"),
    ("va a andar bien para programar?", "evaluar_adecuacion"),
    # justificacion
    ("Por que me recomendaste esta GPU?", "justificar_recomendacion"),
    ("por que elegiste ese procesador", "justificar_recomendacion"),
    # recomendacion
    ("Cual es la mejor placa de video?", "recomendar_componente"),
    ("que fuente me conviene", "recomendar_componente"),
    # opciones
    ("que opciones de motherboard tengo", "opciones_disponibles"),
    ("que motherboards me sirven", "opciones_disponibles"),
    # resumen y ayuda
    ("como voy", "resumen"),
    ("hola, que sabes hacer?", "ayuda"),
])
def test_recognises_the_intent(bot: Chatbot, pregunta: str, esperada: str):
    assert bot.interpret(pregunta).intent == esperada, bot.interpret(pregunta).scores


# --- Los tres casos que fallaban antes ---------------------------------------

def test_budget_word_does_not_hijack_a_recommendation_question(bot: Chatbot):
    """Antes ganaba el primer `if` que coincidiera, y 'presupuesto' iba antes."""
    lectura = bot.interpret("Cual es la mejor placa de video que me entra en el presupuesto?")

    assert lectura.intent == "recomendar_componente"
    assert lectura.slots["categoria"] == "gpu"
    assert lectura.scores["recomendar_componente"] > lectura.scores["estado_presupuesto"]


def test_a_question_about_the_ram_answers_about_the_ram(bot: Chatbot):
    respuesta = bot.reply("Por que esta RAM no es compatible?", COMPLETA_CON_PROBLEMA, "Gaming", 900, 1500)

    assert "DDR4" in respuesta and "DDR5" in respuesta
    assert "socket" not in respuesta.lower(), "antes contestaba sobre el CPU"


def test_asking_about_another_use_case_evaluates_that_one(bot: Chatbot):
    """El uso de la pregunta gana sobre el del desplegable."""
    respuesta = bot.reply("Esta PC sirve para edicion de video?", COMPLETA_CON_PROBLEMA, "Gaming", 900, 1500)

    assert "Edicion de video" in respuesta
    assert "32 GB" in respuesta, "deberia exigir la RAM de edicion, no la de gaming"


# --- Respuestas --------------------------------------------------------------

def test_lists_what_is_missing(bot: Chatbot):
    respuesta = bot.reply("que me falta?", RECIEN_EMPEZADA, "Gaming", 900, 1500)

    assert "Motherboard" in respuesta
    assert "7" in respuesta


def test_recommends_within_the_remaining_budget(bot: Chatbot):
    respuesta = bot.reply("cual es la mejor placa de video?", RECIEN_EMPEZADA, "Gaming", 0, 700)

    assert "GPU" in respuesta
    precios = [int(parte.split("$")[1].split(" ")[0]) for parte in respuesta.split("—") if "$" in parte]
    assert precios and max(precios) <= 700


def test_explains_the_dead_end_naming_the_blocker(bot: Chatbot):
    """Con CPU AM5 y RAM DDR4 no queda ninguna motherboard posible."""
    respuesta = bot.reply("que motherboards me sirven?", COMPLETA_CON_PROBLEMA, "Gaming", 900, 1500)

    assert "Ninguna" in respuesta
    assert "Ryzen 7 7700" in respuesta or "Fury Beast" in respuesta


def test_justification_does_not_sell_a_weak_part_as_a_virtue(bot: Chatbot):
    """La GT 1030 no rinde para gaming: eso va como reparo, no como razon."""
    respuesta = bot.reply("por que me recomendaste esa gpu?", COMPLETA_CON_PROBLEMA, "Gaming", 900, 1500)

    assert "GT 1030" in respuesta
    assert "se queda corta" in respuesta


def test_unknown_questions_offer_what_it_can_do(bot: Chatbot):
    respuesta = bot.reply("cual es la capital de francia", RECIEN_EMPEZADA, "Gaming", 900, 1500)

    assert "Puedo responder" in respuesta


def test_empty_message_does_not_crash(bot: Chatbot):
    assert bot.reply("", RECIEN_EMPEZADA, "Gaming", 900, 1500)


# --- Integridad del catalogo de intenciones ----------------------------------

def test_every_intent_has_a_handler(bot: Chatbot):
    for intent in INTENTS:
        assert hasattr(bot, f"_answer_{intent.name}"), intent.name


def test_every_intent_is_documented():
    for intent in INTENTS:
        assert intent.description, intent.name
        assert intent.keywords, intent.name


# --- Entidades nuevas: atributo, componente, filtro --------------------------

@pytest.mark.parametrize("texto,esperado", [
    ("que socket usa", "socket"),
    ("cuanto consume", "tdp"),
    ("cuanta vram tiene", "vram_gb"),
    ("cuanto cuesta", "price"),
    ("cuantos nucleos", "cores"),
    ("nada de eso", None),
])
def test_finds_the_attribute(texto: str, esperado):
    assert find_attribute(normalize(texto)) == esperado


def test_vram_is_not_read_as_the_ram_category():
    """Por subcadena, 'vram' activaba la categoria RAM."""
    texto = normalize("cuanta vram tiene la RX 7900 XT?")

    assert find_attribute(texto) == "vram_gb"
    assert find_category(texto) is None


@pytest.mark.parametrize("texto,esperado", [
    ("las GPUs de menos de 300", ("<=", 300, "precio")),
    ("fuentes de mas de 700 w", (">=", 700, "w")),
    ("coolers de menos de 100 mm", ("<=", 100, "mm")),
    ("memorias de al menos 32 gb", (">=", 32, "gb")),
    ("una placa cualquiera", None),
])
def test_finds_the_numeric_filter(texto: str, esperado):
    assert find_filter(normalize(texto)) == esperado


def test_plurals_still_match_the_category():
    """Exigir la palabra exacta dejaba afuera justo como se pregunta en plural."""
    for texto in ("las gpus", "las fuentes", "los coolers", "las memorias"):
        assert find_category(normalize(texto)) is not None, texto


@pytest.mark.parametrize("pregunta,esperado", [
    ("que socket usa el Ryzen 9 7900X?", ("cpu", "ryzen_9_7900x")),
    ("cuanto consume la RTX 4090?", ("gpu", "rtx_4090")),
    ("la Fury Beast 16GB DDR5", ("ram", "kingston_16_ddr5")),
])
def test_resolves_a_component_by_name(bot: Chatbot, pregunta: str, esperado):
    assert bot.find_component(normalize(pregunta)) == esperado


def test_a_bare_number_does_not_identify_a_component(bot: Chatbot):
    """'menos de 300' matcheaba el gabinete Q300L; '100 mm', el i3-12100F."""
    assert bot.find_component(normalize("mostrame las gpus de menos de 300")) is None
    assert bot.find_component(normalize("coolers de menos de 100 mm")) is None


# --- Consultas Prolog generadas ---------------------------------------------

@pytest.mark.parametrize("categoria,identificador,atributo,esperado", [
    ("cpu", "ryzen_9_7900x", "socket", "cpu('ryzen_9_7900x', _, _, Valor, _, _, _, _, _)"),
    ("gpu", "rtx_4090", "tdp", "gpu('rtx_4090', _, _, _, Valor, _, _)"),
    ("psu", "seasonic_750w", "wattage", "psu('seasonic_750w', _, _, Valor, _, _)"),
    ("storage", "samsung_980_2tb", "capacity_gb", "storage_capacidad('samsung_980_2tb', Valor)"),
    ("cpu", "i9_13900k", "productivity_score", "cpu_scores('i9_13900k', _, Valor)"),
])
def test_builds_the_prolog_goal_for_an_attribute(categoria, identificador, atributo, esperado):
    assert attribute_goal(categoria, identificador, atributo) == esperado


def test_unknown_attribute_yields_no_goal():
    assert attribute_goal("cpu", "ryzen_7_7700", "color") == ""


# --- Intenciones nuevas ------------------------------------------------------

@pytest.mark.parametrize("pregunta,esperada", [
    ("que socket usa el Ryzen 9 7900X?", "consultar_atributo"),
    ("cuanto consume la RTX 4090?", "consultar_atributo"),
    ("cuanto cuesta el i9-13900K?", "consultar_atributo"),
    ("mostrame las GPUs de menos de 300", "buscar_con_filtro"),
    ("que fuentes hay de mas de 700 w?", "buscar_con_filtro"),
    ("que conviene mas, la RTX 4060 o la RX 7600?", "comparar_componentes"),
])
def test_recognises_the_new_intents(bot: Chatbot, pregunta: str, esperada: str):
    assert bot.interpret(pregunta).intent == esperada, bot.interpret(pregunta).scores


def test_asking_the_price_of_a_named_part_is_not_a_budget_question(bot: Chatbot):
    """'cuanto cuesta' esta en las dos intenciones; la entidad desempata."""
    lectura = bot.interpret("cuanto cuesta el i9-13900K?")

    assert lectura.intent == "consultar_atributo"
    assert lectura.slots["componente"] == "i9_13900k"


def test_answers_an_attribute_question_with_the_value_and_the_query(bot: Chatbot):
    respuesta = bot.reply("que socket usa el Ryzen 9 7900X?", {}, "Gaming", 900, 1500)

    assert "AM5" in respuesta
    assert "cpu('ryzen_9_7900x'" in respuesta


def test_filters_a_category_by_a_threshold(bot: Chatbot):
    respuesta = bot.reply("mostrame las GPUs de menos de 300", {}, "Gaming", 900, 1500)

    assert "GT 1030" in respuesta
    assert "RTX 4090" not in respuesta


def test_compares_two_components_in_a_table(bot: Chatbot):
    respuesta = bot.reply("que conviene mas, la RTX 4060 o la RX 7600?", {}, "Gaming", 900, 1500)

    assert "RTX 4060" in respuesta and "RX 7600" in respuesta
    assert respuesta.count("|") > 8, "deberia ser una tabla"


def test_refuses_to_compare_across_categories(bot: Chatbot):
    respuesta = bot.reply("comparar la RTX 4060 con el Ryzen 9 7900X", {}, "Gaming", 900, 1500)

    assert "categorias distintas" in respuesta


# --- Seguimiento -------------------------------------------------------------

def test_a_follow_up_inherits_the_previous_intent(bot: Chatbot):
    """'¿y el cooler?' no trae verbo: hereda la intencion y cambia la entidad."""
    completa = {
        "cpu": "ryzen_7_7700", "motherboard": "msi_b650", "ram": "kingston_16_ddr4",
        "gpu": "gt_1030", "storage": "kingston_nv2_1tb", "psu": "corsair_650w",
        "case": "nzxt_h5_flow", "cooler": "hyper_212",
    }
    bot.reply("por que esta RAM no es compatible?", completa, "Gaming", 900, 1500)

    lectura = bot.interpret("y el cooler?")

    assert lectura.intent == "explicar_incompatibilidad"
    assert lectura.slots["categoria"] == "cooler"


def test_memory_can_be_cleared(bot: Chatbot):
    bot.interpret("por que esta RAM no es compatible?")
    bot.reset_memory()

    assert bot.interpret("y el cooler?").intent == "ayuda"
