"""El asistente conversacional.

Un reconocedor de intenciones por palabras clave es fragil por naturaleza: basta
que alguien lo diga distinto para que falle. Por eso cada intencion se prueba con
varias formas de preguntar lo mismo, y no con la frase exacta con la que se
escribieron las palabras clave.
"""

from pathlib import Path

import pytest

from src.chatbot import INTENTS, Chatbot, find_category, find_use_case, normalize
from src.expert_engine import ExpertEngine


ROOT = Path(__file__).resolve().parents[1]

COMPLETA_CON_PROBLEMA = {
    "cpu": "ryzen_7_7700", "motherboard": "msi_b650", "ram": "kingston_16_ddr4",
    "gpu": "gt_1030", "storage": "kingston_nv2_1tb", "psu": "corsair_650w",
    "case": "nzxt_h5_flow", "cooler": "hyper_212",
}
RECIEN_EMPEZADA = {"cpu": "ryzen_7_7700"}


@pytest.fixture(scope="module")
def bot() -> Chatbot:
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
