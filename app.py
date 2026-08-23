from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import gradio as gr
import pandas as pd

from src.expert_engine import CATEGORIES, CATEGORY_LABELS, USE_PROFILES, ExpertEngine
from src.formal_models import Automaton, SocketTuringMachine, run_complexity_experiment
from src.prolog_bridge import PrologBridge


ROOT = Path(__file__).parent
engine = ExpertEngine(ROOT / "data" / "components.json")

# El motor de inferencia del sistema experto es Prolog: con el bridge conectado,
# cada regla de compatibilidad la resuelve prolog/knowledge_base.pl. Si SWI-Prolog
# no esta instalado, responde el motor Python equivalente y la app sigue andando.
# Que los dos coincidan se verifica en tests/test_prolog_parity.py.
bridge = PrologBridge(
    engine,
    ROOT / "prolog" / "knowledge_base.pl",
    ROOT / "prolog" / "generated_facts.pl",
)
bridge.connect()
engine.attach_bridge(bridge)

CATEGORY_ICONS = {
    "cpu": "◆",
    "motherboard": "▧",
    "ram": "▦",
    "gpu": "◈",
    "storage": "▰",
    "psu": "⚡",
    "case": "□",
    "cooler": "❄",
}

APP_CSS = """
:root {
  --bg: #eef3f8;
  --panel: #ffffff;
  --panel-soft: #f8fbff;
  --ink: #172033;
  --muted: #667085;
  --line: #d7e0ea;
  --teal: #087f8c;
  --blue: #255ee8;
  --amber: #b7791f;
  --red: #b42318;
  --green: #16794c;
  --shadow: 0 18px 50px rgba(31, 45, 61, .10);
}
body {
  background: var(--bg) !important;
}
.gradio-container {
  background:
    radial-gradient(circle at 12% -10%, rgba(37, 94, 232, .14) 0, transparent 31%),
    radial-gradient(circle at 92% 3%, rgba(8, 127, 140, .14) 0, transparent 29%),
    var(--bg) !important;
  color: var(--ink) !important;
  max-width: none !important;
  min-height: 100vh !important;
  padding: 18px 28px 36px !important;
}
.gradio-container * {
  letter-spacing: 0 !important;
}
.gradio-container label,
.gradio-container span,
.gradio-container p,
.gradio-container h1,
.gradio-container h2,
.gradio-container h3,
.gradio-container div {
  color: inherit;
}
.tabs {
  background: transparent !important;
}
#settings_bar {
  max-width: 1360px;
  margin: 0 auto 14px;
  padding: 14px;
  border: 1px solid rgba(215, 224, 234, .95);
  border-radius: 8px;
  background: rgba(255,255,255,.92) !important;
  box-shadow: var(--shadow);
}
#settings_bar label,
#settings_bar .wrap label,
#settings_bar span {
  color: var(--ink) !important;
  opacity: 1 !important;
  font-weight: 700 !important;
}
#settings_bar input,
#settings_bar textarea,
#settings_bar select,
#settings_bar .input,
#settings_bar [role="combobox"] {
  background: #ffffff !important;
  color: var(--ink) !important;
  border-color: var(--line) !important;
}
#settings_bar .container,
#settings_bar .form,
#settings_bar .wrap {
  background: transparent !important;
  border-color: transparent !important;
}
.app-shell {
  display: grid;
  gap: 18px;
  max-width: 1360px;
  margin: 0 auto;
}
.hero {
  padding: 26px 28px;
  border: 1px solid rgba(215, 224, 234, .95);
  border-radius: 8px;
  background:
    linear-gradient(135deg, rgba(255,255,255,.98) 0%, rgba(247,251,255,.98) 46%, rgba(242,249,246,.98) 100%);
  box-shadow: var(--shadow);
}
.hero h1 {
  margin: 0;
  font-size: 32px;
  line-height: 1.05;
  letter-spacing: 0;
  color: var(--ink) !important;
  font-weight: 850;
}
.hero p {
  margin: 8px 0 0;
  color: var(--muted) !important;
  font-weight: 500;
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}
.metric {
  border: 1px solid var(--line);
  background: #ffffff;
  border-radius: 8px;
  padding: 12px;
}
.metric b {
  display: block;
  font-size: 20px;
  color: var(--ink) !important;
}
.metric span {
  color: var(--muted) !important;
  font-size: 12px;
  font-weight: 650;
}
.progress-rail {
  display: grid;
  grid-template-columns: repeat(8, minmax(88px, 1fr));
  gap: 8px;
  max-width: 1360px;
  margin: 0 auto;
}
.step-pill {
  min-height: 92px;
  border: 1px solid var(--line);
  background: var(--panel);
  border-radius: 8px;
  padding: 10px;
  position: relative;
  box-shadow: 0 8px 24px rgba(31,45,61,.06);
}
.step-pill.done { border-color: #8fd0b0; background: #eefaf4; }
.step-pill.active { border-color: var(--blue); box-shadow: 0 0 0 2px rgba(47,91,234,.14); }
.step-pill.warn { border-color: #e8b76d; background: #fff8ea; }
.step-icon {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: #edf1f7;
  color: var(--ink);
  font-size: 17px;
}
.step-pill.active .step-icon { background: #e8edff; color: var(--blue); }
.step-pill.done .step-icon { background: #dff7eb; color: var(--green); }
.step-title {
  margin-top: 8px;
  font-weight: 750;
  font-size: 13px;
  color: var(--ink) !important;
}
.step-value {
  margin-top: 4px;
  color: var(--muted) !important;
  font-size: 12px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.workspace {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(340px, .8fr);
  gap: 18px;
  align-items: start;
  max-width: 1360px;
  margin: 0 auto;
}
.panel {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel);
  padding: 18px;
  box-shadow: 0 12px 36px rgba(31,45,61,.08);
}
.panel h3 {
  margin: 0 0 14px;
  color: var(--ink) !important;
  font-size: 18px;
  font-weight: 850;
}
.step-head {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr);
  gap: 14px;
  align-items: center;
}
.step-head-icon {
  width: 52px;
  height: 52px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: #e8edff;
  color: var(--blue);
  font-size: 25px;
}
.step-head h2 {
  margin: 0;
  font-size: 24px;
  letter-spacing: 0;
  color: var(--ink) !important;
  font-weight: 850;
}
.step-head p {
  margin: 5px 0 0;
  color: var(--muted) !important;
  font-weight: 500;
}
.option-note {
  margin-top: 12px;
  padding: 12px;
  border-radius: 8px;
  border: 1px dashed #b9c4d4;
  color: var(--muted) !important;
  background: var(--panel-soft);
  font-weight: 600;
}
.component-card {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 14px;
  background: #ffffff;
  box-shadow: 0 12px 36px rgba(31,45,61,.07);
}
.component-card h3 {
  margin: 0 0 6px;
  font-size: 18px;
  color: var(--ink) !important;
  font-weight: 850;
}
.component-card p {
  color: var(--muted) !important;
}
.component-card .price {
  color: var(--teal);
  font-size: 22px;
  font-weight: 800;
}
.spec-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}
.spec {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 9px 10px;
  background: #f8fafc;
}
.spec small {
  color: var(--muted) !important;
  display: block;
  font-size: 11px;
  font-weight: 700;
}
.spec b {
  font-size: 14px;
  color: var(--ink) !important;
}
.build-list {
  display: grid;
  gap: 8px;
}
.build-row {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) auto;
  gap: 9px;
  align-items: center;
  padding: 9px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fbfcff;
}
.build-row .mini-icon {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: #edf1f7;
}
.build-row strong, .build-row span {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.build-row span {
  display: block;
  color: var(--muted) !important;
  font-size: 12px;
}
.build-row strong, .build-row b {
  color: var(--ink) !important;
}
.status-good { color: var(--green) !important; font-weight: 800; }
.status-warn { color: var(--amber) !important; font-weight: 800; }
.status-bad { color: var(--red) !important; font-weight: 800; }
.budget-bar {
  height: 10px;
  background: #e7edf5;
  border-radius: 999px;
  overflow: hidden;
  margin: 10px 0 4px;
}
.budget-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--teal), var(--blue));
  width: var(--w);
}
.checks {
  display: grid;
  gap: 8px;
}
.check {
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--line);
  background: #fbfcff;
  color: var(--ink) !important;
  font-weight: 550;
}
.check.ok { border-color: #99d6b7; background: #f0fbf5; }
.check.bad { border-color: #f0a6a0; background: #fff5f4; }
.check.warn { border-color: #f0cf8f; background: #fffaef; }
.engine-badge { float: right; font-size: 11px; font-weight: 600; padding: 3px 9px;
  border-radius: 999px; background: #e6effa; color: #24507f; letter-spacing: .03em; }
.engine-badge.fallback { background: #f3f0e6; color: #7a6a3d; }
.panel h4 { margin: 14px 0 6px; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; opacity: .7; }
#component_choice {
  margin: 14px 0;
  border: 1px solid var(--line) !important;
  border-radius: 8px !important;
  background: #ffffff !important;
  padding: 14px !important;
  box-shadow: 0 12px 36px rgba(31,45,61,.08);
}
#component_choice,
#component_choice fieldset,
#component_choice .wrap,
#component_choice .form,
#component_choice .container {
  background: #ffffff !important;
  color: var(--ink) !important;
  border-color: transparent !important;
}
#component_choice > label,
#component_choice legend,
#component_choice .label-wrap span,
#component_choice span {
  color: var(--ink) !important;
  opacity: 1 !important;
}
#component_choice label {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 13px 14px;
  background: #f9fbfe !important;
  margin-bottom: 8px;
  color: var(--ink) !important;
  font-weight: 700 !important;
  box-shadow: 0 6px 20px rgba(31,45,61,.05);
}
#component_choice label:hover {
  border-color: var(--blue);
  background: #f7f9ff;
}
#component_choice label span,
#component_choice label p {
  color: var(--ink) !important;
  opacity: 1 !important;
  white-space: normal !important;
  line-height: 1.35 !important;
}
#component_choice input[type="radio"] {
  accent-color: var(--blue);
}
button.primary-action {
  background: var(--ink) !important;
  color: #ffffff !important;
}
.gradio-container button {
  border-radius: 8px !important;
  font-weight: 800 !important;
}
.gradio-container [role="tab"] {
  color: var(--ink) !important;
  font-weight: 800 !important;
}
@media (max-width: 980px) {
  .workspace, .metric-grid { grid-template-columns: 1fr; }
  .progress-rail { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
"""


