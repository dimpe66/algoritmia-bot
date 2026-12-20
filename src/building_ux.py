"""Ayudas de decisión basadas en los mismos datos y perfiles del motor experto."""
from functools import lru_cache
from html import escape
from pathlib import Path

from src.expert_engine import CATEGORIES, CATEGORY_LABELS, USE_PROFILES, profile_label, budget_range_error

ROOT = Path(__file__).resolve().parents[1]

# Ejemplos de actividades, no promesas de rendimiento de una aplicación concreta.
PROFILES = {
    "Gaming": ("Jugar, transmitir y compartir", "Priorizamos la placa de video y un procesador equilibrado.", [("Steam", "steam", "#77adf3", "https://store.steampowered.com/about/"), ("Discord", "discord", "#a8afff", "https://discord.com/"), ("OBS Studio", "obsstudio", "#bec8d8", "https://obsproject.com/")]),
    "Estudio liviano": ("Clases, apuntes y videollamadas", "Un equipo sencillo para estudiar sin pagar potencia de más.", [("Google Docs", "googledocs", "#8ab4ff", "https://workspace.google.com/products/docs/"), ("Google Meet", "googlemeet", "#84d8ae", "https://workspace.google.com/products/meet/"), ("Chrome", "googlechrome", "#e7c76f", "https://www.google.com/chrome/")]),
    "Estudio intensivo": ("Análisis, código y muchas tareas a la vez", "Más CPU, memoria y espacio para proyectos de la facultad.", [("MATLAB", "matlab", "#f4ab72", "https://www.mathworks.com/products/matlab.html"), ("Jupyter", "jupyter", "#f4ab72", "https://jupyter.org/"), ("Python", "python", "#e9d37d", "https://www.python.org/")]),
    "Trabajo liviano": ("Documentos, planillas y reuniones", "Respuesta ágil para las herramientas del día a día.", [("Word", "word", "#86b9ff", "https://www.microsoft.com/microsoft-365/word"), ("Excel", "excel", "#85d2a8", "https://www.microsoft.com/microsoft-365/excel"), ("Google Meet", "googlemeet", "#84d8ae", "https://workspace.google.com/products/meet/")]),
    "Trabajo intensivo": ("Datos, diseño y multitarea exigente", "Memoria y CPU para archivos grandes y varias herramientas abiertas.", [("Excel", "excel", "#85d2a8", "https://www.microsoft.com/microsoft-365/excel"), ("Power BI", "powerbi", "#f1d679", "https://www.microsoft.com/power-platform/products/power-bi"), ("Photoshop", "photoshop", "#8abbff", "https://www.adobe.com/products/photoshop.html")]),
    "Edicion de video": ("Editar, dar color y exportar", "Un balance de CPU, GPU y memoria para proyectos audiovisuales.", [("Premiere", "premiere", "#bcadff", "https://www.adobe.com/products/premiere.html"), ("DaVinci Resolve", "davinciresolve", "#9ed9ed", "https://www.blackmagicdesign.com/products/davinciresolve"), ("After Effects", "aftereffects", "#bcadff", "https://www.adobe.com/products/aftereffects.html")]),
    "CAD / modelado 3D": ("Diseñar, modelar y renderizar", "GPU y memoria para escenas; CPU para el trabajo de diseño.", [("Blender", "blender", "#f6b778", "https://www.blender.org/features/"), ("AutoCAD", "autocad", "#f795a3", "https://www.autodesk.com/products/autocad/overview"), ("Fusion", "autodesk", "#c3d5e5", "https://www.autodesk.com/products/fusion-360/overview")]),
    "Simulacion": ("Calcular y analizar modelos", "Priorizamos CPU y RAM para cargas científicas exigentes.", [("MATLAB", "matlab", "#f4ab72", "https://www.mathworks.com/products/matlab.html"), ("COMSOL", "comsol", "#8ebcff", "https://www.comsol.com/comsol-multiphysics"), ("Python", "python", "#e9d37d", "https://www.python.org/")]),
    "Programacion": ("Escribir código y levantar proyectos", "CPU y memoria para el editor, contenedores y herramientas de desarrollo.", [("VS Code", "vscode", "#85bdff", "https://code.visualstudio.com/docs"), ("Python", "python", "#e9d37d", "https://www.python.org/"), ("Docker", "docker", "#87c8ff", "https://www.docker.com/")]),
    "Uso general": ("Navegar, mirar y disfrutar", "Un equipo equilibrado para el uso cotidiano.", [("Chrome", "googlechrome", "#e7c76f", "https://www.google.com/chrome/"), ("Spotify", "spotify", "#8cdda6", "https://www.spotify.com/"), ("VLC", "vlcmediaplayer", "#f4b47e", "https://www.videolan.org/vlc/")]),
}


