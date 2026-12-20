"""Diagramas vectoriales legibles en A4, derivados de los modelos del proyecto."""
from html import escape


class Figure:
    def __init__(self,width,height,title):
        self.parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#425267"/></marker></defs><rect width="100%" height="100%" fill="white"/>']

    def text(self,x,y,label,size=15):
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{size}" fill="#1b2736">{escape(label)}</text>')

    def node(self,x,y,label,accept=False,width=140,height=56):
        self.parts.append(f'<rect x="{x-width/2}" y="{y-height/2}" width="{width}" height="{height}" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/>')
        if accept:self.parts.append(f'<rect x="{x-width/2+5}" y="{y-height/2+5}" width="{width-10}" height="{height-10}" rx="9" fill="none" stroke="#425267"/>')
        for i,line in enumerate(label.split('\n')):self.text(x,y+5+(i-(len(label.split('\n'))-1)/2)*20,line,14)

    def edge(self,path,label='',x=0,y=0):
        self.parts.append(f'<path d="{path}" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/>')
        if label:self.text(x,y,label,14)

    def render(self):return ''.join(self.parts)+'</svg>'


def automaton_svg():
    f=Figure(780,400,'Autómata finito del proceso de configuración')
    f.edge('M0 90 L23 90')
    f.edge('M165 90 L268 90','elegir_uso',217,76)
    f.edge('M410 90 L568 90','definir_presupuesto',489,76)
    f.edge('M610 62 C610 32 670 32 670 62','seleccionar_componente',640,18)
    f.edge('M640 118 L640 250','completar',684,185)
    f.edge('M610 252 Q520 185 610 118','validar_error',513,185)
    f.edge('M570 280 L412 280','validar_ok',490,265)
    f.edge('M95 118 L95 250','otro evento',146,190)
    f.edge('M65 308 C5 378 185 378 125 308','cualquier evento',95,375)
    for x,y,label,accept in [(95,90,'INICIO',False),(340,90,'USO_ELEGIDO',False),(640,90,'CONFIGURANDO',False),(640,280,'VALIDACION',False),(340,280,'ACEPTADA',True),(95,280,'ERROR',False)]:f.node(x,y,label,accept)
    f.text(430,365,'Toda transición no definida conduce a ERROR.',14)
    return f.render()


def turing_svg():
    f=Figure(780,510,'Familias de estados de la máquina de Turing de igualdad')
    f.edge('M0 95 L28 95')
    f.edge('M170 95 L313 95','a / ·, R',240,81)
    f.edge('M455 95 L593 95','# / #, R',525,81)
    f.edge('M70 67 C70 37 130 37 130 67','· / ·, R',100,20)
    f.edge('M355 67 C355 37 415 37 415 67','b / b, R (b ∈ Σ)',385,20)
    f.edge('M635 67 C635 37 695 37 695 67','· / ·, R',665,20)
    f.edge('M625 124 L450 232','a / ·, L',565,185)
    f.edge('M335 232 L140 124','_ / _, R',235,158)
    f.edge('M355 232 C355 212 415 212 415 232','Σ, ·, # / mismo, L',385,192)
    f.edge('M100 123 L100 230','# / #, R',149,190)
    f.edge('M170 245 C245 203 245 318 170 275','· / ·, R',260,263)
    f.edge('M100 288 L100 400','_ / _, L',148,350)
    f.edge('M665 123 L665 400','b ≠ a o _',710,270)
    f.edge('M152 288 L595 430','quedan símbolos',418,358)
    for x,y,label,accept in [(100,95,'q_lee',False),(385,95,'q_busca_a',False),(665,95,'q_compara_a',False),(385,260,'q_vuelve',False),(100,260,'q_verifica',False),(100,430,'q_acepta',True),(665,430,'q_rechaza',False)]:f.node(x,y,label,accept)
    f.text(390,490,'Se repiten q_busca_a y q_compara_a por cada a ∈ Σ.',14)
    return f.render()


def architecture_svg():
    f=Figure(780,430,'Arquitectura de la solución e integración Python–Prolog')
    f.node(100,95,'Gradio\nGuía gráfica',width=170,height=65)
    f.node(390,95,'ExpertEngine\nestado y diagnóstico',width=190,height=65)
    f.node(680,95,'PySwip\nPrologBridge',width=170,height=65)
    f.edge('M185 95 L293 95','selección',240,79)
    f.edge('M485 95 L593 95','metas',540,79)
    f.node(680,305,'SWI-Prolog\nhechos y reglas',width=170,height=65)
    f.node(390,305,'Catálogo JSON\n8 categorías',width=190,height=65)
    f.node(100,305,'Búsqueda Python\nbacktracking y poda',width=170,height=65)
    f.edge('M680 128 L680 270','consultas',719,205)
    f.edge('M485 305 L593 305','exportación',541,289)
    f.edge('M390 272 L390 130','datos',420,205)
    f.edge('M295 305 L187 305','opciones',239,289)
    f.edge('M100 272 L100 130','recomendación',164,205)
    f.text(390,400,'La validación interactiva consulta Prolog; la búsqueda intensiva usa Python.',14)
    return f.render()