def blank_selection() -> dict[str, str | None]:
    return {category: None for category in CATEGORIES}


def money(value: int | float) -> str:
    return f"${int(value):,}".replace(",", ".")


def clamp_step(step_index: int | float | None) -> int:
    return max(0, min(len(CATEGORIES) - 1, int(step_index or 0)))


def choice_label(category: str, item: dict[str, Any]) -> str:
    if category == "cpu":
        specs = f"{item['socket']} | {item['cores']}c/{item['threads']}t | {item['tdp']} W"
    elif category == "motherboard":
        specs = f"{item['socket']} | {item['ram_type']} | {item['form_factor']}"
    elif category == "ram":
        specs = f"{item['capacity_gb']} GB | {item['ram_type']} | {item['speed_mhz']} MHz"
    elif category == "gpu":
        specs = f"{item['vram_gb']} GB VRAM | {item['tdp']} W | {item['length_mm']} mm"
    elif category == "storage":
        specs = f"{item['capacity_gb']} GB | {item['interface']} | score {item['speed_score']}"
    elif category == "psu":
        specs = f"{item['wattage']} W | {item['certification']} | {item['form_factor']}"
    elif category == "case":
        specs = f"GPU {item['max_gpu_length_mm']} mm | cooler {item['max_cooler_height_mm']} mm"
    else:
        specs = f"{', '.join(item['supported_sockets'])} | {item['max_tdp']} W | {item['height_mm']} mm"
    return f"{CATEGORY_ICONS[category]} {item['model']} | {money(item['price'])} | {specs}"


