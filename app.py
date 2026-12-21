from __future__ import annotations

import json
import html
import os
import tempfile
from pathlib import Path
from typing import Any

import gradio as gr
import pandas as pd

from src.expert_engine import COMPONENT_SCHEMA, CATEGORIES, CATEGORY_LABELS, USE_PROFILES, ExpertEngine, profile_label, budget_range_error
from src.formal_models import Automaton, run_complexity_experiment
from src.guided_ui import (GUIDED_CSS, guided_content, scene_state, studio_html,
                           HEADER_JS, BUILD_TOOLS_JS, build_tools_html, context_actions_html,
                           SCENE_EVENTS_JS, SCENE_FOCUS_JS)
from src.prolog_bridge import PROLOG_LOCK, PrologBridge
from src.theme import DARK_CSS, DARK_HEAD, DARK_INIT, dark_theme
from src.building_ux import (PROFILES, profile_picker_html, PROFILE_JS, CARDS_JS, SAVINGS_JS,
                             AUTO_DIALOG, AUTO_JS, OPEN_AUTO_JS, REVIEW_JS,
                             EDIT_DIALOG, EDIT_JS, open_edit_js, edit_build_selection,
                             budget_feedback_html, BUDGET_JS)
from src.build_report import create_build_report
from src.turing_ui import TURING_CSS, simulation_data, turing_data_html, turing_scene_html


ROOT = Path(__file__).resolve().parent
REPORT_DIR = Path(tempfile.mkdtemp(prefix="pc-build-reports-"))
gr.set_static_paths(paths=[ROOT / "web" / "vendor", REPORT_DIR])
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

# Iconos de linea, dibujados como SVG en vez de glifos unicode: los glifos
# (◆ ▧ ▦) tienen pesos distintos segun la fuente y se ven desparejos.
CATEGORY_ICONS = {
    "cpu": '<rect x="7" y="7" width="10" height="10" rx="1.5"/><rect x="3.5" y="3.5" width="17" height="17" rx="3"/>'
           '<path d="M9 1.5V3.5M15 1.5V3.5M9 20.5V22.5M15 20.5V22.5M1.5 9H3.5M1.5 15H3.5M20.5 9H22.5M20.5 15H22.5"/>',
    "motherboard": '<rect x="3" y="3" width="18" height="18" rx="2.5"/><rect x="6.5" y="6.5" width="6" height="6" rx="1"/>'
                   '<path d="M16 7.5h3M16 11h3M7 16h10M7 18.5h6"/>',
    "ram": '<rect x="2.5" y="7" width="19" height="8" rx="1.5"/>'
           '<path d="M6 10v2.5M9.5 10v2.5M13 10v2.5M16.5 10v2.5M5.5 15v2.5M9.5 15v2.5M14 15v2.5M18 15v2.5"/>',
    "gpu": '<rect x="2" y="6" width="20" height="11" rx="2.5"/><circle cx="9" cy="11.5" r="3.2"/>'
           '<path d="M15.5 9.5h3.5M15.5 13h3.5M5.5 17v3M18 17v3"/>',
    "storage": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="12" cy="12" r="4.2"/><circle cx="12" cy="12" r="1"/>',
    "psu": '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><circle cx="8" cy="12" r="3.4"/>'
           '<path d="M15.2 9l-1.7 3.4h2.7L14.6 15.5"/>',
    "case": '<rect x="5" y="2.5" width="14" height="19" rx="2.5"/><path d="M8.5 6h7M8.5 8.8h7"/><circle cx="12" cy="15" r="3.2"/>',
    "cooler": '<circle cx="12" cy="12" r="8.6"/><circle cx="12" cy="12" r="1.6"/>'
              '<path d="M12 10.4c0-2.8.9-4.6 2.7-4.6s1.8 2.8-2.7 4.6M13.6 12c2.8 0 4.6.9 4.6 2.7s-2.8 1.8-4.6-2.7'
              'M12 13.6c0 2.8-.9 4.6-2.7 4.6s-1.8-2.8 2.7-4.6M10.4 12c-2.8 0-4.6-.9-4.6-2.7s2.8-1.8 4.6 2.7"/>',
}

# El motivo de cada paso. Antes se mostraba el de `next_step`, que es el del paso
# *recomendado*: parado en CPU se leia la explicacion de la motherboard.
STEP_REASONS = {
    "cpu": "Define el socket, y con eso condiciona motherboard, cooler y consumo total.",
    "motherboard": "Tiene que compartir socket con el CPU. Además determina el tipo de RAM y las interfaces de disco.",
    "ram": "El tipo DDR y la capacidad máxima los impone la motherboard.",
    "gpu": "Define el rendimiento gráfico, y su consumo y largo condicionan fuente y gabinete.",
    "storage": "Se válida contra las interfaces (NVMe / SATA) que expone la motherboard.",
    "psu": "La potencia depende del consumo de CPU y GPU; el conector, del modelo de GPU.",
    "case": "Tiene que aceptar el formato de la motherboard, el largo de la GPU y la altura del cooler.",
    "cooler": "Debe soportar el socket y el TDP del CPU, y entrar en la altura del gabinete.",
}


def icon(category: str, size: int = 22) -> str:
    """Icono de categoría como SVG inline, heredando el color del contenedor."""
    return (
        f'<svg class="ico" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
        f'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{CATEGORY_ICONS[category]}</svg>'
    )


def status_icon(kind: str) -> str:
    """Marca de estado: check, cruz o admiracion, dibujadas y no tipografiadas."""
    paths = {
        "ok": '<path d="M4.5 8.6l2.7 2.7 4.8-5.2"/>',
        "bad": '<path d="M5 5l6 6M11 5l-6 6"/>',
        "warn": '<path d="M8 4v5"/><circle cx="8" cy="11.6" r=".9" fill="currentColor" stroke="none"/>',
        "info": '<circle cx="8" cy="4.6" r=".9" fill="currentColor" stroke="none"/><path d="M8 7.4v4.6"/>',
    }
    return (
        f'<svg class="tick" viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" '
        f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'{paths.get(kind, paths["info"])}</svg>'
    )


