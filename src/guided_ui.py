"""Vista guiada: HTML de presentación y estado pequeño para una escena persistente."""
from __future__ import annotations

import html
import json
from pathlib import Path
from urllib.parse import quote

from src.expert_engine import CATEGORIES, CATEGORY_LABELS, ExpertEngine

COPY = {
    "cpu": ("El cerebro de tu PC.", "Define la velocidad para trabajar, jugar y crear.", "Procesador"),
    "motherboard": ("Todo se conecta acá.", "Estas placas funcionan con tu procesador.", "Motherboard"),
    "ram": ("Más espacio para tus ideas.", "Más memoria permite hacer más cosas al mismo tiempo.", "Memoria RAM"),
    "gpu": ("Dale vida a cada píxel.", "Elegí la potencia gráfica para tus juegos y proyectos.", "Placa de video"),
    "storage": ("Un lugar para todo.", "Un SSD abre tus programas más rápido; más capacidad guarda más archivos.", "Almacenamiento"),
    "psu": ("Energía para tu equipo.", "La fuente tiene que alimentar todo lo que elegiste.", "Fuente"),
    "case": ("Tu PC encuentra su lugar.", "Elegí un gabinete con espacio para tus componentes.", "Gabinete"),
    "cooler": ("El toque final: mantenerla fresca.", "Una buena refrigeración ayuda a tu procesador a rendir.", "Refrigeración"),
}


def studio_html(root: Path) -> str:
    template = (root / "web" / "builder.html").read_text(encoding="utf8")
    script = (root / "web" / "scene.js").read_text(encoding="utf8")
    url = "/gradio_api/file=" + quote((root / "web" / "vendor" / "three.module.js").as_posix(), safe="/:")
    template = template.replace("/*SCENE_SCRIPT*/", script.replace("__THREE_URL__", url))
    return '<iframe title="Estudio de armado de PC en 3D" class="pc-studio" srcdoc="' + html.escape(template, quote=True) + '"></iframe>'


def scene_state(engine: ExpertEngine, selection: dict, category: str) -> str:
    data = {"category": category, "components": engine.selected_components(selection), "labels": CATEGORY_LABELS}
    return '<span data-build="' + html.escape(json.dumps(data, ensure_ascii=False), quote=True) + '"></span>'


def short_spec(category: str, item: dict) -> str:
    if category == "cpu": return f"{item['cores']} núcleos · {item['socket']}"
    if category == "motherboard": return f"{item['ram_type']} · {item['form_factor']}"
    if category == "ram": return f"{item['capacity_gb']} GB · {item['ram_type']}"
    if category == "gpu": return f"{item['vram_gb']} GB de video"
    if category == "storage": return f"{item['capacity_gb']} GB · {item['interface']}"
    if category == "psu": return f"{item['wattage']} W · {item['certification']}"
    if category == "case": return " / ".join(item['supported_motherboards'])
    return f"Hasta {item['max_tdp']} W"


def guided_content(engine: ExpertEngine, selection: dict, step: int, budget: int, use_case: str) -> tuple[str, list, str | None, str]:
    cat = CATEGORIES[step]
    title, desc, label = COPY[cat]
    options = engine.compatible_options(cat, selection)
    chosen = engine.by_id(cat, selection.get(cat))
    if chosen and all(item['id'] != chosen['id'] for item in options):
        options = [chosen, *options]
    options = sorted(options, key=lambda item: item['price'])
    labels = [(f"{item['model']}  ·  ${item['price']:,}\n{short_spec(cat, item)}", item['id']) for item in options]
    heading = f'<div class="guided-heading"><span class="guided-kicker">PASO {step+1:02d} / 08 · {label.upper()}</span><h2>{title}</h2><p>{desc}</p></div>'
    count = len(engine.missing_categories(selection))
    total = engine.total_cost(selection)
    conflicts = [c for c in engine.compatibility_checks(selection) if not c.ok]
    warnings = [c for c in engine.adequacy(selection, use_case) if not c.ok]
    if conflicts:
        status = f'<div class="guided-notice bad">Revisá la compatibilidad: {html.escape(conflicts[0].message)}</div>'
    elif not options:
        status = '<div class="guided-notice">No hay opciones compatibles. Volvé un paso o revisá tus elecciones en modo experto.</div>'
    elif not count:
        status = '<div class="guided-notice good">✓ Tu PC está completa y sus componentes son compatibles.</div>'
    else:
        status = f'<div class="guided-notice good">✓ {len(options)} opciones · compatibilidad comprobada al elegir</div>'
    if not count and warnings:
        status += f'<div class="guided-notice">Puede quedarse corta para {html.escape(use_case)}. Revisá la adecuación en modo experto.</div>'
    if budget > 0 and total > budget:
        status += f'<div class="guided-notice bad">Superás tu presupuesto en ${total-budget:,}. Elegí una opción más económica.</div>'
    width = min(100, total / budget * 100) if budget > 0 else 0
    summary = f'<div class="guided-summary"><div><span>TU INVERSIÓN</span><strong>${total:,}</strong></div><div class="guided-summary-right"><span>{"SIN TOPE" if budget <= 0 else "DE $"+format(budget,",")}</span><b>{8-count} / 8 piezas</b></div></div><div class="guided-budget-track"><i style="width:{width}%;background:{"var(--bad)" if total>budget>0 else "var(--accent)"}"></i></div>{status}'
    return heading, labels, chosen['id'] if chosen else None, summary


