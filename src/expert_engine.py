from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import json
import math
import re
from pathlib import Path
from typing import Any


CATEGORIES = ["cpu", "motherboard", "ram", "gpu", "storage", "psu", "case", "cooler"]

# Orden en el que la busqueda con poda asigna categorias. Sigue el grafo de
# dependencias del TP: primero lo que mas restringe (el socket del CPU condiciona
# motherboard y cooler; la motherboard condiciona RAM y storage), y al final la
# fuente, que depende del consumo de CPU y GPU. Cuanto antes se aplique una
# restriccion, mas grande es el subarbol que se descarta.
SEARCH_ORDER = ["cpu", "motherboard", "ram", "storage", "case", "cooler", "gpu", "psu"]
CATEGORY_LABELS = {
    "cpu": "CPU",
    "motherboard": "Motherboard",
    "ram": "RAM",
    "gpu": "GPU",
    "storage": "Storage",
    "psu": "Fuente",
    "case": "Gabinete",
    "cooler": "Cooler",
}

USE_PROFILES = {
    "Estudio liviano": {"cpu": 70, "gpu": 0, "ram": 8, "storage": 500, "weights": {"cpu": 2, "gpu": 0.5, "ram": 1, "storage": 1}},
    "Estudio intensivo": {"cpu": 100, "gpu": 0, "ram": 16, "storage": 1000, "weights": {"cpu": 2, "gpu": 0.8, "ram": 1.5, "storage": 1}},
    "Gaming": {"cpu": 105, "gpu": 110, "ram": 16, "storage": 1000, "weights": {"cpu": 2, "gpu": 4, "ram": 1.2, "storage": 1}},
    "Trabajo liviano": {"cpu": 80, "gpu": 0, "ram": 8, "storage": 500, "weights": {"cpu": 2, "gpu": 0.5, "ram": 1, "storage": 1}},
    "Trabajo intensivo": {"cpu": 150, "gpu": 90, "ram": 32, "storage": 1000, "weights": {"cpu": 3.5, "gpu": 1.5, "ram": 2, "storage": 1}},
    "Edicion de video": {"cpu": 150, "gpu": 120, "ram": 32, "storage": 1000, "weights": {"cpu": 3, "gpu": 2.5, "ram": 2.5, "storage": 1.5}},
    "CAD / modelado 3D": {"cpu": 130, "gpu": 120, "ram": 32, "storage": 1000, "weights": {"cpu": 2.5, "gpu": 3, "ram": 2, "storage": 1}},
    "Simulacion": {"cpu": 170, "gpu": 110, "ram": 32, "storage": 1000, "weights": {"cpu": 4, "gpu": 2, "ram": 2.5, "storage": 1}},
    "Programacion": {"cpu": 110, "gpu": 0, "ram": 16, "storage": 1000, "weights": {"cpu": 2.5, "gpu": 0.5, "ram": 1.5, "storage": 1}},
    "Uso general": {"cpu": 80, "gpu": 0, "ram": 8, "storage": 500, "weights": {"cpu": 1.5, "gpu": 0.5, "ram": 1, "storage": 1}},
}


def profile_label(use_case: str) -> str:
    """Etiqueta visible; conserva los identificadores de los perfiles existentes."""
    return {"Edicion de video":"Edición de video", "Programacion":"Programación", "Simulacion":"Simulación"}.get(use_case, use_case)


def budget_range_error(min_budget, max_budget) -> str:
    """Un máximo de cero conserva el significado existente de presupuesto sin tope."""
    try:
        low, high = float(min_budget or 0), float(max_budget or 0)
    except (TypeError, ValueError):
        return 'Ingresá importes de presupuesto válidos.'
    if not math.isfinite(low) or not math.isfinite(high):
        return 'Ingresá importes de presupuesto válidos.'
    if low < 0 or high < 0:
        return 'Los importes del presupuesto no pueden ser negativos.'
    if high > 0 and low > high:
        return 'El presupuesto mínimo no puede ser mayor que el máximo.'
    return ''


