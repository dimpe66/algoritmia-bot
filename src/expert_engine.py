from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
from typing import Any


CATEGORIES = ["cpu", "motherboard", "ram", "gpu", "storage", "psu", "case", "cooler"]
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


@dataclass
class Check:
    ok: bool
    message: str


class ExpertEngine:
    def __init__(self, data_path: str | Path = "data/components.json") -> None:
        self.data_path = Path(data_path)
        self.components = self.load_components()

    def load_components(self) -> dict[str, list[dict[str, Any]]]:
        with self.data_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        for category in CATEGORIES:
            data.setdefault(category, [])
        return data

    def save_components(self) -> None:
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        with self.data_path.open("w", encoding="utf-8") as file:
            json.dump(self.components, file, indent=2, ensure_ascii=False)

    def reload(self) -> None:
        self.components = self.load_components()

    def by_id(self, category: str, component_id: str | None) -> dict[str, Any] | None:
        if not component_id:
            return None
        return next((item for item in self.components.get(category, []) if item["id"] == component_id), None)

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

    def compatibility_checks(self, selection: dict[str, str | None]) -> list[Check]:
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

        if cpu and mb:
            checks.append(self._check(cpu["socket"] == mb["socket"], f'CPU {cpu["model"]} usa socket {cpu["socket"]}; motherboard {mb["model"]} usa {mb["socket"]}.'))
        if mb and ram:
            ok = mb["ram_type"] == ram["ram_type"] and ram["capacity_gb"] <= mb["max_ram_gb"]
            checks.append(self._check(ok, f'RAM {ram["model"]}: {ram["ram_type"]}, {ram["capacity_gb"]} GB. Motherboard: {mb["ram_type"]}, max {mb["max_ram_gb"]} GB.'))
        if mb and storage:
            checks.append(self._check(storage["interface"] in mb["storage_interfaces"], f'Storage {storage["model"]} usa {storage["interface"]}; motherboard soporta {", ".join(mb["storage_interfaces"])}.'))
        if mb and case:
            ok = mb["form_factor"] in case["supported_motherboards"]
            checks.append(self._check(ok, f'Motherboard {mb["form_factor"]}; gabinete soporta {", ".join(case["supported_motherboards"])}.'))
        if gpu and case:
            checks.append(self._check(gpu["length_mm"] <= case["max_gpu_length_mm"], f'GPU mide {gpu["length_mm"]} mm; gabinete permite hasta {case["max_gpu_length_mm"]} mm.'))
        if cpu and cooler:
            ok = cpu["socket"] in cooler["supported_sockets"] and cpu["tdp"] <= cooler["max_tdp"]
            checks.append(self._check(ok, f'CPU {cpu["socket"]}, {cpu["tdp"]} W; cooler soporta {", ".join(cooler["supported_sockets"])} y hasta {cooler["max_tdp"]} W.'))
        if cooler and case:
            checks.append(self._check(cooler["height_mm"] <= case["max_cooler_height_mm"], f'Cooler mide {cooler["height_mm"]} mm; gabinete permite hasta {case["max_cooler_height_mm"]} mm.'))
        if gpu and psu:
            required = self.required_wattage(selection)
            connector_ok = gpu["power_connector"] in psu["gpu_connectors"]
            wattage_ok = psu["wattage"] >= required
            checks.append(self._check(wattage_ok and connector_ok, f'Fuente {psu["wattage"]} W con conectores {", ".join(psu["gpu_connectors"])}. Requerido estimado: {required} W y conector GPU: {gpu["power_connector"]}.'))
        if psu and case:
            checks.append(self._check(psu["form_factor"] in case["psu_form_factors"], f'Fuente {psu["form_factor"]}; gabinete soporta {", ".join(case["psu_form_factors"])}.'))

        return checks

    def _check(self, ok: bool, detail: str) -> Check:
        prefix = "OK" if ok else "Incompatible"
        return Check(ok, f"{prefix}: {detail}")

    def is_compatible(self, selection: dict[str, str | None]) -> bool:
        return all(check.ok for check in self.compatibility_checks(selection))

    def required_wattage(self, selection: dict[str, str | None]) -> int:
        cpu = self.by_id("cpu", selection.get("cpu"))
        gpu = self.by_id("gpu", selection.get("gpu"))
        cpu_tdp = int(cpu.get("tdp", 65)) if cpu else 65
        gpu_tdp = int(gpu.get("tdp", 0)) if gpu else 0
        return int((cpu_tdp + gpu_tdp + 80) * 1.2 + 0.999)

    def budget_status(self, selection: dict[str, str | None], min_budget: int, max_budget: int) -> str:
        total = self.total_cost(selection)
        if max_budget <= 0:
            return f"Costo actual: ${total}. Defini un presupuesto maximo para evaluarlo."
        if total > max_budget:
            return f"Excede el presupuesto: ${total} / ${max_budget}."
        if min_budget and total < min_budget:
            return f"Muy por debajo del rango esperado: ${total} / ${min_budget}-${max_budget}."
        if total >= max_budget * 0.9:
            return f"Cerca del limite: ${total} / ${max_budget}."
        return f"Dentro del presupuesto: ${total} / ${max_budget}."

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
            checks.append(self._check(score >= profile["cpu"], f'CPU {cpu["model"]}: score {score}; recomendado para {use_case}: {profile["cpu"]}+.'))
        if ram:
            checks.append(self._check(ram["capacity_gb"] >= profile["ram"], f'RAM {ram["capacity_gb"]} GB; recomendado para {use_case}: {profile["ram"]} GB o mas.'))
        if storage:
            checks.append(self._check(storage["capacity_gb"] >= profile["storage"], f'Storage {storage["capacity_gb"]} GB; recomendado para {use_case}: {profile["storage"]} GB o mas.'))
        if profile["gpu"] > 0:
            if gpu:
                checks.append(self._check(gpu["score"] >= profile["gpu"], f'GPU {gpu["model"]}: score {gpu["score"]}; recomendado para {use_case}: {profile["gpu"]}+.'))
            else:
                checks.append(Check(False, f"Incompatible: para {use_case} conviene seleccionar una GPU dedicada."))
        return checks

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
            return "Storage", "Permite completar una configuracion usable y se valida contra las interfaces de la motherboard."
        if "gpu" in missing:
            return "GPU", "Define gran parte del rendimiento grafico y afecta fuente y gabinete."
        if selection.get("gpu") and "psu" in missing:
            return "Fuente", "La potencia y conectores dependen sobre todo de CPU y GPU."
        if "case" in missing:
            return "Gabinete", "Debe aceptar formato de motherboard, largo de GPU, altura del cooler y formato de fuente."
        if "cooler" in missing:
            return "Cooler", "Debe soportar el socket y TDP del CPU, y entrar en el gabinete."
        return "Validacion", "La configuracion ya tiene todos los componentes principales."

    def compatible_options(self, category: str, selection: dict[str, str | None]) -> list[dict[str, Any]]:
        options = []
        for item in self.components.get(category, []):
            candidate = dict(selection)
            candidate[category] = item["id"]
            if self.is_compatible(candidate):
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

    def recommend_build(self, use_case: str, max_budget: int) -> tuple[dict[str, str | None], str]:
        best_selection: dict[str, str | None] = {}
        best_score = -1.0
        categories = [self.components[category] for category in CATEGORIES]
        evaluated = 0
        compatible = 0

        for combo in product(*categories):
            selection = {category: item["id"] for category, item in zip(CATEGORIES, combo)}
            evaluated += 1
            if self.total_cost(selection) > max_budget:
                continue
            if not self.is_compatible(selection):
                continue
            compatible += 1
            adequacy_penalty = sum(80 for check in self.adequacy(selection, use_case) if not check.ok)
            score = self.score_config(selection, use_case) - adequacy_penalty
            if score > best_score:
                best_score = score
                best_selection = selection

        if not best_selection:
            return {}, f"No encontre una configuracion completa dentro de ${max_budget}. Se evaluaron {evaluated} combinaciones."
        return best_selection, f"Recomendacion generada: {compatible} configuraciones compatibles dentro del presupuesto, {evaluated} combinaciones evaluadas."

    def summary(self, selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
        lines = [f"Uso: {use_case}", self.budget_status(selection, min_budget, max_budget), ""]
        for category in CATEGORIES:
            item = self.by_id(category, selection.get(category))
            lines.append(f"{CATEGORY_LABELS[category]}: {item['model'] if item else 'Sin seleccionar'}")
        lines.append("")
        checks = self.compatibility_checks(selection)
        if checks:
            lines.extend(check.message for check in checks)
        else:
            lines.append("Todavia no hay pares suficientes para validar compatibilidad.")
        lines.append("")
        lines.extend(check.message for check in self.adequacy(selection, use_case))
        next_name, reason = self.next_step(selection)
        lines.append("")
        lines.append(f"Proximo paso recomendado: {next_name}. {reason}")
        if not self.missing_categories(selection):
            lines.append("Configuracion completa y compatible." if self.is_compatible(selection) else "Configuracion completa, pero con incompatibilidades.")
        return "\n".join(lines)

    def assistant_reply(self, message: str, selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
        text = (message or "").lower()
        if any(word in text for word in ["faltan", "falta", "incompleta"]):
            missing = [CATEGORY_LABELS[category] for category in self.missing_categories(selection)]
            return "Faltan: " + (", ".join(missing) if missing else "ningun componente principal.")
        if any(word in text for word in ["proximo", "siguiente", "ahora", "recomendas"]):
            step, reason = self.next_step(selection)
            return f"Te recomiendo elegir {step}. {reason}"
        if any(word in text for word in ["presupuesto", "precio", "costo", "plata"]):
            return self.budget_status(selection, min_budget, max_budget)
        if any(word in text for word in ["valida", "compatible", "incompatible"]):
            checks = self.compatibility_checks(selection)
            if not checks:
                return "Todavia faltan selecciones para validar compatibilidad."
            return "\n".join(check.message for check in checks)
        if any(word in text for word in ["sirve", "adecuada", "uso", "gaming", "edicion", "cad"]):
            checks = self.adequacy(selection, use_case)
            return "\n".join(check.message for check in checks) if checks else "Necesito mas componentes seleccionados para evaluar adecuacion."
        if any(word in text for word in ["resumen", "estado"]):
            return self.summary(selection, use_case, min_budget, max_budget)
        return "Puedo responder sobre compatibilidad, presupuesto, componentes faltantes, proximo paso y adecuacion al uso."

    def upsert_component(self, category: str, payload: str) -> str:
        if category not in CATEGORIES:
            return "Categoria invalida."
        try:
            item = json.loads(payload)
        except json.JSONDecodeError as exc:
            return f"JSON invalido: {exc}"
        if not isinstance(item, dict) or not item.get("id") or not item.get("model"):
            return "El componente debe tener al menos id y model."
        bucket = self.components[category]
        for index, existing in enumerate(bucket):
            if existing["id"] == item["id"]:
                bucket[index] = item
                self.save_components()
                return f"Actualizado: {item['model']}"
        bucket.append(item)
        self.save_components()
        return f"Agregado: {item['model']}"

    def delete_component(self, category: str, component_id: str) -> str:
        before = len(self.components.get(category, []))
        self.components[category] = [item for item in self.components.get(category, []) if item["id"] != component_id]
        if len(self.components[category]) == before:
            return "No encontre ese id."
        self.save_components()
        return f"Eliminado: {component_id}"

    def table_rows(self, category: str) -> list[dict[str, Any]]:
        return self.components.get(category, [])
