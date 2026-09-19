# Sistema Experto para Configuracion de PCs

Primera iteracion funcional del TP de Logica y Algoritmia. La app permite seleccionar componentes de PC, validar compatibilidad, explicar incompatibilidades, evaluar presupuesto, recomendar una configuracion y probar modelos teoricos minimos.

## Funcionalidades

- Configurador libre de CPU, motherboard, RAM, GPU, storage, fuente, gabinete y cooler.
- Interfaz guiada paso a paso con progreso visual, tarjetas de estado y diagnostico lateral.
- Filtros dinamicos para ocultar opciones incompatibles con lo ya seleccionado.
- Validacion explicada: el motivo de cada incompatibilidad lo deduce Prolog (`por_que_incompatible/4`), no esta escrito en el codigo.
- Adecuacion por tipo de uso (gaming, estudio, trabajo, edicion, CAD, simulacion, programacion, uso general), con las reglas en Prolog y los umbrales como hechos generados.
- Recomendacion automatica de build dentro del presupuesto, con busqueda por backtracking y poda (la fuerza bruta queda como referencia para el experimento).
- Asistente por intenciones, sin modelo de lenguaje: normaliza el texto, puntua once intenciones y gana la de mayor puntaje, extrae de que componente y de que uso habla la pregunta, y traduce eso en consultas al motor experto.
- Editor de componentes sobre `data/components.json` (57 componentes, con incompatibilidades deliberadas: 4 sockets, DDR4/DDR5, ATX/mATX/ITX, fuentes ATX/SFX).
- Simulacion del automata del proceso y de una Maquina de Turing real (cinta, cabezal y funcion de transicion explicita) que decide L = {w#w}.
- Experimento de complejidad que mide el mismo problema con y sin poda, y verifica que las dos estrategias encuentran las mismas configuraciones validas.

## Ejecutar

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Gradio mostrara una URL local, normalmente:

```text
http://127.0.0.1:7860
```

## Pruebas

```powershell
.\.venv\Scripts\python -m pytest -q
```

Las pruebas de `tests/test_prolog_parity.py` requieren SWI-Prolog; si no esta instalado
aparecen como `skipped` en lugar de fallar.

La comparacion poda vs fuerza bruta a escala completa (~20 s) esta salteada por defecto:

```powershell
$env:RUN_SLOW_TESTS=1; .\.venv\Scripts\python -m pytest tests/test_search.py
```

## Prolog opcional

```powershell
.\.venv\Scripts\python -m src.prolog_bridge
```

Ese comando genera `prolog/generated_facts.pl` desde el JSON. Si SWI-Prolog esta instalado, tambien prueba una consulta con PySwip.

## El asistente

La consigna pide un sistema experto **que use un bot**, asi que el asistente no es un
extra. No usa modelo de lenguaje: para un dominio chico y cerrado, un reconocedor de
intenciones alcanza y ademas es deterministico y testeable.

Cada pregunta pasa por el mismo pipeline:

```text
"¿por que esta RAM no es compatible?"
        ↓  normalizar        "por que esta ram no es compatible"
        ↓  intencion         se puntuan las once y gana la mejor
        ↓  entidades         {"categoria": "ram"}
        ↓  Prolog            compatible_mb_ram('msi_b650', 'kingston_16_ddr4')
        ↓  redactar          la respuesta, citando la consulta que la respalda
```

Puntuar todas las intenciones en vez de cortar en la primera coincidencia es lo que
hace que "cual es la mejor placa de video que me entra en el **presupuesto**?" responda
una recomendacion y no el estado del presupuesto. Extraer entidades es lo que hace que
"¿sirve para **edicion de video**?" se evalue contra ese uso y no contra el del
desplegable.

**El multiplicador son las entidades, no las intenciones.** El bot reconoce categoria,
uso, atributo, componente concreto (por nombre, entre los 57 del catalogo) y umbrales
numericos. Con eso, catorce intenciones cubren cientos de preguntas distintas sin
escribir un handler por cada una.

Y no responde con plantillas: **genera la consulta Prolog** a partir del esquema de los
hechos y la ejecuta.

```text
"que socket usa el Ryzen 9 7900X?"
  ?- cpu('ryzen_9_7900x', _, _, Valor, _, _, _, _, _).      → Valor = AM5

"coolers de menos de 100 mm"
  ?- cooler(Id, _, _, _, _, Valor), Valor =< 100.           → 2 soluciones

"por que esta RAM no es compatible?"
  ?- por_que_incompatible(mb_ram('msi_b650', 'kingston_16_ddr4'), A, R, D).
                                                            → tipo_de_ram, DDR4, DDR5
```

Ese ultimo es el punto importante: **el motivo no esta escrito en ningun lado**. Sale de
negar la condicion que decide la compatibilidad, en `prolog/knowledge_base.pl`. Por
backtracking puede devolver varios a la vez: un cooler puede fallar por socket y por
disipacion al mismo tiempo.

La casilla *Mostrar como interpreto la pregunta* deja ver las etapas en vivo: sirve para
la demo y para la seccion del informe sobre el chatbot.

## Busqueda y complejidad

El espacio de configuraciones es el producto cartesiano de las ocho categorias:
10 x 10 x 6 x 10 x 5 x 6 x 5 x 5 = **4.500.000 combinaciones**.

Enumerarlas todas tarda ~95 s. La busqueda con poda (`ExpertEngine.search_configurations`)
recorre las categorias en orden de dependencia y descarta una rama entera apenas la
seleccion parcial viola una regla o no entra en el presupuesto: explora ~152.000 nodos
y tarda ~2,5 s. Encuentra exactamente el mismo optimo, y eso esta testeado.

La pestana **Teoria funcional** mide las dos estrategias lado a lado:

```text
por_categoria  combinaciones  validas  nodos_con_poda  ms_con_poda  ms_sin_poda  ahorro
            2            256       16              52         0.40         4.11     10x
            3          6.561      378             651         5.97        93.30     16x
            4         65.536    7.296          10.036        96.36       933.13     10x
            5        390.625   30.600          44.775       414.84     5.696.30     14x
```

## Estructura

```text
app.py                    Interfaz Gradio
data/components.json      Dataset inicial editable
prolog/knowledge_base.pl  Reglas Prolog base
prolog/generated_facts.pl Hechos generados desde JSON
src/expert_engine.py      Motor experto funcional
src/chatbot.py            Asistente: intenciones, entidades y respuestas
src/prolog_bridge.py      Exportacion e integracion opcional PySwip
src/formal_models.py      Automata, Turing y experimento
tests/test_engine.py      Casos de prueba del motor experto
tests/test_chatbot.py     Intenciones, entidades y respuestas del asistente
tests/test_crud.py        Validacion del catalogo editable
tests/test_search.py      Poda vs fuerza bruta, y cobertura del dataset
tests/test_formal_models.py  Automata y Maquina de Turing
tests/test_prolog_parity.py  Equivalencia entre el motor Python y Prolog
```

## Nota sobre Prolog

`prolog/knowledge_base.pl` es la fuente de verdad conceptual del sistema experto. La app
incluye ademas un motor Python en `src/expert_engine.py` para que la demo corra en
maquinas sin SWI-Prolog instalado.

Que los dos digan lo mismo no es una promesa: se verifica en `tests/test_prolog_parity.py`,
que compara los veredictos de ambos motores sobre una muestra de configuraciones completas
y sobre la formula de potencia requerida. Esas pruebas se saltean solas si SWI-Prolog o
PySwip no estan disponibles, asi que conviene correrlas al menos una vez en Colab.

Pendiente: que `app.py` consulte a Prolog cuando esta disponible, en lugar de usar siempre
el motor Python.
