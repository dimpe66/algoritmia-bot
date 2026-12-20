"""Vista guiada: HTML de presentación y estado pequeño para una escena persistente."""
from __future__ import annotations

import html
import json
from pathlib import Path
from urllib.parse import quote

from src.expert_engine import CATEGORIES, CATEGORY_LABELS, ExpertEngine, profile_label
from src.building_ux import component_cards, savings_html, money, open_edit_js

COPY = {
    "cpu": ("Selección de procesador", "El socket y el consumo condicionan la motherboard y la refrigeración.", "Procesador"),
    "motherboard": ("Selección de motherboard", "Compará socket, tipo de RAM, formato e interfaces de almacenamiento.", "Motherboard"),
    "ram": ("Selección de memoria RAM", "Elegí el tipo, la capacidad y la frecuencia compatibles con la motherboard.", "Memoria RAM"),
    "gpu": ("Selección de placa de video", "Compará rendimiento gráfico, memoria de video, consumo y dimensiones.", "Placa de video"),
    "storage": ("Selección de almacenamiento", "Compará capacidad, interfaz y tipo de unidad: NVMe, SSD SATA o HDD.", "Almacenamiento"),
    "psu": ("Selección de fuente de alimentación", "Verificá potencia, conectores y formato para los componentes elegidos.", "Fuente"),
    "case": ("Selección de gabinete", "Verificá formato de motherboard, longitud de GPU y espacio para refrigeración.", "Gabinete"),
    "cooler": ("Selección de refrigeración", "Verificá compatibilidad de socket, capacidad térmica y dimensiones.", "Refrigeración"),
}

STAGE_LABELS = {**CATEGORY_LABELS, 'storage': 'Almacenamiento'}
STAGE_SHORT_LABELS = ['CPU', 'Mother', 'RAM', 'GPU', 'Disco', 'Fuente', 'Gab.', 'Cooler']


def stage_navigation(engine: ExpertEngine, selection: dict, step: int) -> str:
    stages = []
    for index, category in enumerate(CATEGORIES):
        chosen = engine.by_id(category, selection.get(category))
        label = STAGE_LABELS[category]
        current = ' aria-current="step"' if index == step else ''
        completed = ' is-complete' if chosen else ''
        status = 'seleccionado' if chosen else 'pendiente'
        stages.append(
            f'<button type="button" class="stage-stop{completed}" data-stage="{category}"'
            f' aria-label="Ir a {label}, {status}" title="{label}: {status}"{current}>'
            f'<span class="stage-dot" aria-hidden="true">{"✓" if chosen else ""}</span>'
            f'<span class="stage-name">{STAGE_SHORT_LABELS[index]}</span></button>'
        )
    return '<nav class="stage-navigation" aria-label="Etapas del armado">' + ''.join(stages) + '</nav>'


def context_actions_html(engine: ExpertEngine, selection: dict, category: str) -> str:
    actions = []
    if engine.by_id(category, selection.get(category)):
        actions.append(f'<button type="button" class="piece-remove" data-remove-part="{category}">Quitar {STAGE_LABELS[category]}</button>')
    if category == 'cpu' and any(engine.by_id(cat, selection.get(cat)) for cat in CATEGORIES):
        actions.append('<button type="button" class="piece-platform" data-open-platform>Cambiar Intel / AMD…</button>')
    return '<div class="guided-piece-actions">' + ''.join(actions) + '</div>' if actions else ''


def build_tools_html(selection: dict) -> str:
    if not any(selection.values()):
        return ''
    return '<details class="build-options"><summary>Opciones del armado</summary><button type="button" data-open-reset>Reiniciar armado…</button></details>'


HEADER_JS = "const openPlatform=" + open_edit_js('platform') + ";" + """
let pendingStage=null;
element.addEventListener('click',event=>{
 const stage=event.target.closest('[data-stage]');
 if(stage){pendingStage=stage.dataset.stage;trigger('navigate_stage',{category:pendingStage});}
 const remove=event.target.closest('[data-remove-part]');
 if(remove)trigger('remove_piece',{category:remove.dataset.removePart});
 if(event.target.closest('[data-open-platform]'))openPlatform();
});
watch('value',()=>{
 if(!pendingStage)return;
 element.querySelector('[data-stage="'+pendingStage+'"]')?.focus({preventScroll:true});
 pendingStage=null;
});
"""

