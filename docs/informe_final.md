# Sistema experto para configurar computadoras

Trabajo final · Algorítmica y Lógica Computacional · UCA

## 1. Problema, objetivos y alcance

Una lista de componentes no garantiza una computadora compatible, adecuada al uso ni dentro del presupuesto. Este sistema asiste al usuario con reglas explícitas, explica conflictos y recomienda una configuración completa. Es una aplicación educativa con precios y puntajes orientativos, no una certificación comercial de hardware ni un catálogo de precios en tiempo real.

Se implementaron un modo básico guiado con visualización 3D ilustrativa y un modo experto con selección directa, atributos y diagnóstico. Ambos comparten el estado por sesión. La vista representa el montaje con animaciones, giro, zoom y despiece. Las geometrías son esquemáticas: no son modelos CAD de cada fabricante.

## 2. Arquitectura y tecnologías

`data/components.json → hechos Prolog → knowledge_base.pl → PySwip → motor Python → Gradio / bot`

- **Datos:** JSON editable, ocho categorías, 57 componentes. El editor valida los campos y regenera los hechos.
- **Conocimiento:** reglas declarativas de SWI-Prolog para socket, memoria, almacenamiento, gabinete, refrigeración y fuente.
- **Integración:** PySwip consulta SWI-Prolog; el bridge serializa las consultas de los hilos de Gradio. El estado y errores del motor son visibles y existe reconexión.
- **Aplicación:** Python coordina la selección y conserva una implementación equivalente para respaldo y búsqueda intensiva. Un error del motor cambia el estado a respaldo Python y muestra la causa.
- **Interfaz:** Gradio, con estados por sesión. Three.js r160 vendorizado renderiza la escena WebGL, sin depender de un CDN durante la demo. La escena persiste al cambiar selecciones y respeta movimiento reducido.
- **Bot:** reconocimiento de intenciones por palabras clave. Consulta faltantes, compatibilidad, presupuesto, adecuación y próximo paso. No usa aprendizaje automático.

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

Se define M = (Q, Σ, δ, q₀, F), con Q = {INICIO, USO_ELEGIDO, CONFIGURANDO, VALIDACION, ACEPTADA, ERROR}, q₀ = INICIO y F = {ACEPTADA}. Σ contiene los seis eventos del diagrama. Las transiciones no definidas van al estado pozo ERROR; desde ERROR cualquier evento permanece en ERROR.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 330" role="img" aria-label="Diagrama de estados"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#64786c"/></marker></defs><rect width="100%" height="100%" fill="#f5f8f3" rx="16"/><path d="M165,140 L216,140" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="192.5" y="128.0" text-anchor="middle" font-size="10" fill="#44584b">elegir_uso</text><path d="M360,140 L416,140" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="390.0" y="128.0" text-anchor="middle" font-size="10" fill="#44584b">definir_presupuesto</text><path d="M465,112 C400,30 580,30 515,112" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="490" y="45" text-anchor="middle" font-size="10" fill="#44584b">seleccionar_componente</text><path d="M560,140 L626,140" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="595.0" y="128.0" text-anchor="middle" font-size="10" fill="#44584b">completar</text><path d="M770,140 L826,140" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="800.0" y="128.0" text-anchor="middle" font-size="10" fill="#44584b">validar_ok</text><path d="M700,170 Q595.0,290 490,170" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="595.0" y="232.5" text-anchor="middle" font-size="10" fill="#44584b">validar_error</text><rect x="25" y="112" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="95" y="144" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">INICIO</text><rect x="220" y="112" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="290" y="144" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">USO_ELEGIDO</text><rect x="420" y="112" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="490" y="144" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">CONFIGURANDO</text><rect x="630" y="112" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="700" y="144" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">VALIDACION</text><rect x="830" y="112" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><rect x="835" y="117" width="130" height="46" rx="14" fill="none" stroke="#789367"/><text x="900" y="144" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">ACEPTADA</text></svg>

