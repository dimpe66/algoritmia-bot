<section class="cover">
<img class="cover-logo" src="assets/uca-ingenieria.png" alt="UCA · Facultad de Ingeniería y Ciencias Agrarias">
<div class="cover-title"><h1>TRABAJO PRÁCTICO FINAL</h1><p class="course">Algorítmica y Lógica Computacional</p><p class="project">Sistema experto para configurar computadoras</p></div>
<div class="cover-meta"><p><strong>Año de cursada:</strong> 2025</p><p><strong>Alumnos:</strong> Facundo Nahuel Alonso y Bautista D’Imperio</p><p><strong>Carrera:</strong> Ingeniería en Informática</p></div>
</section>

## Problema y objetivo del proyecto

Elegir piezas de una computadora implica tomar decisiones que están relacionadas entre sí. Un procesador puede no compartir socket con la motherboard, una memoria puede utilizar otra generación DDR y una fuente puede resultar insuficiente para el consumo de la selección. Además, que una configuración sea compatible no significa que resulte adecuada para el uso previsto o que respete el presupuesto.

El problema que aborda este proyecto es la dificultad de evaluar esas relaciones cuando el usuario no conoce todos los atributos técnicos. Una lista de productos y precios permite comparar costos, pero no explica por qué una combinación puede funcionar ni qué consecuencias tiene reemplazar una pieza por otra.

El objetivo es implementar un sistema experto que asista en el armado de una PC, tomando como referencia la consigna de Algorítmica y Lógica Computacional [1]. La solución representa conocimiento mediante hechos y reglas, conecta Python con SWI-Prolog y relaciona la aplicación con complejidad, autómatas, máquinas de Turing y problemas NP. La asistencia se ofrece mediante la interfaz gráfica de armado. El informe documenta la implementación, sus resultados y los límites de cada modelo.

## El caso de estudio y dataset

El caso de estudio es una persona que busca configurar una computadora según sus actividades y un rango de presupuesto. Para representar ese dominio se utiliza un catálogo local en `data/components.json`, organizado en ocho categorías. El catálogo contiene 57 componentes e incluye alternativas compatibles y otras deliberadamente incompatibles para ejercitar las reglas del sistema.

<div class="catalog-table">

| Categoría | Cantidad | Atributos utilizados en las decisiones |
|---|---:|---|
| CPU | 10 | Socket, núcleos, hilos, TDP y puntajes orientativos. |
| Motherboard | 10 | Socket, tipo y capacidad de RAM, formato e interfaces de almacenamiento. |
| RAM | 6 | Tipo DDR, capacidad, velocidad y número de módulos. |
| GPU | 10 | Puntaje gráfico, VRAM, TDP, longitud y conector de alimentación. |
| Storage | 5 | Tipo de unidad, interfaz, capacidad y puntaje de velocidad. |
| Fuente | 6 | Potencia, formato, certificación y conectores de GPU. |
| Gabinete | 5 | Formatos de motherboard y fuente admitidos; límites de GPU y cooler. |
| Cooler | 5 | Sockets admitidos, TDP máximo y altura. |


</div>

Los precios están expresados en USD y son orientativos. Los puntajes se utilizan como escalas relativas dentro del prototipo y no se obtuvieron de un relevamiento comercial actualizado ni de una campaña de benchmarks. Esta distinción es necesaria para interpretar los resultados: el sistema evalúa las propiedades declaradas en su catálogo y no certifica el comportamiento de todos los productos disponibles en el mercado.

### Diccionario de datos

El significado de los principales campos se resume a continuación. Cada categoría cuenta, además, con un esquema que define los atributos requeridos por el editor y la exportación a Prolog.

<div class="dictionary-table">

| Campo o conjunto | Interpretación |
|---|---|
| `id` | Identificador utilizado para recuperar o actualizar un componente dentro de su categoría. |
| `brand / model` | Marca y denominación que se muestran al usuario. |
| `price` | Precio orientativo en dólares estadounidenses; puede ser cero, como en un cooler incluido. |
| `socket / ram_type` | Categorías que deben coincidir entre los componentes relacionados. |
| `tdp / max_tdp / wattage` | Valores del catálogo para estimar consumo y verificar fuente y refrigeración. |
| `length_mm / height_mm` | Dimensiones que se comparan con los límites declarados del gabinete. |
| `score y puntajes específicos` | Escalas educativas utilizadas por los perfiles; no representan FPS ni benchmarks certificados. |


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

