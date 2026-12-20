"""Contenido del informe: conserva la evidencia técnica y adopta la estructura de la plantilla."""
import re

from src.expert_engine import CATEGORY_LABELS


def academic_content(original,engine,architecture,query_results,verification):
    matches=list(re.finditer(r'^## (.+)$',original,re.M))
    sections={}
    for i,m in enumerate(matches):
        title=m.group(1)
        key=int(title.split('.')[0]) if re.match(r'\d+\.',title) else 'appendix'
        sections[key]=original[m.end():matches[i+1].start() if i+1<len(matches) else len(original)].strip()
    # Proteger el SVG del procesamiento inline de Markdown (p. ej. _ / _).
    for number,caption in [(4,'Figura 4. Autómata del proceso; las transiciones no definidas llevan al estado ERROR.'),(5,'Figura 5. Máquina de Turing: familias de búsqueda y comparación, verificación, aceptación y rechazo.')]:
        sections[number]=re.sub(r'(<svg\b[\s\S]*?</svg>)',lambda m:'<figure>'+m.group(1)+'<figcaption>'+caption+'</figcaption></figure>',sections[number],count=1)
    counts='| Categoría | Cantidad | Atributos utilizados en las decisiones |\n|---|---:|---|\n'
    attributes={
        'cpu':'Socket, núcleos, hilos, TDP y puntajes orientativos.',
        'motherboard':'Socket, tipo y capacidad de RAM, formato e interfaces de almacenamiento.',
        'ram':'Tipo DDR, capacidad, velocidad y número de módulos.',
        'gpu':'Puntaje gráfico, VRAM, TDP, longitud y conector de alimentación.',
        'storage':'Tipo de unidad, interfaz, capacidad y puntaje de velocidad.',
        'psu':'Potencia, formato, certificación y conectores de GPU.',
        'case':'Formatos de motherboard y fuente admitidos; límites de GPU y cooler.',
        'cooler':'Sockets admitidos, TDP máximo y altura.'}
    for category,items in engine.components.items():counts+=f'| {CATEGORY_LABELS[category]} | {len(items)} | {attributes[category]} |\n'
    field_table='| Campo o conjunto | Interpretación |\n|---|---|\n'
    for key,desc in [
        ('id','Identificador utilizado para recuperar o actualizar un componente dentro de su categoría.'),
        ('brand / model','Marca y denominación que se muestran al usuario.'),
        ('price','Precio orientativo en dólares estadounidenses; puede ser cero, como en un cooler incluido.'),
        ('socket / ram_type','Categorías que deben coincidir entre los componentes relacionados.'),
        ('tdp / max_tdp / wattage','Valores del catálogo para estimar consumo y verificar fuente y refrigeración.'),
        ('length_mm / height_mm','Dimensiones que se comparan con los límites declarados del gabinete.'),
        ('score y puntajes específicos','Escalas educativas utilizadas por los perfiles; no representan FPS ni benchmarks certificados.')]:field_table+=f'| `{key}` | {desc} |\n'
    mb_rows='| Variable MB | Motherboard del catálogo |\n|---|---|\n'
    for answer in query_results:
        item=engine.by_id('motherboard',answer['MB'])
        mb_rows+=f'| `{answer["MB"]}` | {item["brand"]} {item["model"]} |\n'
    tests=verification['tests']
    coverage=verification['catalog']
    environment_table='| Componente del entorno | Versión |\n|---|---|\n'
    env=verification['environment']
    for name,value in [
        ('Plataforma',f"{env['Sistema operativo']} · Python {env['Python']}"),
        ('Inferencia',f"SWI-Prolog {env['SWI-Prolog']} · PySwip {env['PySwip']}"),
        ('Interfaz y gráficos',f"Gradio {env['Gradio']} · Three.js {env['Three.js']}"),
        ('Reportes PDF',f"ReportLab {env['ReportLab']}"),
        ('Pruebas',f"Pytest {env['Pytest']} · Playwright {env['Playwright']}")
    ]:environment_table+=f'| {name} | {value} |\n'
    test_table='| Módulo de pruebas | Casos aprobados |\n|---|---:|\n'
    for name,count in tests['files'].items():test_table+=f'| `{name}` | {count} |\n'
    coverage_table='| Categoría | Componentes | Con armado compatible |\n|---|---:|---:|\n'
    for category,items in engine.components.items():
        found=sum(bool(row['build']) for row in coverage['examples'] if row['category']==category)
        coverage_table+=f'| {CATEGORY_LABELS[category]} | {len(items)} | {found} |\n'
    evidence=sections[8]
    # El cuadro ancho del informe anterior se divide en dos cuadros legibles en A4.
    start=evidence.index('| Opciones por categoría')
    end=evidence.index('\n\n',start)
    evidence_intro=evidence[:start]
    evidence_tail=evidence[end:]
    original_rows=[line.split('|')[1:-1] for line in evidence[start:end].splitlines()[2:]]
    table1='| Opciones por categoría | Combinaciones | Soluciones | Nodos con poda |\n|---:|---:|---:|---:|\n'
    table2='| Opciones por categoría | Tiempo con poda (ms) | Tiempo sin poda (ms) | Objetivo con / sin poda | Coinciden |\n|---:|---:|---:|---|---|\n'
    for row in original_rows:
        table1+='| '+' | '.join(cell.strip() for cell in row[:4])+' |\n'
        table2+='| '+' | '.join(row[i].strip().replace('None / None','Sin soluciones') for i in [0,4,5,6,7])+' |\n'
    return f'''## Problema y objetivo del proyecto

Elegir piezas de una computadora implica tomar decisiones que están relacionadas entre sí. Un procesador puede no compartir socket con la motherboard, una memoria puede utilizar otra generación DDR y una fuente puede resultar insuficiente para el consumo de la selección. Además, que una configuración sea compatible no significa que resulte adecuada para el uso previsto o que respete el presupuesto.

El problema que aborda este proyecto es la dificultad de evaluar esas relaciones cuando el usuario no conoce todos los atributos técnicos. Una lista de productos y precios permite comparar costos, pero no explica por qué una combinación puede funcionar ni qué consecuencias tiene reemplazar una pieza por otra.

El objetivo es implementar un sistema experto que asista en el armado de una PC, tomando como referencia la consigna de Algorítmica y Lógica Computacional [1]. La solución representa conocimiento mediante hechos y reglas, conecta Python con SWI-Prolog y relaciona la aplicación con complejidad, autómatas, máquinas de Turing y problemas NP. La asistencia se ofrece mediante la interfaz gráfica de armado. El informe documenta la implementación, sus resultados y los límites de cada modelo.

## El caso de estudio y dataset

El caso de estudio es una persona que busca configurar una computadora según sus actividades y un rango de presupuesto. Para representar ese dominio se utiliza un catálogo local en `data/components.json`, organizado en ocho categorías. El catálogo contiene {sum(len(items) for items in engine.components.values())} componentes e incluye alternativas compatibles y otras deliberadamente incompatibles para ejercitar las reglas del sistema.

<div class="catalog-table">

{counts}

</div>

Los precios están expresados en USD y son orientativos. Los puntajes se utilizan como escalas relativas dentro del prototipo y no se obtuvieron de un relevamiento comercial actualizado ni de una campaña de benchmarks. Esta distinción es necesaria para interpretar los resultados: el sistema evalúa las propiedades declaradas en su catálogo y no certifica el comportamiento de todos los productos disponibles en el mercado.

### Diccionario de datos

El significado de los principales campos se resume a continuación. Cada categoría cuenta, además, con un esquema que define los atributos requeridos por el editor y la exportación a Prolog.

<div class="dictionary-table">

{field_table}

</div>

### Calidad y mantenimiento del catálogo

El editor permite dar de alta, modificar y eliminar componentes sin escribir el JSON manualmente. La validación controla campos obligatorios, tipos y restricciones del esquema antes de guardar. El identificador permite actualizar una pieza existente sin duplicarla, y las modificaciones se conservan en el archivo del catálogo.

Después de una modificación se regeneran los hechos Prolog y se revalida la selección abierta. Si se elimina una pieza que estaba elegida, el configurador deja esa categoría pendiente. Si una categoría obligatoria queda sin componentes, la búsqueda informa el faltante y no presenta una PC parcial como si estuviera completa.

## Arquitectura de la solución

La aplicación separa la presentación, la coordinación de decisiones y la base de conocimientos. Python administra el catálogo y el estado de cada sesión; SWI-Prolog resuelve las consultas de compatibilidad cuando está disponible. La biblioteca PySwip permite realizar esas consultas desde Python [2], [3].

### Base de conocimientos e integración

La base de conocimientos está compuesta por hechos exportados desde el catálogo y reglas declarativas en `prolog/knowledge_base.pl`. El módulo `PrologBridge` conecta el intérprete, carga los hechos y materializa las respuestas de cada consulta. El acceso se serializa porque Gradio puede atender eventos en distintos hilos.

El motor `ExpertEngine` conserva una implementación Python equivalente para el respaldo y para la búsqueda intensiva. La validación interactiva consulta Prolog cuando la conexión está disponible. En cambio, la enumeración con poda utiliza reglas Python para evitar cientos de miles de cruces entre lenguajes. La configuración elegida vuelve a validarse al mostrarse.

Si una consulta de inferencia falla, el indicador cambia al motor de respaldo y se muestra el motivo. La pestaña Prolog permite consultar el estado y reconectar. Las pruebas de paridad comparan ambos motores sobre muestras de configuraciones; ese resultado aporta evidencia de consistencia, sin constituir una demostración formal de equivalencia universal.

### Representación gráfica de la arquitectura

<figure>{architecture}<figcaption>Figura 1. Responsabilidades y flujo entre la interfaz, el motor Python, el catálogo y SWI-Prolog. Las respuestas retornan a la capa que realizó la consulta.</figcaption></figure>

### Tecnologías y responsabilidades

| Tecnología | Responsabilidad en el proyecto |
|---|---|
| Python | Estado del armado, catálogo, búsqueda, adecuación y coordinación de eventos. |
| SWI-Prolog y PySwip | Hechos, reglas y consultas de compatibilidad entre componentes. |
| Gradio | Formularios, diálogos, guía de armado y presentación de resultados. |
| Three.js | Representación 3D ilustrativa con geometrías, cámara y animaciones. |
| ReportLab | Generación del PDF de una configuración concreta. |
| Pytest y Playwright | Pruebas del motor, integración y recorridos de interfaz. |

Gradio permite construir la interfaz por componentes [4]. La escena de Three.js utiliza cámara, geometrías y materiales para representar el montaje [5]. El reporte individual se genera con ReportLab [7]; no depende de un navegador instalado en el equipo que ejecuta la aplicación.

## Configurador y toma de decisiones

La interfaz organiza el problema en dos modos que comparten la misma selección. El usuario puede pasar del modo básico al experto sin perder las piezas elegidas ni reiniciar la cámara de la escena. El contexto del armado se define mediante el perfil de uso y el presupuesto mínimo y máximo, identificado en dólares estadounidenses.

El formulario valida que el mínimo no supere un máximo positivo; el valor cero en el máximo representa ausencia de tope. Un rango inválido se señala en los campos y bloquea la recomendación automática y la generación del resumen. La selección de componentes se conserva, y la misma restricción se verifica en el servidor y en la generación del PDF.

### Modo básico y selección del uso

El modo básico guía la elección de CPU, motherboard, RAM, GPU, almacenamiento, fuente, gabinete y refrigeración. Cada paso presenta alternativas relacionadas con la selección actual. Las tarjetas muestran el precio, una explicación breve y un indicador que ayuda a comparar sin reducir la decisión al costo.

El encabezado del panel identifica la categoría activa y contiene ocho puntos conectados para navegar entre etapas. Las piezas elegidas se conservan al cambiar de categoría; los pasos completos se marcan en la misma línea de navegación.

La elección del uso se realiza en un diálogo con actividades y programas de ejemplo. Los ejemplos permiten reconocer el perfil, pero no representan una promesa de rendimiento para una versión concreta de cada aplicación. Los criterios de CPU y GPU se vinculan con los puntajes del catálogo; memoria y almacenamiento se comparan por capacidad; motherboard, fuente, gabinete y cooler se describen por expansión, espacio o margen eléctrico y térmico.

<figure><img src="assets/configurador-basico.png" alt="Configuración completa en el modo básico"><figcaption>Figura 2. Modo básico con una selección completa: representación 3D, tarjeta explicativa, costo acumulado y acceso al resumen.</figcaption></figure>

### Modo experto, diagnóstico y asistencia

El modo experto permite seleccionar directamente las ocho categorías, consultar los atributos de cada pieza y observar el diagnóstico. Se distinguen tres niveles: compatibilidad técnica, adecuación al uso y presupuesto. Una placa de video puede ser compatible con el resto del armado y, al mismo tiempo, quedar por debajo del nivel sugerido para gaming.

La asistencia se integra en la elección de componentes: filtra alternativas compatibles, explica la adecuación al uso y actualiza los faltantes, el presupuesto y el diagnóstico. Es posible quitar una pieza conservando las demás. Cambiar Intel/AMD desde el paso de CPU requiere confirmar un reinicio de las ocho piezas: también se retiran gabinete, almacenamiento, GPU y fuente para evitar restricciones heredadas sobre la nueva plataforma. El reinicio general produce el mismo resultado; el perfil y los límites del presupuesto se conservan. Las reglas de compatibilidad filtran las alternativas; los simuladores de autómata y máquina de Turing son demostraciones independientes y no bloquean la navegación.

### Presupuesto, confirmación y resumen final

Si se supera el máximo, el sistema propone reemplazos más económicos que conservan la compatibilidad de la selección actual. Cada sugerencia indica el ahorro y advierte si puede afectar la adecuación. Los cambios se aplican únicamente cuando el usuario los elige; el sistema no incrementa el presupuesto por su cuenta.

El armado automático requiere una confirmación antes de reemplazar los componentes actuales. Cancelar conserva la selección, y la imposibilidad de encontrar una solución también deja intactas las elecciones previas. Al completar las ocho categorías, el botón de revisión abre un resumen con modelos, precios, total y advertencias. El usuario puede descargar un PDF que representa esa selección en el momento de generarse.

<figure class="narrow"><img src="assets/resumen-configuracion.png" alt="Resumen del armado con descarga PDF"><figcaption>Figura 3. Revisión de una configuración concreta antes de descargar su reporte individual.</figcaption></figure>

La escena es una representación ilustrativa. Incluye giro, zoom, despiece, variantes de GPU, refrigeración y almacenamiento, y apoyos visibles en el chasis. Los paneles frontal y superior tienen aberturas, rejillas y fijaciones para representar el recorrido del aire y el montaje. Estas geometrías no reemplazan planos CAD ni una verificación de tolerancias físicas.

Los controles Expandir y Contraer alternan entre el montaje y la separación de piezas. El encendido activa los LEDs, la iluminación interior y el giro de los ventiladores; el estado apagado detiene los ventiladores y apaga la iluminación. Al seleccionar una pieza 3D se abre una tarjeta con su modelo; desde ella se navega a la categoría correspondiente. La tarjeta se cierra al pulsar fuera, utilizar su cierre o presionar Escape.

## Ejemplo de consulta Prolog

{sections[3]}

La siguiente consulta solicita las motherboards que comparten el socket del procesador indicado. Se ejecutó contra SWI-Prolog utilizando los hechos del catálogo en un archivo temporal independiente del utilizado por la aplicación.

```prolog
?- compatible_cpu_mb('ryzen_7_7700', MB).
```

{mb_rows}

Al fijar los dos componentes también se puede obtener una respuesta sin soluciones:

```prolog
?- compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m').
false.
```

El ejemplo permite seguir la inferencia desde un dato concreto hasta una decisión: el Ryzen 7 7700 declara socket AM5, mientras que esa motherboard declara otro socket. La regla no encuentra un valor de `Socket` que satisfaga ambos predicados.

## Modelos formales

Los modelos formales se presentan como diseños ejecutables asociados al dominio. Se documenta qué representan y qué parte de la aplicación no pretenden reemplazar. Las definiciones de estados, alfabetos y transiciones permiten relacionar la práctica con los modelos de computación estudiados [6].

### Autómata finito del proceso

{sections[4]}

### Máquina de Turing para igualdad de cadenas

{sections[5]}

La visualización 3D representa una cinta con celdas y un cabezal de lectura y escritura. La ejecución en Python produce configuraciones estructuradas con estado, posición del cabezal, símbolo leído, escritura y movimiento. El módulo `src/turing_ui.py` serializa esa secuencia para `web/turing_scene.js`; la traza textual y la animación proceden de la misma ejecución.

Los controles permiten reproducir, pausar, avanzar, retroceder, modificar la velocidad y seleccionar una posición de la línea de tiempo. La vista reconstruye la cinta a partir de su contenido inicial y las escrituras registradas, y muestra una ventana de celdas alrededor del cabezal. Se distinguen aceptación, rechazo, entrada inválida y límite de pasos. El modo de movimiento reducido permite recorrer las configuraciones sin desplazamientos animados.

<figure><img src="assets/turing-cinta-3d.png" alt="Cinta 3D de Turing con estado, cabezal y transición aplicada"><figcaption>Figura 6. Ejecución de AM5#AM5 en el paso 4: el cabezal está sobre la primera posición de la segunda cadena, en el estado q_compara_A. La interfaz presenta la transición aplicada y los controles de reproducción.</figcaption></figure>

## Búsqueda y complejidad

### Objetivo y corrección de la poda

{sections[6]}

### Problemas NP y alcance de la generalización

{sections[7]}

### Comparación experimental y resultados

{evidence_intro}

{table1}

{table2}

{evidence_tail}

## Pruebas y validación

La validación combina pruebas automatizadas del motor, consultas reales a SWI-Prolog y recorridos de la interfaz. La ejecución completa registró **{tests['passed']} pruebas aprobadas, {tests['failures']} fallos, {tests['errors']} errores y {tests['skipped']} omisiones**, en {tests['duration_seconds']:.2f} segundos. Se incluyó la comparación de la búsqueda con poda contra fuerza bruta sobre el catálogo completo. Los resultados se conservan en `docs/resultados_pruebas.xml`; el entorno y el resumen estructurado están en `docs/verificacion_informe.json`.

| Caso | Comportamiento verificado |
|---|---|
| Socket incompatible | Se rechaza el par Ryzen 7 7700–Gigabyte B760M. |
| Fuente y refrigeración | Se comparan potencia, conectores, socket y TDP con el catálogo. |
| Catálogo incompleto | Una categoría vacía no produce una PC parcial presentada como completa. |
| Adecuación al uso | Se diferencia una limitación de rendimiento de una incompatibilidad técnica. |
| Búsqueda y poda | Se comparan cantidad de soluciones y valor del objetivo, incluidas penalizaciones. |
| Integración Prolog | Se comparan reglas y se realizan consultas con y sin soluciones. |
| Confirmación del armado | Cancelar o no encontrar una solución conserva la selección anterior. |
| Ahorro y reporte | Se aplican reemplazos compatibles y se descarga un PDF de la selección. |
| Cambio de plataforma | Se retiran las ocho piezas; el costo vuelve a cero y se conservan perfil y presupuesto. |
| Restricciones heredadas | Se reproduce el bloqueo de motherboard por gabinete y disco SATA y se verifica el reinicio completo. |
| Cobertura del catálogo | Cada componente tiene al menos un armado completo compatible. |
| Cinta de Turing | Los cuadros reproducen la función de transición, distinguen el límite y preservan Unicode. |
| Rango de presupuesto | Se rechaza un mínimo superior a un máximo positivo; se admiten igualdad y ausencia de tope. |
| Inspección 3D | Una tarjeta navega a su categoría sin modificar las piezas y se cierra mediante controles y clic externo. |

Los recorridos con Playwright verifican perfiles, tarjetas, desplazamiento de los menús expertos, conservación de las escenas, confirmaciones, resumen descargable, consultas Prolog y adaptación a móvil. La cinta 3D se comprueba con reproducción, pausa, pasos, velocidad, repetición de entradas, cadenas vacías, caracteres Unicode, aceptación, rechazo y límite de ejecución. Las capturas de las figuras 2, 3 y 6 se obtuvieron de la interfaz actual mediante `scripts/capture_report.py`; sus parámetros se registran en `docs/capturas_informe.json`.

### Cobertura de componentes

Se fijó cada pieza del catálogo y se buscó un armado completo que la incluyera. La comprobación encontró cobertura para **{coverage['covered']} de {coverage['components']} componentes**, y los armados testigo se validaron también con SWI-Prolog. La búsqueda de cobertura no impone un presupuesto máximo ni umbrales de adecuación al uso. La validez de una combinación específica se evalúa por separado.

{coverage_table}

Los testigos se conservan en `docs/catalog_coverage.json`. Los costos registrados corresponden a ejemplos compatibles y no se presentan como costos mínimos.

Estas pruebas aportan evidencia sobre los casos ejercitados. No prueban que el catálogo sea exhaustivo, que los puntajes representen a todo el mercado ni que cualquier combinación futura de datos produzca el comportamiento esperado sin nuevas validaciones.

## Riesgos del proyecto y limitaciones

### Alcance de la compatibilidad y calidad del catálogo

La compatibilidad depende de los atributos cargados. Las reglas actuales no cubren todas las versiones de BIOS, todos los conectores, tolerancias, disponibilidad comercial o dimensiones de cada variante de fabricante. Por eso el resultado debe interpretarse como una validación dentro del modelo educativo. La actualización del catálogo exige verificar hechos, precios y atributos antes de utilizarlo como asesoramiento de compra.

### Puntajes, presupuesto y representación visual

Los umbrales y penalizaciones son decisiones del modelo. Un indicador favorable no equivale a una cantidad de FPS ni a un tiempo de renderizado. Los programas de ejemplo describen actividades y su exigencia cambia según la versión y el proyecto. La representación 3D aproxima formas, tamaños y fijaciones; no certifica encastres exactos. Los precios no se actualizan automáticamente desde proveedores.

### Respaldo del motor y uso compartido

Mantener reglas equivalentes en Python y Prolog implica riesgo de divergencia. Se reduce ese riesgo con pruebas de paridad y con un indicador visible del motor utilizado. El catálogo es compartido entre sesiones, mientras que la selección es individual. El prototipo no implementa autenticación ni un esquema de permisos para edición: su alcance es la demostración local y la colaboración de confianza. La consola Prolog está destinada a consultas educativas de confianza.

## Conclusión

El proyecto permite abordar la configuración de una computadora como un conjunto de decisiones relacionadas, en lugar de una lista aislada de productos. La base de conocimientos expresa las compatibilidades de forma declarativa, la integración Python–Prolog permite consultarlas desde la aplicación y la interfaz presenta sus consecuencias mediante explicaciones, filtros y diagnóstico.

Desde la experiencia de uso, los dos modos atienden necesidades diferentes: el guiado reduce la cantidad de decisiones simultáneas y el experto expone los atributos y las restricciones. Las confirmaciones, la edición de piezas, las sugerencias de ahorro y el resumen descargable permiten revisar los cambios y conservar una evidencia de la selección realizada. La guía gráfica presenta los resultados de las reglas del sistema experto durante el armado.

La implementación incorpora un autómata del proceso, una máquina de Turing de igualdad y un experimento de búsqueda con y sin poda. El catálogo finito se distingue de los lenguajes generales, y el programa implementado se separa de la generalización utilizada para discutir NP. El resultado es un prototipo funcional y verificable dentro de su alcance educativo, cuya evolución requiere ampliar y contrastar el catálogo, las reglas y los criterios de adecuación.

## Referencias

<div class="references">

[1] Departamento de Informática, UCA, «Algorítmica y Lógica Computacional. Trabajo final», consigna proporcionada en `AlgLog_Final_2023.pdf`.

[2] SWI-Prolog, «Reference manual». [En línea]. Disponible en: https://www.swi-prolog.org/pldoc/doc_for?object=manual. [Consulta: diciembre de 2026].

[3] PySwip Contributors, «PySwip Documentation». [En línea]. Disponible en: https://pyswip.readthedocs.io/en/latest/. [Consulta: diciembre de 2026].

[4] Gradio, «Blocks: documentación». [En línea]. Disponible en: https://www.gradio.app/docs/gradio/blocks. Véase también la API instalada de Gradio 6.25.0 utilizada en la implementación.

[5] Three.js, «Fundamentals». [En línea]. Disponible en: https://threejs.org/manual/pages/fundamentals.html. Licencia de la versión incluida en `web/vendor/THREE-LICENSE.txt`.

[6] E. Rich, *Automata, Computability and Complexity: Theory and Applications*, material de teoría de la computación. [En línea]. Disponible en: https://www.cs.utexas.edu/~ear/cs341/automatabook/AutomataTheoryBook.pdf.

[7] ReportLab, «User Guide. Introduction». [En línea]. Disponible en: https://docs.reportlab.com/reportlab/userguide/ch1_intro/. [Consulta: diciembre de 2026].

[8] Repositorio del proyecto, código Python, reglas Prolog, catálogo, pruebas y registros de ejecución. Evidencia local en `docs/experimento.json`, `docs/resultados_pruebas.xml`, `docs/verificacion_informe.json`, `docs/catalog_coverage.json` y `docs/capturas_informe.json`.

</div>

## Anexo A. Función de transición de la máquina de Turing

La siguiente tabla explicita la función de transición para Σ = {{a,b}}. Cada fila muestra estado y símbolo leídos, estado siguiente, símbolo escrito y dirección del movimiento. Las transiciones no definidas rechazan la entrada.

{sections['appendix']}

## Anexo B. Instalación y reproducibilidad

{sections[10]}

## Anexo C. Entorno y resultados de verificación

La ejecución automatizada se inició el {tests['timestamp'].split('T')[0]}. Las versiones utilizadas se detallan a continuación; Three.js se distribuye dentro del repositorio.

<div class="environment-table">

{environment_table}

</div>

La suite completa aprobó {tests['passed']} de {tests['tests']} casos, sin errores, fallos ni omisiones. La distribución por módulo es la siguiente:

{test_table}

El comando de reproducción incluye las pruebas de comparación exhaustiva:

```powershell
$env:RUN_SLOW_TESTS="1"
.\\.venv\\Scripts\\python.exe -m pytest -q -rs --junitxml=docs/resultados_pruebas.xml
```

La cobertura del catálogo se reproduce con `python scripts/check_catalog.py`. Los recorridos de interfaz se ejecutan con `scripts/check_ui.py`, `scripts/check_turing_ui.py` y `scripts/check_scene_ux.py`, configurando `APP_URL` con la URL de la aplicación. Los tiempos observados dependen del equipo y la carga del sistema.
'''
