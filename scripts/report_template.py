"""Maquetación académica basada en la plantilla PDF proporcionada por el usuario."""
import base64
import json
import re
import unicodedata
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt


CSS = r'''
@page{size:A4;margin:72pt 72pt 52pt;@bottom-center{content:counter(page);font:11pt "Times New Roman",serif;color:#111}}
@page:first{@bottom-center{content:none}}
*{box-sizing:border-box}html{background:#e9e9e9}body{background:white;color:#111;font:11pt/1.323 "Times New Roman",Times,serif;max-width:210mm;margin:24px auto;padding:72pt;box-shadow:0 4px 25px #0002}
p{margin:0 0 10pt;text-align:justify;text-indent:6.75pt;orphans:3;widows:3}h1,h2,h3,h4{break-after:avoid;page-break-after:avoid;color:#111;text-align:left}h2{font-size:15pt;line-height:1.16;margin:19pt 0 14pt;font-weight:bold}h3{font-size:12pt;line-height:1.25;margin:14pt 0 10pt}h4{font-size:11pt;margin:10pt 0 8pt}a{color:#1d4267;text-decoration:none;overflow-wrap:anywhere}strong{font-weight:bold}
table{border-collapse:collapse;table-layout:fixed;width:100%;font:10pt/1.25 "Times New Roman",serif;margin:12pt 0 15pt}th,td{border:1px solid #9c9c9c;padding:5pt 6pt;vertical-align:top;text-align:left;overflow-wrap:anywhere}th{background:#f5f5f5;font-weight:bold}thead{display:table-header-group}tr{break-inside:avoid}ul,ol{padding-left:20pt;margin:7pt 0 13pt}li{margin-bottom:5pt;orphans:2;widows:2}li p{text-indent:0}pre{font:8pt/1.35 Consolas,"Courier New",monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f7f7f7;border:1px solid #dedede;padding:10pt;margin:12pt 0;tab-size:4;break-inside:avoid}code{font-family:Consolas,"Courier New",monospace;font-size:.87em}pre code{font-size:inherit}figure{margin:16pt 0;break-inside:avoid;page-break-inside:avoid}figure img,figure svg{display:block;width:100%;height:auto}figcaption{font:9pt/1.35 "Times New Roman",serif;text-align:center;margin-top:8pt;color:#333}figure.narrow{margin-left:20pt;margin-right:20pt}p:has(>svg),p:has(>img){text-indent:0}svg{width:100%;height:auto}.page-break{break-before:page}.references p{padding-left:18pt;text-indent:-18pt;margin-bottom:12pt;font-size:10pt}.appendix-table td{font-family:Consolas,monospace;font-size:8pt}
.cover{position:relative;height:698pt;break-after:page;page-break-after:always}.cover-logo{position:absolute;top:-14pt;left:50%;transform:translateX(-50%);width:298pt;height:auto}.cover-title{position:absolute;top:130pt;left:0;right:0;text-align:center}.cover-title h1{font:700 20pt/1.1 "Times New Roman",serif;text-align:center;margin:0 0 7pt}.cover-title .course{font:bold 26pt/1.12 "Times New Roman",serif;margin:0;text-align:center;text-indent:0}.cover-title .project{font:17pt/1.3 "Times New Roman",serif;margin:17pt auto 0;text-align:center;text-indent:0;max-width:410pt}.cover-meta{position:absolute;top:438pt;left:0;right:0;font-size:15pt;line-height:1.322}.cover-meta p{text-align:left;text-indent:0;margin:0}
.contents{break-after:page;page-break-after:always}.contents h2{margin:0 0 18pt}.toc{list-style:none;padding:0;margin:0;font:10.5pt/1.3 Arial,sans-serif}.toc li{margin:0 0 3pt;display:flex;align-items:baseline;gap:3pt}.toc .level-2{font-weight:bold}.toc .level-3{padding-left:15pt}.toc a{color:#111;flex:none;max-width:94%;overflow-wrap:normal}.toc .leader{flex:1;border-bottom:1pt dotted #333;transform:translateY(-2pt);min-width:8pt}.toc .page{min-width:14pt;text-align:right}
.catalog-table th:nth-child(1){width:23%}.catalog-table th:nth-child(2){width:13%}.catalog-table th:nth-child(3){width:64%}.dictionary-table th:first-child{width:34%}.environment-table th:first-child{width:30%}
@media print{html{background:white}body{padding:0;margin:0;max-width:none;box-shadow:none}.cover{height:698pt}h2:first-child{margin-top:0}a{color:inherit}.screen-only{display:none}}
'''