<figure><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 430" role="img" aria-label="Arquitectura de la solución e integración Python–Prolog"><title>Arquitectura de la solución e integración Python–Prolog</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#425267"/></marker></defs><rect width="100%" height="100%" fill="white"/><rect x="15.0" y="62.5" width="170" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="100" y="90.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Gradio</text><text x="100" y="110.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Guía gráfica</text><rect x="295.0" y="62.5" width="190" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="390" y="90.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">ExpertEngine</text><text x="390" y="110.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">estado y diagnóstico</text><rect x="595.0" y="62.5" width="170" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="680" y="90.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">PySwip</text><text x="680" y="110.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">PrologBridge</text><path d="M185 95 L293 95" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="240" y="79" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">selección</text><path d="M485 95 L593 95" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="540" y="79" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">metas</text><rect x="595.0" y="272.5" width="170" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="680" y="300.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">SWI-Prolog</text><text x="680" y="320.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">hechos y reglas</text><rect x="295.0" y="272.5" width="190" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="390" y="300.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Catálogo JSON</text><text x="390" y="320.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">8 categorías</text><rect x="15.0" y="272.5" width="170" height="65" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="100" y="300.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Búsqueda Python</text><text x="100" y="320.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">backtracking y poda</text><path d="M680 128 L680 270" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="719" y="205" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">consultas</text><path d="M485 305 L593 305" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="541" y="289" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">exportación</text><path d="M390 272 L390 130" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="420" y="205" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">datos</text><path d="M295 305 L187 305" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="239" y="289" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">opciones</text><path d="M100 272 L100 130" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="164" y="205" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">recomendación</text><text x="390" y="400" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">La validación interactiva consulta Prolog; la búsqueda intensiva usa Python.</text></svg><figcaption>Figura 1. Responsabilidades y flujo entre la interfaz, el motor Python, el catálogo y SWI-Prolog. Las respuestas retornan a la capa que realizó la consulta.</figcaption></figure>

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

Un hecho registra propiedades concretas. Una regla establece una relación; por ejemplo, compartir socket:

```prolog
compatible_cpu_mb(CPU, MB) :-
    cpu(CPU, _, _, Socket, _, _, _, _, _),
    motherboard(MB, _, _, Socket, _, _, _, _).
```

La variable `Socket` se unifica en ambos predicados. La conjunción exige que ambos hechos se cumplan. La consulta `compatible_cpu_mb('ryzen_7_7700', MB)` devuelve las motherboards posibles mediante backtracking. Cambiar la posición de la variable permite consultar los CPU de una motherboard. Una consulta sin soluciones devuelve `false`; no es un fallo del intérprete.

El diagnóstico separa **compatibilidad** (restricciones obligatorias), **adecuación** (umbrales orientativos según el uso) y **presupuesto**. Una GPU de bajo rendimiento puede ser compatible y poco adecuada para gaming. El consumo se estima como `ceil((TDP_CPU + TDP_GPU + 80) × 1.2)`; es una simplificación educativa.

La siguiente consulta solicita las motherboards que comparten el socket del procesador indicado. Se ejecutó contra SWI-Prolog utilizando los hechos del catálogo en un archivo temporal independiente del utilizado por la aplicación.

```prolog
?- compatible_cpu_mb('ryzen_7_7700', MB).
```

| Variable MB | Motherboard del catálogo |
|---|---|
| `msi_b650` | MSI B650 Gaming Plus WiFi |
| `asus_b650m_itx` | ASUS ROG Strix B650E-I ITX |
| `gigabyte_x670` | Gigabyte X670 AORUS Elite |


Al fijar los dos componentes también se puede obtener una respuesta sin soluciones:

```prolog
?- compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m').
false.
```

El ejemplo permite seguir la inferencia desde un dato concreto hasta una decisión: el Ryzen 7 7700 declara socket AM5, mientras que esa motherboard declara otro socket. La regla no encuentra un valor de `Socket` que satisfaga ambos predicados.

## Modelos formales

Los modelos formales se presentan como diseños ejecutables asociados al dominio. Se documenta qué representan y qué parte de la aplicación no pretenden reemplazar. Las definiciones de estados, alfabetos y transiciones permiten relacionar la práctica con los modelos de computación estudiados [6].

### Autómata finito del proceso

Se define M = (Q, Σ, δ, q₀, F), con Q = {INICIO, USO_ELEGIDO, CONFIGURANDO, VALIDACION, ACEPTADA, ERROR}, q₀ = INICIO y F = {ACEPTADA}. Σ contiene los seis eventos del diagrama. Las transiciones no definidas llevan a ERROR, interpretado como estado pozo. La implementación informa el primer evento inválido y termina ese recorrido.