# Esquema de cada categoria: (campo, tipo, etiqueta, ayuda).
# Es la unica fuente de verdad sobre que campos tiene un componente: la valida el
# motor, y la interfaz arma el formulario a partir de ella.
COMPONENT_SCHEMA: dict[str, list[tuple[str, str, str, str]]] = {
    "cpu": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", "AMD, Intel..."),
        ("model", "texto", "Modelo", "Nombre comercial completo"),
        ("price", "entero", "Precio (USD)", "Precio en dólares"),
        ("socket", "texto", "Socket", "Tiene que coincidir con el de la motherboard: AM4, AM5, LGA1700, LGA1200"),
        ("cores", "entero", "Núcleos", ""),
        ("threads", "entero", "Hilos", ""),
        ("tdp", "entero", "TDP (W)", "Consumo: define la fuente y el cooler necesarios"),
        ("score", "entero", "Score general", "Rendimiento relativo, para el ranking"),
        ("gaming_score", "entero", "Score gaming", ""),
        ("productivity_score", "entero", "Score productividad", "Es el que se usa para evaluar adecuación"),
        ("integrated_gpu", "booleano", "GPU integrada", "sí / no"),
    ],
    "motherboard": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("socket", "texto", "Socket", "Tiene que coincidir con el del CPU"),
        ("ram_type", "texto", "Tipo de RAM", "DDR4 o DDR5"),
        ("max_ram_gb", "entero", "RAM máxima (GB)", "Tope de capacidad que acepta"),
        ("form_factor", "texto", "Formato", "ATX, mATX o ITX: lo tiene que aceptar el gabinete"),
        ("pcie", "texto", "PCIe", "3.0, 4.0, 5.0"),
        ("m2_slots", "entero", "Slots M.2", ""),
        ("storage_interfaces", "lista", "Interfaces de disco", "Separadas por coma: NVMe, SATA"),
    ],
    "ram": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("ram_type", "texto", "Tipo", "DDR4 o DDR5: lo impone la motherboard"),
        ("capacity_gb", "entero", "Capacidad (GB)", "No puede superar el máximo de la motherboard"),
        ("speed_mhz", "entero", "Velocidad (MHz)", ""),
        ("modules", "entero", "Módulos", "Cantidad de barras del kit"),
        ("score", "entero", "Score", ""),
    ],
    "gpu": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("vram_gb", "entero", "VRAM (GB)", ""),
        ("score", "entero", "Score", "Se compara contra el mínimo del uso elegido"),
        ("tdp", "entero", "Consumo (W)", "Suma al cálculo de la fuente"),
        ("length_mm", "entero", "Largo (mm)", "Tiene que entrar en el gabinete"),
        ("pcie", "texto", "PCIe", "3.0, 4.0, 5.0"),
        ("power_connector", "texto", "Conector", "La fuente lo tiene que ofrecer: none, 6pin, 8pin, 12vhpwr"),
    ],
    "storage": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("storage_type", "texto", "Tipo", "HDD, SATA SSD o NVMe SSD"),
        ("interface", "texto", "Interfaz", "La motherboard la tiene que soportar: NVMe o SATA"),
        ("capacity_gb", "entero", "Capacidad (GB)", ""),
        ("speed_score", "entero", "Score de velocidad", ""),
    ],
    "psu": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("wattage", "entero", "Potencia (W)", "Se compara contra el consumo de CPU más GPU, con 20% de margen"),
        ("certification", "texto", "Certificación", "80+ Bronze, Gold..."),
        ("form_factor", "texto", "Formato", "ATX o SFX: lo tiene que aceptar el gabinete"),
        ("gpu_connectors", "lista", "Conectores", "Separados por coma: none, 6pin, 8pin, 12vhpwr"),
    ],
    "case": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("supported_motherboards", "lista", "Formatos que acepta", "Separados por coma: ATX, mATX, ITX"),
        ("max_gpu_length_mm", "entero", "Largo máx. de GPU (mm)", ""),
        ("max_cooler_height_mm", "entero", "Altura máx. de cooler (mm)", ""),
        ("psu_form_factors", "lista", "Fuentes que acepta", "Separados por coma: ATX, SFX"),
    ],
    "cooler": [
        ("id", "texto", "ID", "Identificador único: minúsculas, números y guion bajo"),
        ("brand", "texto", "Marca", ""),
        ("model", "texto", "Modelo", ""),
        ("price", "entero", "Precio (USD)", ""),
        ("supported_sockets", "lista", "Sockets", "Separados por coma: AM4, AM5, LGA1700, LGA1200"),
        ("max_tdp", "entero", "TDP máximo (W)", "Tiene que llegar al TDP del CPU"),
        ("height_mm", "entero", "Altura (mm)", "Tiene que entrar en el gabinete"),
    ],
}

# Los ids terminan siendo atomos de Prolog; conviene mantenerlos simples.
ID_PATTERN = re.compile(r"^[a-z0-9_]+$")

VERDADEROS = {"si", "sí", "true", "1", "yes", "y", "verdadero"}
FALSOS = {"no", "false", "0", "n", "falso", ""}


@dataclass
class Check:
    ok: bool
    message: str
    kind: str = "compatibilidad"
    categories: tuple[str, ...] = ()
    goal: str = ""  # la meta Prolog que decide esta regla