APP_CSS = """
/* ===========================================================================
   Sistema experto de PCs — hoja de estilos
   Tokens -> layout -> componentes -> animaciones. Todo lo que dice !important
   es para ganarle a un estilo de Gradio, no por costumbre.
   =========================================================================== */

:root {
  --r-sm: 8px;
  --r-md: 12px;
  --r-lg: 16px;
  --r-xl: 22px;
  --r-pill: 999px;
  --ease: cubic-bezier(.22, .68, .3, 1);
  --ease-out: cubic-bezier(.16, 1, .3, 1);
  --fast: .16s;
  --mid: .3s;
  --slow: .55s;
  --shell: 1380px;
}

/* ------------------------------------------- puente con el tema de gradio --- */
/* Gradio expone su paleta como custom properties. Reasignarlas es mucho más
   limpio que perseguir cada componente con !important, y además hace que sus
   widgets nativos sigan el modo claro/oscuro de arriba sin nada extra. */
.gradio-container {
  --body-background-fill: transparent;
  --background-fill-primary: var(--surface);
  --background-fill-secondary: var(--surface-2);
  --block-background-fill: var(--surface);
  --block-border-color: var(--line);
  --block-radius: var(--r-lg);
  --block-shadow: var(--sh-1);
  --panel-background-fill: var(--surface);
  --border-color-primary: var(--line);
  --border-color-accent: var(--accent);

  --input-background-fill: var(--surface-2);
  --input-border-color: var(--line);
  --input-radius: var(--r-sm);

  --button-primary-background-fill: var(--accent);
  --button-primary-text-color: var(--on-accent);
  --button-secondary-background-fill: var(--surface-2);
  --button-secondary-text-color: var(--ink-2);
  --button-large-radius: var(--r-md);
  --button-small-radius: var(--r-md);

  --table-odd-background-fill: var(--surface);
  --table-even-background-fill: var(--surface-2);
  --table-border-color: var(--line);

  --body-text-color: var(--ink);
  --body-text-color-subdued: var(--muted);
  --link-text-color: var(--accent);
  --accordion-text-color: var(--ink);
  --color-accent: var(--accent);
  --color-accent-soft: var(--accent-soft);

  /* La etiqueta de cada componente venia como pildora azul solida. Gradio usa
     dos familias distintas según el componente: label (dataframe) y
     title (textbox, dropdown, radio). Hay que bajar las dos. */
  --block-label-background-fill: transparent;
  --block-label-text-color: var(--muted);
  --block-label-border-color: transparent;
  --block-label-padding: 0 0 7px;
  --block-label-radius: 0;
  --block-label-text-size: 11px;
  --block-label-text-weight: 800;

  --block-title-background-fill: transparent;
  --block-title-text-color: var(--muted);
  --block-title-border-color: transparent;
  --block-title-padding: 0 0 7px;
  --block-title-radius: 0;
  --block-title-text-size: 11px;
  --block-title-text-weight: 800;
}

/* --------------------------------------------------------------- base --- */

body { background: var(--bg) !important; }

.gradio-container {
  background:
    radial-gradient(900px 420px at 8% -8%, var(--bg-tint-a) 0, transparent 60%),
    radial-gradient(760px 380px at 96% -4%, var(--bg-tint-b) 0, transparent 58%),
    var(--bg) !important;
  color: var(--ink) !important;
  max-width: none !important;
  min-height: 100vh !important;
  padding: 16px 26px 48px !important;
  font-family: "Inter", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif !important;
}
.gradio-container * { letter-spacing: 0 !important; }
.gradio-container .ico { flex: none; }

.app-shell { display: grid; gap: 16px; max-width: var(--shell); margin: 0 auto; }

/* ------------------------------------------------------- barra superior --- */

#settings_bar {
  max-width: var(--shell);
  margin: 0 auto 16px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: color-mix(in srgb, var(--surface) 88%, transparent) !important;
  backdrop-filter: blur(10px);
  box-shadow: var(--sh-2);
  animation: rise var(--slow) var(--ease-out) both;
}
#settings_bar input, #settings_bar textarea, #settings_bar select,
#settings_bar .input, #settings_bar [role="combobox"] {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border: 1px solid var(--line) !important;
  border-radius: var(--r-sm) !important;
  transition: border-color var(--fast) var(--ease), box-shadow var(--fast) var(--ease);
}
#settings_bar input:focus, #settings_bar [role="combobox"]:focus-within {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 18%, transparent) !important;
}
#settings_bar .container, #settings_bar .form, #settings_bar .wrap {
  background: transparent !important;
  border-color: transparent !important;
}

/* ---------------------------------------------------------------- hero --- */

.hero {
  position: relative;
  overflow: hidden;
  padding: 24px 26px 22px;
  border: 1px solid var(--line);
  border-radius: var(--r-xl);
  background: linear-gradient(135deg,
    color-mix(in srgb, var(--surface) 96%, var(--accent) 4%) 0%,
    var(--surface) 55%,
    color-mix(in srgb, var(--surface) 96%, var(--teal) 4%) 100%);
  box-shadow: var(--sh-3);
  animation: rise var(--slow) var(--ease-out) both;
}
.hero::after {
  content: "";
  position: absolute; inset: 0 0 auto 0; height: 3px;
  background: linear-gradient(90deg, var(--accent), var(--teal), var(--accent));
  background-size: 200% 100%;
  animation: slide-bg 9s linear infinite;
}
.hero-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; flex-wrap: wrap; }
.hero h1 {
  margin: 0; font-size: 27px; line-height: 1.12; font-weight: 800;
  color: var(--ink) !important;
}
.hero p { margin: 7px 0 0; color: var(--muted) !important; font-weight: 500; max-width: 62ch; font-size: 14px; }

.metric-grid {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px; margin-top: 18px;
}
.metric {
  border: 1px solid var(--line);
  background: var(--surface-2);
  border-radius: var(--r-md);
  padding: 11px 13px;
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 55ms + 90ms);
  transition: transform var(--fast) var(--ease), box-shadow var(--fast) var(--ease);
}
.metric:hover { transform: translateY(-2px); box-shadow: var(--sh-2); }
.metric b { display: block; font-size: 21px; font-weight: 800; color: var(--ink) !important; line-height: 1.2; }
.metric span { color: var(--muted) !important; font-size: 11.5px; font-weight: 650; }

.budget-wrap { margin-top: 16px; }
.budget-scale { display: flex; justify-content: space-between; font-size: 11px; color: var(--muted) !important; font-weight: 650; margin-bottom: 6px; }
.budget-bar {
  position: relative; height: 9px; border-radius: var(--r-pill);
  background: var(--surface-3); overflow: hidden;
}
.budget-fill {
  height: 100%; border-radius: var(--r-pill);
  background: linear-gradient(90deg, var(--teal), var(--accent));
  width: var(--w);
  animation: fill var(--slow) var(--ease-out) both;
}
.budget-fill.over { background: linear-gradient(90deg, #e2725b, var(--bad)); }
.budget-min {
  position: absolute; top: -3px; bottom: -3px; width: 2px;
  background: var(--line-strong); left: var(--min); border-radius: 2px;
}

/* ------------------------------------------------------------- stepper --- */

.rail-wrap { position: relative; }
.rail-line {
  position: absolute; left: 0; right: 0; top: 27px; height: 2px;
  background: var(--line); border-radius: 2px;
}
.rail-line i {
  display: block; height: 100%; width: var(--w); border-radius: 2px;
  background: linear-gradient(90deg, var(--teal), var(--accent));
  animation: fill var(--slow) var(--ease-out) both;
}
.progress-rail {
  position: relative;
  display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 8px;
}
.step-pill {
  position: relative;
  border: 1px solid var(--line);
  background: var(--surface);
  border-radius: var(--r-md);
  padding: 12px 11px 11px;
  box-shadow: var(--sh-1);
  cursor: default;
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 45ms + 120ms);
  transition: transform var(--fast) var(--ease), box-shadow var(--fast) var(--ease),
              border-color var(--fast) var(--ease), background var(--fast) var(--ease);
}
.step-pill:hover { transform: translateY(-3px); box-shadow: var(--sh-2); }
.step-num {
  position: absolute; top: 9px; right: 11px;
  font-size: 10.5px; font-weight: 800; color: var(--muted) !important;
}
.step-icon {
  width: 32px; height: 32px; border-radius: 10px;
  display: grid; place-items: center;
  background: var(--surface-3); color: var(--ink-2);
  transition: background var(--mid) var(--ease), color var(--mid) var(--ease);
}
.step-title { margin-top: 10px; font-weight: 700; font-size: 12.5px; color: var(--ink) !important; }
.step-value {
  margin-top: 3px; color: var(--muted) !important; font-size: 11.5px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.step-pill.done { border-color: var(--ok-line); background: var(--ok-soft); }
.step-pill.done .step-icon { background: color-mix(in srgb, var(--ok) 16%, transparent); color: var(--ok); }
.step-pill.done .step-num { color: var(--ok) !important; }
.step-pill.warn { border-color: var(--warn-line); background: var(--warn-soft); }
.step-pill.warn .step-icon { background: color-mix(in srgb, var(--warn) 18%, transparent); color: var(--warn); }
.step-pill.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent), var(--sh-2);
}
.step-pill.active .step-icon { background: var(--accent-soft); color: var(--accent); }
.step-pill.active::after {
  content: ""; position: absolute; left: 11px; right: 11px; bottom: -1px; height: 2px;
  border-radius: 2px; background: var(--accent);
  animation: wipe var(--slow) var(--ease-out) both;
}

/* ------------------------------------------------------------ workspace --- */

.workspace {
  display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(360px, .78fr);
  gap: 16px; align-items: start; max-width: var(--shell); margin: 0 auto;
}

.panel {
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--surface);
  padding: 18px 20px;
  box-shadow: var(--sh-2);
  animation: rise var(--mid) var(--ease-out) both;
}
.panel + .panel { margin-top: 16px; }
.panel h3 {
  margin: 0 0 14px; color: var(--ink) !important;
  font-size: 15px; font-weight: 800;
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
}
.panel h4 {
  margin: 18px 0 8px; font-size: 11px; font-weight: 800;
  text-transform: uppercase; letter-spacing: .06em !important;
  color: var(--muted) !important;
  display: flex; align-items: center; gap: 8px;
}
.panel h4::after { content: ""; flex: 1; height: 1px; background: var(--line); }
.panel h4:first-of-type { margin-top: 4px; }

.step-head { display: grid; grid-template-columns: 50px minmax(0, 1fr); gap: 14px; align-items: center; }
.step-head-icon {
  width: 50px; height: 50px; border-radius: 14px;
  display: grid; place-items: center;
  background: var(--accent-soft); color: var(--accent);
  animation: pop var(--slow) var(--ease-out) both;
}
.step-head h2 { margin: 0; font-size: 20px; font-weight: 800; color: var(--ink) !important; }
.step-head .eyebrow {
  font-size: 11px; font-weight: 800; letter-spacing: .06em !important;
  text-transform: uppercase; color: var(--accent) !important; display: block; margin-bottom: 3px;
}
.step-head p { margin: 6px 0 0; color: var(--muted) !important; font-weight: 500; font-size: 13.5px; }

.option-note {
  margin-top: 14px; padding: 11px 13px; border-radius: var(--r-md);
  border: 1px solid var(--line); color: var(--ink-2) !important;
  background: var(--surface-2); font-weight: 600; font-size: 13px;
  display: flex; align-items: center; gap: 9px;
}
.option-note.empty { border-color: var(--bad-line); background: var(--bad-soft); color: var(--bad) !important; }
.option-note b { color: var(--ink) !important; }
.count-chip {
  display: inline-grid; place-items: center; min-width: 22px; height: 22px; padding: 0 7px;
  border-radius: var(--r-pill); background: var(--accent); color: var(--on-accent) !important;
  font-size: 12px; font-weight: 800;
  animation: pop var(--mid) var(--ease-out) both;
}
.option-note.empty .count-chip { background: var(--bad); }

/* --------------------------------------------------------- ficha detalle --- */

.component-card {
  border: 1px solid var(--line); border-radius: var(--r-lg);
  padding: 16px 18px; background: var(--surface); box-shadow: var(--sh-2);
  animation: rise var(--mid) var(--ease-out) both;
}
.component-card.placeholder { border-style: dashed; background: var(--surface-2); box-shadow: none; }
.card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
.component-card h3 { margin: 0; font-size: 17px; font-weight: 800; color: var(--ink) !important; display: block; }
.component-card .brand { color: var(--muted) !important; font-size: 12.5px; font-weight: 600; margin-top: 2px; }
.component-card p { color: var(--muted) !important; margin: 6px 0 0; font-size: 13.5px; }
.component-card .price {
  color: var(--teal) !important; font-size: 22px; font-weight: 800; white-space: nowrap;
}
.spec-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin-top: 14px; }
.spec {
  border: 1px solid var(--line); border-radius: var(--r-sm);
  padding: 9px 10px; background: var(--surface-2);
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 40ms + 60ms);
}
.spec small { color: var(--muted) !important; display: block; font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em !important; }
.spec b { font-size: 13.5px; color: var(--ink) !important; display: block; margin-top: 2px; }

/* ------------------------------------------------------------ build list --- */

.build-list { display: grid; gap: 7px; }
.build-row {
  display: grid; grid-template-columns: 34px minmax(0, 1fr) auto; gap: 11px; align-items: center;
  padding: 9px 11px; border: 1px solid var(--line); border-radius: var(--r-md);
  background: var(--surface-2);
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 35ms);
  transition: border-color var(--fast) var(--ease), background var(--fast) var(--ease);
}
.build-row.filled { background: var(--surface); border-color: var(--line-strong); }
.build-row.pending { opacity: .72; border-style: dashed; }
.build-row .mini-icon {
  width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  background: var(--surface-3); color: var(--muted);
}
.build-row.filled .mini-icon { background: var(--accent-soft); color: var(--accent); }
.build-row strong { color: var(--ink) !important; font-size: 13px; display: block; }
.build-row span {
  display: block; color: var(--muted) !important; font-size: 11.5px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.build-row b { color: var(--ink) !important; font-size: 13px; font-variant-numeric: tabular-nums; }
.build-total {
  display: flex; align-items: baseline; justify-content: space-between;
  margin-top: 14px; padding-top: 14px; border-top: 1px dashed var(--line);
}
.build-total span { color: var(--muted) !important; font-size: 12.5px; font-weight: 650; }
.build-total b { font-size: 22px; font-weight: 800; color: var(--ink) !important; font-variant-numeric: tabular-nums; }

/* ------------------------------------------------------------ resultados --- */

.checks { display: grid; gap: 7px; }
.check {
  display: grid; grid-template-columns: 16px minmax(0, 1fr); gap: 10px; align-items: start;
  padding: 10px 12px; border-radius: var(--r-md);
  border: 1px solid var(--line); background: var(--surface-2);
  color: var(--ink-2) !important; font-weight: 500; font-size: 13px; line-height: 1.45;
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 45ms);
}
.check .tick { margin-top: 2px; }
.check b { color: var(--ink) !important; font-weight: 700; }
.check.ok   { border-color: var(--ok-line);   background: var(--ok-soft);   color: color-mix(in srgb, var(--ok) 75%, var(--ink)) !important; }
.check.bad  { border-color: var(--bad-line);  background: var(--bad-soft);  color: color-mix(in srgb, var(--bad) 72%, var(--ink)) !important; }
.check.warn { border-color: var(--warn-line); background: var(--warn-soft); color: color-mix(in srgb, var(--warn) 72%, var(--ink)) !important; }

.status-good { color: var(--ok) !important; font-weight: 800; }
.status-warn { color: var(--warn) !important; font-weight: 800; }
.status-bad  { color: var(--bad) !important; font-weight: 800; }

.engine-badge {
  margin-left: auto; font-size: 10.5px; font-weight: 700; padding: 4px 10px;
  border-radius: var(--r-pill); background: var(--accent-soft); color: var(--accent-ink) !important;
  display: inline-flex; align-items: center; gap: 6px;
}
.engine-badge::before {
  content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor;
  animation: beat 2.4s var(--ease) infinite;
}
.engine-badge.fallback { background: var(--warn-soft); color: var(--warn) !important; }

/* ------------------------------------------------------------- opciones --- */

#component_choice {
  margin: 14px 0 !important;
  border: 1px solid var(--line) !important;
  border-radius: var(--r-lg) !important;
  background: var(--surface) !important;
  padding: 16px !important;
  box-shadow: var(--sh-2);
}
#component_choice, #component_choice fieldset, #component_choice .wrap,
#component_choice .form, #component_choice .container {
  background: transparent !important; color: var(--ink) !important; border-color: transparent !important;
}
#component_choice > label, #component_choice legend, #component_choice .label-wrap span {
  color: var(--muted) !important; opacity: 1 !important;
  font-size: 11px !important; font-weight: 800 !important;
  text-transform: uppercase; letter-spacing: .06em !important;
}
#component_choice label {
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  padding: 12px 14px;
  background: var(--surface-2) !important;
  margin-bottom: 7px;
  color: var(--ink) !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  box-shadow: none;
  transition: border-color var(--fast) var(--ease), background var(--fast) var(--ease),
              transform var(--fast) var(--ease), box-shadow var(--fast) var(--ease);
}
#component_choice label:hover {
  border-color: var(--accent);
  background: var(--surface) !important;
  transform: translateX(3px);
  box-shadow: var(--sh-2);
}
#component_choice label:has(input:checked) {
  border-color: var(--accent);
  background: var(--accent-soft) !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 14%, transparent);
}
#component_choice label span, #component_choice label p {
  color: var(--ink) !important; opacity: 1 !important;
  white-space: normal !important; line-height: 1.4 !important;
}
#component_choice input[type="radio"] { accent-color: var(--accent); }

/* -------------------------------------------------------------- botones --- */

.gradio-container button {
  border-radius: var(--r-md) !important;
  font-weight: 700 !important;
  font-size: 13px !important;
  transition: transform var(--fast) var(--ease), box-shadow var(--fast) var(--ease),
              background var(--fast) var(--ease), border-color var(--fast) var(--ease) !important;
}
.gradio-container button:hover { transform: translateY(-1px); }
.gradio-container button:active { transform: translateY(0); }
button.primary-action {
  background: var(--accent) !important;
  color: var(--on-accent) !important;
  border: 1px solid var(--accent) !important;
  box-shadow: var(--sh-accent) !important;
}
button.primary-action:hover { background: var(--accent-ink) !important; }
button.ghost-action {
  background: var(--surface) !important;
  color: var(--ink-2) !important;
  border: 1px solid var(--line) !important;
}
button.ghost-action:hover { border-color: var(--line-strong) !important; background: var(--surface-2) !important; }
button.danger-action { background: var(--surface) !important; color: var(--bad) !important; border: 1px solid var(--bad-line) !important; }
button.danger-action:hover { background: var(--bad-soft) !important; }

.gradio-container .nav-row { gap: 8px !important; margin-top: 4px; }
.gradio-container .nav-row button { min-width: 0 !important; white-space: nowrap; }

/* --------------------------------------------------------------- tabs --- */

.tabs { background: transparent !important; }
.gradio-container [role="tablist"] {
  max-width: var(--shell); margin: 0 auto 4px !important;
  border-bottom: 1px solid var(--line) !important; gap: 2px !important;
}
.gradio-container [role="tab"] {
  color: var(--muted) !important; font-weight: 700 !important; font-size: 13.5px !important;
  border: none !important; background: transparent !important;
  padding: 10px 16px !important; border-radius: var(--r-sm) var(--r-sm) 0 0 !important;
  position: relative;
  transition: color var(--fast) var(--ease), background var(--fast) var(--ease) !important;
}
.gradio-container [role="tab"]:hover { color: var(--ink) !important; background: color-mix(in srgb, var(--surface) 70%, transparent) !important; }
.gradio-container [role="tab"][aria-selected="true"] { color: var(--accent) !important; background: var(--surface) !important; }
.gradio-container [role="tab"][aria-selected="true"]::after {
  content: ""; position: absolute; left: 12px; right: 12px; bottom: -1px; height: 2px;
  background: var(--accent); border-radius: 2px;
  animation: wipe var(--mid) var(--ease-out) both;
}

/* --------------------------------------------- encabezado de cada pestaña --- */

.tab-intro {
  max-width: var(--shell); margin: 0 auto 14px;
  padding: 18px 22px; border: 1px solid var(--line); border-radius: var(--r-lg);
  background: linear-gradient(135deg, var(--surface) 0%, var(--surface-2) 100%);
  box-shadow: var(--sh-1);
  animation: rise var(--mid) var(--ease-out) both;
}
.tab-intro h2 { margin: 0; font-size: 19px; font-weight: 800; color: var(--ink) !important; }
.tab-intro p { margin: 7px 0 0; color: var(--muted) !important; font-size: 13.5px; max-width: 84ch; line-height: 1.55; }
.tab-intro code {
  background: var(--surface-3); padding: 1px 6px; border-radius: 5px;
  font-size: 12.5px; color: var(--accent-ink) !important;
}
.hint-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 9px; margin-top: 14px; }
.hint {
  border: 1px solid var(--line); border-radius: var(--r-md); padding: 10px 12px;
  background: var(--surface); font-size: 12.5px; color: var(--muted) !important;
  animation: rise var(--mid) var(--ease-out) both;
  animation-delay: calc(var(--i, 0) * 45ms + 60ms);
  transition: border-color var(--fast) var(--ease), transform var(--fast) var(--ease);
}
.hint:hover { border-color: var(--accent); transform: translateY(-2px); }
.hint code { display: block; margin-bottom: 4px; background: none; padding: 0; font-size: 12.5px; font-weight: 700; color: var(--accent-ink) !important; }

/* ------------------------------------------ componentes propios de gradio --- */

.gradio-container .block, .gradio-container .form {
  border-radius: var(--r-lg) !important; border-color: var(--line) !important;
}
.gradio-container input, .gradio-container textarea, .gradio-container select {
  border-radius: var(--r-sm) !important;
  transition: border-color var(--fast) var(--ease), box-shadow var(--fast) var(--ease) !important;
}
.gradio-container input:focus, .gradio-container textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent) !important;
}
.gradio-container .tab-wrapper, .gradio-container .tabitem { border: none !important; background: transparent !important; padding: 0 !important; }
.gradio-container table { font-size: 12.5px !important; }
.gradio-container thead th { background: var(--surface-3) !important; font-weight: 800 !important; }

.panel > p { color: var(--muted) !important; font-size: 13.5px; margin: 0 0 4px; line-height: 1.55; max-width: 90ch; }
.panel > p code, .panel li code {
  background: var(--surface-3); padding: 1px 6px; border-radius: 5px;
  font-size: 12.5px; color: var(--accent-ink) !important;
}
.section-tag {
  display: inline-block; font-size: 10.5px; font-weight: 800;
  text-transform: uppercase; letter-spacing: .06em !important;
  color: var(--accent) !important; background: var(--accent-soft);
  padding: 3px 9px; border-radius: var(--r-pill); margin-bottom: 8px;
}
.gradio-container .example-row button {
  background: var(--surface) !important; color: var(--ink-2) !important;
  border: 1px solid var(--line) !important; font-size: 12.5px !important;
  font-weight: 600 !important; border-radius: var(--r-pill) !important;
}
.gradio-container .example-row button:hover {
  border-color: var(--accent) !important; color: var(--accent-ink) !important;
  background: var(--accent-soft) !important;
}

/* ------------------------------------------------- correcciones gradio 6 --- */

/* No hay variable de tema para esto, así que va por selector. Cubre las tres
   formas en que Gradio anida la etiqueta según el componente. */
.gradio-container .block > span,
.gradio-container .block > label > span,
.gradio-container .block > div > span,
.gradio-container fieldset > span {
  text-transform: uppercase;
  letter-spacing: .06em !important;
}

/* El selector de componentes va en una sola columna: las etiquetas llevan
   modelo, precio y specs, y en dos columnas se cortaban contra el borde. */
#component_choice .wrap:not(.default) {
  flex-direction: column !important;
  align-items: stretch !important;
  gap: 0 !important;
}
#component_choice label { width: 100% !important; }
#component_choice label > span { flex: 1 1 auto; }

/* La fila de acciones reparte el ancho en partes iguales. */
.gradio-container .example-row { flex-wrap: wrap !important; }

/* ----------------------------------------------------------- animaciones --- */

@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes pop  { 0% { opacity: 0; transform: scale(.82); } 65% { transform: scale(1.06); } 100% { opacity: 1; transform: scale(1); } }
@keyframes fill { from { width: 0; } }
@keyframes wipe { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes beat { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
@keyframes slide-bg { to { background-position: 200% 0; } }

/* Respeta a quien pidio menos movimiento en su sistema. */
@media (prefers-reduced-motion: reduce) {
  .gradio-container *, .gradio-container *::before, .gradio-container *::after {
    animation-duration: .01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: .01ms !important;
  }
}

/* ---------------------------------------------------------- responsive --- */

@media (max-width: 1180px) {
  .workspace { grid-template-columns: 1fr; }
  .spec-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .gradio-container { padding: 12px 14px 36px !important; }
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .progress-rail { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .rail-line { display: none; }
  .hero h1 { font-size: 22px; }
}
@media (max-width: 560px) {
  .progress-rail { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .metric-grid { grid-template-columns: 1fr; }
}
"""