Una secuencia aceptada es `elegir_uso, definir_presupuesto, seleccionar_componente, completar, validar_ok`. Empezar por `definir_presupuesto` lleva a ERROR. El autómata reconoce secuencias del proceso con memoria finita; no valida atributos de hardware. Es un modelo didáctico ejecutable en la pestaña teórica, separado de la lógica de navegación de Gradio.

## 5. Máquina de Turing

Se construye una MT determinista de una cinta para L = {w#w | w ∈ Σ*}. Para el modelo teórico se fija un alfabeto, por ejemplo Σ = {a,b}. La demostración de sockets construye la tabla usando los caracteres de la entrada. Γ = Σ ∪ {#, _, ·}; `_` es blanco y `·` marca un símbolo procesado. La entrada debe tener exactamente un separador y no contener blanco ni marca. Se acepta `#`, correspondiente a w = ε.

La máquina marca el primer símbolo pendiente de la izquierda, lo recuerda en el estado q_busca_a, cruza #, compara el siguiente símbolo pendiente de la derecha, lo marca y vuelve al inicio. Cuando no queda izquierda, comprueba que tampoco quede derecha. Diferencias, longitudes distintas y transiciones no definidas rechazan. El simulador corta a los 10.000 pasos: un corte se informa y no demuestra que la entrada no pertenezca al lenguaje.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 330" role="img" aria-label="Diagrama de estados"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#64786c"/></marker></defs><rect width="100%" height="100%" fill="#f5f8f3" rx="16"/><path d="M165,145 L226,145" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="197.5" y="133.0" text-anchor="middle" font-size="10" fill="#44584b">a → marca,R</text><path d="M275,117 C210,35 390,35 325,117" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="300" y="50" text-anchor="middle" font-size="10" fill="#44584b">b → b,R; hasta #</text><path d="M370,145 L436,145" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="405.0" y="133.0" text-anchor="middle" font-size="10" fill="#44584b"># → #,R</text><path d="M580,145 L646,145" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="615.0" y="133.0" text-anchor="middle" font-size="10" fill="#44584b">a → marca,L</text><path d="M720,175 Q407.5,295 95,175" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="407.5" y="237.5" text-anchor="middle" font-size="10" fill="#44584b">hasta blanco; R</text><path d="M95,115 Q512.5,45 930,115" fill="none" stroke="#64786c" stroke-width="1.8" marker-end="url(#arrow)"/><text x="512.5" y="80.0" text-anchor="middle" font-size="10" fill="#44584b"># y derecha marcada</text><rect x="25" y="117" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="95" y="149" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">q_lee</text><rect x="230" y="117" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="300" y="149" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">q_busca_a</text><rect x="440" y="117" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="510" y="149" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">q_compara_a</text><rect x="650" y="117" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><text x="720" y="149" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">q_vuelve</text><rect x="860" y="117" width="140" height="56" rx="18" fill="white" stroke="#789367" stroke-width="1.8"/><rect x="865" y="122" width="130" height="46" rx="14" fill="none" stroke="#789367"/><text x="930" y="149" text-anchor="middle" fill="#243b2c" font-family="sans-serif" font-size="11">q_verifica / acepta</text></svg>

El diagrama resume familias de estados: hay un q_busca_a y un q_compara_a por símbolo a; q_verifica y q_acepta son estados distintos en el código. Las marcas se saltan; una comparación distinta conduce a q_rechaza. La tabla completa para Σ={a,b} está en el apéndice. El algoritmo realiza O(m²) movimientos para entradas de longitud m, sin contar la construcción o impresión de la traza.

**Límite de la interpretación:** para Σ con al menos dos símbolos y longitud no acotada, el lenguaje de copia no es libre de contexto; incluso un autómata linealmente acotado lo decide. Para el catálogo finito de sockets, el lenguaje es finito y regular. La MT se usa para estudiar un modelo formal, no porque validar sockets requiera su potencia expresiva.

## 6. Búsqueda, objetivo y corrección de la poda

Cada solución elige exactamente un elemento de cada una de las ocho categorías. El espacio actual tiene 10 × 10 × 6 × 10 × 5 × 6 × 5 × 5 = 4.500.000 combinaciones. Si una categoría obligatoria está vacía, no existe configuración completa y se informa el faltante.

Se maximiza `objetivo = score_config − 80 × cantidad_de_criterios_de_adecuación_incumplidos`. Los pesos dependen del perfil. Son preferencias del modelo y deben calibrarse con expertos para un producto real; una penalización no convierte una preferencia en una restricción obligatoria. El objetivo inicial es −∞ para no perder soluciones con puntaje negativo.

La búsqueda recursiva asigna categorías según dependencias. Se poda una rama cuando una restricción ya evaluable falla o cuando `costo_parcial + precio_mínimo_de_categorías_restantes > presupuesto`. Con precios no negativos, ninguna extensión puede reducir ese costo; tampoco una selección posterior corrige un par incompatible ya fijado. Por eso la poda conserva las soluciones factibles. No se poda por una cota de rendimiento: se visitan todas las soluciones factibles restantes.

Con ocho categorías fijas y n opciones por categoría, la enumeración es O(n⁸) bajo costo acotado de cada regla. Si se generaliza a k categorías, el espacio es nᵏ. La poda mejora muchos casos prácticos, sin garantizar un mejor orden en el peor caso. Su memoria de búsqueda es O(k), además de los catálogos; no materializa el producto completo.

## 7. P, NP y una generalización relacionada

Para la aplicación con ocho categorías fijas, la enumeración es polinómica en el tamaño del catálogo. Tener millones de combinaciones o ejecutar backtracking no demuestra NP-completitud.

Para relacionar el trabajo con problemas NP se considera una **generalización distinta**, con cantidad variable de categorías y restricciones de compatibilidad arbitrarias. El problema de decisión pregunta: «¿Existe una elección por categoría, compatible, de costo ≤ B y objetivo ≥ T?». Un certificado es la lista de componentes, verificable en tiempo polinómico si las reglas son explícitas y verificables en tiempo polinómico.

La versión generalizada es NP-difícil por reducción de 3-COLOR: se crea una categoría por vértice con tres componentes (colores). Para cada arista se prohíben elecciones del mismo color; todos los costos y puntajes se fijan en cero. Una configuración compatible existe exactamente cuando el grafo es 3-coloreable. Junto con la verificación polinómica, esa versión de decisión es NP-completa. **La reducción no clasifica al programa actual**, que tiene ocho categorías y un conjunto específico de reglas de hardware.

## 8. Experimento reproducible

Se compara el mismo catálogo recortado, presupuesto 1500 y perfil Gaming. Ambas estrategias cuentan soluciones y calculan el mejor valor del objetivo incluyendo penalizaciones; solo se informa coincidencia si coinciden ambas métricas. No se exige la misma selección cuando hay empates. Presupuesto ≤ 0 significa sin tope en ambas estrategias.

| Opciones por categoría | Combinaciones | Soluciones | Nodos con poda | ms con poda | ms sin poda | Objetivo con/sin poda | Coinciden |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 0 | 2 | 0.06 | 0.06 | None / None | si |
| 2 | 256 | 16 | 52 | 0.7 | 9.8 | 393.4 / 393.4 | si |
| 3 | 6,561 | 378 | 651 | 19.14 | 297.81 | 780.4 / 780.4 | si |
| 4 | 65,536 | 7296 | 10036 | 324.8 | 2402.7 | 848.4 / 848.4 | si |


Tiempos obtenidos con Python 3.12.10 en esta ejecución; varían por equipo y carga. Una medición por tamaño es ilustrativa, no un benchmark estadístico. La enumeración se omite por encima de 400.000 combinaciones y se informa «no medido», sin afirmar equivalencia para esa fila. El archivo `experimento.json` conserva los resultados numéricos.

## 9. Validación y casos de demostración

Registro de esta entrega:

```text
Entorno: Windows, Python 3.12.10, SWI-Prolog 11.0.3, PySwip 0.3.3.
RUN_SLOW_TESTS=1 python -m pytest -q -rs

........................................................................ [ 90%]
........                                                                 [100%]
80 passed in 148.75s (0:02:28)

Navegador: Chromium (Playwright), escritorio y movil.
OK: WebGL, seleccion, pasos, despiece, zoom, cambio de modos con escena persistente, armado completo, encendido, consultas Prolog con y sin soluciones, vista movil sin overflow y movimiento reducido.
Sin errores JavaScript. Capturas revisadas en .artifacts/.
```

La suite cubre incompatibilidad de socket, potencia de fuente, filtrado relevante, alta/edición/baja del catálogo, persistencia, estados del autómata, cinta de Turing y búsqueda contra fuerza bruta. También cubre categorías vacías, fallos visibles de Prolog, óptimos con penalización y presupuesto sin tope. La integración real compara reglas Python y SWI-Prolog en muestras e incluye consultas con y sin soluciones.

Ejecutar todas las pruebas, incluida la comparación del catálogo completo:

```powershell
$env:RUN_SLOW_TESTS="1"
.\.venv\Scripts\python.exe -m pytest -q -rs
```

SWI-Prolog debe estar instalado para que sus pruebas no se omitan. El resultado de la ejecución de validación se guarda en `docs/validacion.txt`. La verificación visual en navegador debe comprobar selección, navegación, giro, zoom, despiece, persistencia entre modos y consultas Prolog.

Casos para exponer: (1) PC completa dentro del presupuesto; (2) Ryzen 7 7700 con Gigabyte B760M, rechazado por socket; (3) fuente insuficiente para CPU y GPU; (4) PC compatible pero poco adecuada al uso; (5) presupuesto que no permite una configuración completa.

## 10. Instalación, uso y entrega

Se requieren Python 3.12, las dependencias de `requirements.txt`, SWI-Prolog de 64 bits y un navegador con WebGL para 3D. El modo experto funciona sin WebGL. `requirements-dev.txt` incorpora las herramientas de prueba visual y regeneración del informe.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
winget install --id SWI-Prolog.SWI-Prolog --exact
.\.venv\Scripts\python.exe app.py
```

Abrir la URL local indicada. Para regenerar el informe: `python scripts/generate_report.py`. El HTML incluye los gráficos y puede imprimirse como PDF desde el navegador sin conexión. Para la defensa se propone: problema (1 min), arquitectura y Prolog (3 min), demo (3 min), modelos y complejidad (4 min), validación y límites (2 min).

## 11. Limitaciones y evolución

Los precios y scores son orientativos, la compatibilidad es parcial (no cubre BIOS, todos los conectores ni todas las tolerancias físicas), el catálogo se comparte entre sesiones y no tiene autenticación. El bot entiende intenciones limitadas. La escena aproxima atributos como formato, longitud o cantidad de módulos; no certifica encastres. El prototipo está orientado a una demostración local. La búsqueda y la interpretación de reglas se duplican entre Python y Prolog y requieren mantener pruebas de paridad.

Evolución propuesta: calibrar perfiles, ampliar reglas, agregar trazas de inferencia explicadas, historial/exportación de configuraciones y ampliar el catálogo con fuentes verificadas.

## 12. Fuentes

- Consigna local: `AlgLog_Final_2023.pdf`, Trabajo final, Departamento de Informática UCA.
- SWI-Prolog: https://www.swi-prolog.org/pldoc/doc_for?object=manual
- PySwip: https://pyswip.readthedocs.io/
- Gradio: https://www.gradio.app/docs
- Three.js: https://threejs.org/manual/ y licencia MIT en `web/vendor/THREE-LICENSE.txt`.
- Elaine Rich, *Automata, Computability and Complexity*: https://www.cs.utexas.edu/~ear/cs341/automatabook/AutomataTheoryBook.pdf
- Código y pruebas del repositorio; resultados experimentales regenerados por este script.

## Apéndice: función de transición para Σ = {a,b}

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