def id_from_choice(category: str, label: str | None) -> str | None:
    if not label:
        return None
    for item in engine.components.get(category, []):
        if choice_label(category, item) == label:
            return item["id"]
    return None


def step_choices(category: str, selection: dict[str, str | None]) -> list[str]:
    return [choice_label(category, item) for item in engine.compatible_options(category, selection)]


def progress_percent(selection: dict[str, str | None]) -> int:
    return round((len(CATEGORIES) - len(engine.missing_categories(selection))) / len(CATEGORIES) * 100)


def budget_state(selection: dict[str, str | None], max_budget: int) -> tuple[str, str]:
    total = engine.total_cost(selection)
    if max_budget <= 0:
        return "warn", "Sin limite"
    if total > max_budget:
        return "bad", "Excedido"
    if total >= max_budget * 0.9:
        return "warn", "Al limite"
    return "good", "En rango"


def progress_html(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int) -> str:
    total = engine.total_cost(selection)
    percent = progress_percent(selection)
    state, budget_label = budget_state(selection, max_budget)
    compatibility_label = "Sin conflictos" if engine.is_compatible(selection) else "Revisar"
    compatibility_class = "good" if engine.is_compatible(selection) else "bad"
    budget_width = min(100, round(total / max_budget * 100)) if max_budget else 0

    pills = []
    for index, category in enumerate(CATEGORIES):
        item = engine.by_id(category, selection.get(category))
        classes = ["step-pill"]
        if item:
            classes.append("done")
        if index == step_index:
            classes.append("active")
        if item and not engine.is_compatible({**selection, category: item["id"]}):
            classes.append("warn")
        value = item["model"] if item else "Pendiente"
        pills.append(
            f"""
            <div class="{' '.join(classes)}">
              <div class="step-icon">{CATEGORY_ICONS[category]}</div>
              <div class="step-title">{index + 1}. {CATEGORY_LABELS[category]}</div>
              <div class="step-value">{value}</div>
            </div>
            """
        )

    return f"""
    <div class="app-shell">
      <section class="hero">
        <h1>Constructor inteligente de PC</h1>
        <p>Elegi componentes paso a paso; el sistema experto filtra compatibilidad, presupuesto y adecuacion al uso.</p>
        <div class="metric-grid">
          <div class="metric"><b>{percent}%</b><span>Progreso</span></div>
          <div class="metric"><b>{money(total)}</b><span>Costo actual</span></div>
          <div class="metric"><b class="status-{state}">{budget_label}</b><span>Presupuesto max {money(max_budget or 0)}</span></div>
          <div class="metric"><b class="status-{compatibility_class}">{compatibility_label}</b><span>Compatibilidad</span></div>
        </div>
        <div class="budget-bar"><div class="budget-fill" style="--w:{budget_width}%"></div></div>
      </section>
      <section class="progress-rail">{''.join(pills)}</section>
    </div>
    """