def blank_selection() -> dict[str, str | None]:
    return {category: None for category in CATEGORIES}


def money(value: int | float) -> str:
    return f"${int(value):,}".replace(",", ".")


def clamp_step(step_index: int | float | None) -> int:
    return max(0, min(len(CATEGORIES) - 1, int(step_index or 0)))


def choice_label(category: str, item: dict[str, Any]) -> str:
    """Texto de cada opción del selector.

    gr.Radio solo acepta texto plano, así que la jerarquia se da con separadores
    y no con formato. `id_from_choice` compara contra esta misma cadena.
    """
    if category == "cpu":
        specs = f"{item['socket']} · {item['cores']}c/{item['threads']}t · {item['tdp']} W"
    elif category == "motherboard":
        specs = f"{item['socket']} · {item['ram_type']} · {item['form_factor']}"
    elif category == "ram":
        specs = f"{item['capacity_gb']} GB · {item['ram_type']} · {item['speed_mhz']} MHz"
    elif category == "gpu":
        specs = f"{item['vram_gb']} GB VRAM · {item['tdp']} W · {item['length_mm']} mm"
    elif category == "storage":
        specs = f"{item['capacity_gb']} GB · {item['interface']} · score {item['speed_score']}"
    elif category == "psu":
        specs = f"{item['wattage']} W · {item['certification']} · {item['form_factor']}"
    elif category == "case":
        specs = f"GPU hasta {item['max_gpu_length_mm']} mm · cooler hasta {item['max_cooler_height_mm']} mm"
    else:
        specs = f"{', '.join(item['supported_sockets'])} · {item['max_tdp']} W · {item['height_mm']} mm"
    return f"{item['model']}   ·   {money(item['price'])}   ·   {specs}"