def money(value):
    return "$" + f"{int(value):,}".replace(",", ".")


def budget_feedback_html(min_budget, max_budget):
    error = budget_range_error(min_budget, max_budget)
    if error:
        return f'<p class="budget-range-error" id="budget-range-error" data-budget-error role="alert">{escape(error)}</p>'
    return '<p class="currency-note">Precios orientativos del catálogo en dólares estadounidenses. Máximo 0: sin tope.</p>'


BUDGET_JS = """
function updateBudgetFields(){
 const invalid=Boolean(element.querySelector('[data-budget-error]'));
 document.querySelectorAll('#budget_fields input').forEach(input=>{
   const descriptions=(input.getAttribute('aria-describedby')||'').split(' ').filter(id=>id&&id!=='budget-range-error');
   if(invalid){input.setAttribute('aria-invalid','true');descriptions.push('budget-range-error');}
   else input.removeAttribute('aria-invalid');
   if(descriptions.length)input.setAttribute('aria-describedby',descriptions.join(' '));
   else input.removeAttribute('aria-describedby');
 });
}
watch('value',updateBudgetFields);
updateBudgetFields();
"""


@lru_cache(maxsize=40)
def software_icon(slug):
    path = ROOT / "web" / "icons" / (slug + ".svg")
    if path.exists():
        return path.read_text(encoding="utf8").replace('<svg ', '<svg style="color:inherit!important;fill:currentColor!important" ', 1)
    initials = {"matlab":"M", "comsol":"C", "word":"W", "excel":"X", "powerbi":"BI", "photoshop":"Ps", "premiere":"Pr", "aftereffects":"Ae", "autocad":"A", "vscode":"&lt;/&gt;"}
    return f'<b aria-hidden="true">{initials.get(slug, escape(slug[:2].upper()))}</b>'


def software_badges(apps):
    return ''.join(f'<span class="software" title="{escape(name)}"><span class="software-icon" style="color:{color}!important">{software_icon(slug)}</span><span>{escape(name)}</span></span>' for name,slug,color,_ in apps)


def profile_picker_html(current):
    title, desc, apps = PROFILES[current]
    cards = []
    for name,(subtitle,reason,programs) in PROFILES.items():
        cards.append(f'<button type="button" class="profile-option" data-profile="{escape(name)}" aria-pressed="{str(name==current).lower()}"><span class="profile-name">{escape(profile_label(name))}</span><span class="profile-subtitle">{escape(subtitle)}</span><span class="profile-apps">{software_badges(programs)}</span><span class="profile-reason">{escape(reason)}</span></button>')
    return f'''<button type="button" class="profile-opener" data-open-profiles aria-haspopup="dialog" aria-label="Cambiar uso principal: {escape(profile_label(current))}"><span class="profile-opener-icon" aria-hidden="true">◈</span><span class="profile-copy"><small>USO PRINCIPAL</small><span class="profile-title-line"><strong>{escape(profile_label(current))}</strong><span class="change-profile">Cambiar <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="m7 10 5 5 5-5"/></svg></span></span><span class="profile-description">{escape(title)}</span></span></button>
    <dialog class="ux-dialog profile-dialog" aria-labelledby="profiles-title"><div class="dialog-heading"><div><span class="guided-kicker">USO PRINCIPAL</span><h2 id="profiles-title">Seleccionar perfil de uso</h2></div><button type="button" data-close-dialog aria-label="Cerrar usos">✕</button></div><p>Elegí el perfil más parecido a tus actividades habituales.</p><div class="profile-grid">{''.join(cards)}</div><p class="dialog-footnote">Los programas son ejemplos de actividad. La exigencia depende del proyecto y la versión; estos perfiles no garantizan un rendimiento concreto.</p></dialog>'''