def step_header_html(selection: dict[str, str | None], step_index: int) -> str:
    category = CATEGORIES[step_index]
    _, reason = engine.next_step(selection)
    options_count = len(engine.compatible_options(category, selection))
    return f"""
    <div class="panel">
      <div class="step-head">
        <div class="step-head-icon">{CATEGORY_ICONS[category]}</div>
        <div>
          <h2>{step_index + 1}. Elegir {CATEGORY_LABELS[category]}</h2>
          <p>{reason}</p>
        </div>
      </div>
      <div class="option-note">{options_count} opciones compatibles disponibles para este paso.</div>
    </div>
    """


def component_detail_html(selection: dict[str, str | None], step_index: int) -> str:
    category = CATEGORIES[step_index]
    item = engine.by_id(category, selection.get(category))
    if not item:
        return """
        <div class="component-card">
          <h3>Sin seleccion en este paso</h3>
          <p>Elegi una opcion compatible para ver atributos clave, impacto en presupuesto y reglas relacionadas.</p>
        </div>
        """
    specs = specs_for(category, item)
    spec_html = "".join(f'<div class="spec"><small>{name}</small><b>{value}</b></div>' for name, value in specs)
    return f"""
    <div class="component-card">
      <h3>{item['model']}</h3>
      <div class="price">{money(item['price'])}</div>
      <div class="spec-grid">{spec_html}</div>
    </div>
    """