def id_from_choice(category: str, label: str | None) -> str | None:
    if not label:
        return None
    for item in engine.components.get(category, []):
        if choice_label(category, item) == label:
            return item["id"]
    return None


def option_shortfall(category: str, item: dict[str, Any], selection: dict[str, str | None], max_budget: int) -> int:
    """Cuanto se pasaria del tope, como minimo, si se elige `item` y se completa la PC."""
    return engine.completion_shortfall({**selection, category: item["id"]}, max_budget)


def budget_aware_label(category: str, item: dict[str, Any], selection: dict[str, str | None], max_budget: int) -> str:
    """El texto de la opción, con un aviso si elegirla deja la PC imposible de
    completar dentro del presupuesto. Solo avisa: el modo experto permite
    explorar, y la decisión queda en manos del usuario."""
    label = choice_label(category, item)
    candidate = {**selection, category: item["id"]}
    blocked = engine.blocked_category(candidate)
    if blocked:
        label += f"   ·   ⚠ sin {CATEGORY_LABELS[blocked].lower()} compatible para completar"
        return label
    shortfall = option_shortfall(category, item, selection, max_budget)
    if shortfall:
        label += f"   ·   ⚠ no alcanza para completar (+{money(shortfall)})"
    return label


def step_choices(category: str, selection: dict[str, str | None], max_budget: int = 0) -> list[tuple[str, str]]:
    """Opciones del paso como (texto visible, valor). El valor es siempre
    `choice_label`, para que `id_from_choice` siga encontrando el componente
    aunque el texto visible lleve el aviso de presupuesto."""
    return [
        (budget_aware_label(category, item, selection, max_budget), choice_label(category, item))
        for item in engine.compatible_options(category, selection)
    ]


def progress_percent(selection: dict[str, str | None]) -> int:
    return round((len(CATEGORIES) - len(engine.missing_categories(selection))) / len(CATEGORIES) * 100)


def budget_state(selection: dict[str, str | None], max_budget: int, min_budget: int = 0) -> tuple[str, str]:
    if budget_range_error(min_budget, max_budget):
        return "bad", "Rango inválido"
    total = engine.total_cost(selection)
    if max_budget <= 0:
        return "warn", "Sin límite"
    if total > max_budget:
        return "bad", "Excedido"
    if total >= max_budget * 0.9:
        return "warn", "Al límite"
    return "good", "En rango"


def progress_html(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int) -> str:
    total = engine.total_cost(selection)
    percent = progress_percent(selection)
    state, budget_label = budget_state(selection, max_budget, min_budget)

    # Una sola pasada de compatibilidad para todo el encabezado: con Prolog
    # conectado, recalcularla por cada paso serian decenas de consultas por render.
    checks = engine.compatibility_checks(selection)
    conflicting = {category for check in checks if not check.ok for category in check.categories}
    compatible = not conflicting
    compatibility_label = "Sin conflictos" if compatible else f"{len(conflicting)} en conflicto"
    compatibility_class = "good" if compatible else "bad"

    budget_width = min(100, round(total / max_budget * 100)) if max_budget else 0
    min_marker = min(100, round(min_budget / max_budget * 100)) if max_budget and min_budget else 0
    over = " over" if max_budget and total > max_budget else ""

    pills = []
    for index, category in enumerate(CATEGORIES):
        item = engine.by_id(category, selection.get(category))
        classes = ["step-pill"]
        if item:
            classes.append("done")
        if item and category in conflicting:
            classes.append("warn")
        if index == step_index:
            classes.append("active")
        pills.append(
            f"""
            <div class="{' '.join(classes)}" style="--i:{index}">
              <div class="step-num">{index + 1}</div>
              <div class="step-icon">{icon(category, 19)}</div>
              <div class="step-title">{CATEGORY_LABELS[category]}</div>
              <div class="step-value">{item["model"] if item else "Pendiente"}</div>
            </div>
            """
        )

    metrics = [
        (f"{percent}%", "Progreso", ""),
        (money(total), "Costo acumulado", ""),
        (budget_label, f"Tope {money(max_budget or 0)}", f"status-{state}"),
        (compatibility_label, "Compatibilidad", f"status-{compatibility_class}"),
    ]
    metric_html = "".join(
        f'<div class="metric" style="--i:{index}"><b class="{css}">{value}</b><span>{label}</span></div>'
        for index, (value, label, css) in enumerate(metrics)
    )

    return f"""
    <div class="app-shell">
      <section class="hero">
        <div class="hero-top">
          <div>
            <h1>Constructor inteligente de PC</h1>
            <p>Elegí los componentes en el orden que quieras. El sistema experto filtra por
            compatibilidad, evalúa si sirven para <b>{profile_label(use_case)}</b> y controla el presupuesto.</p>
          </div>
        </div>
        <div class="metric-grid">{metric_html}</div>
        <div class="budget-wrap">
          <div class="budget-scale"><span>{money(0)}</span><span>{money(max_budget or 0)}</span></div>
          <div class="budget-bar">
            {f'<div class="budget-min" style="--min:{min_marker}%"></div>' if min_marker else ''}
            <div class="budget-fill{over}" style="--w:{budget_width}%"></div>
          </div>
        </div>
      </section>
      <section class="rail-wrap">
        <div class="rail-line"><i style="--w:{percent}%"></i></div>
        <div class="progress-rail">{''.join(pills)}</div>
      </section>
    </div>
    """


def step_header_html(selection: dict[str, str | None], step_index: int) -> str:
    category = CATEGORIES[step_index]
    options_count = len(engine.compatible_options(category, selection))
    empty = " empty" if options_count == 0 else ""
    note = (
        "opciones compatibles con lo que ya elegiste."
        if options_count
        else "opciones: ningún componente de esta categoría es compatible con la selección actual."
    )
    return f"""
    <div class="panel">
      <div class="step-head">
        <div class="step-head-icon">{icon(category, 26)}</div>
        <div>
          <span class="eyebrow">Paso {step_index + 1} de {len(CATEGORIES)}</span>
          <h2>Elegir {CATEGORY_LABELS[category]}</h2>
          <p>{STEP_REASONS[category]}</p>
        </div>
      </div>
      <div class="option-note{empty}">
        <span class="count-chip">{options_count}</span> {note}
      </div>
      {context_actions_html(engine, selection, category)}
    </div>
    """


def component_detail_html(selection: dict[str, str | None], step_index: int) -> str:
    category = CATEGORIES[step_index]
    item = engine.by_id(category, selection.get(category))
    if not item:
        return f"""
        <div class="component-card placeholder">
          <h3>Sin selección en este paso</h3>
          <p>Elegí una de las opciones de arriba para ver sus atributos, cuánto suma al
          presupuesto y que reglas de compatibilidad quedan involucradas.</p>
        </div>
        """
    spec_html = "".join(
        f'<div class="spec" style="--i:{index}"><small>{name}</small><b>{value}</b></div>'
        for index, (name, value) in enumerate(specs_for(category, item))
    )
    return f"""
    <div class="component-card">
      <div class="card-head">
        <div>
          <h3>{item["model"]}</h3>
          <div class="brand">{item["brand"]} · {CATEGORY_LABELS[category]}</div>
        </div>
        <div class="price">{money(item["price"])}</div>
      </div>
      <div class="spec-grid">{spec_html}</div>
    </div>
    """


