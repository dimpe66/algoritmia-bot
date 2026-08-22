from __future__ import annotations

from itertools import product
from time import perf_counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.expert_engine import ExpertEngine


class Automaton:
    transitions = {
        ("INICIO", "elegir_uso"): "USO_ELEGIDO",
        ("USO_ELEGIDO", "definir_presupuesto"): "CONFIGURANDO",
        ("CONFIGURANDO", "seleccionar_componente"): "CONFIGURANDO",
        ("CONFIGURANDO", "completar"): "VALIDACION",
        ("VALIDACION", "validar_ok"): "ACEPTADA",
        ("VALIDACION", "validar_error"): "CONFIGURANDO",
    }

    def run(self, events: list[str]) -> tuple[str, list[str]]:
        state = "INICIO"
        trace = [f"Inicio -> {state}"]
        for event in events:
            next_state = self.transitions.get((state, event))
            if not next_state:
                trace.append(f"{state} --{event}--> ERROR")
                return "ERROR", trace
            trace.append(f"{state} --{event}--> {next_state}")
            state = next_state
        return state, trace


class SocketTuringMachine:
    def run(self, tape: str) -> tuple[bool, list[str]]:
        trace = [f"Entrada: {tape}"]
        if "#" not in tape:
            trace.append("Rechaza: falta separador #.")
            return False, trace
        left, right = tape.split("#", 1)
        trace.append(f"Lee socket CPU: {left}")
        trace.append("Avanza hasta #")
        trace.append(f"Lee socket motherboard: {right}")
        accepted = left == right
        trace.append("Acepta: sockets iguales." if accepted else "Rechaza: sockets diferentes.")
        return accepted, trace


def run_complexity_experiment(engine: "ExpertEngine", use_case: str, budget: int, max_per_category: int) -> list[dict[str, int | float]]:
    rows: list[dict[str, int | float]] = []
    categories = list(engine.components.keys())
    for size in range(1, max_per_category + 1):
        pools = [engine.components[category][:size] for category in categories]
        total_combinations = 1
        for pool in pools:
            total_combinations *= len(pool)

        start = perf_counter()
        valid = 0
        inside_budget = 0
        for combo in product(*pools):
            selection = {category: item["id"] for category, item in zip(categories, combo)}
            if engine.total_cost(selection) <= budget:
                inside_budget += 1
                if engine.is_compatible(selection):
                    valid += 1
        elapsed_ms = round((perf_counter() - start) * 1000, 3)
        rows.append(
            {
                "componentes_por_categoria": size,
                "combinaciones_maximas": total_combinations,
                "dentro_presupuesto": inside_budget,
                "validas": valid,
                "tiempo_ms": elapsed_ms,
            }
        )
    return rows