def specs_for(category: str, item: dict[str, Any]) -> list[tuple[str, Any]]:
    if category == "cpu":
        return [("Socket", item["socket"]), ("Nucleos / hilos", f"{item['cores']} / {item['threads']}"), ("TDP", f"{item['tdp']} W"), ("Score", item["score"])]
    if category == "motherboard":
        return [("Socket", item["socket"]), ("RAM", item["ram_type"]), ("Formato", item["form_factor"]), ("M.2", item["m2_slots"])]
    if category == "ram":
        return [("Tipo", item["ram_type"]), ("Capacidad", f"{item['capacity_gb']} GB"), ("Velocidad", f"{item['speed_mhz']} MHz"), ("Modulos", item["modules"])]
    if category == "gpu":
        return [("VRAM", f"{item['vram_gb']} GB"), ("TDP", f"{item['tdp']} W"), ("Largo", f"{item['length_mm']} mm"), ("Score", item["score"])]
    if category == "storage":
        return [("Tipo", item["storage_type"]), ("Interfaz", item["interface"]), ("Capacidad", f"{item['capacity_gb']} GB"), ("Score", item["speed_score"])]
    if category == "psu":
        return [("Potencia", f"{item['wattage']} W"), ("Certificacion", item["certification"]), ("Formato", item["form_factor"]), ("Conectores", ", ".join(item["gpu_connectors"]))]
    if category == "case":
        return [("Motherboards", ", ".join(item["supported_motherboards"])), ("GPU max", f"{item['max_gpu_length_mm']} mm"), ("Cooler max", f"{item['max_cooler_height_mm']} mm"), ("PSU", ", ".join(item["psu_form_factors"]))]
    return [("Sockets", ", ".join(item["supported_sockets"])), ("TDP max", f"{item['max_tdp']} W"), ("Altura", f"{item['height_mm']} mm"), ("Marca", item["brand"])]