def specs_for(category: str, item: dict[str, Any]) -> list[tuple[str, Any]]:
    if category == "cpu":
        return [("Socket", item["socket"]), ("Núcleos / hilos", f"{item['cores']} / {item['threads']}"), ("TDP", f"{item['tdp']} W"), ("Score", item["score"])]
    if category == "motherboard":
        return [("Socket", item["socket"]), ("RAM", item["ram_type"]), ("Formato", item["form_factor"]), ("M.2", item["m2_slots"])]
    if category == "ram":
        return [("Tipo", item["ram_type"]), ("Capacidad", f"{item['capacity_gb']} GB"), ("Velocidad", f"{item['speed_mhz']} MHz"), ("Módulos", item["modules"])]
    if category == "gpu":
        return [("VRAM", f"{item['vram_gb']} GB"), ("TDP", f"{item['tdp']} W"), ("Largo", f"{item['length_mm']} mm"), ("Score", item["score"])]
    if category == "storage":
        return [("Tipo", item["storage_type"]), ("Interfaz", item["interface"]), ("Capacidad", f"{item['capacity_gb']} GB"), ("Score", item["speed_score"])]
    if category == "psu":
        return [("Potencia", f"{item['wattage']} W"), ("Certificación", item["certification"]), ("Formato", item["form_factor"]), ("Conectores", ", ".join(item["gpu_connectors"]))]
    if category == "case":
        return [("Motherboards", ", ".join(item["supported_motherboards"])), ("GPU max", f"{item['max_gpu_length_mm']} mm"), ("Cooler max", f"{item['max_cooler_height_mm']} mm"), ("PSU", ", ".join(item["psu_form_factors"]))]
    return [("Sockets", ", ".join(item["supported_sockets"])), ("TDP max", f"{item['max_tdp']} W"), ("Altura", f"{item['height_mm']} mm"), ("Marca", item["brand"])]