<figure><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 400" role="img" aria-label="Autómata finito del proceso de configuración"><title>Autómata finito del proceso de configuración</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#425267"/></marker></defs><rect width="100%" height="100%" fill="white"/><path d="M0 90 L23 90" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><path d="M165 90 L268 90" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="217" y="76" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">elegir_uso</text><path d="M410 90 L568 90" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="489" y="76" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">definir_presupuesto</text><path d="M610 62 C610 32 670 32 670 62" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="640" y="18" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">seleccionar_componente</text><path d="M640 118 L640 250" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="684" y="185" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">completar</text><path d="M610 252 Q520 185 610 118" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="513" y="185" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">validar_error</text><path d="M570 280 L412 280" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="490" y="265" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">validar_ok</text><path d="M95 118 L95 250" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="146" y="190" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">otro evento</text><path d="M65 308 C5 378 185 378 125 308" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="95" y="375" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">cualquier evento</text><rect x="25.0" y="62.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="95" y="95.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">INICIO</text><rect x="270.0" y="62.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="340" y="95.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">USO_ELEGIDO</text><rect x="570.0" y="62.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="640" y="95.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">CONFIGURANDO</text><rect x="570.0" y="252.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="640" y="285.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">VALIDACION</text><rect x="270.0" y="252.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><rect x="275.0" y="257.0" width="130" height="46" rx="9" fill="none" stroke="#425267"/><text x="340" y="285.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">ACEPTADA</text><rect x="25.0" y="252.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="95" y="285.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">ERROR</text><text x="430" y="365" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Toda transición no definida conduce a ERROR.</text></svg><figcaption>Figura 4. Autómata del proceso; las transiciones no definidas llevan al estado ERROR.</figcaption></figure>

Una secuencia aceptada es `elegir_uso, definir_presupuesto, seleccionar_componente, completar, validar_ok`. Empezar por `definir_presupuesto` lleva a ERROR. El autómata reconoce secuencias del proceso con memoria finita; no valida atributos de hardware. Es un modelo didáctico ejecutable en la pestaña teórica, separado de la lógica de navegación de Gradio.

### Máquina de Turing para igualdad de cadenas