def build_html(selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
    rows = []
    for category in CATEGORIES:
        item = engine.by_id(category, selection.get(category))
        model = item["model"] if item else "Pendiente"
        price = money(item["price"]) if item else "-"
        rows.append(
            f"""
            <div class="build-row">
              <div class="mini-icon">{CATEGORY_ICONS[category]}</div>
              <div><strong>{CATEGORY_LABELS[category]}</strong><span>{model}</span></div>
              <b>{price}</b>
            </div>
            """
        )
    total = engine.total_cost(selection)
    missing = len(engine.missing_categories(selection))
    return f"""
    <div class="panel">
      <h3>Build actual</h3>
      <div class="build-list">{''.join(rows)}</div>
      <div class="option-note">
        <b>Total: {money(total)}</b><br>
        Uso: {use_case}<br>
        Faltan {missing} componentes.
      </div>
    </div>
    """


def expert_html(selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
    """Los tres niveles del sistema experto, separados y en orden:
    compatibilidad (puede funcionar), adecuacion (sirve para el uso) y
    presupuesto (es una buena eleccion)."""
    checks = engine.compatibility_checks(selection)
    adequacy = engine.adequacy(selection, use_case)

    def block(items: list[Any], empty_message: str, bad_class: str) -> str:
        if not items:
            return f'<div class="check">{empty_message}</div>'
        return "".join(
            f'<div class="check {"ok" if item.ok else bad_class}">{item.message}</div>'
            for item in items
        )

    return f"""
    <div class="panel">
      <h3>Diagnostico experto<span class="engine-badge {"" if engine.prolog_available else "fallback"}">motor: {engine.reasoner}</span></h3>
      <h4>1 · Compatibilidad</h4>
      <div class="checks">{block(checks, "Todavia no hay pares suficientes para validar compatibilidad.", "bad")}</div>
      <h4>2 · Adecuacion a {use_case}</h4>
      <div class="checks">{block(adequacy, "Elegi componentes para evaluar la adecuacion al uso.", "warn")}</div>
      <h4>3 · Presupuesto</h4>
      <div class="checks"><div class="check">{engine.budget_status(selection, min_budget, max_budget)}</div></div>
    </div>
    """


def current_choice_update(selection: dict[str, str | None], step_index: int) -> Any:
    category = CATEGORIES[step_index]
    choices = step_choices(category, selection)
    item = engine.by_id(category, selection.get(category))
    value = choice_label(category, item) if item else None
    if value and value not in choices:
        choices = [value, *choices]
    return gr.update(label=f"Opciones compatibles de {CATEGORY_LABELS[category]}", choices=choices, value=value)


def render_state(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    step_index = clamp_step(step_index)
    selection = selection or blank_selection()
    return [
        selection,
        step_index,
        progress_html(selection, step_index, use_case, int(min_budget or 0), int(max_budget or 0)),
        step_header_html(selection, step_index),
        current_choice_update(selection, step_index),
        component_detail_html(selection, step_index),
        build_html(selection, use_case, int(min_budget or 0), int(max_budget or 0)),
        expert_html(selection, use_case, int(min_budget or 0), int(max_budget or 0)),
    ]


def select_component(choice: str | None, selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    selection = dict(selection or blank_selection())
    step_index = clamp_step(step_index)
    category = CATEGORIES[step_index]
    selection[category] = id_from_choice(category, choice)
    return render_state(selection, step_index, use_case, min_budget, max_budget)


def move_step(delta: int, selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    return render_state(selection or blank_selection(), clamp_step(step_index + delta), use_case, min_budget, max_budget)


def recommended_step(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    selection = selection or blank_selection()
    step_name, _ = engine.next_step(selection)
    reverse = {value: key for key, value in CATEGORY_LABELS.items()}
    category = reverse.get(step_name, "cpu")
    if step_name == "Validacion":
        return render_state(selection, len(CATEGORIES) - 1, use_case, min_budget, max_budget)
    return render_state(selection, CATEGORIES.index(category), use_case, min_budget, max_budget)


def recommend_build(use_case: str, max_budget: int):
    selection, _ = engine.recommend_build(use_case, int(max_budget or 0))
    if not selection:
        selection = blank_selection()
    return render_state(selection, len(CATEGORIES) - 1, use_case, 0, max_budget)


def reset_config(use_case: str, min_budget: int, max_budget: int):
    return render_state(blank_selection(), 0, use_case, min_budget, max_budget)


def refresh_config(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    return render_state(selection or blank_selection(), step_index, use_case, min_budget, max_budget)


def chat(message: str, history: list[dict[str, str]], selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int):
    reply = engine.assistant_reply(message, selection or blank_selection(), use_case, int(min_budget or 0), int(max_budget or 0))
    history = history or []
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})
    return history, ""


def label_to_category(label: str) -> str:
    reverse = {value: key for key, value in CATEGORY_LABELS.items()}
    return reverse.get(label, "cpu")


def category_table(category_label: str):
    category = label_to_category(category_label)
    return pd.DataFrame(engine.table_rows(category))


def component_template(category_label: str) -> str:
    category = label_to_category(category_label)
    sample = engine.table_rows(category)[0] if engine.table_rows(category) else {"id": "", "model": "", "price": 0}
    return json.dumps(sample, indent=2, ensure_ascii=False)


def save_component(category_label: str, payload: str, selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    # Ver el final de la funcion: despues de tocar el JSON hay que recargar Prolog.
    category = label_to_category(category_label)
    message = engine.upsert_component(category, payload)
    ui = render_state(selection or blank_selection(), step_index, use_case, min_budget, max_budget)
    bridge.refresh_facts()
    return [message, category_table(category_label), *ui]


def delete_component(category_label: str, component_id: str, selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    category = label_to_category(category_label)
    message = engine.delete_component(category, component_id)
    selection = dict(selection or blank_selection())
    if selection.get(category) == component_id:
        selection[category] = None
    ui = render_state(selection, step_index, use_case, min_budget, max_budget)
    bridge.refresh_facts()
    return [message, category_table(category_label), *ui]


def prolog_status_html() -> str:
    if engine.prolog_available:
        return """
        <div class="panel">
          <h3>Motor de inferencia</h3>
          <div class="check ok">Prolog conectado. Las reglas de compatibilidad las resuelve
          <b>prolog/knowledge_base.pl</b>, no el codigo Python.</div>
          <div class="check">Los hechos se generan desde <b>data/components.json</b> hacia
          <b>prolog/generated_facts.pl</b> cada vez que arranca la app o editas la base.</div>
        </div>
        """
    return f"""
    <div class="panel">
      <h3>Motor de inferencia</h3>
      <div class="check bad">SWI-Prolog no disponible: {bridge.error}</div>
      <div class="check">La app sigue funcionando con el motor Python equivalente
      de <b>src/expert_engine.py</b>.</div>
    </div>
    """


def run_prolog_query(goal: str) -> str:
    """Ejecuta una consulta cruda contra el motor y muestra las sustituciones."""
    goal = (goal or "").strip().rstrip(".")
    if not goal:
        return "Escribi una consulta, por ejemplo: compatible_cpu_mb('ryzen_7_7700', MB)"
    if not engine.prolog_available:
        return f"Prolog no esta disponible en este entorno.\n{bridge.error}"
    try:
        answers = bridge.query(goal)
    except Exception as exc:
        return f"La consulta fallo:\n{exc}"
    if not answers:
        return "false.\n\nProlog no encontro ninguna solucion."
    if answers == [{}]:
        return "true.\n\nLa meta se cumple, sin variables que instanciar."
    lines = [f"{len(answers)} solucion(es):", ""]
    for answer in answers:
        lines.append("  " + ",  ".join(f"{name} = {value}" for name, value in answer.items()))
    return "\n".join(lines)


def prolog_rules_text() -> str:
    return (ROOT / "prolog" / "knowledge_base.pl").read_text(encoding="utf-8")


def prolog_facts_text() -> str:
    path = ROOT / "prolog" / "generated_facts.pl"
    return path.read_text(encoding="utf-8") if path.exists() else "Todavia no se generaron hechos."


def turing_demo(cpu_socket: str, mb_socket: str) -> str:
    machine = SocketTuringMachine()
    accepted, trace = machine.run(f"{cpu_socket}#{mb_socket}")
    result = "ACEPTA" if accepted else "RECHAZA"
    return result + "\n\n" + "\n".join(trace)


def automaton_demo(events: str) -> str:
    automaton = Automaton()
    parsed_events = [event.strip() for event in events.split(",") if event.strip()]
    state, trace = automaton.run(parsed_events)
    return f"Estado final: {state}\n\n" + "\n".join(trace)


def complexity_demo(max_per_category: int, budget: int, use_case: str):
    rows = run_complexity_experiment(engine, use_case, int(budget), int(max_per_category))
    return pd.DataFrame(rows)


with gr.Blocks(title="Sistema Experto de PCs", fill_width=True) as demo:
    selection_state = gr.State(blank_selection())
    step_state = gr.State(0)

    with gr.Row(elem_id="settings_bar"):
        use_case = gr.Dropdown(list(USE_PROFILES.keys()), value="Gaming", label="Uso principal", scale=2)
        min_budget = gr.Number(value=900, precision=0, label="Presupuesto minimo")
        max_budget = gr.Number(value=1500, precision=0, label="Presupuesto maximo")

    with gr.Tab("Configurador"):
        progress = gr.HTML()
        with gr.Row(elem_classes=["workspace"]):
            with gr.Column(scale=7):
                step_header = gr.HTML()
                component_choice = gr.Radio(label="Opciones compatibles", choices=[], elem_id="component_choice")
                selected_detail = gr.HTML()
                with gr.Row():
                    prev_button = gr.Button("‹ Anterior")
                    next_button = gr.Button("Siguiente ›", elem_classes=["primary-action"])
                    recommended_button = gr.Button("Ir al recomendado")
                    recommend_button = gr.Button("Auto build")
                    reset_button = gr.Button("Limpiar")
            with gr.Column(scale=4):
                build_panel = gr.HTML()
                expert_panel = gr.HTML()

    with gr.Tab("Asistente"):
        chatbot = gr.Chatbot(label="Bot", height=360)
        assistant_input = gr.Textbox(label="Pregunta", placeholder="Ej: Que me falta? Esta configuracion es valida? Estoy excediendo el presupuesto?")
        assistant_input.submit(chat, [assistant_input, chatbot, selection_state, use_case, min_budget, max_budget], [chatbot, assistant_input])

    with gr.Tab("Base de componentes"):
        editor_category = gr.Dropdown(list(CATEGORY_LABELS.values()), value="CPU", label="Categoria")
        components_table = gr.Dataframe(value=category_table("CPU"), label="Componentes", interactive=False, wrap=True)
        component_json = gr.Code(value=component_template("CPU"), language="json", label="Agregar o editar componente")
        component_id = gr.Textbox(label="ID a eliminar")
        with gr.Row():
            template_button = gr.Button("Cargar ejemplo")
            save_button = gr.Button("Guardar")
            delete_button = gr.Button("Eliminar")
            reload_button = gr.Button("Recargar tabla")
        editor_status = gr.Textbox(label="Resultado", lines=2)

    with gr.Tab("Prolog"):
        prolog_status = gr.HTML(prolog_status_html())
        gr.Markdown(
            "Consultas de ejemplo (probalas cambiando lo que esta entre comillas por variables "
            "en mayuscula, que es lo que hace la magia):\n"
            "- `compatible_cpu_mb('ryzen_7_7700', MB)` — que motherboards le sirven a ese CPU\n"
            "- `compatible_cpu_mb(CPU, 'msi_b650')` — que CPUs entran en esa motherboard\n"
            "- `compatible_mb_ram('msi_b650', RAM)` — que memorias acepta\n"
            "- `potencia_requerida('i7_13700', 'rtx_4070_super', W)` — cuantos watts hacen falta\n"
            "- `configuracion_valida(CPU, 'msi_b650', RAM, GPU, S, PSU, C, K)` — configuraciones completas"
        )
        prolog_goal = gr.Textbox(
            value="compatible_cpu_mb('ryzen_7_7700', MB)",
            label="Consulta Prolog",
        )
        prolog_run = gr.Button("Consultar", elem_classes=["primary-action"])
        prolog_output = gr.Textbox(label="Respuesta del motor", lines=12)
        with gr.Accordion("Reglas cargadas: prolog/knowledge_base.pl", open=False):
            prolog_rules = gr.Code(value=prolog_rules_text(), label="knowledge_base.pl")
        with gr.Accordion("Hechos generados: prolog/generated_facts.pl", open=False):
            prolog_facts = gr.Code(value=prolog_facts_text(), label="generated_facts.pl")

    with gr.Tab("Teoria funcional"):
        with gr.Row():
            automaton_events = gr.Textbox(value="elegir_uso, definir_presupuesto, seleccionar_componente, completar, validar_ok", label="Eventos del automata separados por coma")
            automaton_button = gr.Button("Simular automata")
        automaton_output = gr.Textbox(label="Traza del automata", lines=8)
        with gr.Row():
            cpu_socket = gr.Textbox(value="AM5", label="Socket CPU")
            mb_socket = gr.Textbox(value="AM5", label="Socket motherboard")
            turing_button = gr.Button("Simular Maquina de Turing")
        turing_output = gr.Textbox(label="Traza de Turing", lines=8)
        with gr.Row():
            experiment_size = gr.Slider(1, 5, value=4, step=1, label="Componentes por categoria")
            experiment_budget = gr.Number(value=1500, precision=0, label="Presupuesto")
            experiment_button = gr.Button("Medir complejidad")
        experiment_table = gr.Dataframe(label="Experimento")

    ui_outputs = [selection_state, step_state, progress, step_header, component_choice, selected_detail, build_panel, expert_panel]
    component_choice.change(select_component, [component_choice, selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    prev_button.click(lambda selection, step, use, min_b, max_b: move_step(-1, selection, step, use, min_b, max_b), [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    next_button.click(lambda selection, step, use, min_b, max_b: move_step(1, selection, step, use, min_b, max_b), [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    recommended_button.click(recommended_step, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    recommend_button.click(recommend_build, [use_case, max_budget], ui_outputs)
    reset_button.click(reset_config, [use_case, min_budget, max_budget], ui_outputs)
    use_case.change(refresh_config, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    min_budget.change(refresh_config, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    max_budget.change(refresh_config, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)

    editor_category.change(category_table, editor_category, components_table)
    editor_category.change(component_template, editor_category, component_json)
    template_button.click(component_template, editor_category, component_json)
    save_button.click(save_component, [editor_category, component_json, selection_state, step_state, use_case, min_budget, max_budget], [editor_status, components_table, *ui_outputs])
    delete_button.click(delete_component, [editor_category, component_id, selection_state, step_state, use_case, min_budget, max_budget], [editor_status, components_table, *ui_outputs])
    reload_button.click(category_table, editor_category, components_table)

    prolog_run.click(run_prolog_query, prolog_goal, prolog_output)
    prolog_goal.submit(run_prolog_query, prolog_goal, prolog_output)

    automaton_button.click(automaton_demo, automaton_events, automaton_output)
    turing_button.click(turing_demo, [cpu_socket, mb_socket], turing_output)
    experiment_button.click(complexity_demo, [experiment_size, experiment_budget, use_case], experiment_table)
    demo.load(reset_config, [use_case, min_budget, max_budget], ui_outputs)


if __name__ == "__main__":
    # GRADIO_SHARE=1 publica un link temporal de gradio.live (72 hs), util para
    # mostrar la demo sin que el otro instale nada, y para correr en Colab.
    share = os.environ.get("GRADIO_SHARE", "").lower() in {"1", "true", "si"}
    demo.launch(
        css=APP_CSS,
        theme=gr.themes.Soft(primary_hue="blue", neutral_hue="slate"),
        share=share,
    )
