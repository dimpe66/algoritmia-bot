"""Genera el informe y diagramas a partir del código y catálogo del proyecto."""
from pathlib import Path
import json
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.expert_engine import ExpertEngine, CATEGORIES
from src.formal_models import Automaton, build_equality_tm, run_complexity_experiment
from report_figures import automaton_svg, turing_svg, architecture_svg
from report_content import academic_content
from report_template import cover_html, write_report
from report_evidence import report_evidence
from src.prolog_bridge import PrologBridge
import tempfile


def main():
    folder=ROOT/'docs'; folder.mkdir(exist_ok=True)
    engine=ExpertEngine(ROOT/'data/components.json')
    rows=run_complexity_experiment(engine,'Gaming',1500,4)
    (folder/'experimento.json').write_text(json.dumps({'python':platform.python_version(),'perfil':'Gaming','presupuesto':1500,'resultados':rows},indent=2),encoding='utf8')
    automaton=automaton_svg()
    turing=turing_svg()
    architecture=architecture_svg()
    (folder/'arquitectura.svg').write_text(architecture,encoding='utf8')
    (folder/'automata.svg').write_text(automaton,encoding='utf8')
    (folder/'turing.svg').write_text(turing,encoding='utf8')
    machine=build_equality_tm(['a','b'])
    (folder/'transiciones_turing.txt').write_text('\n'.join(machine.transitions_table()),encoding='utf8')
    table='| Opciones por categoría | Combinaciones | Soluciones | Nodos con poda | ms con poda | ms sin poda | Objetivo con/sin poda | Coinciden |\n|---|---|---|---|---|---|---|---|\n'
    for r in rows:
        table+=f"| {r['por_categoria']} | {r['combinaciones']:,} | {r['validas']} | {r['nodos_con_poda']} | {r['ms_con_poda']} | {r['ms_sin_poda']} | {r['objetivo_con_poda']} / {r['objetivo_sin_poda']} | {r['mismo_resultado']} |\n"
    sizes=' × '.join(str(len(engine.components[c])) for c in CATEGORIES)
    md=f'''# Sistema experto para configurar computadoras

Trabajo final · Algorítmica y Lógica Computacional · UCA

## 1. Problema, objetivos y alcance

Una lista de componentes no garantiza una computadora compatible, adecuada al uso ni dentro del presupuesto. Este sistema asiste al usuario con reglas explícitas, explica conflictos y recomienda una configuración completa. Es una aplicación educativa con precios y puntajes orientativos, no una certificación comercial de hardware ni un catálogo de precios en tiempo real.

Se implementaron un modo básico guiado con visualización 3D ilustrativa y un modo experto con selección directa, atributos y diagnóstico. Ambos comparten el estado por sesión. La vista representa el montaje con animaciones, giro, zoom y despiece. Las geometrías son esquemáticas: no son modelos CAD de cada fabricante.

La elección del perfil se realiza en un diálogo con actividades y programas de ejemplo. Las tarjetas explican la adecuación al uso y destacan precios en USD; sus indicadores provienen del catálogo y no son benchmarks. Al superar el presupuesto se sugieren reemplazos compatibles que el usuario decide aplicar. El armado automático requiere confirmación y conserva la selección anterior si no existe solución. Se puede quitar una pieza, o reiniciar todo el armado para cambiar entre Intel y AMD; el reinicio exige confirmación y retira las ocho piezas para evitar restricciones heredadas. La asistencia se integra en los filtros, las explicaciones y el diagnóstico del configurador. Al finalizar, el usuario revisa un resumen y descarga un PDF de esa configuración. Las GPU ilustrativas varían en tamaño y cantidad de ventiladores; también se distinguen refrigeración stock, torre y líquida, y unidades NVMe, SATA SSD y HDD.

## 2. Arquitectura y tecnologías

`data/components.json → hechos Prolog → knowledge_base.pl → PySwip → motor Python → guía gráfica Gradio`

- **Datos:** JSON editable, ocho categorías, {sum(len(v) for v in engine.components.values())} componentes. El editor valida los campos y regenera los hechos.
- **Conocimiento:** reglas declarativas de SWI-Prolog para socket, memoria, almacenamiento, gabinete, refrigeración y fuente.
- **Integración:** PySwip consulta SWI-Prolog; el bridge serializa las consultas de los hilos de Gradio. El estado y errores del motor son visibles y existe reconexión.
- **Aplicación:** Python coordina la selección y conserva una implementación equivalente para respaldo y búsqueda intensiva. Un error del motor cambia el estado a respaldo Python y muestra la causa.
- **Interfaz:** Gradio, con estados por sesión. Three.js r160 vendorizado renderiza las escenas WebGL sin depender de un CDN. Las escenas persisten al cambiar selecciones y respetan movimiento reducido.
- **Asistencia gráfica:** filtros de compatibilidad, explicaciones, presupuesto, adecuación y próximo paso durante la elección de piezas.

La validación interactiva utiliza Prolog cuando está disponible. La recomendación enumera y filtra en Python para evitar cientos de miles de cruces Python–Prolog; la configuración elegida vuelve a validarse al mostrarse. Las pruebas comparan ambos motores sobre muestras, no constituyen una demostración de equivalencia universal.

## 3. Hechos, reglas e inferencia

Un hecho registra propiedades concretas. Una regla establece una relación; por ejemplo, compartir socket:

```prolog
compatible_cpu_mb(CPU, MB) :-
    cpu(CPU, _, _, Socket, _, _, _, _, _),
    motherboard(MB, _, _, Socket, _, _, _, _).
```

La variable `Socket` se unifica en ambos predicados. La conjunción exige que ambos hechos se cumplan. La consulta `compatible_cpu_mb('ryzen_7_7700', MB)` devuelve las motherboards posibles mediante backtracking. Cambiar la posición de la variable permite consultar los CPU de una motherboard. Una consulta sin soluciones devuelve `false`; no es un fallo del intérprete.

El diagnóstico separa **compatibilidad** (restricciones obligatorias), **adecuación** (umbrales orientativos según el uso) y **presupuesto**. Una GPU de bajo rendimiento puede ser compatible y poco adecuada para gaming. El consumo se estima como `ceil((TDP_CPU + TDP_GPU + 80) × 1.2)`; es una simplificación educativa.

## 4. Autómata finito del proceso

Se define M = (Q, Σ, δ, q₀, F), con Q = {{INICIO, USO_ELEGIDO, CONFIGURANDO, VALIDACION, ACEPTADA, ERROR}}, q₀ = INICIO y F = {{ACEPTADA}}. Σ contiene los seis eventos del diagrama. Las transiciones no definidas llevan a ERROR, interpretado como estado pozo. La implementación informa el primer evento inválido y termina ese recorrido.

{automaton}

Una secuencia aceptada es `elegir_uso, definir_presupuesto, seleccionar_componente, completar, validar_ok`. Empezar por `definir_presupuesto` lleva a ERROR. El autómata reconoce secuencias del proceso con memoria finita; no valida atributos de hardware. Es un modelo didáctico ejecutable en la pestaña teórica, separado de la lógica de navegación de Gradio.

## 5. Máquina de Turing

Se construye una MT determinista de una cinta para L = {{w#w | w ∈ Σ*}}. Para el modelo teórico se fija un alfabeto, por ejemplo Σ = {{a,b}}. La simulación de sockets construye la tabla usando los caracteres de la entrada. Γ = Σ ∪ {{#, _, ·}}; `_` es blanco y `·` marca un símbolo procesado. La entrada debe tener exactamente un separador y no contener blanco ni marca. Se acepta `#`, correspondiente a w = ε.

La máquina marca el primer símbolo pendiente de la izquierda, lo recuerda en el estado q_busca_a, cruza #, compara el siguiente símbolo pendiente de la derecha, lo marca y vuelve al inicio. Cuando no queda izquierda, comprueba que tampoco quede derecha. Diferencias, longitudes distintas y transiciones no definidas rechazan. El simulador corta a los 10.000 pasos: un corte se informa y no demuestra que la entrada no pertenezca al lenguaje.

{turing}

El diagrama resume familias de estados: hay un q_busca_a y un q_compara_a por símbolo a; q_verifica y q_acepta son estados distintos en el código. Las marcas se saltan; una comparación distinta conduce a q_rechaza. La tabla completa para Σ={{a,b}} está en el apéndice. El algoritmo realiza O(m²) movimientos para entradas de longitud m, sin contar la construcción o impresión de la traza.

**Límite de la interpretación:** para Σ con al menos dos símbolos y longitud no acotada, el lenguaje de copia no es libre de contexto; incluso un autómata linealmente acotado lo decide. Para el catálogo finito de sockets, el lenguaje es finito y regular. La MT se usa para estudiar un modelo formal, no porque validar sockets requiera su potencia expresiva.

## 6. Búsqueda, objetivo y corrección de la poda

Cada solución elige exactamente un elemento de cada una de las ocho categorías. El espacio actual tiene {sizes} = 4.500.000 combinaciones. Si una categoría obligatoria está vacía, no existe configuración completa y se informa el faltante.

Se maximiza `objetivo = score_config − 80 × cantidad_de_criterios_de_adecuación_incumplidos`. Los pesos dependen del perfil. Son preferencias del modelo y deben calibrarse con expertos para un producto real; una penalización no convierte una preferencia en una restricción obligatoria. El objetivo inicial es −∞ para no perder soluciones con puntaje negativo.

La búsqueda recursiva asigna categorías según dependencias. Se poda una rama cuando una restricción ya evaluable falla o cuando `costo_parcial + precio_mínimo_de_categorías_restantes > presupuesto`. Con precios no negativos, ninguna extensión puede reducir ese costo; tampoco una selección posterior corrige un par incompatible ya fijado. Por eso la poda conserva las soluciones factibles. No se poda por una cota de rendimiento: se visitan todas las soluciones factibles restantes.

Con ocho categorías fijas y n opciones por categoría, la enumeración es O(n⁸) bajo costo acotado de cada regla. Si se generaliza a k categorías, el espacio es nᵏ. La poda mejora muchos casos prácticos, sin garantizar un mejor orden en el peor caso. Su memoria de búsqueda es O(k), además de los catálogos; no materializa el producto completo.

## 7. P, NP y una generalización relacionada

Para la aplicación con ocho categorías fijas, la enumeración es polinómica en el tamaño del catálogo. Tener millones de combinaciones o ejecutar backtracking no demuestra NP-completitud.

Para relacionar el trabajo con problemas NP se considera una **generalización distinta**, con cantidad variable de categorías y restricciones de compatibilidad arbitrarias. El problema de decisión pregunta: «¿Existe una elección por categoría, compatible, de costo ≤ B y objetivo ≥ T?». Un certificado es la lista de componentes, verificable en tiempo polinómico si las reglas son explícitas y verificables en tiempo polinómico.

La versión generalizada es NP-difícil por reducción de 3-COLOR: se crea una categoría por vértice con tres componentes (colores). Para cada arista se prohíben elecciones del mismo color; todos los costos y puntajes se fijan en cero. Una configuración compatible existe exactamente cuando el grafo es 3-coloreable. Junto con la verificación polinómica, esa versión de decisión es NP-completa. **La reducción no clasifica al programa actual**, que tiene ocho categorías y un conjunto específico de reglas de hardware.

## 8. Experimento reproducible

Se compara el mismo catálogo recortado, presupuesto 1500 y perfil Gaming. Ambas estrategias cuentan soluciones y calculan el mejor valor del objetivo incluyendo penalizaciones; solo se informa coincidencia si coinciden ambas métricas. No se exige la misma selección cuando hay empates. Presupuesto ≤ 0 significa sin tope en ambas estrategias.

{table}

Tiempos obtenidos con Python {platform.python_version()} en esta ejecución; varían por equipo y carga. Una medición por tamaño es ilustrativa, no un benchmark estadístico. La enumeración se omite por encima de 400.000 combinaciones y se informa «no medido», sin afirmar equivalencia para esa fila. El archivo `experimento.json` conserva los resultados numéricos.

## 9. Verificación del sistema

La suite cubre incompatibilidad de socket, potencia de fuente, filtrado relevante, alta/edición/baja del catálogo, persistencia, estados del autómata, cinta de Turing y búsqueda contra fuerza bruta. También cubre categorías vacías, fallos visibles de Prolog, óptimos con penalización y presupuesto sin tope. La integración real compara reglas Python y SWI-Prolog en muestras e incluye consultas con y sin soluciones.

Ejecutar todas las pruebas, incluida la comparación del catálogo completo:

```powershell
$env:RUN_SLOW_TESTS="1"
.\\.venv\\Scripts\\python.exe -m pytest -q -rs
```

SWI-Prolog debe estar instalado para ejecutar las pruebas de integración. Los resultados automatizados se conservan en `docs/resultados_pruebas.xml`. Los recorridos de navegador cubren selección, navegación, giro, zoom, despiece, persistencia de las escenas y consultas Prolog.

## 10. Instalación y ejecución

Se requieren Python 3.12, las dependencias de `requirements.txt`, SWI-Prolog de 64 bits y un navegador con WebGL para las vistas 3D. El modo experto permite configurar componentes sin WebGL. `requirements-dev.txt` incorpora las herramientas de pruebas automatizadas y verificación en navegador.

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
winget install --id SWI-Prolog.SWI-Prolog --exact
.\\.venv\\Scripts\\python.exe app.py
```

La aplicación se publica de forma local en `http://127.0.0.1:7860`. La variable `APP_PORT` permite modificar el puerto. Al iniciar se carga el catálogo y se intenta conectar el motor SWI-Prolog; el estado de la conexión se consulta en la pestaña Prolog.

## 11. Limitaciones y evolución

Los precios y scores son orientativos, la compatibilidad es parcial (no cubre BIOS, todos los conectores ni todas las tolerancias físicas), el catálogo se comparte entre sesiones y no tiene autenticación. La escena aproxima atributos como formato, longitud o cantidad de módulos; no certifica encastres. El prototipo está orientado a una demostración local. La búsqueda y la interpretación de reglas se duplican entre Python y Prolog y requieren mantener pruebas de paridad.

Evolución propuesta: calibrar perfiles, ampliar reglas, agregar trazas de inferencia explicadas, historial/exportación de configuraciones y ampliar el catálogo con fuentes verificadas.

## 12. Fuentes

- Consigna local: `AlgLog_Final_2023.pdf`, Trabajo final, Departamento de Informática UCA.
- SWI-Prolog: https://www.swi-prolog.org/pldoc/doc_for?object=manual
- PySwip: https://pyswip.readthedocs.io/
- Gradio: https://www.gradio.app/docs
- Three.js: https://threejs.org/manual/ y licencia MIT en `web/vendor/THREE-LICENSE.txt`.
- Elaine Rich, *Automata, Computability and Complexity*: https://www.cs.utexas.edu/~ear/cs341/automatabook/AutomataTheoryBook.pdf
- Código y pruebas del repositorio; resultados experimentales regenerados por este script.

## Apéndice: función de transición para Σ = {{a,b}}

```text
{chr(10).join(machine.transitions_table())}
```
'''
    metadata=json.loads((folder/'report_metadata.json').read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory(prefix='report-prolog-') as temp:
        bridge=PrologBridge(engine,ROOT/'prolog/knowledge_base.pl',Path(temp)/'facts.pl')
        if not bridge.connect():
            raise RuntimeError('El informe requiere comprobar la consulta Prolog: '+bridge.error)
        query_results=bridge.query("compatible_cpu_mb('ryzen_7_7700', MB)")
        assert bridge.query("compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m')")==[]
        number=bridge.query('current_prolog_flag(version, Version)')[0]['Version']
        prolog_version=f'{number//10000}.{number//100%100}.{number%100}'
    (folder/'consulta_prolog.json').write_text(json.dumps(query_results,indent=2,ensure_ascii=False),encoding='utf8')
    verification=report_evidence(folder,engine,prolog_version)
    md=academic_content(md,engine,architecture,query_results,verification)
    (folder/'informe_final.md').write_text(cover_html(metadata)+'\n\n'+md,encoding='utf8')
    write_report(md,metadata,folder,pdf='--pdf' in sys.argv)
    print('Informe técnico actualizado: docs/informe_final.html y docs/informe_final.md')


if __name__ == '__main__':
    main()
