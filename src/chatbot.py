"""Asistente conversacional del sistema experto.

No usa modelo de lenguaje: la consigna no lo pide y para un dominio chico y
cerrado como este un reconocedor de intenciones es mas apropiado, ademas de
deterministico y testeable.

El pipeline tiene tres etapas bien separadas:

    "¿por que esta RAM no es compatible?"
              |
    1. NORMALIZAR   ->  "por que esta ram no es compatible"
              |
    2. INTENCION    ->  se puntuan TODAS y gana la mejor
              |         (explicar_incompatibilidad, 9 puntos)
    3. ENTIDADES    ->  {"categoria": "ram"}
              |
    4. PROLOG       ->  compatible_mb_ram('msi_b650', 'kingston_16_ddr4')
              |
    5. REDACTAR     ->  la respuesta, citando la consulta que la respalda

La version anterior solo hacia una forma degenerada de la etapa 2: una cadena de
`if` donde ganaba el primero que coincidiera. Por eso "¿cual es la mejor placa de
video que me entra en el presupuesto?" contestaba el estado del presupuesto, y
"¿por que esta RAM no es compatible?" contestaba sobre el CPU.

Sobre autómatas: cada intencion queda descrita por un conjunto de palabras clave,
es decir una expresion regular sobre el vocabulario. Eso es un lenguaje regular y
por lo tanto reconocible por un AFD; el reconocedor se puede formalizar asi en el
informe.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
import re
import unicodedata

from src.expert_engine import CATEGORIES, CATEGORY_LABELS, USE_PROFILES

if TYPE_CHECKING:
    from src.expert_engine import ExpertEngine


# --- Etapa 3: vocabulario de entidades --------------------------------------

# Como nombra la gente a cada categoria. Se busca por subcadena sobre el texto
# normalizado, asi que las formas mas largas tienen que ir primero.
CATEGORY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "gpu": ("placa de video", "placa grafica", "tarjeta grafica", "placa de gpu", "grafica", "gpu", "geforce", "radeon"),
    "motherboard": ("motherboard", "placa madre", "placa base", "mother", "mobo", "board"),
    "cpu": ("procesador", "microprocesador", "micro", "cpu"),
    "ram": ("memoria ram", "memorias", "memoria", "ram"),
    "storage": ("almacenamiento", "disco duro", "disco", "ssd", "nvme", "hdd", "storage"),
    "psu": ("fuente de alimentacion", "fuente", "psu", "alimentacion"),
    "case": ("gabinete", "caja", "torre", "chasis", "case"),
    "cooler": ("refrigeracion", "disipador", "cooler", "ventilador"),
}

# Las claves de USE_PROFILES ya son legibles; esto agrega como se dicen en la calle.
USE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "Gaming": ("gaming", "jugar", "juegos", "gamer"),
    "Edicion de video": ("edicion de video", "editar video", "edicion", "premiere", "render"),
    "CAD / modelado 3D": ("cad", "modelado", "3d", "autocad", "solidworks"),
    "Simulacion": ("simulacion", "simular"),
    "Programacion": ("programacion", "programar", "desarrollo", "codear"),
    "Estudio liviano": ("estudio liviano", "estudiar liviano"),
    "Estudio intensivo": ("estudio intensivo", "estudiar", "estudio", "facultad", "cursada"),
    "Trabajo liviano": ("trabajo liviano", "oficina", "ofimatica"),
    "Trabajo intensivo": ("trabajo intensivo", "trabajo pesado", "trabajar", "trabajo"),
    "Uso general": ("uso general", "general", "todo un poco", "navegar"),
}


# Atributos que se pueden preguntar de un componente. El multiplicador real del
# bot son las entidades, no las intenciones: un solo handler sobre 8 categorias
# y ~15 atributos cubre mas preguntas que diez handlers sueltos.
ATTRIBUTE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "socket": ("que socket", "socket", "zocalo"),
    "tdp": ("cuanto consume", "consumo", "tdp"),
    "price": ("cuanto cuesta", "cuanto sale", "cuanto vale", "precio"),
    "vram_gb": ("cuanta vram", "vram", "memoria de video"),
    "cores": ("nucleos", "cores"),
    "threads": ("hilos", "threads"),
    "ram_type": ("tipo de ram", "que ddr", "ddr"),
    "capacity_gb": ("capacidad", "cuantos gb", "cuanta capacidad"),
    "speed_mhz": ("velocidad", "frecuencia", "mhz"),
    "wattage": ("potencia", "cuantos watts"),
    "form_factor": ("form factor", "formato"),
    "length_mm": ("cuanto mide", "largo", "longitud"),
    "height_mm": ("altura", "cuan alto"),
    "max_tdp": ("cuanto disipa", "tdp maximo"),
    "score": ("score", "puntaje", "rendimiento"),
    "power_connector": ("conector", "que conector"),
    "max_ram_gb": ("ram maxima", "cuanta ram soporta"),
}

# Como se lee cada atributo en una respuesta. Sin esto las respuestas mezclaban
# castellano con los nombres de campo del JSON.
ATTRIBUTE_LABELS: dict[str, str] = {
    "price": "precio", "brand": "marca", "socket": "socket", "cores": "nucleos",
    "threads": "hilos", "tdp": "consumo", "score": "score",
    "gaming_score": "score gaming", "productivity_score": "score de productividad",
    "integrated_gpu": "GPU integrada", "ram_type": "tipo de RAM",
    "max_ram_gb": "RAM maxima", "form_factor": "formato", "pcie": "PCIe",
    "m2_slots": "slots M.2", "storage_interfaces": "interfaces de disco",
    "capacity_gb": "capacidad", "speed_mhz": "velocidad", "modules": "modulos",
    "vram_gb": "VRAM", "length_mm": "largo", "power_connector": "conector",
    "storage_type": "tipo", "interface": "interfaz", "speed_score": "score de velocidad",
    "wattage": "potencia", "certification": "certificacion", "gpu_connectors": "conectores",
    "supported_motherboards": "formatos que acepta", "max_gpu_length_mm": "largo maximo de GPU",
    "max_cooler_height_mm": "altura maxima de cooler", "psu_form_factors": "fuentes que acepta",
    "supported_sockets": "sockets", "max_tdp": "TDP maximo", "height_mm": "altura",
}


def attribute_label(attribute: str) -> str:
    return ATTRIBUTE_LABELS.get(attribute, attribute.replace("_", " "))


# Con que atributo se compara un numero segun la unidad y la categoria.
UNIT_ATTRIBUTE: dict[str, dict[str, str]] = {
    "precio": {category: "price" for category in CATEGORIES},
    "w": {"cpu": "tdp", "gpu": "tdp", "psu": "wattage", "cooler": "max_tdp"},
    "gb": {"ram": "capacity_gb", "storage": "capacity_gb", "gpu": "vram_gb", "motherboard": "max_ram_gb"},
    "mm": {"gpu": "length_mm", "cooler": "height_mm", "case": "max_gpu_length_mm"},
}

# Palabras que aparecen en los nombres de modelo y no sirven para identificar
# un componente concreto ("memoria", "video"...). Sin esto, "la memoria" se
# resolveria a un modelo cualquiera que tenga esa palabra.
SPANS_AMBIGUOS = {
    "de", "la", "el", "los", "las", "un", "una", "que", "para", "con", "por",
    "gb", "ram", "gpu", "cpu", "video", "memoria", "placa", "fuente", "disco",
    "pro", "plus", "mas", "core", "ti", "super",
}

# Orden de los argumentos de cada hecho en generated_facts.pl. Sirve para armar
# consultas Prolog al vuelo: para preguntar el socket de un CPU se genera
# cpu('ryzen_7_7700', _, _, Valor, _, _, _, _, _).
FACT_FIELDS: dict[str, tuple[str, ...]] = {
    "cpu": ("id", "brand", "model", "socket", "cores", "threads", "tdp", "score", "price"),
    "motherboard": ("id", "brand", "model", "socket", "ram_type", "max_ram_gb", "form_factor", "storage_interfaces"),
    "ram": ("id", "brand", "model", "ram_type", "capacity_gb", "price"),
    "gpu": ("id", "model", "vram_gb", "score", "tdp", "length_mm", "power_connector"),
    "storage": ("id", "model", "storage_type", "interface", "price"),
    "psu": ("id", "brand", "model", "wattage", "form_factor", "gpu_connectors"),
    "case": ("id", "brand", "model", "supported_motherboards", "max_gpu_length_mm", "max_cooler_height_mm", "psu_form_factors"),
    "cooler": ("id", "brand", "model", "supported_sockets", "max_tdp", "height_mm"),
}

# Lo que no entra en el hecho principal vive en un hecho auxiliar:
# (categoria, atributo) -> (predicado, aridad, posicion del valor).
AUX_FACTS: dict[tuple[str, str], tuple[str, int, int]] = {
    ("cpu", "gaming_score"): ("cpu_scores", 3, 1),
    ("cpu", "productivity_score"): ("cpu_scores", 3, 2),
    ("storage", "capacity_gb"): ("storage_capacidad", 2, 1),
    ("gpu", "vram_gb"): ("gpu_vram", 2, 1),
}


def attribute_goal(category: str, component_id: str, attribute: str, variable: str = "Valor") -> str:
    """Consulta Prolog para un atributo concreto, generada a partir del esquema."""
    fields = FACT_FIELDS.get(category, ())
    if attribute in fields:
        args = ["_"] * len(fields)
        args[0] = f"'{component_id}'" if component_id else "Id"
        args[fields.index(attribute)] = variable
        return f"{category}({', '.join(args)})"
    auxiliar = AUX_FACTS.get((category, attribute))
    if auxiliar:
        predicado, aridad, posicion = auxiliar
        args = ["_"] * aridad
        args[0] = f"'{component_id}'" if component_id else "Id"
        args[posicion] = variable
        return f"{predicado}({', '.join(args)})"
    return ""


COMPARADORES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("menos de", "menor a", "por debajo de", "hasta", "no mas de", "maximo"), "<="),
    (("mas de", "mayor a", "por encima de", "desde", "al menos", "minimo"), ">="),
)


# --- Etapa 2: catalogo de intenciones ---------------------------------------


@dataclass(frozen=True)
class Intent:
    """Una intencion: como se reconoce y que entidades la refuerzan."""

    name: str
    keywords: dict[str, int]
    # Si la pregunta menciona alguna de estas entidades, la intencion suma. Es
    # lo que desempata "mejor placa de video dentro del presupuesto" a favor de
    # recomendar y no de presupuesto.
    boosted_by: tuple[str, ...] = ()
    description: str = ""


INTENTS: tuple[Intent, ...] = (
    Intent(
        "explicar_incompatibilidad",
        {"no es compatible": 4, "incompatib": 4, "por que no": 4, "motivo": 3,
         "por que": 2, "porque": 2, "choca": 3, "no me deja": 3, "no aparece": 3},
        boosted_by=("categoria",),
        description="por que dos componentes no pueden ir juntos",
    ),
    Intent(
        "justificar_recomendacion",
        {"recomendaste": 5, "elegiste": 5, "por que me": 4, "por que esa": 4,
         "por que esta": 3, "justific": 4, "en que te basaste": 5},
        boosted_by=("categoria",),
        description="por que el sistema sugirio un componente",
    ),
    Intent(
        "recomendar_componente",
        {"mejor": 3, "cual me conviene": 4, "conviene": 3, "recomenda": 3,
         "sugeri": 3, "que me recomendas": 4, "cual elijo": 3, "cual pongo": 3},
        boosted_by=("categoria",),
        description="cual es la mejor opcion de una categoria",
    ),
    Intent(
        "opciones_disponibles",
        {"que opciones": 4, "cuales hay": 4, "que hay": 2, "opciones": 3,
         "me sirven": 3, "puedo poner": 3, "puedo elegir": 3, "compatibles hay": 4},
        boosted_by=("categoria",),
        description="que componentes son compatibles con lo elegido",
    ),
    Intent(
        "evaluar_adecuacion",
        {"sirve": 3, "alcanza": 3, "rinde": 3, "es buena": 3, "adecuad": 4,
         "va a andar": 4, "puedo usarla": 3, "esta bien para": 4},
        boosted_by=("uso",),
        description="si la configuracion sirve para un uso determinado",
    ),
    Intent(
        "estado_presupuesto",
        {"presupuesto": 3, "excediendo": 4, "me paso": 3, "gastando": 3,
         "cuanto sale": 4, "cuanto cuesta": 4, "precio total": 4, "plata": 3, "caro": 2},
        description="como viene el gasto contra el tope",
    ),
    Intent(
        "componentes_faltantes",
        {"que me falta": 5, "faltan": 4, "falta": 3, "incompleta": 4,
         "que necesito": 4, "me queda": 2},
        description="que categorias siguen sin elegir",
    ),
    Intent(
        "proximo_paso",
        {"que elijo ahora": 5, "deberia elegir": 5, "por donde sigo": 5, "que sigue": 4,
         "proximo": 4, "siguiente": 4, "ahora que": 4, "elegir ahora": 4, "elijo ahora": 4,
         "que hago": 3, "continuar": 3, "seguir": 2, "ahora": 2},
        description="cual conviene elegir a continuacion",
    ),
    Intent(
        "validar_configuracion",
        {"es valida": 5, "esta bien": 3, "funciona": 3, "va a funcionar": 4,
         "valida": 3, "todo ok": 3, "hay problemas": 4, "compatible": 2},
        description="si la configuracion completa es valida",
    ),
    Intent(
        "consultar_atributo",
        {"cuanto": 2, "cuanta": 2, "cuantos": 2, "cuantas": 2, "que socket": 4,
         "que conector": 4, "que tipo": 3, "cuales son las specs": 4, "specs": 3,
         "caracteristicas": 3, "datos de": 3},
        boosted_by=("atributo", "componente"),
        description="un atributo concreto de un componente",
    ),
    Intent(
        "buscar_con_filtro",
        {"menos de": 4, "mas de": 4, "hasta": 2, "por debajo de": 4, "por encima de": 4,
         "al menos": 3, "mostrame": 3, "listame": 3, "cuales cuestan": 4, "baratas": 3, "baratos": 3},
        boosted_by=("categoria", "filtro"),
        description="componentes que cumplen un umbral numerico",
    ),
    Intent(
        "comparar_componentes",
        {"o la": 3, "o el": 3, "comparar": 4, "diferencia entre": 4, "cual es mejor": 4,
         "versus": 4, " vs ": 4, "conviene mas": 4},
        boosted_by=("componente",),
        description="comparar dos componentes entre si",
    ),
    Intent(
        "resumen",
        {"resumen": 4, "como voy": 4, "como viene": 4, "estado": 3, "situacion": 3},
        description="un panorama general",
    ),
    Intent(
        "ayuda",
        {"ayuda": 4, "que sabes": 4, "que podes": 4, "que entendes": 4, "hola": 3, "opciones tenes": 3},
        description="que cosas entiende el asistente",
    ),
)


@dataclass
class Reading:
    """Lo que el bot entendio. Se expone para poder testearlo y documentarlo."""

    intent: str
    score: int
    slots: dict[str, str] = field(default_factory=dict)
    scores: dict[str, int] = field(default_factory=dict)


# --- Etapa 1: normalizacion --------------------------------------------------


def normalize(text: str) -> str:
    """Minusculas, sin acentos y con los espacios colapsados.

    Sin esto, "¿Por qué?" y "por que" serian dos cosas distintas.
    """
    lowered = (text or "").lower()
    sin_acentos = "".join(
        char for char in unicodedata.normalize("NFD", lowered)
        if unicodedata.category(char) != "Mn"
    )
    limpio = "".join(char if char.isalnum() else " " for char in sin_acentos)
    return " ".join(limpio.split())


def contiene_palabra(text: str, phrase: str) -> bool:
    """Coincidencia por palabra completa, tolerando el plural.

    Por subcadena, "vram" activaba la categoria RAM. Pero exigir la palabra
    exacta dejaba afuera "GPUs", "fuentes" y "coolers", que es justo como se
    pregunta cuando se buscan varios: se permite una s o es al final.
    """
    return re.search(r"\b" + re.escape(phrase) + r"(?:e?s)?\b", text) is not None


def find_category(text: str) -> str | None:
    """Primera categoria mencionada, priorizando la expresion mas larga."""
    mejor: tuple[int, str] | None = None
    for category, synonyms in CATEGORY_SYNONYMS.items():
        for synonym in synonyms:
            if contiene_palabra(text, synonym) and (mejor is None or len(synonym) > mejor[0]):
                mejor = (len(synonym), category)
    return mejor[1] if mejor else None


def find_use_case(text: str) -> str | None:
    mejor: tuple[int, str] | None = None
    for use_case, synonyms in USE_SYNONYMS.items():
        for synonym in synonyms:
            if synonym in text and (mejor is None or len(synonym) > mejor[0]):
                mejor = (len(synonym), use_case)
    return mejor[1] if mejor else None


def find_attribute(text: str) -> str | None:
    mejor: tuple[int, str] | None = None
    for attribute, synonyms in ATTRIBUTE_SYNONYMS.items():
        for synonym in synonyms:
            if synonym in text and (mejor is None or len(synonym) > mejor[0]):
                mejor = (len(synonym), attribute)
    return mejor[1] if mejor else None


def find_filter(text: str) -> tuple[str, int, str] | None:
    """Un umbral numerico: (comparador, valor, unidad).

    "gpus de menos de 300" -> ("<=", 300, "precio")
    "fuentes de mas de 700 w" -> (">=", 700, "w")
    """
    for expresiones, comparador in COMPARADORES:
        for expresion in expresiones:
            posicion = text.find(expresion)
            if posicion < 0:
                continue
            resto = text[posicion + len(expresion):].split()
            for indice, palabra in enumerate(resto[:3]):
                digitos = "".join(char for char in palabra if char.isdigit())
                if not digitos:
                    continue
                cola = " ".join(resto[indice:indice + 2])
                if "w" in cola.replace(digitos, "") and "gb" not in cola:
                    unidad = "w"
                elif "gb" in cola:
                    unidad = "gb"
                elif "mm" in cola:
                    unidad = "mm"
                else:
                    unidad = "precio"
                return comparador, int(digitos), unidad
    return None


class Chatbot:
    """Traduce preguntas en consultas al sistema experto."""

    def __init__(self, engine: "ExpertEngine") -> None:
        self.engine = engine
        # De que se venia hablando, para preguntas de seguimiento.
        self._memoria: dict[str, str] = {}

    # -- Etapas 1 a 3 --------------------------------------------------------

    def interpret(self, message: str) -> Reading:
        text = normalize(message)
        slots: dict[str, str] = {}

        componente = self.find_component(text)
        if componente:
            slots["componente"] = componente[1]
            slots.setdefault("categoria", componente[0])

        category = find_category(text)
        if category:
            slots["categoria"] = category
        use_case = find_use_case(text)
        if use_case:
            slots["uso"] = use_case
        attribute = find_attribute(text)
        if attribute:
            slots["atributo"] = attribute
        umbral = find_filter(text)
        if umbral:
            slots["filtro"] = umbral



        scores: dict[str, int] = {}
        for intent in INTENTS:
            score = sum(weight for keyword, weight in intent.keywords.items() if keyword in text)
            # Dos puntos por cada entidad que esta intencion sabe aprovechar: mas
            # evidencia, mas confianza. Es lo que hace que "cuanto cuesta el
            # i9-13900K" sea una consulta de atributo y no del presupuesto.
            if score:
                score += 2 * sum(1 for slot in intent.boosted_by if slot in slots)
            if score:
                scores[intent.name] = score

        if not scores:
            # Seguimiento: "¿y el cooler?" no trae verbo, pero si una entidad.
            # Se hereda la intencion anterior y se le aplica la entidad nueva.
            anterior = self._memoria.get("intent")
            if anterior and any(clave in slots for clave in ("categoria", "componente", "uso")):
                slots["_texto"] = text
                return Reading(anterior, 0, slots, scores)
            return Reading("ayuda", 0, slots, scores)

        best = max(scores.items(), key=lambda item: item[1])
        slots["_texto"] = text
        self._memoria["intent"] = best[0]
        return Reading(best[0], best[1], slots, scores)

    def find_components(self, text: str, limite: int = 2) -> list[tuple[str, str]]:
        """Todos los componentes nombrados, para poder comparar dos."""
        encontrados: list[tuple[str, str]] = []
        restante = text
        for _ in range(limite):
            hallado = self.find_component(restante)
            if not hallado or hallado in encontrados:
                break
            encontrados.append(hallado)
            item = self.engine.by_id(hallado[0], hallado[1])
            if item:
                # Se saca el modelo del texto para poder encontrar el siguiente.
                for palabra in normalize(item["model"]).split():
                    restante = restante.replace(palabra, " ")
                restante = " ".join(restante.split())
        return encontrados

    def find_component(self, text: str) -> tuple[str, str] | None:
        """Resuelve un componente concreto nombrado en la pregunta.

        Prueba las secuencias de palabras mas largas primero y exige que la
        coincidencia sea unica: si "4070" matchea dos modelos, no adivina.
        """
        entradas = [
            (normalize(item["model"]), normalize(item["id"].replace("_", " ")), category, item["id"])
            for category in CATEGORIES
            for item in self.engine.components[category]
        ]
        palabras = text.split()
        for largo in range(min(5, len(palabras)), 0, -1):
            for inicio in range(len(palabras) - largo + 1):
                tramo = " ".join(palabras[inicio:inicio + largo])
                if len(tramo) < 3 or tramo in SPANS_AMBIGUOS:
                    continue
                if largo == 1 and tramo.isalpha() and len(tramo) < 5:
                    continue
                # Un numero suelto no identifica nada: "menos de 300" matcheaba
                # el gabinete Q300L, y "100 mm" el Core i3-12100F.
                if tramo.replace(" ", "").isdigit():
                    continue
                encontrados = {
                    (category, identificador)
                    for modelo, ident, category, identificador in entradas
                    if tramo in modelo or tramo in ident
                }
                if len(encontrados) == 1:
                    return next(iter(encontrados))
        return None

    def reset_memory(self) -> None:
        self._memoria = {}

    # -- Etapa 4: consultar a Prolog ----------------------------------------

    def _ask_prolog(self, goal: str) -> tuple[bool | None, str]:
        """Resuelve una meta y devuelve (respuesta, cita para mostrar).

        Si Prolog no esta disponible devuelve (None, "") y el bot responde igual
        con el motor Python: la conversacion no se rompe por eso.
        """
        if not self.engine.prolog_available:
            return None, ""
        try:
            answers = self.engine.bridge.query(goal)
        except Exception:
            return None, ""
        veredicto = bool(answers)
        return veredicto, f"\n\n`?- {goal}.`  →  **{'true' if veredicto else 'false'}**"

    def _solutions(self, goal: str, variable: str) -> list[str]:
        if not self.engine.prolog_available:
            return []
        try:
            answers = self.engine.bridge.query(goal)
        except Exception:
            return []
        return [str(answer[variable]) for answer in answers if variable in answer]

    # -- Etapa 5: redactar ---------------------------------------------------

    def reply(
        self,
        message: str,
        selection: dict[str, str | None],
        use_case: str,
        min_budget: int,
        max_budget: int,
        explain: bool = False,
    ) -> str:
        reading = self.interpret(message)
        handler = getattr(self, f"_answer_{reading.intent}", self._answer_ayuda)
        answer = handler(reading, selection, use_case, min_budget, max_budget)
        return answer + (self.explain_reading(reading) if explain else "")

    def explain_reading(self, reading: Reading) -> str:
        """Muestra las etapas del pipeline. Sirve para la demo y el informe."""
        entidades = ", ".join(f"{clave}={valor}" for clave, valor in reading.slots.items()) or "ninguna"
        competencia = sorted(reading.scores.items(), key=lambda par: -par[1])[:3]
        detalle = ", ".join(f"{nombre} {puntos}" for nombre, puntos in competencia) or "sin coincidencias"
        return (
            f"\n\n---\n"
            f"*Intencion:* **{reading.intent}** ({reading.score} pts) · "
            f"*Entidades:* {entidades}\n"
            f"*Competencia:* {detalle}"
        )

    # ---- respuestas --------------------------------------------------------

    def _answer_componentes_faltantes(self, reading, selection, use_case, min_budget, max_budget) -> str:
        missing = self.engine.missing_categories(selection)
        if not missing:
            return "No falta nada: las ocho categorias estan elegidas. Preguntame si la configuracion es valida."
        nombres = ", ".join(CATEGORY_LABELS[category] for category in missing)
        return f"Te faltan **{len(missing)}** de {len(CATEGORIES)}: {nombres}."

    def _answer_proximo_paso(self, reading, selection, use_case, min_budget, max_budget) -> str:
        step, reason = self.engine.next_step(selection)
        if step == "Validacion":
            return "Ya elegiste todo. Preguntame si la configuracion es valida o si sirve para tu uso."
        return f"Te conviene elegir **{step}**. {reason}"

    def _answer_estado_presupuesto(self, reading, selection, use_case, min_budget, max_budget) -> str:
        total = self.engine.total_cost(selection)
        estado = self.engine.budget_status(selection, min_budget, max_budget)
        if max_budget and total <= max_budget:
            resto = max_budget - total
            faltan = len(self.engine.missing_categories(selection))
            extra = f" Te quedan **${resto}**" + (f" para {faltan} componentes." if faltan else " de margen.")
            return estado + extra
        return estado

    def _answer_validar_configuracion(self, reading, selection, use_case, min_budget, max_budget) -> str:
        checks = self.engine.compatibility_checks(selection)
        if not checks:
            return "Todavia no hay dos componentes relacionados como para validar algo. Elegi un CPU y una motherboard, por ejemplo."

        fallidos = [check for check in checks if not check.ok]
        missing = self.engine.missing_categories(selection)

        if fallidos:
            detalle = "\n".join(f"- {check.message}" for check in fallidos)
            cita = self._ask_prolog(fallidos[0].goal)[1] if fallidos[0].goal else ""
            return f"**No, hay {len(fallidos)} problema(s):**\n{detalle}{cita}"

        if missing:
            return (
                f"Lo elegido hasta ahora es compatible ({len(checks)} reglas verificadas), "
                f"pero la configuracion esta incompleta: faltan {len(missing)} componentes."
            )

        goal = "configuracion_valida({})".format(
            ", ".join(f"'{selection[category]}'" for category in
                      ["cpu", "motherboard", "ram", "gpu", "storage", "psu", "case", "cooler"])
        )
        _, cita = self._ask_prolog(goal)
        return f"**Si, la configuracion es valida.** Se verificaron {len(checks)} reglas de compatibilidad.{cita}"

    def _answer_explicar_incompatibilidad(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        checks = self.engine.compatibility_checks(selection, focus=categoria)

        if not checks:
            if categoria:
                etiqueta = CATEGORY_LABELS[categoria]
                if not selection.get(categoria):
                    return f"Todavia no elegiste {etiqueta}, asi que no hay nada que comparar."
                return f"{etiqueta} no tiene con que chocar todavia: elegi los componentes con los que se relaciona."
            return "Elegi al menos dos componentes relacionados y te explico si hay conflicto."

        fallidos = [check for check in checks if not check.ok]
        if not fallidos:
            cita = self._ask_prolog(checks[0].goal)[1] if checks[0].goal else ""
            objeto = CATEGORY_LABELS[categoria] if categoria else "Lo elegido"
            return f"{objeto} **si es compatible**. Lo que verifique:\n" + \
                   "\n".join(f"- {check.message}" for check in checks) + cita

        lineas = []
        for check in fallidos:
            lineas.append(f"- {check.message}")
            # Los motivos los deduce prolog/knowledge_base.pl, no estan escritos
            # en ningun lado: salen de negar la condicion que decide compatibilidad.
            for atributo, requerido, disponible in self.engine.explain(check):
                lineas.append(f"  - `{atributo}`: requiere **{requerido}**, disponible **{self._render(disponible)}**")
        cita = self._ask_prolog(fallidos[0].goal)[1] if fallidos[0].goal else ""
        return "**Por esto:**\n" + "\n".join(lineas) + cita

    @staticmethod
    def _render(valor) -> str:
        return ", ".join(str(parte) for parte in valor) if isinstance(valor, list) else str(valor)

    def _answer_evaluar_adecuacion(self, reading, selection, use_case, min_budget, max_budget) -> str:
        objetivo = reading.slots.get("uso", use_case)
        checks = self.engine.adequacy(selection, objetivo)
        if not checks:
            return f"Necesito que elijas algunos componentes para evaluar si sirve para {objetivo}."

        flojos = [check for check in checks if not check.ok]
        encabezado = f"Para **{objetivo}**"
        if reading.slots.get("uso") and reading.slots["uso"] != use_case:
            encabezado += " (aunque arriba tenes seleccionado " + use_case + ")"

        if not flojos:
            return f"{encabezado}: **si, sirve.** " + " ".join(check.message for check in checks)
        lineas = "\n".join(f"- {check.message}" for check in checks)
        return f"{encabezado}: se queda corta en {len(flojos)} punto(s).\n{lineas}"

    def _answer_justificar_recomendacion(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        if not categoria:
            return ("Decime de que componente hablas y te explico por que quedo elegido. "
                    "Por ejemplo: por que me recomendaste esa GPU?")
        item = self.engine.by_id(categoria, selection.get(categoria))
        if not item:
            return f"Todavia no hay {CATEGORY_LABELS[categoria]} en la configuracion."

        compatibles = [check for check in self.engine.compatibility_checks(selection, focus=categoria) if check.ok]
        razones = [f"cuesta ${item['price']}"]
        if compatibles:
            razones.append(f"es compatible con el resto ({len(compatibles)} reglas verificadas)")

        # La adecuacion se informa aparte segun el veredicto: presentar un punto
        # flojo como si fuera una razon a favor confundia.
        propios = [check for check in self.engine.adequacy(selection, use_case) if item["model"] in check.message]
        reparo = ""
        if propios:
            check = propios[0]
            detalle = check.message.split(": ", 1)[-1].rstrip(".")
            if check.ok:
                razones.append(f"y rinde para {use_case} ({detalle})")
            else:
                reparo = (f"\n\nEso si, para **{use_case}** se queda corta: {detalle}. "
                          "Entro igual porque es lo mejor que permitia el presupuesto.")

        return (
            f"**{item['model']}** quedo elegido porque " + "; ".join(razones) + "."
            + reparo
            + "\n\nEl ranking ordena por el score de la categoria, penaliza lo que no alcanza "
              "para el uso elegido y descarta todo lo que no entra en el presupuesto."
        )

    def _answer_opciones_disponibles(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        if not categoria:
            step, _ = self.engine.next_step(selection)
            return f"Decime de que categoria. Si queres seguir el orden sugerido, el proximo es {step}."

        opciones = self.engine.compatible_options(categoria, selection)
        etiqueta = CATEGORY_LABELS[categoria]
        if not opciones:
            return self._explain_dead_end(categoria, selection)

        listado = "\n".join(f"- {item['model']} — ${item['price']}" for item in opciones[:6])
        resto = f"\n…y {len(opciones) - 6} mas." if len(opciones) > 6 else ""
        return f"Hay **{len(opciones)}** opciones de {etiqueta} compatibles:\n{listado}{resto}"

    def _explain_dead_end(self, categoria: str, selection: dict[str, str | None]) -> str:
        """Cuando no queda ninguna opcion, identificar que eleccion lo provoca.

        Se prueba cada componente de la categoria y se cuenta que regla falla mas
        veces: esa es la restriccion que conviene revisar.
        """
        etiqueta = CATEGORY_LABELS[categoria]
        culpables: dict[str, int] = {}
        for item in self.engine.components[categoria]:
            candidato = dict(selection)
            candidato[categoria] = item["id"]
            for check in self.engine.compatibility_checks(candidato, focus=categoria):
                if check.ok:
                    continue
                for otra in check.categories:
                    if otra != categoria and selection.get(otra):
                        culpables[otra] = culpables.get(otra, 0) + 1

        if not culpables:
            return f"No hay ninguna {etiqueta} compatible con lo que elegiste."

        principal = max(culpables.items(), key=lambda par: par[1])[0]
        bloqueante = self.engine.by_id(principal, selection.get(principal))
        nombre = bloqueante["model"] if bloqueante else CATEGORY_LABELS[principal]
        return (
            f"Ninguna de las {len(self.engine.components[categoria])} opciones de {etiqueta} "
            f"es compatible con lo que elegiste. Lo que mas restringe es "
            f"**{CATEGORY_LABELS[principal]}: {nombre}**; si lo cambias deberian aparecer opciones."
        )

    def _answer_recomendar_componente(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        if not categoria:
            return "Decime de que componente queres la recomendacion. Por ejemplo: cual es la mejor placa de video?"

        opciones = self.engine.compatible_options(categoria, selection)
        etiqueta = CATEGORY_LABELS[categoria]
        if not opciones:
            return f"No hay ninguna {etiqueta} compatible con lo que elegiste."

        # Presupuesto que queda sin contar lo que ya ocupa esta categoria.
        otros = {cat: value for cat, value in selection.items() if cat != categoria}
        disponible = (max_budget - self.engine.total_cost(otros)) if max_budget else None
        if disponible is not None:
            dentro = [item for item in opciones if item["price"] <= disponible]
            if not dentro:
                mas_barata = min(opciones, key=lambda item: item["price"])
                return (f"Ninguna {etiqueta} compatible entra en los ${disponible} que te quedan. "
                        f"La mas barata es {mas_barata['model']} a ${mas_barata['price']}.")
            opciones = dentro

        campo = SCORE_FIELD.get(categoria)
        if campo:
            ordenadas = sorted(opciones, key=lambda item: (-item.get(campo, 0), item["price"]))
            criterio = f"por {campo.replace('_', ' ')}, dentro de lo que entra en el presupuesto"
        else:
            ordenadas = sorted(opciones, key=lambda item: item["price"])
            criterio = "de menor a mayor precio, porque en esta categoria no hay un score de rendimiento"

        top = ordenadas[:3]
        listado = "\n".join(
            f"{posicion}. **{item['model']}** — ${item['price']}"
            + (f" · {campo.replace('_', ' ')} {item.get(campo)}" if campo else "")
            for posicion, item in enumerate(top, start=1)
        )
        return f"La mejor {etiqueta} que te entra es **{top[0]['model']}**.\n{listado}\n\nOrdenadas {criterio}."

    def _answer_consultar_atributo(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        component_id = reading.slots.get("componente") or (selection.get(categoria) if categoria else None)
        if not component_id:
            return ("Decime de que componente. Podes nombrarlo ('la RTX 4060') o elegirlo "
                    "en el configurador y preguntarme por su categoria.")
        # La categoria real es la del componente, aunque la pregunta mencione otra.
        if reading.slots.get("componente"):
            categoria = next(
                (cat for cat in CATEGORIES if self.engine.by_id(cat, component_id)), categoria
            )
        elif not categoria:
            categoria = next((cat for cat in CATEGORIES if self.engine.by_id(cat, component_id)), None)
        item = self.engine.by_id(categoria, component_id) if categoria else None
        if not item:
            return "No encontre ese componente en el catalogo."

        atributo = reading.slots.get("atributo")
        if not atributo or atributo not in item:
            visibles = [campo for campo in FACT_FIELDS.get(categoria, ()) if campo not in ("id", "model")]
            resumen = " · ".join(f"{attribute_label(campo)}: {self._render(item[campo])}"
                                 for campo in visibles if campo in item)
            return f"**{item['model']}** — {resumen}"

        # La consulta generada se muestra siempre: es la traduccion de la pregunta
        # a logica, y vale aunque Prolog no este conectado. Lo que solo aparece
        # con Prolog vivo es el resultado.
        goal = attribute_goal(categoria, component_id, atributo)
        valor = self._render(item[atributo])
        cita = ""
        if goal:
            cita = f"\n\n`?- {goal}.`"
            soluciones = self._solutions(goal, "Valor")
            if soluciones:
                cita += f"  →  **Valor = {soluciones[0]}**"
        return f"**{item['model']}**: {attribute_label(atributo)} = **{valor}**.{cita}"

    def _answer_buscar_con_filtro(self, reading, selection, use_case, min_budget, max_budget) -> str:
        categoria = reading.slots.get("categoria")
        umbral = reading.slots.get("filtro")
        if not categoria:
            return "Decime de que categoria. Por ejemplo: mostrame las GPUs de menos de 300."
        if not umbral:
            return "Decime el umbral. Por ejemplo: fuentes de mas de 700 w."

        comparador, valor, unidad = umbral
        atributo = UNIT_ATTRIBUTE.get(unidad, {}).get(categoria, "price")
        cumplen = [
            item for item in self.engine.components[categoria]
            if atributo in item and (item[atributo] <= valor if comparador == "<=" else item[atributo] >= valor)
        ]
        etiqueta = CATEGORY_LABELS[categoria]
        nombre = attribute_label(atributo)
        signo = "hasta" if comparador == "<=" else "desde"
        if not cumplen:
            return f"Ningun componente de {etiqueta} tiene {nombre} {signo} {valor}."

        cumplen.sort(key=lambda item: item[atributo], reverse=comparador == ">=")
        listado = "\n".join(
            f"- {item['model']} — {nombre} {item[atributo]}"
            + ("" if atributo == "price" else f" · ${item['price']}")
            for item in cumplen[:6]
        )
        resto = f"\n…y {len(cumplen) - 6} mas." if len(cumplen) > 6 else ""
        plural = etiqueta if etiqueta.endswith("s") else etiqueta + "s"

        # La misma consulta, generada para Prolog.
        goal = attribute_goal(categoria, "", atributo)
        # En Prolog el operador es =< , no <=. Generar la consulta mal la haria
        # inejecutable, que es peor que no mostrarla.
        operador = "=<" if comparador == "<=" else ">="
        cita = f"\n\n`?- {goal}, Valor {operador} {valor}.`" if goal else ""
        return f"**{len(cumplen)}** {plural} con {nombre} {signo} {valor}:\n{listado}{resto}{cita}"

    def _answer_comparar_componentes(self, reading, selection, use_case, min_budget, max_budget) -> str:
        encontrados = self.find_components(reading.slots.get("_texto", ""))
        if len(encontrados) < 2:
            return ("Nombrame los dos componentes que queres comparar. "
                    "Por ejemplo: que conviene mas, la RTX 4060 o la RX 7600?")
        (cat_a, id_a), (cat_b, id_b) = encontrados[:2]
        a = self.engine.by_id(cat_a, id_a)
        b = self.engine.by_id(cat_b, id_b)
        if cat_a != cat_b:
            return f"**{a['model']}** y **{b['model']}** son de categorias distintas, no tiene sentido compararlos."

        campos = [campo for campo in FACT_FIELDS.get(cat_a, ()) if campo not in ("id", "model", "brand")]
        filas = [f"| Atributo | {a['model']} | {b['model']} |", "|---|---|---|"]
        for campo in campos:
            if campo in a and campo in b:
                filas.append(f"| {attribute_label(campo)} | {self._render(a[campo])} | {self._render(b[campo])} |")
        return "\n".join(filas)

    def _answer_resumen(self, reading, selection, use_case, min_budget, max_budget) -> str:
        return self.engine.summary(selection, use_case, min_budget, max_budget)

    def _answer_ayuda(self, reading, selection, use_case, min_budget, max_budget) -> str:
        ejemplos = [
            "que componentes me faltan?",
            "que elijo ahora?",
            "por que esta RAM no es compatible?",
            "cual es la mejor placa de video que me entra?",
            "esta PC sirve para edicion de video?",
            "por que me recomendaste esa GPU?",
            "estoy excediendo el presupuesto?",
            "la configuracion es valida?",
        ]
        listado = "\n".join(f"- {ejemplo}" for ejemplo in ejemplos)
        return "Puedo responder cosas como estas:\n" + listado


# Campo que representa "mejor" en cada categoria. Donde no hay score de
# rendimiento, la recomendacion se ordena por precio y el bot lo aclara.
SCORE_FIELD: dict[str, str] = {
    "cpu": "score",
    "gpu": "score",
    "ram": "score",
    "storage": "speed_score",
    "psu": "wattage",
    "cooler": "max_tdp",
}