GUIDED_CSS = """
.gradio-container .main { padding:0 !important; max-width:1440px; margin:0 auto; }
.pc-studio { width:100%; height:620px; border:0; display:block; border-radius:20px; }
#scene_state { display:none !important; }
#expert_mode { display:none !important; }
#mode_picker { background:transparent !important; border:0 !important; margin:0 0 18px !important; }
#mode_picker .wrap { gap:8px; background:transparent !important; padding:0 !important; box-shadow:none !important; }
#mode_picker label { border:1px solid var(--line); border-radius:12px; padding:11px 19px; background:var(--surface); color:var(--ink-2); cursor:pointer; }
#mode_picker label:has(input:checked) { background:var(--accent-soft); color:var(--accent); border-color:var(--accent); }
#mode_picker label:has(input:checked) span { color:var(--accent) !important; }
#guided_layout { gap:28px !important; align-items:start !important; }
#guided_controls { gap:12px !important; padding:22px !important; background:var(--surface) !important; border:1px solid var(--line) !important; border-radius:20px !important; }
.studio-intro {display:flex;align-items:center;justify-content:space-between;margin:12px 0 24px;gap:16px}
.studio-intro h1{margin:0;font-size:29px;letter-spacing:-1.2px;color:var(--ink);font-weight:750}.studio-intro p{margin:6px 0 0;font-size:13px;color:var(--muted)}
.studio-mark{font-size:11px;font-weight:700;letter-spacing:1.5px;background:var(--accent-soft);color:var(--accent);border:1px solid var(--ok-line);border-radius:8px;padding:10px 14px;white-space:nowrap}
.guided-heading h2{font-size:27px!important;line-height:1.13!important;color:var(--ink)!important;letter-spacing:-.8px;margin:9px 0 9px!important;font-weight:700!important}
.guided-heading p{font-size:13px;color:var(--muted);line-height:1.6;margin:0}
.guided-kicker{font-size:10px;letter-spacing:1.4px;color:var(--accent);font-weight:700}
#guided_choices{border:0!important;background:transparent!important;padding:0!important;max-height:287px;overflow-y:auto;scrollbar-width:thin}
#guided_choices .wrap{display:flex!important;flex-direction:column!important;gap:7px!important}
#guided_choices label{width:100%!important;background:var(--surface-2)!important;border:1px solid var(--line)!important;border-radius:11px!important;padding:12px!important;margin:0!important;box-shadow:none!important;transition:background .2s,border .2s,transform .2s!important;cursor:pointer}
#guided_choices label:hover{border-color:var(--line-strong)!important;transform:translateX(2px)}
#guided_choices label:has(input:checked){background:var(--accent-soft)!important;border-color:var(--accent)!important;box-shadow:0 0 0 1px var(--accent)!important}
#guided_choices label span{font-size:12px!important;color:var(--ink-2)!important;white-space:pre-line!important;line-height:1.8!important}
#guided_choices label:has(input:checked) span{color:var(--ink)!important}
#guided_choices input{accent-color:var(--accent)}
.guided-summary{display:flex;justify-content:space-between;align-items:end;padding-top:13px;border-top:1px solid var(--line)}
.guided-summary span{display:block;font-size:9px;letter-spacing:1px;color:var(--muted)}.guided-summary strong{display:block;font-size:27px;color:var(--ink);letter-spacing:-1px;line-height:1.4}.guided-summary b{display:block;font-size:12px;color:var(--ink-2);margin-top:6px}.guided-summary-right{text-align:right}
.guided-budget-track{height:4px;background:var(--surface-3);border-radius:4px;overflow:hidden;margin:9px 0}.guided-budget-track i{display:block;height:100%;transition:width .4s ease}
.guided-notice{font-size:11px;line-height:1.6;color:var(--warn);padding:5px 0}.guided-notice.good{color:var(--ok)}.guided-notice.bad{color:var(--bad)}
#guided_next{background:var(--accent)!important;color:var(--on-accent)!important;border-color:var(--accent)!important;min-height:42px;box-shadow:none!important}
#guided_next:hover{background:var(--accent-ink)!important}
#guided_prev{background:var(--surface-2)!important;color:var(--ink-2)!important;border-color:var(--line)!important;min-height:42px}
#guided_auto{background:transparent!important;border:0!important;color:var(--accent)!important;font-size:11px!important;box-shadow:none!important}
.guided-footer{display:flex;justify-content:space-between;font-size:10px;color:var(--muted);margin-top:12px;gap:15px}
@media(max-width:900px){#guided_layout{gap:16px!important}.studio-intro h1{font-size:24px}.studio-mark{display:none}}
@media(max-width:600px){.pc-studio{height:500px}#guided_controls{padding:17px!important}.guided-heading h2{font-size:23px!important}.studio-intro{margin-bottom:16px}}
"""