PROFILE_JS = """
watch('value',()=>element.querySelector('[data-open-profiles]')?.focus({preventScroll:true}));
element.addEventListener('click', (event) => {
    if (event.target.closest('[data-open-profiles]')) {element.querySelector('dialog').showModal();return;}
    if (event.target.closest('[data-close-dialog]')) {element.querySelector('dialog').close();return;}
    const card=event.target.closest('[data-profile]');
    if(card){element.querySelector('dialog').close();trigger('profile', {profile:card.dataset.profile});}
});
"""


def component_advice(engine, category, item, selection, use_case):
    """(nivel de 1 a 4, etiqueta, motivo). No compara precio ni inventa benchmarks."""
    p=USE_PROFILES[use_case]
    if category in ('cpu','gpu','ram','storage'):
        target=p[category]
        value={'cpu':item.get('productivity_score',item.get('score',0)), 'gpu':item.get('score',0), 'ram':item.get('capacity_gb',0), 'storage':item.get('capacity_gb',0)}[category]
        ratio=value/target if target else None
        if ratio is None:
            level,label=0,'Sin exigencia gráfica'
        elif ratio<.7: level,label=1,'Limitada para tu uso'
        elif ratio<1: level,label=2,'Justa para tu uso'
        elif ratio<1.4: level,label=3,'Adecuada para tu uso'
        else: level,label=4,'Con margen para tu uso'
        reasons={
            'cpu':f"{item.get('cores',0)} núcleos para tus tareas. " + ("Alcanza el nivel de CPU del perfil." if ratio and ratio>=1 else "Queda por debajo del nivel de CPU del perfil."),
            'gpu':f"{item.get('vram_gb',0)} GB de video. " + ("Este perfil no pide una GPU potente." if not target else "Más margen gráfico para tus proyectos." if ratio and ratio>=1.4 else "Cumple el nivel gráfico del perfil." if ratio and ratio>=1 else "Conviene priorizar otra GPU para este uso."),
            'ram':f"{item.get('capacity_gb',0)} GB {item.get('ram_type','')} · {item.get('speed_mhz',0)} MHz. Para este uso: {p['ram']} GB o más.",
            'storage':("SSD: prioriza respuesta ágil. " if 'SSD' in item.get('storage_type','') else "HDD: prioriza capacidad, con menor agilidad que un SSD. ")+f"Perfil: {p['storage']} GB o más.",
        }
        return level,label,reasons[category]
    if category=='motherboard':
        slots=item.get('m2_slots',0)
        return (4 if slots>=2 else 3),'Expansión',f"Hasta {item['max_ram_gb']} GB de RAM y {slots} ranura(s) M.2. {item['ram_type']} debe coincidir con la memoria."
    if category=='psu':
        required=engine.required_wattage(selection)
        margin=item['wattage']-required
        return (4 if margin>=150 else 3 if margin>=0 else 1),'Margen de energía',f"{item['wattage']} W disponibles; tu selección requiere unos {required} W, incluido el margen de seguridad."
    if category=='cooler':
        cpu=engine.by_id('cpu',selection.get('cpu'))
        demand=cpu['tdp'] if cpu else 65
        margin=item['max_tdp']-demand
        return (4 if margin>=70 else 3 if margin>=0 else 1),'Margen térmico',f"Admite hasta {item['max_tdp']} W de TDP. " + (f"Tu CPU declara {demand} W." if cpu else "Se válida con el procesador que elijas.")
    formats=len(item['supported_motherboards'])
    return (4 if formats>=3 else 3),'Espacio y formatos',f"Acepta {' / '.join(item['supported_motherboards'])}; GPU de hasta {item['max_gpu_length_mm']} mm."