def build_html(selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
    rows = []
    for index, category in enumerate(CATEGORIES):
        item = engine.by_id(category, selection.get(category))
        rows.append(
            f"""
            <div class="build-row {"filled" if item else "pending"}" style="--i:{index}">
              <div class="mini-icon">{icon(category, 18)}</div>
              <div>
                <strong>{CATEGORY_LABELS[category]}</strong>
                <span>{item["model"] if item else "Pendiente"}</span>
              </div>
              <b>{money(item["price"]) if item else "—"}</b>
            </div>
            """
        )
    missing = len(engine.missing_categories(selection))
    faltan = "Configuración completa" if not missing else f"Faltan {missing} de {len(CATEGORIES)}"
    return f"""
    <div class="panel">
      <h3>Build actual</h3>
      <div class="build-list">{''.join(rows)}</div>
      <div class="build-total">
        <span>{faltan}</span>
        <b>{money(engine.total_cost(selection))}</b>
      </div>
    </div>
    """


def expert_html(selection: dict[str, str | None], use_case: str, min_budget: int, max_budget: int) -> str:
    """Los tres niveles del sistema experto, separados y en orden:
    compatibilidad (puede funcionar), adecuación (sirve para el uso) y
    presupuesto (es una buena eleccion)."""
    checks = engine.compatibility_checks(selection)
    adequacy = engine.adequacy(selection, use_case)

    def render(items: list[Any], empty_message: str, bad_kind: str) -> str:
        if not items:
            return f'<div class="check">{status_icon("info")}<div>{empty_message}</div></div>'
        out = []
        for index, item in enumerate(items):
            kind = "ok" if item.ok else bad_kind
            # El mensaje viene como "Prefijo: detalle"; el prefijo va en negrita.
            head, _, tail = item.message.partition(": ")
            body = f"<b>{head}.</b> {tail}" if tail else item.message
            out.append(
                f'<div class="check {kind}" style="--i:{index}">{status_icon(kind)}<div>{body}</div></div>'
            )
        return "".join(out)

    budget_state_class, _ = budget_state(selection, max_budget, min_budget)
    budget_kind = {"good": "ok", "warn": "warn", "bad": "bad"}[budget_state_class]

    # Lo que falta para terminar la PC, no solo lo gastado: si no, el usuario
    # puede gastar casi todo en las primeras piezas y quedarse sin presupuesto.
    completion = ""
    missing = engine.missing_categories(selection)
    minimum = engine.min_completion_cost(selection)
    blocked = engine.blocked_category(selection) if missing else None
    if blocked:
        completion = (
            f'<div class="check bad">{status_icon("bad")}<div><b>No se puede completar.</b> '
            f"Ningún componente de {CATEGORY_LABELS[blocked]} es compatible con lo que elegiste. "
            f"Cambiá alguna de las piezas elegidas.</div></div>"
        )
    elif missing and max_budget > 0 and minimum is not None and not budget_range_error(min_budget, max_budget):
        if minimum > max_budget:
            completion = (
                f'<div class="check bad">{status_icon("bad")}<div><b>No alcanza para completar.</b> '
                f"Con lo elegido, terminar la PC cuesta como mínimo {money(minimum)}: "
                f"{money(minimum - max_budget)} más que el tope. Cambiá alguna pieza por una más económica.</div></div>"
            )
        else:
            completion = (
                f'<div class="check ok">{status_icon("ok")}<div><b>Se puede completar.</b> '
                f"Terminar la PC cuesta como mínimo {money(minimum)}; quedan "
                f"{money(max_budget - minimum)} de margen sobre ese mínimo.</div></div>"
            )

    return f"""
    <div class="panel">
      <h3>Diagnóstico experto
        <span class="engine-badge {"" if engine.prolog_available else "fallback"}">motor: {engine.reasoner}</span>
      </h3>
      {f'<p class="guided-notice bad">{html.escape(bridge.error)}</p>' if bridge.error else ''}
      <h4>1 · Compatibilidad</h4>
      <div class="checks">{render(checks, "Elegí al menos dos componentes relacionados para validar compatibilidad.", "bad")}</div>
      <h4>2 · Adecuación a {profile_label(use_case)}</h4>
      <div class="checks">{render(adequacy, "Elegí componentes para evaluar si sirven para el uso seleccionado.", "warn")}</div>
      <h4>3 · Presupuesto</h4>
      <div class="checks">
        <div class="check {budget_kind}">{status_icon(budget_kind)}<div>{engine.budget_status(selection, min_budget, max_budget)}</div></div>
        {completion}
      </div>
    </div>
    """


def current_choice_update(selection: dict[str, str | None], step_index: int, max_budget: int = 0) -> Any:
    category = CATEGORIES[step_index]
    choices = step_choices(category, selection, max_budget)
    item = engine.by_id(category, selection.get(category))
    value = choice_label(category, item) if item else None
    if value and value not in [plain for _, plain in choices]:
        choices = [(budget_aware_label(category, item, selection, max_budget), value), *choices]
    return gr.update(label=f"Opciones compatibles de {CATEGORY_LABELS[category]}", choices=choices, value=value)


def guided_updates(selection, step, use_case, budget, budget_valid=True):
    heading, cards, summary = guided_content(engine, selection, step, budget, use_case)
    if bridge.error:
        summary += '<div class="guided-notice">Motor de respaldo Python activo. Revisá el estado en la pestaña Prolog.</div>'
    return [heading, cards, summary,
            scene_state(engine, selection, CATEGORIES[step]),
            gr.update(interactive=step > 0),
            gr.update(value="Revisar mi PC ✓" if step == len(CATEGORIES)-1 else "Continuar →",
                      interactive=bool(selection.get(CATEGORIES[step])) and (step<len(CATEGORIES)-1 or budget_valid))]


def select_direct_component(category, value, selection, step, use_case, low, high):
    selection = dict(selection or blank_selection())
    selection[category] = value if engine.by_id(category, value) else None
    return render_state(selection, CATEGORIES.index(category), use_case, low, high)


def select_guided_component(value, selection, step, use_case, low, high):
    return select_direct_component(CATEGORIES[clamp_step(step)], value, selection, step, use_case, low, high)


def select_guided_card(selection, step, use_case, low, high, evt: gr.EventData):
    category = evt._data.get('category')
    value = evt._data.get('component_id')
    if category != CATEGORIES[clamp_step(step)]:
        return render_state(selection, step, use_case, low, high)
    valid = {item['id'] for item in engine.compatible_options(category, selection or {})}
    if value not in valid:
        gr.Warning('La opción ya no es compatible con la selección actual.')
        return render_state(selection, step, use_case, low, high)
    return select_direct_component(category, value, selection, step, use_case, low, high)


def pick_profile(selection, step, use_case, low, high, evt: gr.EventData):
    profile = evt._data.get('profile')
    if profile not in PROFILES:
        profile = use_case
    return [profile, profile_picker_html(profile), *render_state(selection, step, profile, low, high)]


def apply_budget_saving(selection, step, use_case, low, high, evt: gr.EventData):
    data = evt._data
    category, value = data.get('category'), data.get('component_id')
    old = engine.by_id(category, (selection or {}).get(category)) if category in CATEGORIES else None
    item = engine.by_id(category, value) if category in CATEGORIES else None
    candidate = {**(selection or {}), category:value}
    if not old or not item or old['id'] != data.get('old_id') or item['price'] >= old['price'] or not engine.is_compatible(candidate):
        gr.Warning('La sugerencia cambió; revisá las opciones actualizadas.')
        return render_state(selection, step, use_case, low, high)
    return render_state(candidate, CATEGORIES.index(category), use_case, low, high)


def advance_guided(selection, step, use_case, low, high):
    selection = selection or blank_selection()
    if not selection.get(CATEGORIES[clamp_step(step)]):
        gr.Warning("Elegí un componente para continuar.")
        return render_state(selection, step, use_case, low, high)
    if step == len(CATEGORIES)-1:
        error = budget_range_error(low, high)
        if error:
            gr.Warning(error)
            return render_state(selection, step, use_case, low, high)
        missing = engine.missing_categories(selection)
        if missing:
            gr.Info("Todavía faltan piezas. Vamos a completar tu PC.")
            step = CATEGORIES.index(missing[0])
        else:
            result = render_state(selection, step, use_case, low, high)
            result[-1], _ = create_build_report(engine, selection, use_case, int(low or 0), int(high or 0), REPORT_DIR)
            return result
        return render_state(selection, step, use_case, low, high)
    return move_step(1, selection, step, use_case, low, high)


def render_state(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    step_index = clamp_step(step_index)
    selection = selection or blank_selection()
    budget_error = budget_range_error(min_budget, max_budget)
    feedback = budget_feedback_html(min_budget, max_budget)
    def amount(value):
        try:
            return int(value or 0)
        except (TypeError, ValueError, OverflowError):
            return 0
    low, high = amount(min_budget), amount(max_budget)
    return [
        selection,
        step_index,
        progress_html(selection, step_index, use_case, low, high),
        step_header_html(selection, step_index),
        current_choice_update(selection, step_index, high),
        component_detail_html(selection, step_index),
        build_html(selection, use_case, low, high),
        expert_html(selection, use_case, low, high),
        *guided_updates(selection, step_index, use_case, high, not budget_error),
        *[gr.update(choices=[(budget_aware_label(cat, item, selection, high), item["id"]) for item in engine.components[cat]], value=selection.get(cat)) for cat in CATEGORIES],
        build_tools_html(selection),
        feedback,
        gr.update(interactive=not budget_error),
        gr.update(interactive=not budget_error),
        "", # Invalidate a previously generated summary when the selection changes.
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
    if step_name == "Validación":
        return render_state(selection, len(CATEGORIES) - 1, use_case, min_budget, max_budget)
    return render_state(selection, CATEGORIES.index(category), use_case, min_budget, max_budget)


def recommend_build(selection, step_index, use_case, min_budget, max_budget):
    error = budget_range_error(min_budget, max_budget)
    if error:
        gr.Warning(error)
        return render_state(selection, step_index, use_case, min_budget, max_budget)
    recommended, message = engine.recommend_build(use_case, int(max_budget or 0))
    if not recommended:
        gr.Warning(message)
        return render_state(selection or blank_selection(), step_index, use_case, min_budget, max_budget)
    return render_state(recommended, len(CATEGORIES) - 1, use_case, min_budget, max_budget)


def reset_config(use_case: str, min_budget: int, max_budget: int):
    return render_state(blank_selection(), 0, use_case, min_budget, max_budget)


def navigate_build_stage(selection, step, use_case, low, high, evt: gr.EventData):
    category = evt._data.get('category')
    if category in CATEGORIES:
        step = CATEGORIES.index(category)
    return render_state(selection, step, use_case, low, high)


def remove_current_component(selection, step, use_case, low, high, evt: gr.EventData):
    step = clamp_step(step)
    if evt._data.get('category') != CATEGORIES[step]:
        return render_state(selection, step, use_case, low, high)
    updated = edit_build_selection(selection, 'remove', CATEGORIES[step])
    return render_state(updated, step, use_case, low, high)


def confirm_build_edit(selection, step, use_case, low, high, evt: gr.EventData):
    action = evt._data.get('action')
    if action not in ('platform', 'reset'):
        return render_state(selection, step, use_case, low, high)
    return render_state(edit_build_selection(selection, action), 0, use_case, low, high)


def refresh_config(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    return render_state(selection or blank_selection(), step_index, use_case, min_budget, max_budget)


def label_to_category(label: str) -> str:
    reverse = {value: key for key, value in CATEGORY_LABELS.items()}
    return reverse.get(label, "cpu")


def category_table(category_label: str):
    category = label_to_category(category_label)
    return pd.DataFrame(engine.table_rows(category))


# --- Editor de componentes --------------------------------------------------
#
# El formulario se arma desde COMPONENT_SCHEMA: hay tantos cuadros de texto como
# campos tenga la categoria mas grande, y en cada cambio de categoria se les
# reasigna etiqueta, ayuda y visibilidad. Asi no hay que escribir JSON a mano,
# que era como se colaban componentes incompletos.

MAX_FIELDS = max(len(fields) for fields in COMPONENT_SCHEMA.values())
NEW_COMPONENT = "+  Componente nuevo"


def component_choices(category: str) -> list[str]:
    return [NEW_COMPONENT] + [f"{item['model']}  ·  {item['id']}" for item in engine.components[category]]


def id_from_picker(choice: str | None) -> str | None:
    if not choice or choice == NEW_COMPONENT:
        return None
    return choice.rsplit("·", 1)[-1].strip()


def field_updates(category: str, item: dict[str, Any] | None) -> list[Any]:
    """Reconfigura los cuadros del formulario para la categoría dada."""
    schema = COMPONENT_SCHEMA[category]
    updates = []
    for index in range(MAX_FIELDS):
        if index >= len(schema):
            updates.append(gr.update(visible=False, value="", info=None))
            continue
        field, kind, label, help_text = schema[index]
        value = ""
        if item is not None:
            raw = item.get(field, "")
            if kind == "lista":
                value = ", ".join(raw) if isinstance(raw, list) else str(raw)
            elif kind == "booleano":
                value = "sí" if raw else "no"
            else:
                value = str(raw)
        updates.append(gr.update(
            visible=True,
            label=label,
            info=help_text or None,
            value=value,
            # El id identifica al componente: al editar uno existente se bloquea
            # para no crear un duplicado sin querer.
            interactive=not (field == "id" and item is not None),
        ))
    return updates


def editor_feedback(kind: str, message: str) -> str:
    return f"""
    <div class="checks" style="margin-top:4px">
      <div class="check {kind}">{status_icon(kind)}<div>{message}</div></div>
    </div>
    """


def editor_hint(category: str) -> str:
    total = len(engine.components[category])
    return editor_feedback(
        "info",
        f"{CATEGORY_LABELS[category]}: {total} componentes cargados. "
        "Elegí uno para editarlo, o <b>Componente nuevo</b> para agregar.",
    )


def on_category(category_label: str):
    category = label_to_category(category_label)
    return [
        gr.update(choices=component_choices(category), value=NEW_COMPONENT),
        category_table(category_label),
        editor_hint(category),
        *field_updates(category, None),
    ]


def on_pick(category_label: str, choice: str | None):
    category = label_to_category(category_label)
    item = engine.by_id(category, id_from_picker(choice))
    if item is None:
        message = editor_feedback("info", f"Nuevo {CATEGORY_LABELS[category]}: completá todos los campos.")
    else:
        message = editor_feedback("info", f"Editando <b>{item['model']}</b>. El ID no se puede cambiar.")
    return [message, *field_updates(category, item)]


def save_component(category_label: str, choice: str | None, *values):
    """Valida el formulario y guarda. Nada entra sin cumplir el esquema."""
    category = label_to_category(category_label)
    schema = COMPONENT_SCHEMA[category]
    raw = {field: values[index] for index, (field, *_rest) in enumerate(schema)}

    component, errors = engine.parse_component(category, raw)
    if errors:
        detalle = "<br>".join(f"· {error}" for error in errors)
        return [
            editor_feedback("bad", f"<b>No se guardó.</b><br>{detalle}"),
            gr.update(),
            category_table(category_label),
        ]

    existing = engine.by_id(category, component["id"])
    creando = id_from_picker(choice) is None
    if creando and existing is not None:
        return [
            editor_feedback("bad", f"<b>No se guardó.</b> Ya existe un componente con el id '{component['id']}'."),
            gr.update(),
            category_table(category_label),
        ]

    ok, message = engine.upsert_component(category, component)
    bridge.refresh_facts()
    choices = component_choices(category)
    if ok:
        picker = gr.update(choices=choices, value=f"{component['model']}  ·  {component['id']}")
    else:
        picker = gr.update(choices=choices)
    return [editor_feedback("ok" if ok else "bad", message), picker, category_table(category_label)]


def remove_component(category_label: str, choice: str | None):
    category = label_to_category(category_label)
    component_id = id_from_picker(choice)
    if component_id is None:
        return [
            editor_feedback("warn", "Elegí un componente de la lista para eliminarlo."),
            gr.update(),
            category_table(category_label),
            *field_updates(category, None),
        ]
    ok, message = engine.delete_component(category, component_id)
    bridge.refresh_facts()
    return [
        editor_feedback("ok" if ok else "bad", message),
        gr.update(choices=component_choices(category), value=NEW_COMPONENT),
        category_table(category_label),
        *field_updates(category, None),
    ]


def refresh_after_edit(selection: dict[str, str | None], step_index: int, use_case: str, min_budget: int, max_budget: int):
    """Tras tocar el catálogo hay que revalidar la configuración actual: puede
    haber quedado apuntando a un componente que ya no existe."""
    selection = dict(selection or blank_selection())
    for category in CATEGORIES:
        if selection.get(category) and engine.by_id(category, selection[category]) is None:
            selection[category] = None
    return render_state(selection, step_index, use_case, min_budget, max_budget)


def prolog_status_html() -> str:
    if engine.prolog_available:
        return f"""
        <div class="panel">
          <h3>Motor de inferencia
            <span class="engine-badge">conectado</span>
          </h3>
          <div class="checks">
            <div class="check ok" style="--i:0">{status_icon("ok")}<div>
              <b>SWI-Prolog respondiendo.</b> Las reglas de compatibilidad las resuelve
              <code>prolog/knowledge_base.pl</code>, no el código Python.</div></div>
            <div class="check" style="--i:1">{status_icon("info")}<div>
              Los hechos se generan desde <code>data/components.json</code> hacia
              <code>prolog/generated_facts.pl</code> al arrancar la app y cada vez que
              editás la base de componentes.</div></div>
          </div>
        </div>
        """
    return f"""
    <div class="panel">
      <h3>Motor de inferencia
        <span class="engine-badge fallback">no disponible</span>
      </h3>
      <div class="checks">
        <div class="check bad" style="--i:0">{status_icon("bad")}<div>
          <b>SWI-Prolog no disponible.</b> {html.escape(bridge.error)}</div></div>
        <div class="check" style="--i:1">{status_icon("info")}<div>
          La app sigue funcionando con el motor Python equivalente de
          <code>src/expert_engine.py</code>.</div></div>
      </div>
    </div>
    """


def run_prolog_query(goal: str) -> str:
    """Ejecuta una consulta cruda contra el motor y muestra las sustituciones."""
    goal = (goal or "").strip().rstrip(".")
    if not goal:
        return "Escribí una consulta, por ejemplo: compatible_cpu_mb('ryzen_7_7700', MB)"
    if not engine.prolog_available:
        return f"Prolog no está disponible en este entorno.\n{bridge.error}"
    try:
        answers = bridge.query(goal)
    except Exception as exc:
        return f"La consulta fallo:\n{exc}"
    if not answers:
        return "false.\n\nProlog no encontró ninguna solución."
    if answers == [{}]:
        return "true.\n\nLa meta se cumple, sin variables que instanciar."
    lines = [f"{len(answers)} solución(es):", ""]
    for answer in answers:
        lines.append("  " + ",  ".join(f"{name} = {value}" for name, value in answer.items()))
    if len(answers) == 100:
        lines.append("\nSe muestran como máximo 100 soluciones. Acotá la consulta para ver otras.")
    return "\n".join(lines)


def prolog_rules_text() -> str:
    return (ROOT / "prolog" / "knowledge_base.pl").read_text(encoding="utf-8")


def prolog_facts_text() -> str:
    path = ROOT / "prolog" / "generated_facts.pl"
    return path.read_text(encoding="utf-8") if path.exists() else "Todavía no se generaron hechos."


def reconnect_prolog():
    with PROLOG_LOCK:
        bridge.connect()
    return prolog_status_html(), prolog_facts_text()


def tab_intro(title: str, body: str, hints: list[tuple[str, str]] | None = None) -> str:
    """Encabezado de pestaña: que es esto y para que sirve."""
    hint_html = ""
    if hints:
        cards = "".join(
            f'<div class="hint" style="--i:{index}"><code>{code}</code>{text}</div>'
            for index, (code, text) in enumerate(hints)
        )
        hint_html = f'<div class="hint-grid">{cards}</div>'
    return f"""
    <div class="tab-intro">
      <h2>{title}</h2>
      <p>{body}</p>
      {hint_html}
    </div>
    """


def section(tag: str, title: str, body: str) -> str:
    return f"""
    <div class="panel">
      <span class="section-tag">{tag}</span>
      <h3>{title}</h3>
      <p>{body}</p>
    </div>
    """


def turing_demo(cpu_socket: str, mb_socket: str):
    trace, data = simulation_data(cpu_socket, mb_socket)
    return trace, turing_data_html(data)


def automaton_demo(events: str) -> str:
    automaton = Automaton()
    parsed_events = [event.strip() for event in events.split(",") if event.strip()]
    state, trace = automaton.run(parsed_events)
    return f"Estado final: {state}\n\n" + "\n".join(trace)


def complexity_demo(max_per_category: int, budget: int, use_case: str):
    rows = run_complexity_experiment(engine, use_case, int(budget), int(max_per_category))
    return pd.DataFrame(rows).rename(columns={"por_categoria":"Por categoría", "validas":"Válidas"})


with gr.Blocks(title="Sistema Experto de PCs", fill_width=True) as demo:
    selection_state = gr.State(blank_selection())
    step_state = gr.State(0)

    use_case = gr.State("Gaming")
    with gr.Row(elem_id="settings_bar"):
        profile_picker = gr.HTML(profile_picker_html("Gaming"), elem_id="profile_picker", js_on_load=PROFILE_JS)
        with gr.Column(scale=1, min_width=300, elem_id="budget_panel"):
            with gr.Row(elem_id="budget_fields"):
                min_budget = gr.Number(value=900, minimum=0, precision=0, label="$ Mínimo (USD)")
                max_budget = gr.Number(value=1500, minimum=0, precision=0, label="$ Máximo (USD)")
            budget_feedback = gr.HTML(budget_feedback_html(900, 1500), elem_id="budget_feedback", js_on_load=BUDGET_JS)

    with gr.Tab("Configurador"):
        with gr.Row(elem_id="builder_heading"):
            gr.HTML('<div class="studio-intro"><div><h1>Configurador de PC</h1><p>Selección de componentes, compatibilidad y presupuesto.</p></div></div>', scale=1)
            mode_picker = gr.Radio(["Básico · guiado 3D", "Experto · todos los datos"], value="Básico · guiado 3D", show_label=False, elem_id="mode_picker", scale=0, min_width=390)
        # Cambiar visible en una Column desmonta su iframe en Gradio.
        # Usar CSS mantiene la cámara, recursos GPU y animaciones existentes.
        scene_data = gr.HTML(elem_id="scene_state", js_on_load=SCENE_EVENTS_JS)
        with gr.Column(elem_id="guided_mode") as guided_mode:
            with gr.Row(elem_id="guided_layout"):
                with gr.Column(scale=7, min_width=320):
                    gr.HTML(studio_html(ROOT), padding=False)
                with gr.Column(scale=4, min_width=300, elem_id="guided_controls"):
                    guided_header = gr.HTML(elem_id="guided_header", js_on_load=HEADER_JS)
                    guided_choices = gr.HTML(elem_id="guided_choices", js_on_load=CARDS_JS)
                    guided_status = gr.HTML(js_on_load=SAVINGS_JS)
                    with gr.Row():
                        guided_prev = gr.Button("Volver", elem_id="guided_prev", scale=1)
                        guided_next = gr.Button("Continuar →", elem_id="guided_next", scale=2)
                    guided_auto = gr.Button("Generar armado automático…", elem_id="guided_auto")
                    guided_tools = gr.HTML(js_on_load=BUILD_TOOLS_JS, elem_id="guided_build_tools")
        with gr.Column(elem_id="expert_mode") as expert_mode:
            with gr.Accordion("Selección directa · todos los componentes", open=True):
                direct_selectors = []
                for row in range(2):
                    with gr.Row():
                        for cat in CATEGORIES[row*4:row*4+4]:
                            direct_selectors.append(gr.Dropdown(label=CATEGORY_LABELS[cat], choices=[], value=None, interactive=True, elem_classes=["expert-selector"], filterable=True))
            progress = gr.HTML()
            with gr.Row(elem_classes=["workspace"]):
                with gr.Column(scale=7):
                    step_header = gr.HTML(elem_id="expert_step_header", js_on_load=HEADER_JS)
                    component_choice = gr.Radio(label="Opciones compatibles", choices=[], elem_id="component_choice")
                    selected_detail = gr.HTML()
                    # Dos filas: primero navegar entre pasos, despues las acciones
                    # sobre la configuracion entera. Los cinco juntos no entraban.
                    with gr.Row(elem_classes=["nav-row"]):
                        prev_button = gr.Button("‹ Anterior", elem_classes=["ghost-action"])
                        next_button = gr.Button("Siguiente ›", elem_classes=["primary-action"])
                    with gr.Row(elem_classes=["nav-row"]):
                        recommended_button = gr.Button("Ir al paso recomendado", elem_classes=["ghost-action"])
                        recommend_button = gr.Button("Armar automáticamente", elem_classes=["ghost-action"])
                        reset_button = gr.Button("Reiniciar armado…", elem_classes=["danger-action"], elem_id="expert_reset_build")
                with gr.Column(scale=4):
                    build_panel = gr.HTML()
                    expert_panel = gr.HTML()

    with gr.Tab("Base de componentes"):
        gr.HTML(tab_intro(
            "Base de componentes",
            "El catálogo que alimenta todo el sistema. Cada categoría tiene sus propios campos "
            "y <b>todos son obligatorios</b>: un componente incompleto rompe la validación de "
            "compatibilidad y la exportación a Prolog, así que el formulario no deja guardar "
            "hasta que este completo. Lo que guardes se escribe en <code>data/components.json</code> "
            "y se regenera como hechos Prolog al instante, sin reiniciar la app.",
        ))
        with gr.Row():
            editor_category = gr.Dropdown(list(CATEGORY_LABELS.values()), value="CPU", label="Categoría")
            component_picker = gr.Dropdown(component_choices("cpu"), value=NEW_COMPONENT, label="Componente a editar")
        editor_status = gr.HTML(editor_hint("cpu"))

        # Tantos cuadros como campos tenga la categoria mas grande; en cada
        # cambio de categoria se les reasigna etiqueta, ayuda y visibilidad.
        field_boxes: list[Any] = []
        for _row in range((MAX_FIELDS + 2) // 3):
            with gr.Row():
                for _slot in range(3):
                    field_boxes.append(gr.Textbox(label="", visible=False))

        with gr.Row(elem_classes=["nav-row"]):
            save_button = gr.Button("Guardar componente", elem_classes=["primary-action"])
            delete_button = gr.Button("Eliminar el seleccionado", elem_classes=["danger-action"])
            revert_button = gr.Button("Descartar cambios", elem_classes=["ghost-action"])

        components_table = gr.Dataframe(
            value=category_table("CPU"), label="Catálogo actual", interactive=False, wrap=True,
        )

    with gr.Tab("Prolog"):
        gr.HTML(tab_intro(
            "Motor Prolog en vivo",
            "Acá se ve el sistema experto razonando. Lo que está entre comillas es un dato "
            "concreto; lo que empieza con mayúscula es una <b>variable</b>, y ahí está la gracia: "
            "la misma regla contesta preguntas distintas según donde pongas la variable.",
            [
                ("compatible_cpu_mb('ryzen_7_7700', MB)", "Que motherboards le sirven a ese CPU"),
                ("compatible_cpu_mb(CPU, 'msi_b650')", "Que CPUs entran en esa motherboard"),
                ("compatible_mb_ram('msi_b650', RAM)", "Que memorias acepta"),
                ("potencia_requerida('i9_13900k', 'rtx_4090', W)", "Cuantos watts hacen falta"),
                ("compatible_cpu_cooler('i9_13900k', C)", "Que coolers bancan ese CPU"),
                ("configuracion_valida(CPU, 'msi_b650', R, G, S, P, C, K)", "Configuraciones completas y válidas"),
            ],
        ))
        prolog_status = gr.HTML(prolog_status_html())
        prolog_reconnect = gr.Button("Reconectar motor Prolog")
        prolog_poll = gr.Timer(value=4)
        prolog_goal = gr.Textbox(value="compatible_cpu_mb('ryzen_7_7700', MB)", label="Consulta Prolog")
        prolog_run = gr.Button("Consultar", elem_classes=["primary-action"])
        prolog_output = gr.Textbox(label="Respuesta del motor", lines=12)
        with gr.Accordion("Reglas cargadas: prolog/knowledge_base.pl", open=False):
            prolog_rules = gr.Code(value=prolog_rules_text(), label="knowledge_base.pl")
        with gr.Accordion("Hechos generados: prolog/generated_facts.pl", open=False):
            prolog_facts = gr.Code(value=prolog_facts_text(), label="generated_facts.pl")

    with gr.Tab("Teoría funcional"):
        gr.HTML(section(
            "Autómata finito",
            "Estados del proceso de configuración",
            "Modela en qué etapa está el usuario. Es un lenguaje regular: alcanza con memoria "
            "finita para saber si una secuencia de acciones es válida. Escribí los eventos "
            "separados por coma y mirá la traza de transiciones.",
        ))
        with gr.Row():
            automaton_events = gr.Textbox(
                value="elegir_uso, definir_presupuesto, seleccionar_componente, completar, validar_ok",
                label="Eventos, separados por coma", scale=4,
            )
            automaton_button = gr.Button("Simular autómata", elem_classes=["primary-action"], scale=1)
        automaton_output = gr.Textbox(label="Traza del autómata", lines=8)

        gr.HTML(section(
            "Máquina de Turing",
            "Compatibilidad de socket como el lenguaje L = {w#w}",
            "Modelo didáctico de igualdad de cadenas: la cinta marca y compara símbolos en "
            "<code>w#w</code>. Para el catálogo finito de sockets alcanzaría un autómata finito. "
            "El lenguaje general, de longitud no acotada y alfabeto de al menos dos símbolos, "
            "no es libre de contexto; un autómata linealmente acotado también lo decide. "
            "La simulación tiene un límite de 10.000 pasos, que se informa si se alcanza.",
        ))
        with gr.Row():
            cpu_socket = gr.Textbox(value="AM5", label="Socket del CPU")
            mb_socket = gr.Textbox(value="AM5", label="Socket de la motherboard")
            turing_button = gr.Button("Simular Máquina de Turing", elem_classes=["primary-action"])
        turing_state = gr.HTML(turing_data_html({
            "outcome":"idle", "input":"AM5#AM5", "left":"AM5", "right":"AM5",
            "frames":[], "initial_tape":[],
        }), elem_id="turing_scene_state")
        gr.HTML(turing_scene_html(ROOT), padding=False)
        with gr.Accordion("Ver traza textual de la cinta", open=False):
            turing_output = gr.Textbox(label="Traza de la cinta", lines=14)

        gr.HTML(section(
            "Complejidad y NP",
            "Cuánto ahorra podar el espacio de búsqueda",
            "El mismo problema resuelto de dos formas: enumerando todas las combinaciones, y "
            "descartando ramas apenas violan una regla. La columna <code>mismo_resultado</code> "
            "compara la cantidad de soluciones y el mejor objetivo con penalizaciones. O(n^8) con ocho categorías fijas. Con 5 componentes por "
            "categoría la enumeración completa ya tarda segundos; por encima se saltea sola.",
        ))
        with gr.Row():
            experiment_size = gr.Slider(1, 5, value=4, step=1, label="Componentes por categoría")
            experiment_budget = gr.Number(value=1500, precision=0, label="Presupuesto")
            experiment_button = gr.Button("Medir complejidad", elem_classes=["primary-action"])
        experiment_table = gr.Dataframe(label="Resultados del experimento")

    auto_dialog = gr.HTML(AUTO_DIALOG, js_on_load=AUTO_JS)
    edit_dialog = gr.HTML(EDIT_DIALOG, js_on_load=EDIT_JS)
    review_dialog = gr.HTML(js_on_load=REVIEW_JS, elem_id="build_review")
    ui_outputs = [selection_state, step_state, progress, step_header, component_choice, selected_detail, build_panel, expert_panel, guided_header, guided_choices, guided_status, scene_data, guided_prev, guided_next, *direct_selectors, guided_tools, budget_feedback, guided_auto, recommend_button, review_dialog]
    mode_picker.change(fn=None, inputs=mode_picker, js="""(mode) => {
        const basic = mode.startsWith('Básico');
        document.getElementById('guided_mode').style.setProperty('display', basic ? 'flex' : 'none', 'important');
        document.getElementById('expert_mode').style.setProperty('display', basic ? 'none' : 'flex', 'important');
        return [];
    }""")
    guided_inputs = [selection_state, step_state, use_case, min_budget, max_budget]
    guided_choices.choose(select_guided_card, guided_inputs, ui_outputs)
    guided_header.navigate_stage(navigate_build_stage, guided_inputs, ui_outputs)
    scene_data.navigate_category(navigate_build_stage, guided_inputs, ui_outputs).then(fn=None, js=SCENE_FOCUS_JS)
    guided_header.remove_piece(remove_current_component, guided_inputs, ui_outputs)
    step_header.remove_piece(remove_current_component, guided_inputs, ui_outputs)
    guided_status.save_budget(apply_budget_saving, guided_inputs, ui_outputs)
    profile_picker.profile(pick_profile, guided_inputs, [use_case, profile_picker, *ui_outputs])
    guided_prev.click(lambda *args: move_step(-1, *args), guided_inputs, ui_outputs)
    guided_next.click(advance_guided, guided_inputs, ui_outputs)
    guided_auto.click(fn=None, js=OPEN_AUTO_JS)
    auto_dialog.confirm_build(recommend_build, guided_inputs, ui_outputs)
    for category, selector in zip(CATEGORIES, direct_selectors):
        selector.input(lambda value, selection, step, use, low, high, cat=category: select_direct_component(cat, value, selection, step, use, low, high), [selector, *guided_inputs], ui_outputs)
    prolog_run.click(run_prolog_query, prolog_goal, prolog_output)
    prolog_goal.submit(run_prolog_query, prolog_goal, prolog_output)
    prolog_reconnect.click(reconnect_prolog, outputs=[prolog_status, prolog_facts])
    prolog_poll.tick(prolog_status_html, outputs=prolog_status, show_progress="hidden")
    component_choice.input(select_component, [component_choice, selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    prev_button.click(lambda selection, step, use, min_b, max_b: move_step(-1, selection, step, use, min_b, max_b), [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    next_button.click(lambda selection, step, use, min_b, max_b: move_step(1, selection, step, use, min_b, max_b), [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    recommended_button.click(recommended_step, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    recommend_button.click(fn=None, js=OPEN_AUTO_JS)
    reset_button.click(fn=None, js=open_edit_js('reset'))
    edit_dialog.confirm_edit(confirm_build_edit, guided_inputs, ui_outputs)
    min_budget.change(refresh_config, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)
    max_budget.change(refresh_config, [selection_state, step_state, use_case, min_budget, max_budget], ui_outputs)

    editor_outputs = [component_picker, components_table, editor_status, *field_boxes]
    picker_outputs = [editor_status, *field_boxes]
    edit_refresh = [selection_state, step_state, use_case, min_budget, max_budget]

    editor_category.change(on_category, editor_category, editor_outputs)
    # .input() y no .change(): al guardar, el servidor mueve el selector al
    # componente recien creado, y con .change() ese salto pisaba el mensaje de
    # exito con un "Editando...". .input() solo reacciona al usuario.
    component_picker.input(on_pick, [editor_category, component_picker], picker_outputs)
    revert_button.click(on_pick, [editor_category, component_picker], picker_outputs)

    # Tras guardar o borrar hay que revalidar la configuracion abierta: puede
    # haber quedado apuntando a un componente que ya no existe.
    save_button.click(
        save_component,
        [editor_category, component_picker, *field_boxes],
        [editor_status, component_picker, components_table],
    ).then(refresh_after_edit, edit_refresh, ui_outputs)

    delete_button.click(
        remove_component,
        [editor_category, component_picker],
        [editor_status, component_picker, components_table, *field_boxes],
    ).then(refresh_after_edit, edit_refresh, ui_outputs)

    automaton_button.click(automaton_demo, automaton_events, automaton_output)
    turing_button.click(turing_demo, [cpu_socket, mb_socket], [turing_output, turing_state])
    cpu_socket.submit(turing_demo, [cpu_socket, mb_socket], [turing_output, turing_state])
    mb_socket.submit(turing_demo, [cpu_socket, mb_socket], [turing_output, turing_state])
    experiment_button.click(complexity_demo, [experiment_size, experiment_budget, use_case], experiment_table)
    demo.load(reset_config, [use_case, min_budget, max_budget], ui_outputs)
    demo.load(on_category, editor_category, editor_outputs)


if __name__ == "__main__":
    # GRADIO_SHARE=1 publica un link temporal de gradio.live (72 hs), util para
    # mostrar la demo sin que el otro instale nada, y para correr en Colab.
    share = os.environ.get("GRADIO_SHARE", "").lower() in {"1", "true", "si"}
    demo.launch(
        css=APP_CSS + GUIDED_CSS + DARK_CSS + TURING_CSS + (ROOT / "web" / "building.css").read_text(encoding="utf8"),
        head=DARK_HEAD,
        js=DARK_INIT,
        server_port=int(os.environ.get("APP_PORT", "7860")),
        theme=dark_theme(),
        share=share,
    )