BUILD_TOOLS_JS = "const openReset=" + open_edit_js('reset') + ";" + """
element.addEventListener('click',event=>{
 if(event.target.closest('[data-open-reset]'))openReset();
});
"""

SCENE_EVENTS_JS = """
const categories=['cpu','motherboard','ram','gpu','storage','psu','case','cooler'];
window.addEventListener('message',event=>{
 const iframe=document.querySelector('iframe.pc-studio');
 if(event.source!==iframe?.contentWindow||event.origin!==window.location.origin)return;
 if(event.data?.type==='pc-builder:navigate'&&categories.includes(event.data.category)){
   trigger('navigate_category',{category:event.data.category});
 }
});
"""

SCENE_FOCUS_JS = """() => {
 const header=document.getElementById('guided_header');
 if(!header)return [];
 header.querySelector('[aria-current=step]')?.focus({preventScroll:true});
 const rect=header.getBoundingClientRect();
 if(rect.top<0||rect.bottom>innerHeight)header.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
 return [];
}"""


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


def guided_content(engine: ExpertEngine, selection: dict, step: int, budget: int, use_case: str) -> tuple[str, str, str]:
    cat = CATEGORIES[step]
    title, desc, _ = COPY[cat]
    options = engine.compatible_options(cat, selection)
    chosen = engine.by_id(cat, selection.get(cat))
    if chosen and all(item['id'] != chosen['id'] for item in options):
        options = [chosen, *options]
    options = sorted(options, key=lambda item: item['price'])
    cards = component_cards(engine, cat, options, selection, budget, use_case)
    heading = (
        '<div class="guided-heading">'
        f'<div class="stage-heading"><div><span class="stage-eyebrow">ETAPA DE CONSTRUCCIÓN</span>'
        f'<strong class="stage-category">{STAGE_LABELS[cat]}</strong></div>'
        f'<span class="stage-count">Paso {step+1:02d} de 08</span></div>'
        f'{stage_navigation(engine, selection, step)}'
        f'<h2>{title}</h2><p>{desc}</p>{context_actions_html(engine, selection, cat)}</div>'
    )
    count = len(engine.missing_categories(selection))
    total = engine.total_cost(selection)
    conflicts = [c for c in engine.compatibility_checks(selection) if not c.ok]
    warnings = [c for c in engine.adequacy(selection, use_case) if not c.ok]
    if conflicts:
        status = f'<div class="guided-notice bad">Revisá la compatibilidad: {html.escape(conflicts[0].message)}</div>'
    elif not options:
        status = '<div class="guided-notice">Sin opciones compatibles. Revisá las otras piezas; para cambiar de plataforma, volvé a CPU.</div>'
    elif not count:
        status = '<div class="guided-notice good">✓ Tu PC está completa y sus componentes son compatibles.</div>'
    else:
        status = f'<div class="guided-notice good">✓ {len(options)} opciones · compatibilidad comprobada al elegir</div>'
    if not count and warnings:
        status += f'<div class="guided-notice">Puede quedarse corta para {html.escape(profile_label(use_case))}. Revisá la adecuación en modo experto.</div>'
    if budget > 0 and total > budget:
        status += f'<div class="guided-notice bad">Superás tu presupuesto en {money(total-budget)}. Elegí una opción más económica.</div>'
    width = min(100, total / budget * 100) if budget > 0 else 0
    summary = f'<div class="guided-summary"><div><span>TU INVERSIÓN · USD</span><strong>{money(total)}</strong></div><div class="guided-summary-right"><span>{"SIN TOPE" if budget <= 0 else "DE "+money(budget)}</span><b>{8-count} / 8 piezas</b></div></div><div class="guided-budget-track"><i style="width:{width}%;background:{"var(--bad)" if total>budget>0 else "var(--accent)"}"></i></div>{status}'
    summary += savings_html(engine, selection, budget, use_case)
    return heading, cards, summary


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