class ExpertEngine:
    def __init__(self, data_path: str | Path = "data/components.json", bridge: Any = None) -> None:
        self.data_path = Path(data_path)
        self.components = self.load_components()
        self.bridge = bridge

    def attach_bridge(self, bridge: Any) -> None:
        """Conecta el motor Prolog.

        A partir de ese momento las reglas de compatibilidad las decide Prolog;
        el motor Python queda como respaldo para cuando SWI-Prolog no esta
        instalado y para la búsqueda exhaustiva, donde una consulta por regla
        seria demasiado lenta.
        """
        self.bridge = bridge

    @property
    def prolog_available(self) -> bool:
        return bool(self.bridge is not None and getattr(self.bridge, "available", False))

    @property
    def reasoner(self) -> str:
        return "Prolog" if self.prolog_available else "Python"

    @staticmethod
    def _atom(component_id: str | None) -> str:
        """Un id de componente como átomo Prolog; `none` si no hay selección."""
        escaped = str(component_id).replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'" if component_id else "none"

    def _decide(self, python_ok: bool, goal: str, use_prolog: bool) -> bool:
        """Resuelve una regla, con Prolog si esta disponible.

        Si la consulta falla en tiempo de ejecución se usa el veredicto de Python
        en lugar de romper la interfaz. Que ambos coincidan lo garantiza
        tests/test_prolog_parity.py.
        """
        if not use_prolog or not self.prolog_available:
            return python_ok
        try:
            return bool(self.bridge.query(goal))
        except Exception as exc:
            self.bridge.error = f"Fallo al consultar {goal}: {exc}. Se usa Python como respaldo."
            self.bridge.available = False
            return python_ok

    def load_components(self) -> dict[str, list[dict[str, Any]]]:
        with self.data_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        for category in CATEGORIES:
            data.setdefault(category, [])
        self._index = {
            category: {item["id"]: item for item in items}
            for category, items in data.items()
        }
        return data

    def reindex(self) -> None:
        """Rehace el indice por id. Hay que llamarlo despues de editar la base."""
        self._index = {
            category: {item["id"]: item for item in items}
            for category, items in self.components.items()
        }

    def save_components(self) -> None:
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        with self.data_path.open("w", encoding="utf-8") as file:
            json.dump(self.components, file, indent=2, ensure_ascii=False)
            file.write("\n")  # sin esto, cada guardado ensucia el diff de git
        self.reindex()

    def reload(self) -> None:
        self.components = self.load_components()

    def by_id(self, category: str, component_id: str | None) -> dict[str, Any] | None:
        if not component_id:
            return None
        return self._index.get(category, {}).get(component_id)

    def option_labels(self, category: str, selection: dict[str, str | None] | None = None) -> list[str]:
        options = self.compatible_options(category, selection or {})
        return [self.display_name(category, item["id"]) for item in options]

    def display_name(self, category: str, component_id: str | None) -> str:
        item = self.by_id(category, component_id)
        if not item:
            return ""
        return f'{item["model"]} (${item["price"]})'

    def id_from_label(self, category: str, label: str | None) -> str | None:
        if not label:
            return None
        for item in self.components.get(category, []):
            if self.display_name(category, item["id"]) == label:
                return item["id"]
        return None

    def total_cost(self, selection: dict[str, str | None]) -> int:
        total = 0
        for category, component_id in selection.items():
            item = self.by_id(category, component_id)
            if item:
                total += int(item.get("price", 0))
        return total

    def selected_components(self, selection: dict[str, str | None]) -> dict[str, dict[str, Any]]:
        return {category: self.by_id(category, component_id) for category, component_id in selection.items() if component_id}

    def compatibility_checks(
        self,
        selection: dict[str, str | None],
        focus: str | None = None,
        use_prolog: bool = True,
    ) -> list[Check]:
        """Válida los pares de componentes ya seleccionados.

        Cada regla lleva su meta Prolog equivalente: si el bridge esta conectado,
        el veredicto lo da `prolog/knowledge_base.pl` y no este archivo.

        Si `focus` es una categoría, solo se aplican las reglas que la involucran.
        Sirve para filtrar opciones sin que una incompatibilidad ajena (por ejemplo
        CPU/motherboard) deje sin opciones a todas las demas categorías.
        """
        selected = self.selected_components(selection)
        checks: list[Check] = []
        cpu = selected.get("cpu")
        mb = selected.get("motherboard")
        ram = selected.get("ram")
        gpu = selected.get("gpu")
        storage = selected.get("storage")
        psu = selected.get("psu")
        case = selected.get("case")
        cooler = selected.get("cooler")
        atom = self._atom

        def add(categories: tuple[str, ...], python_ok: bool, goal: str, detail: str) -> None:
            if focus is not None and focus not in categories:
                return
            ok = self._decide(python_ok, goal, use_prolog)
            checks.append(self._check(ok, detail, categories, goal))

        if cpu and mb:
            add(("cpu", "motherboard"),
                cpu["socket"] == mb["socket"],
                f'compatible_cpu_mb({atom(cpu["id"])}, {atom(mb["id"])})',
                f'CPU {cpu["model"]} usa socket {cpu["socket"]}; motherboard {mb["model"]} usa {mb["socket"]}.')
        if mb and ram:
            add(("motherboard", "ram"),
                mb["ram_type"] == ram["ram_type"] and ram["capacity_gb"] <= mb["max_ram_gb"],
                f'compatible_mb_ram({atom(mb["id"])}, {atom(ram["id"])})',
                f'RAM {ram["model"]}: {ram["ram_type"]}, {ram["capacity_gb"]} GB. Motherboard: {mb["ram_type"]}, max {mb["max_ram_gb"]} GB.')
        if mb and storage:
            add(("motherboard", "storage"),
                storage["interface"] in mb["storage_interfaces"],
                f'compatible_storage_mb({atom(storage["id"])}, {atom(mb["id"])})',
                f'Storage {storage["model"]} usa {storage["interface"]}; motherboard soporta {", ".join(mb["storage_interfaces"])}.')
        if mb and case:
            add(("motherboard", "case"),
                mb["form_factor"] in case["supported_motherboards"],
                f'compatible_mb_case({atom(mb["id"])}, {atom(case["id"])})',
                f'Motherboard {mb["form_factor"]}; gabinete soporta {", ".join(case["supported_motherboards"])}.')
        if gpu and case:
            add(("gpu", "case"),
                gpu["length_mm"] <= case["max_gpu_length_mm"],
                f'compatible_gpu_case({atom(gpu["id"])}, {atom(case["id"])})',
                f'GPU mide {gpu["length_mm"]} mm; gabinete permite hasta {case["max_gpu_length_mm"]} mm.')
        if cpu and cooler:
            add(("cpu", "cooler"),
                cpu["socket"] in cooler["supported_sockets"] and cpu["tdp"] <= cooler["max_tdp"],
                f'compatible_cpu_cooler({atom(cpu["id"])}, {atom(cooler["id"])})',
                f'CPU {cpu["socket"]}, {cpu["tdp"]} W; cooler soporta {", ".join(cooler["supported_sockets"])} y hasta {cooler["max_tdp"]} W.')
        if cooler and case:
            add(("cooler", "case"),
                cooler["height_mm"] <= case["max_cooler_height_mm"],
                f'compatible_cooler_case({atom(cooler["id"])}, {atom(case["id"])})',
                f'Cooler mide {cooler["height_mm"]} mm; gabinete permite hasta {case["max_cooler_height_mm"]} mm.')
        if psu:
            required = self.required_wattage(selection)
            add(("cpu", "gpu", "psu"),
                psu["wattage"] >= required,
                f'psu_suficiente({atom(selection.get("cpu"))}, {atom(selection.get("gpu"))}, {atom(psu["id"])})',
                f'Fuente de {psu["wattage"]} W; consumo estimado del sistema: {required} W (incluye 20% de margen).')
        if gpu and psu:
            add(("gpu", "psu"),
                gpu["power_connector"] in psu["gpu_connectors"],
                f'psu_conector_ok({atom(gpu["id"])}, {atom(psu["id"])})',
                f'GPU {gpu["model"]} requiere conector {gpu["power_connector"]}; la fuente ofrece {", ".join(psu["gpu_connectors"])}.')
        if psu and case:
            add(("psu", "case"),
                psu["form_factor"] in case["psu_form_factors"],
                f'compatible_psu_case({atom(psu["id"])}, {atom(case["id"])})',
                f'Fuente {psu["form_factor"]}; gabinete soporta {", ".join(case["psu_form_factors"])}.')

        return checks

    def _check(self, ok: bool, detail: str, categories: tuple[str, ...] = (), goal: str = "") -> Check:
        prefix = "OK" if ok else "Incompatible"
        return Check(ok, f"{prefix}: {detail}", "compatibilidad", categories, goal)

    def _adequacy_check(self, ok: bool, detail: str) -> Check:
        """La adecuación no es compatibilidad: un componente puede funcionar
        perfectamente y aun así no ser el indicado para el uso elegido."""
        prefix = "Adecuado" if ok else "Poco adecuado"
        return Check(ok, f"{prefix}: {detail}", "adecuacion", (), "")

    def is_compatible(self, selection: dict[str, str | None], use_prolog: bool = True) -> bool:
        return all(check.ok for check in self.compatibility_checks(selection, use_prolog=use_prolog))

    def required_wattage(self, selection: dict[str, str | None]) -> int:
        """Consumo estimado del sistema, con 20% de margen.

        Debe coincidir exactamente con `potencia_requerida/3` de
        prolog/knowledge_base.pl. Ver tests/test_prolog_parity.py.
        """
        cpu = self.by_id("cpu", selection.get("cpu"))
        gpu = self.by_id("gpu", selection.get("gpu"))
        cpu_tdp = int(cpu.get("tdp", 65)) if cpu else 65
        gpu_tdp = int(gpu.get("tdp", 0)) if gpu else 0
        return math.ceil((cpu_tdp + gpu_tdp + 80) * 1.2)

    def budget_status(self, selection: dict[str, str | None], min_budget: int, max_budget: int) -> str:
        error = budget_range_error(min_budget, max_budget)
        if error:
            return error
        total = self.total_cost(selection)
        if max_budget <= 0:
            return f"Costo actual: ${total}. Definí un presupuesto máximo para evaluarlo."
        if total > max_budget:
            return f"Excede el presupuesto: ${total} / ${max_budget}."
        if min_budget and total < min_budget:
            return f"Muy por debajo del rango esperado: ${total} / ${min_budget}-${max_budget}."
        if total >= max_budget * 0.9:
            return f"Cerca del límite: ${total} / ${max_budget}."
        return f"Dentro del presupuesto: ${total} / ${max_budget}."

    def min_completion_cost(self, selection: dict[str, str | None]) -> int | None:
        """Cota inferior de lo que cuesta, como minimo, terminar la PC.

        Lo ya gastado mas, por cada categoria que falta, la pieza mas barata que
        es compatible con lo elegido. Es la misma idea que la poda por costo de
        `search_configurations`: como cada categoria que falta necesita una pieza
        y ninguna cuesta menos que esa, el costo real nunca es menor. Puede
        subestimar (ignora como interactuan entre si las piezas que faltan), pero
        nunca sobreestima, asi que no marca como imposible algo que se puede
        completar. Devuelve None si una categoria no tiene ninguna opcion
        compatible: con esa seleccion la PC no se puede terminar.

        Usa las reglas en Python a proposito: se calcula para cada opcion de cada
        selector en cada render, y cruzar a Prolog tantas veces seria lento. La
        equivalencia de las reglas esta testeada en tests/test_prolog_parity.py.
        """
        total = self.total_cost(selection)
        for category in self.missing_categories(selection):
            cheapest = self._cheapest_compatible_price(selection, category)
            if cheapest is None:
                return None
            total += cheapest
        return total

    def blocked_category(self, selection: dict[str, str | None]) -> str | None:
        """La primera categoria que falta y no tiene ninguna opcion compatible
        con lo elegido (por ejemplo, ninguna fuente alcanza la potencia que
        piden ese CPU y esa GPU). None si todas tienen alguna opcion."""
        for category in self.missing_categories(selection):
            if self._cheapest_compatible_price(selection, category) is None:
                return category
        return None

    def _cheapest_compatible_price(self, selection: dict[str, str | None], category: str) -> int | None:
        prices = []
        for item in self.components.get(category, []):
            candidate = dict(selection)
            candidate[category] = item["id"]
            checks = self.compatibility_checks(candidate, focus=category, use_prolog=False)
            if all(check.ok for check in checks):
                prices.append(int(item.get("price", 0)))
        return min(prices) if prices else None

    def completion_shortfall(self, selection: dict[str, str | None], max_budget: int) -> int:
        """Cuanto supera el tope el costo minimo para completar la PC (0 si entra).

        Sin tope (maximo <= 0) nunca hay faltante. Si la seleccion no se puede
        completar por compatibilidad, tampoco: ese problema ya lo marca el
        diagnostico de compatibilidad.
        """
        if max_budget <= 0:
            return 0
        minimum = self.min_completion_cost(selection)
        if minimum is None:
            return 0
        return max(0, minimum - max_budget)

    def adequacy(self, selection: dict[str, str | None], use_case: str) -> list[Check]:
        profile = USE_PROFILES.get(use_case, USE_PROFILES["Uso general"])
        selected = self.selected_components(selection)
        checks: list[Check] = []
        cpu = selected.get("cpu")
        gpu = selected.get("gpu")
        ram = selected.get("ram")
        storage = selected.get("storage")

        if cpu:
            score = cpu.get("productivity_score", cpu.get("score", 0))
            checks.append(self._adequacy_check(score >= profile["cpu"], f'CPU {cpu["model"]}: score {score}; recomendado para {profile_label(use_case)}: {profile["cpu"]}+.'))
        if ram:
            checks.append(self._adequacy_check(ram["capacity_gb"] >= profile["ram"], f'RAM {ram["capacity_gb"]} GB; recomendado para {profile_label(use_case)}: {profile["ram"]} GB o más.'))
        if storage:
            checks.append(self._adequacy_check(storage["capacity_gb"] >= profile["storage"], f'Storage {storage["capacity_gb"]} GB; recomendado para {profile_label(use_case)}: {profile["storage"]} GB o más.'))
        if profile["gpu"] > 0:
            if gpu:
                checks.append(self._adequacy_check(gpu["score"] >= profile["gpu"], f'GPU {gpu["model"]}: score {gpu["score"]}; recomendado para {profile_label(use_case)}: {profile["gpu"]}+.'))
            else:
                checks.append(self._adequacy_check(False, f'para {profile_label(use_case)} conviene seleccionar una GPU dedicada.'))
        return checks

    def adequacy_penalty(self, selection: dict[str, str | None], use_case: str) -> int:
        """Penalización por adecuación, sin construir los mensajes de texto.

        Da lo mismo que contar los checks fallidos de `adequacy`, pero se usa
        dentro de la búsqueda: con millones de hojas, formatear un f-string por
        componente domina el tiempo total. La equivalencia esta testeada.
        """
        profile = USE_PROFILES.get(use_case, USE_PROFILES["Uso general"])
        cpu = self.by_id("cpu", selection.get("cpu"))
        gpu = self.by_id("gpu", selection.get("gpu"))
        ram = self.by_id("ram", selection.get("ram"))
        storage = self.by_id("storage", selection.get("storage"))

        failures = 0
        if cpu and cpu.get("productivity_score", cpu.get("score", 0)) < profile["cpu"]:
            failures += 1
        if ram and ram["capacity_gb"] < profile["ram"]:
            failures += 1
        if storage and storage["capacity_gb"] < profile["storage"]:
            failures += 1
        if profile["gpu"] > 0 and (gpu is None or gpu["score"] < profile["gpu"]):
            failures += 1
        return failures * 80

    def missing_categories(self, selection: dict[str, str | None]) -> list[str]:
        return [category for category in CATEGORIES if not selection.get(category)]

    def next_step(self, selection: dict[str, str | None]) -> tuple[str, str]:
        missing = set(self.missing_categories(selection))
        if "cpu" in missing:
            return "CPU", "El CPU define el socket y condiciona motherboard, cooler y consumo."
        if selection.get("cpu") and "motherboard" in missing:
            return "Motherboard", "Debe compartir socket con el CPU y define el tipo de RAM."
        if selection.get("motherboard") and "ram" in missing:
            return "RAM", "La RAM debe coincidir con el tipo DDR de la motherboard."
        if "storage" in missing:
            return "Storage", "Permite completar una configuración usable y se válida contra las interfaces de la motherboard."
        if "gpu" in missing:
            return "GPU", "Define gran parte del rendimiento gráfico y afecta fuente y gabinete."
        if selection.get("gpu") and "psu" in missing:
            return "Fuente", "La potencia y conectores dependen sobre todo de CPU y GPU."
        if "case" in missing:
            return "Gabinete", "Debe aceptar formato de motherboard, largo de GPU, altura del cooler y formato de fuente."
        if "cooler" in missing:
            return "Cooler", "Debe soportar el socket y TDP del CPU, y entrar en el gabinete."
        return "Validación", "La configuración ya tiene todos los componentes principales."

    def compatible_options(self, category: str, selection: dict[str, str | None]) -> list[dict[str, Any]]:
        options = []
        for item in self.components.get(category, []):
            candidate = dict(selection)
            candidate[category] = item["id"]
            if all(check.ok for check in self.compatibility_checks(candidate, focus=category)):
                options.append(item)
        return sorted(options, key=lambda component: (component.get("price", 0), component.get("model", "")))

    def score_config(self, selection: dict[str, str | None], use_case: str) -> float:
        profile = USE_PROFILES.get(use_case, USE_PROFILES["Uso general"])
        weights = profile["weights"]
        cpu = self.by_id("cpu", selection.get("cpu")) or {}
        gpu = self.by_id("gpu", selection.get("gpu")) or {}
        ram = self.by_id("ram", selection.get("ram")) or {}
        storage = self.by_id("storage", selection.get("storage")) or {}
        return (
            cpu.get("score", 0) * weights.get("cpu", 1)
            + gpu.get("score", 0) * weights.get("gpu", 1)
            + ram.get("score", ram.get("capacity_gb", 0)) * weights.get("ram", 1)
            + storage.get("speed_score", 0) * weights.get("storage", 1)
        )

    def objective(self, selection: dict[str, str | None], use_case: str) -> float:
        """Objetivo común a recomendación, referencia y experimento."""
        return self.score_config(selection, use_case) - self.adequacy_penalty(selection, use_case)

    def search_configurations(
        self,
        pools: dict[str, list[dict[str, Any]]],
        max_budget: int,
        on_complete: Any = None,
    ) -> dict[str, int]:
        """Backtracking sobre el espacio de configuraciones, con poda.

        Recorre las categorías en SEARCH_ORDER y descarta una rama entera apenas
        la selección parcial viola una regla o no puede entrar en el presupuesto
        ni eligiendo lo más barato en lo que falta. `on_complete` se llama con
        cada configuración completa, compatible y dentro del presupuesto.

        Devuelve las metricas que alimentan el experimento de complejidad.
        """
        stats = {"nodos": 0, "podados_presupuesto": 0, "podados_reglas": 0, "completas": 0}
        if any(not pools.get(category) for category in CATEGORIES):
            return stats
        order = SEARCH_ORDER
        # cheapest_rest[i] = suma de los precios minimos desde la categoria i.
        cheapest_rest = [0] * (len(order) + 1)
        for index in range(len(order) - 1, -1, -1):
            cheapest = min((int(item.get("price", 0)) for item in pools[order[index]]), default=0)
            cheapest_rest[index] = cheapest_rest[index + 1] + cheapest

        selection: dict[str, str | None] = {}

        def descend(index: int, cost: int) -> None:
            if index == len(order):
                stats["completas"] += 1
                if on_complete is not None:
                    on_complete(dict(selection), cost)
                return

            category = order[index]
            for item in pools[category]:
                stats["nodos"] += 1
                price = int(item.get("price", 0))
                if max_budget > 0 and cost + price + cheapest_rest[index + 1] > max_budget:
                    stats["podados_presupuesto"] += 1
                    continue
                selection[category] = item["id"]
                # Solo las reglas que involucran a la categoria recien asignada:
                # los pares anteriores ya fueron validados al bajar.
                if all(check.ok for check in self.compatibility_checks(selection, focus=category, use_prolog=False)):
                    descend(index + 1, cost + price)
                else:
                    stats["podados_reglas"] += 1
                del selection[category]

        descend(0, 0)
        return stats

    def recommend_build(self, use_case: str, max_budget: int) -> tuple[dict[str, str | None], str]:
        """Mejor configuración posible dentro del presupuesto.

        Usa la búsqueda con poda. La versión que enumera todo el espacio esta en
        `brute_force_build`, y las dos se comparan en el experimento de complejidad.
        """
        empty = [CATEGORY_LABELS[c] for c in CATEGORIES if not self.components.get(c)]
        if empty:
            return {}, "No encontré una configuración: faltan componentes en el catálogo de " + ", ".join(empty) + "."
        best: dict[str, Any] = {"selection": {}, "score": -math.inf}

        def evaluate(selection: dict[str, str | None], _cost: int) -> None:
            score = self.objective(selection, use_case)
            if score > best["score"]:
                best["score"] = score
                best["selection"] = selection

        stats = self.search_configurations(self.components, max_budget, evaluate)
        podados = stats["podados_reglas"] + stats["podados_presupuesto"]

        if not best["selection"]:
            return {}, (
                f"No encontré una configuración completa dentro de ${max_budget}. "
                f"Se exploraron {stats['nodos']:,} nodos y se podaron {podados:,} ramas."
            )
        return best["selection"], (
            f"Recomendación generada: {stats['completas']:,} configuraciones válidas, "
            f"{stats['nodos']:,} nodos explorados y {podados:,} ramas podadas "
            f"({stats['podados_reglas']:,} por reglas, {stats['podados_presupuesto']:,} por presupuesto)."
        )

    def brute_force_build(self, use_case: str, max_budget: int) -> tuple[dict[str, str | None], int]:
        """Misma búsqueda, enumerando el producto cartesiano completo.

        Existe para el experimento de complejidad: es la referencia contra la que
        se mide cuanto ahorra la poda. No la usa la interfaz.
        """
        best_selection: dict[str, str | None] = {}
        best_score = -math.inf
        evaluated = 0

        for combo in product(*(self.components[category] for category in CATEGORIES)):
            selection = {category: item["id"] for category, item in zip(CATEGORIES, combo)}
            evaluated += 1
            if max_budget > 0 and self.total_cost(selection) > max_budget:
                continue
            if not self.is_compatible(selection, use_prolog=False):
                continue
            score = self.objective(selection, use_case)
            if score > best_score:
                best_score = score
                best_selection = selection

        return best_selection, evaluated

    def summary(self, selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
        lines = [f"Uso: {profile_label(use_case)}", self.budget_status(selection, min_budget, max_budget), ""]
        for category in CATEGORIES:
            item = self.by_id(category, selection.get(category))
            lines.append(f"{CATEGORY_LABELS[category]}: {item['model'] if item else 'Sin seleccionar'}")
        lines.append("")
        checks = self.compatibility_checks(selection)
        if checks:
            lines.extend(check.message for check in checks)
        else:
            lines.append("Todavía no hay pares suficientes para validar compatibilidad.")
        lines.append("")
        lines.extend(check.message for check in self.adequacy(selection, use_case))
        next_name, reason = self.next_step(selection)
        lines.append("")
        lines.append(f"Próximo paso recomendado: {next_name}. {reason}")
        if not self.missing_categories(selection):
            lines.append("Configuración completa y compatible." if self.is_compatible(selection) else "Configuración completa, pero con incompatibilidades.")
        return "\n".join(lines)

    def schema(self, category: str) -> list[tuple[str, str, str, str]]:
        return COMPONENT_SCHEMA.get(category, [])

    def parse_component(self, category: str, raw: dict[str, str]) -> tuple[dict[str, Any] | None, list[str]]:
        """Convierte lo escrito en el formulario a un componente tipado.

        Devuelve (componente, errores). Si hay errores el componente es None: no
        se guarda nada a medias, porque un componente incompleto rompe la
        validación de compatibilidad y la exportación a Prolog.
        """
        if category not in COMPONENT_SCHEMA:
            return None, [f"Categoría desconocida: {category}."]

        component: dict[str, Any] = {}
        errors: list[str] = []

        for field, kind, label, _help in COMPONENT_SCHEMA[category]:
            value = (raw.get(field) or "").strip() if isinstance(raw.get(field), str) else raw.get(field)

            if kind == "booleano":
                text = str(value).strip().lower()
                if text in VERDADEROS:
                    component[field] = True
                elif text in FALSOS:
                    component[field] = False
                else:
                    errors.append(f"{label}: escribí sí o no.")
                continue

            if value in (None, "", []):
                errors.append(f"Falta {label}.")
                continue

            if kind == "entero":
                try:
                    number = int(str(value).replace(".", "").replace(",", "").strip())
                except ValueError:
                    errors.append(f"{label}: tiene que ser un número entero, no '{value}'.")
                    continue
                if number < 0:
                    errors.append(f"{label}: no puede ser negativo.")
                    continue
                component[field] = number
            elif kind == "lista":
                items = [part.strip() for part in str(value).split(",") if part.strip()]
                if not items:
                    errors.append(f"{label}: escribí al menos un valor, separados por coma.")
                    continue
                component[field] = items
            else:
                component[field] = str(value)

        identifier = component.get("id", "")
        if identifier and not ID_PATTERN.match(identifier):
            errors.append("ID: usa solo minúsculas, números y guion bajo (termina siendo un átomo de Prolog).")

        return (None, errors) if errors else (component, [])

    def upsert_component(self, category: str, component: dict[str, Any]) -> tuple[bool, str]:
        """Agrega o reemplaza un componente ya validado."""
        if category not in CATEGORIES:
            return False, "Categoría inválida."

        _, errors = self.parse_component(category, {k: v for k, v in component.items()})
        if errors:
            return False, " ".join(errors)

        bucket = self.components[category]
        for index, existing in enumerate(bucket):
            if existing["id"] == component["id"]:
                bucket[index] = component
                self.save_components()
                return True, f"Actualizado: {component['model']}."
        bucket.append(component)
        self.save_components()
        return True, f"Agregado: {component['model']}."

    def delete_component(self, category: str, component_id: str) -> tuple[bool, str]:
        if category not in CATEGORIES:
            return False, "Categoría inválida."
        before = len(self.components.get(category, []))
        self.components[category] = [item for item in self.components.get(category, []) if item["id"] != component_id]
        if len(self.components[category]) == before:
            return False, f"No existe ningún componente con id '{component_id}'."
        self.save_components()
        restantes = len(self.components[category])
        if restantes == 0:
            return True, (
                f"Eliminado: {component_id}. Ojo: {CATEGORY_LABELS[category]} quedó sin "
                "componentes, así que ninguna configuración puede completarse."
            )
        return True, f"Eliminado: {component_id}. Quedan {restantes} en {CATEGORY_LABELS[category]}."

    def table_rows(self, category: str) -> list[dict[str, Any]]:
        return self.components.get(category, [])
