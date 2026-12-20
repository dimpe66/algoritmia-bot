"""Resumen descargable de una selección concreta; no depende de Chromium."""
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.building_ux import money
from src.expert_engine import CATEGORIES, CATEGORY_LABELS, profile_label, budget_range_error


def create_build_report(engine,selection,use_case,min_budget,max_budget,output_dir):
    error=budget_range_error(min_budget,max_budget)
    if error:
        raise ValueError(error)
    if engine.missing_categories(selection):
        raise ValueError('Completá las ocho categorías antes de generar el resumen.')
    selected=engine.selected_components(selection)
    compatibility=engine.compatibility_checks(selection)
    adequacy=engine.adequacy(selection,use_case)
    total=engine.total_cost(selection)
    compatible=all(c.ok for c in compatibility)
    within=max_budget<=0 or total<=max_budget
    date=datetime.now(timezone(timedelta(hours=-3))).strftime('%d/%m/%Y · %H:%M')
    output=Path(output_dir)/f'mi-pc-{uuid4().hex}.pdf'
    output.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BuildSmall',fontName='Helvetica',fontSize=8,leading=12,textColor=colors.HexColor('#425264')))
    styles.add(ParagraphStyle(name='BuildTitle',fontName='Helvetica-Bold',fontSize=25,leading=30,textColor=colors.HexColor('#142d26'),spaceAfter=12))
    def para(text,style='BuildSmall'):return Paragraph(escape(str(text)),styles[style])
    story=[para('Resumen de configuración','BuildTitle'),para(f'{profile_label(use_case)} | {date} (Buenos Aires)'),Spacer(1,5*mm),para(f'Total: {money(total)} USD','Heading2'),para(f'Presupuesto: {money(min_budget)} – {money(max_budget)} USD' if max_budget>0 else 'Presupuesto sin tope'),para('Componentes compatibles.' if compatible else 'Hay incompatibilidades: revisar el diagnóstico antes de comprar.'),para('Dentro del presupuesto máximo.' if within else f'Supera el presupuesto máximo en {money(total-max_budget)} USD.'),Spacer(1,5*mm)]
    rows=[[para('Componente'),para('Modelo y atributos'),para('Precio USD')]]
    html_rows=[]
    for cat in CATEGORIES:
        item=selected[cat]
        field_labels={field[0]:field[2] for field in engine.schema(cat)}
        attributes=[]
        for key,value in item.items():
            if key in ('id','brand','model','price','gaming_score','productivity_score','score','speed_score'):continue
            if isinstance(value,list):value=', '.join(str(v) for v in value)
            if isinstance(value,bool):value='Sí' if value else 'No'
            attributes.append(f"{field_labels.get(key,key.replace('_',' '))}: {value}")
        text=f"{item['brand']} {item['model']}\n"+' · '.join(attributes)
        rows.append([para(CATEGORY_LABELS[cat]),para(text),para(money(item['price']))])
        html_rows.append(f'<div class="review-row"><span><small>{escape(CATEGORY_LABELS[cat])}</small><b>{escape(item["model"])}</b></span><strong>{money(item["price"])}</strong></div>')
    table=Table(rows,colWidths=[30*mm,114*mm,26*mm],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf0e4')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#dce3e9')),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9)]))
    story+=[table,Spacer(1,6*mm),para('Diagnóstico de la selección','Heading2')]
    for c in compatibility+adequacy:story.append(para(c.message))
    story += [Spacer(1,5*mm),para('Precios y puntajes orientativos del catálogo educativo. No es una cotización comercial ni una certificación completa de compatibilidad. Los indicadores de adecuación no son benchmarks. El reporte refleja la selección al momento de generarse.')]
    SimpleDocTemplate(str(output),pagesize=A4,rightMargin=20*mm,leftMargin=20*mm,topMargin=18*mm,bottomMargin=18*mm,title='Resumen de mi PC',author='PC Build Studio').build(story)
    url='/gradio_api/file='+quote(output.as_posix(),safe='/:')
    problems=[c.message for c in compatibility+adequacy if not c.ok]
    if not within:problems.append(f'Superás el presupuesto por {money(total-max_budget)} USD.')
    diagnosis=''.join(f'<li>{escape(message)}</li>' for message in problems)
    html=f'''<dialog class="ux-dialog review-dialog" aria-labelledby="review-title"><div class="dialog-heading"><div><span class="guided-kicker">CONFIGURACIÓN DE PC</span><h2 id="review-title">Resumen de componentes</h2><p>{escape(profile_label(use_case))} · {date}</p></div><button type="button" data-close-review aria-label="Cerrar resumen">✕</button></div><div class="review-status {"good" if compatible and within else "warn"}">{"✓ Componentes compatibles" if compatible else "Revisar incompatibilidades"} · {"Dentro del presupuesto" if within else "Fuera del presupuesto"}</div><div class="review-list">{''.join(html_rows)}</div><div class="review-total"><span>TOTAL ESTIMADO</span><strong>{money(total)} <small>USD</small></strong></div>{'<details><summary>Qué conviene revisar</summary><ul>'+diagnosis+'</ul></details>' if problems else ''}<p class="dialog-footnote">Precios orientativos. El PDF incluye los atributos y el diagnóstico de esta selección.</p><div class="dialog-actions"><button type="button" data-close-review>Volver a mi PC</button><a class="download-build" href="{url}" download="mi-pc.pdf">Descargar resumen PDF ↓</a></div></dialog>'''
    return html,output