Se construye una MT determinista de una cinta para L = {w#w | w ∈ Σ*}. Para el modelo teórico se fija un alfabeto, por ejemplo Σ = {a,b}. La simulación de sockets construye la tabla usando los caracteres de la entrada. Γ = Σ ∪ {#, _, ·}; `_` es blanco y `·` marca un símbolo procesado. La entrada debe tener exactamente un separador y no contener blanco ni marca. Se acepta `#`, correspondiente a w = ε.

La máquina marca el primer símbolo pendiente de la izquierda, lo recuerda en el estado q_busca_a, cruza #, compara el siguiente símbolo pendiente de la derecha, lo marca y vuelve al inicio. Cuando no queda izquierda, comprueba que tampoco quede derecha. Diferencias, longitudes distintas y transiciones no definidas rechazan. El simulador corta a los 10.000 pasos: un corte se informa y no demuestra que la entrada no pertenezca al lenguaje.

<figure><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 510" role="img" aria-label="Familias de estados de la máquina de Turing de igualdad"><title>Familias de estados de la máquina de Turing de igualdad</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#425267"/></marker></defs><rect width="100%" height="100%" fill="white"/><path d="M0 95 L28 95" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><path d="M170 95 L313 95" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="240" y="81" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">a / ·, R</text><path d="M455 95 L593 95" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="525" y="81" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736"># / #, R</text><path d="M70 67 C70 37 130 37 130 67" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="100" y="20" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">· / ·, R</text><path d="M355 67 C355 37 415 37 415 67" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="385" y="20" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">b / b, R (b ∈ Σ)</text><path d="M635 67 C635 37 695 37 695 67" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="665" y="20" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">· / ·, R</text><path d="M625 124 L450 232" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="565" y="185" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">a / ·, L</text><path d="M335 232 L140 124" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="235" y="158" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">_ / _, R</text><path d="M355 232 C355 212 415 212 415 232" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="385" y="192" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Σ, ·, # / mismo, L</text><path d="M100 123 L100 230" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="149" y="190" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736"># / #, R</text><path d="M170 245 C245 203 245 318 170 275" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="260" y="263" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">· / ·, R</text><path d="M100 288 L100 400" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="148" y="350" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">_ / _, L</text><path d="M665 123 L665 400" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="710" y="270" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">b ≠ a o _</text><path d="M152 288 L595 430" fill="none" stroke="#425267" stroke-width="1.7" marker-end="url(#arrow)"/><text x="418" y="358" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">quedan símbolos</text><rect x="30.0" y="67.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="100" y="100.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_lee</text><rect x="315.0" y="67.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="385" y="100.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_busca_a</text><rect x="595.0" y="67.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="665" y="100.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_compara_a</text><rect x="315.0" y="232.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="385" y="265.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_vuelve</text><rect x="30.0" y="232.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="100" y="265.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_verifica</text><rect x="30.0" y="402.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><rect x="35.0" y="407.0" width="130" height="46" rx="9" fill="none" stroke="#425267"/><text x="100" y="435.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_acepta</text><rect x="595.0" y="402.0" width="140" height="56" rx="13" fill="#f6f7f9" stroke="#425267" stroke-width="1.7"/><text x="665" y="435.0" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">q_rechaza</text><text x="390" y="490" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#1b2736">Se repiten q_busca_a y q_compara_a por cada a ∈ Σ.</text></svg><figcaption>Figura 5. Máquina de Turing: familias de búsqueda y comparación, verificación, aceptación y rechazo.</figcaption></figure>

El diagrama resume familias de estados: hay un q_busca_a y un q_compara_a por símbolo a; q_verifica y q_acepta son estados distintos en el código. Las marcas se saltan; una comparación distinta conduce a q_rechaza. La tabla completa para Σ={a,b} está en el apéndice. El algoritmo realiza O(m²) movimientos para entradas de longitud m, sin contar la construcción o impresión de la traza.

**Límite de la interpretación:** para Σ con al menos dos símbolos y longitud no acotada, el lenguaje de copia no es libre de contexto; incluso un autómata linealmente acotado lo decide. Para el catálogo finito de sockets, el lenguaje es finito y regular. La MT se usa para estudiar un modelo formal, no porque validar sockets requiera su potencia expresiva.

La visualización 3D representa una cinta con celdas y un cabezal de lectura y escritura. La ejecución en Python produce configuraciones estructuradas con estado, posición del cabezal, símbolo leído, escritura y movimiento. El módulo `src/turing_ui.py` serializa esa secuencia para `web/turing_scene.js`; la traza textual y la animación proceden de la misma ejecución.

Los controles permiten reproducir, pausar, avanzar, retroceder, modificar la velocidad y seleccionar una posición de la línea de tiempo. La vista reconstruye la cinta a partir de su contenido inicial y las escrituras registradas, y muestra una ventana de celdas alrededor del cabezal. Se distinguen aceptación, rechazo, entrada inválida y límite de pasos. El modo de movimiento reducido permite recorrer las configuraciones sin desplazamientos animados.

<figure><img src="assets/turing-cinta-3d.png" alt="Cinta 3D de Turing con estado, cabezal y transición aplicada"><figcaption>Figura 6. Ejecución de AM5#AM5 en el paso 4: el cabezal está sobre la primera posición de la segunda cadena, en el estado q_compara_A. La interfaz presenta la transición aplicada y los controles de reproducción.</figcaption></figure>

## Búsqueda y complejidad

### Objetivo y corrección de la poda

Cada solución elige exactamente un elemento de cada una de las ocho categorías. El espacio actual tiene 10 × 10 × 6 × 10 × 5 × 6 × 5 × 5 = 4.500.000 combinaciones. Si una categoría obligatoria está vacía, no existe configuración completa y se informa el faltante.

Se maximiza `objetivo = score_config − 80 × cantidad_de_criterios_de_adecuación_incumplidos`. Los pesos dependen del perfil. Son preferencias del modelo y deben calibrarse con expertos para un producto real; una penalización no convierte una preferencia en una restricción obligatoria. El objetivo inicial es −∞ para no perder soluciones con puntaje negativo.

La búsqueda recursiva asigna categorías según dependencias. Se poda una rama cuando una restricción ya evaluable falla o cuando `costo_parcial + precio_mínimo_de_categorías_restantes > presupuesto`. Con precios no negativos, ninguna extensión puede reducir ese costo; tampoco una selección posterior corrige un par incompatible ya fijado. Por eso la poda conserva las soluciones factibles. No se poda por una cota de rendimiento: se visitan todas las soluciones factibles restantes.

Con ocho categorías fijas y n opciones por categoría, la enumeración es O(n⁸) bajo costo acotado de cada regla. Si se generaliza a k categorías, el espacio es nᵏ. La poda mejora muchos casos prácticos, sin garantizar un mejor orden en el peor caso. Su memoria de búsqueda es O(k), además de los catálogos; no materializa el producto completo.

### Problemas NP y alcance de la generalización

Para la aplicación con ocho categorías fijas, la enumeración es polinómica en el tamaño del catálogo. Tener millones de combinaciones o ejecutar backtracking no demuestra NP-completitud.

Para relacionar el trabajo con problemas NP se considera una **generalización distinta**, con cantidad variable de categorías y restricciones de compatibilidad arbitrarias. El problema de decisión pregunta: «¿Existe una elección por categoría, compatible, de costo ≤ B y objetivo ≥ T?». Un certificado es la lista de componentes, verificable en tiempo polinómico si las reglas son explícitas y verificables en tiempo polinómico.

La versión generalizada es NP-difícil por reducción de 3-COLOR: se crea una categoría por vértice con tres componentes (colores). Para cada arista se prohíben elecciones del mismo color; todos los costos y puntajes se fijan en cero. Una configuración compatible existe exactamente cuando el grafo es 3-coloreable. Junto con la verificación polinómica, esa versión de decisión es NP-completa. **La reducción no clasifica al programa actual**, que tiene ocho categorías y un conjunto específico de reglas de hardware.

### Comparación experimental y resultados

Se compara el mismo catálogo recortado, presupuesto 1500 y perfil Gaming. Ambas estrategias cuentan soluciones y calculan el mejor valor del objetivo incluyendo penalizaciones; solo se informa coincidencia si coinciden ambas métricas. No se exige la misma selección cuando hay empates. Presupuesto ≤ 0 significa sin tope en ambas estrategias.



| Opciones por categoría | Combinaciones | Soluciones | Nodos con poda |
|---:|---:|---:|---:|
| 1 | 1 | 0 | 2 |
| 2 | 256 | 16 | 52 |
| 3 | 6,561 | 378 | 651 |
| 4 | 65,536 | 7296 | 10036 |


| Opciones por categoría | Tiempo con poda (ms) | Tiempo sin poda (ms) | Objetivo con / sin poda | Coinciden |
|---:|---:|---:|---|---|
| 1 | 0.08 | 0.1 | Sin soluciones | si |
| 2 | 1.46 | 12.82 | 393.4 / 393.4 | si |
| 3 | 26.17 | 429.09 | 780.4 / 780.4 | si |
| 4 | 416.22 | 2416.29 | 848.4 / 848.4 | si |





Tiempos obtenidos con Python 3.12.10 en esta ejecución; varían por equipo y carga. Una medición por tamaño es ilustrativa, no un benchmark estadístico. La enumeración se omite por encima de 400.000 combinaciones y se informa «no medido», sin afirmar equivalencia para esa fila. El archivo `experimento.json` conserva los resultados numéricos.

## Pruebas y validación

La validación combina pruebas automatizadas del motor, consultas reales a SWI-Prolog y recorridos de la interfaz. La ejecución completa registró **179 pruebas aprobadas, 0 fallos, 0 errores y 0 omisiones**, en 409.80 segundos. Se incluyó la comparación de la búsqueda con poda contra fuerza bruta sobre el catálogo completo. Los resultados se conservan en `docs/resultados_pruebas.xml`; el entorno y el resumen estructurado están en `docs/verificacion_informe.json`.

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

Se fijó cada pieza del catálogo y se buscó un armado completo que la incluyera. La comprobación encontró cobertura para **57 de 57 componentes**, y los armados testigo se validaron también con SWI-Prolog. La búsqueda de cobertura no impone un presupuesto máximo ni umbrales de adecuación al uso. La validez de una combinación específica se evalúa por separado.

| Categoría | Componentes | Con armado compatible |
|---|---:|---:|
| CPU | 10 | 10 |
| Motherboard | 10 | 10 |
| RAM | 6 | 6 |
| GPU | 10 | 10 |
| Storage | 5 | 5 |
| Fuente | 6 | 6 |
| Gabinete | 5 | 5 |
| Cooler | 5 | 5 |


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

La siguiente tabla explicita la función de transición para Σ = {a,b}. Cada fila muestra estado y símbolo leídos, estado siguiente, símbolo escrito y dirección del movimiento. Las transiciones no definidas rechazan la entrada.

```text
delta(q_busca_a, #) = (q_compara_a, #, R)
delta(q_busca_a, a) = (q_busca_a, a, R)
delta(q_busca_a, b) = (q_busca_a, b, R)
delta(q_busca_b, #) = (q_compara_b, #, R)
delta(q_busca_b, a) = (q_busca_b, a, R)
delta(q_busca_b, b) = (q_busca_b, b, R)
delta(q_compara_a, _) = (q_rechaza, _, R)
delta(q_compara_a, a) = (q_vuelve, ·, L)
delta(q_compara_a, b) = (q_rechaza, b, R)
delta(q_compara_a, ·) = (q_compara_a, ·, R)
delta(q_compara_b, _) = (q_rechaza, _, R)
delta(q_compara_b, a) = (q_rechaza, a, R)
delta(q_compara_b, b) = (q_vuelve, ·, L)
delta(q_compara_b, ·) = (q_compara_b, ·, R)
delta(q_lee, #) = (q_verifica, #, R)
delta(q_lee, a) = (q_busca_a, ·, R)
delta(q_lee, b) = (q_busca_b, ·, R)
delta(q_lee, ·) = (q_lee, ·, R)
delta(q_verifica, _) = (q_acepta, _, L)
delta(q_verifica, a) = (q_rechaza, a, R)
delta(q_verifica, b) = (q_rechaza, b, R)
delta(q_verifica, ·) = (q_verifica, ·, R)
delta(q_vuelve, #) = (q_vuelve, #, L)
delta(q_vuelve, _) = (q_lee, _, R)
delta(q_vuelve, a) = (q_vuelve, a, L)
delta(q_vuelve, b) = (q_vuelve, b, L)
delta(q_vuelve, ·) = (q_vuelve, ·, L)
```

## Anexo B. Instalación y reproducibilidad

Se requieren Python 3.12, las dependencias de `requirements.txt`, SWI-Prolog de 64 bits y un navegador con WebGL para las vistas 3D. El modo experto permite configurar componentes sin WebGL. `requirements-dev.txt` incorpora las herramientas de pruebas automatizadas y verificación en navegador.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
winget install --id SWI-Prolog.SWI-Prolog --exact
.\.venv\Scripts\python.exe app.py
```

La aplicación se publica de forma local en `http://127.0.0.1:7860`. La variable `APP_PORT` permite modificar el puerto. Al iniciar se carga el catálogo y se intenta conectar el motor SWI-Prolog; el estado de la conexión se consulta en la pestaña Prolog.

## Anexo C. Entorno y resultados de verificación

La ejecución automatizada se inició el 2026-12-20. Las versiones utilizadas se detallan a continuación; Three.js se distribuye dentro del repositorio.

<div class="environment-table">

| Componente del entorno | Versión |
|---|---|
| Plataforma | Windows 10 · Python 3.12.10 |
| Inferencia | SWI-Prolog 11.0.3 · PySwip 0.3.3 |
| Interfaz y gráficos | Gradio 6.25.0 · Three.js r160 (distribución local) |
| Reportes PDF | ReportLab 4.5.1 |
| Pruebas | Pytest 9.1.1 · Playwright 1.66.1 |


</div>

La suite completa aprobó 179 de 179 casos, sin errores, fallos ni omisiones. La distribución por módulo es la siguiente:

| Módulo de pruebas | Casos aprobados |
|---|---:|
| `tests/test_building_ux.py` | 27 |
| `tests/test_catalog_coverage.py` | 57 |
| `tests/test_crud.py` | 21 |
| `tests/test_engine.py` | 9 |
| `tests/test_formal_models.py` | 20 |
| `tests/test_prolog_parity.py` | 6 |
| `tests/test_regressions.py` | 15 |
| `tests/test_search.py` | 18 |
| `tests/test_turing_ui.py` | 6 |


El comando de reproducción incluye las pruebas de comparación exhaustiva:

```powershell
$env:RUN_SLOW_TESTS="1"
.\.venv\Scripts\python.exe -m pytest -q -rs --junitxml=docs/resultados_pruebas.xml
```

La cobertura del catálogo se reproduce con `python scripts/check_catalog.py`. Los recorridos de interfaz se ejecutan con `scripts/check_ui.py`, `scripts/check_turing_ui.py` y `scripts/check_scene_ux.py`, configurando `APP_URL` con la URL de la aplicación. Los tiempos observados dependen del equipo y la carga del sistema.