def slug(text):
    text=unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',text).strip('-')


def cover_html(metadata):
    students=', '.join(metadata['alumnos'][:-1])+' y '+metadata['alumnos'][-1] if len(metadata['alumnos'])>1 else metadata['alumnos'][0]
    return f'''<section class="cover">
<img class="cover-logo" src="assets/uca-ingenieria.png" alt="UCA · Facultad de Ingeniería y Ciencias Agrarias">
<div class="cover-title"><h1>TRABAJO PRÁCTICO FINAL</h1><p class="course">{escape(metadata['materia'])}</p><p class="project">{escape(metadata['titulo'])}</p></div>
<div class="cover-meta"><p><strong>Año de cursada:</strong> {metadata['anio_cursada']}</p><p><strong>Alumnos:</strong> {escape(students)}</p><p><strong>Carrera:</strong> {escape(metadata['carrera'])}</p></div>
</section>'''


def render_report(markdown,metadata,folder,page_numbers=None):
    md=MarkdownIt('default',{'html':True})
    tokens=md.parse(markdown)
    headings=[]
    for i,t in enumerate(tokens):
        if t.type=='heading_open' and t.tag in ('h2','h3'):
            title=tokens[i+1].content;identifier=slug(title)
            t.attrSet('id',identifier);headings.append((int(t.tag[1]),title,identifier))
    body=md.renderer.render(tokens,md.options,{})
    pages=page_numbers or {}
    toc='<section class="contents"><h2>Contenidos</h2><ul class="toc">'+''.join(f'<li class="level-{level}"><a href="#{identifier}">{escape(title)}</a><span class="leader"></span><span class="page">{pages.get(identifier,"—")}</span></li>' for level,title,identifier in headings)+'</ul></section>'
    content=cover_html(metadata)+toc+'<main>'+body+'</main>'
    # El HTML de entrega sigue siendo autónomo, aun con logo y capturas.
    def embed(match):
        path=folder/match.group(1)
        if not path.exists():raise FileNotFoundError(f'Falta el recurso del informe: {path}')
        mime='image/png' if path.suffix=='.png' else 'image/svg+xml'
        return 'src="data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()+'"'
    content=re.sub(r'src="(assets/[^\"]+)"',embed,content)
    html='<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(metadata['titulo'])+'</title><style>'+CSS+'</style></head><body>'+content+'</body></html>'
    return html,headings


def write_report(markdown,metadata,folder,pdf=False):
    html,headings=render_report(markdown,metadata,folder)
    html_path=folder/'informe_final.html';pdf_path=folder/'informe_final.pdf'
    html_path.write_text(html,encoding='utf8')
    if not pdf:return
    from pypdf import PdfReader
    from playwright.sync_api import sync_playwright
    def normalize(text):return ' '.join(text.split())
    previous=None
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page()
        for iteration in range(4):
            page.goto(html_path.as_uri())
            page.pdf(path=str(pdf_path),format='A4',print_background=True,prefer_css_page_size=True,display_header_footer=False)
            reader=PdfReader(pdf_path)
            found={}
            for number,pdf_page in enumerate(reader.pages[2:],3):
                lines={normalize(line) for line in (pdf_page.extract_text() or '').splitlines()}
                for _,title,identifier in headings:
                    if normalize(title) in lines:found.setdefault(identifier,number)
            missing=[title for _,title,identifier in headings if identifier not in found]
            if missing:raise RuntimeError('No se pudieron paginar estos títulos: '+', '.join(missing))
            if found==previous:break
            previous=found
            html,_=render_report(markdown,metadata,folder,found)
            html_path.write_text(html,encoding='utf8')
        else:raise RuntimeError('El índice del PDF no estabilizó su paginación.')
        browser.close()
    (folder/'indice_paginas.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf8')
    print(f'PDF: {len(reader.pages)} páginas. Índice comprobado con el texto del PDF.')