def component_cards(engine, category, items, selection, budget, use_case):
    cards=[]
    current=engine.by_id(category,selection.get(category))
    current_price=current['price'] if current else 0
    total=engine.total_cost(selection)
    for item in items:
        level,label,reason=component_advice(engine,category,item,selection,use_case)
        chosen=selection.get(category)==item['id']
        excess=total-current_price+item['price']-budget if budget>0 else 0
        segments=''.join(f'<i class="{"lit" if n<level else ""}"></i>' for n in range(4))
        budget_note=f'<span class="card-budget">Superaría el tope por {money(excess)}</span>' if excess>0 else ''
        cards.append(f'''<button type="button" class="option-card level-{level}" data-component="{escape(item['id'])}" data-category="{category}" aria-pressed="{str(chosen).lower()}"><span class="card-main"><span class="card-name">{escape(item['model'])}</span><span class="card-brand">{escape(item['brand'])}</span><span class="card-reason">{escape(reason)}</span>{budget_note}</span><span class="card-side"><strong class="card-price">{money(item['price'])}<small>USD</small></strong><span class="decision-meter" aria-label="{escape(label)}"><span class="meter-bars">{segments}</span><span class="meter-label">{escape(label)}</span></span></span><span class="card-selected" aria-hidden="true">✓</span></button>''')
    note=f'<p class="cards-explainer">{len(items)} opciones · Deslizá para compararlas. Orientación para {escape(profile_label(use_case))} según el catálogo; no son benchmarks.</p>'
    return '<div class="decision-cards">'+''.join(cards)+'</div>'+note


CARDS_JS = """
let previous=null;
element.addEventListener('click',event=>{
    const card=event.target.closest('[data-component]');
    if(card){
        previous={id:card.dataset.component,category:card.dataset.category,scroll:element.querySelector('.decision-cards').scrollTop};
        trigger('choose',{component_id:card.dataset.component,category:card.dataset.category});
    }
});
watch('value',()=>{
    if(!previous)return;
    const card=[...element.querySelectorAll('[data-component]')].find(c=>c.dataset.component===previous.id&&c.dataset.category===previous.category);
    if(card){element.querySelector('.decision-cards').scrollTop=previous.scroll;card.focus({preventScroll:true});}
    previous=null;
});
"""


def budget_alternatives(engine, selection, budget, use_case, limit=3):
    if budget<=0 or engine.total_cost(selection)<=budget:
        return []
    choices=[]
    before_penalty=engine.adequacy_penalty(selection,use_case)
    before_objective=engine.objective(selection,use_case)
    for cat in CATEGORIES:
        old=engine.by_id(cat,selection.get(cat))
        if not old:continue
        for item in engine.components[cat]:
            if item['price']>=old['price']:continue
            candidate={**selection,cat:item['id']}
            if not engine.is_compatible(candidate):continue
            saving=old['price']-item['price']
            penalty=engine.adequacy_penalty(candidate,use_case)-before_penalty
            loss=before_objective-engine.objective(candidate,use_case)
            choices.append(dict(category=cat,component_id=item['id'],old_id=old['id'],model=item['model'],saving=saving,penalty=penalty,loss=loss))
    # Primero conservar adecuación; luego menor pérdida por dólar ahorrado.
    choices.sort(key=lambda x:(x['penalty']>0,max(0,x['loss'])/x['saving'],-x['saving']))
    picked=[]
    for item in choices:
        if item['category'] not in {p['category'] for p in picked}:picked.append(item)
        if len(picked)==limit:break
    return picked


def savings_html(engine,selection,budget,use_case):
    if budget<=0 or engine.total_cost(selection)<=budget:return ''
    options=budget_alternatives(engine,selection,budget,use_case)
    if not options:return '<div class="savings-box"><b>Revisemos el presupuesto</b><p>No encontré reemplazos directos más económicos que conserven la compatibilidad. Podés revisar tus elecciones anteriores.</p></div>'
    buttons=[]
    for item in options:
        note='Puede reducir la adecuación al uso.' if item['penalty']>0 else 'Conserva la adecuación actual al uso.'
        buttons.append(f'<button type="button" data-saving="{escape(item["component_id"])}" data-category="{item["category"]}" data-old="{escape(item["old_id"])}"><span><b>{escape(CATEGORY_LABELS[item["category"]])} → {escape(item["model"])}</b><small>{note}</small></span><strong>−{money(item["saving"])}</strong></button>')
    return '<div class="savings-box"><b>Podés bajar el costo cambiando…</b><p>Reemplazos compatibles. El ahorro puede ser parcial; elegís vos qué aplicar.</p>'+''.join(buttons)+'</div>'


SAVINGS_JS = """
element.addEventListener('click',event=>{
 const b=event.target.closest('[data-saving]');
 if(b)trigger('save_budget',{component_id:b.dataset.saving,category:b.dataset.category,old_id:b.dataset.old});
});
"""

AUTO_DIALOG = '''<dialog id="auto_confirm_dialog" class="ux-dialog auto-dialog" aria-labelledby="auto-title"><span class="guided-kicker">ARMADO AUTOMÁTICO</span><h2 id="auto-title">¿Generar una nueva configuración?</h2><p>Se reemplazarán tus componentes actuales por una selección compatible, según tu uso y presupuesto máximo.</p><p>Cancelar mantiene la selección actual.</p><div class="dialog-actions"><button type="button" data-cancel-auto>Seguir eligiendo</button><button type="button" data-confirm-auto>Confirmar armado automático</button></div></dialog>'''

AUTO_JS = """
element.addEventListener('click',event=>{
 if(event.target.closest('[data-cancel-auto]'))element.querySelector('dialog').close();
 if(event.target.closest('[data-confirm-auto]')){element.querySelector('dialog').close();trigger('confirm_build');}
});
"""

OPEN_AUTO_JS = """() => {const d=document.getElementById('auto_confirm_dialog');if(d&&!d.open)d.showModal();return [];}"""

REVIEW_JS = """
function openReview(){const d=element.querySelector('dialog');if(d&&!d.open)d.showModal();}
watch('value',openReview);
element.addEventListener('click',event=>{if(event.target.closest('[data-close-review]'))element.querySelector('dialog').close();});
"""


def edit_build_selection(selection, action, category=None):
    """Edita una copia. Cambiar de plataforma y reiniciar limpian todas las piezas."""
    updated = {cat: (selection or {}).get(cat) for cat in CATEGORIES}
    if action == 'remove' and category in CATEGORIES:
        cleared = (category,)
    elif action in ('platform', 'reset'):
        cleared = CATEGORIES
    else:
        raise ValueError('Acción de edición de armado inválida.')
    for cat in cleared:
        updated[cat] = None
    return updated


EDIT_DIALOG = '''<dialog id="edit_confirm_dialog" class="ux-dialog auto-dialog" aria-labelledby="edit-title" aria-describedby="edit-description"><span class="guided-kicker">EDITAR TU ARMADO</span><h2 id="edit-title"></h2><p id="edit-description"></p><p>Tu perfil de uso y los límites del presupuesto se conservan.</p><div class="dialog-actions"><button type="button" data-cancel-edit>Cancelar</button><button type="button" data-confirm-edit></button></div></dialog>'''

EDIT_JS = """
element.addEventListener('click',event=>{
 const d=element.querySelector('dialog');
 if(event.target.closest('[data-cancel-edit]'))d.close();
 if(event.target.closest('[data-confirm-edit]')){
   const action=d.dataset.action;
   d.close();
   trigger('confirm_edit',{action});
 }
});
"""


def open_edit_js(action):
    if action not in ('platform', 'reset'):
        raise ValueError('Acción de confirmación inválida.')
    return """() => {
      const d=document.getElementById('edit_confirm_dialog');
      if(!d || d.open)return [];
      const platform=ACTION==='platform';
      d.dataset.action=ACTION;
      d.querySelector('h2').textContent=platform?'¿Empezar de cero para cambiar de plataforma?':'¿Reiniciar todo el armado?';
      d.querySelector('#edit-description').textContent=platform?
        'Se quitarán los ocho componentes, incluidos la GPU, el almacenamiento, la fuente y el gabinete. Volverás a CPU para elegir Intel o AMD sin restricciones de las piezas anteriores. El costo acumulado volverá a cero.':
        'Se quitarán los ocho componentes y volverás al primer paso. El costo acumulado volverá a cero.';
      d.querySelector('[data-confirm-edit]').textContent=platform?'Reiniciar y cambiar plataforma':'Reiniciar armado';
      d.showModal();
      d.querySelector('[data-cancel-edit]').focus();
      return [];
    }""".replace('ACTION', repr(action))
