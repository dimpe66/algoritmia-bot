# Sistema Experto para Configuracion de PCs

Primera iteracion funcional del TP de Logica y Algoritmia. La app permite seleccionar componentes de PC, validar compatibilidad, explicar incompatibilidades, evaluar presupuesto, recomendar una configuracion y probar modelos teoricos minimos.

## Funcionalidades

- Configurador libre de CPU, motherboard, RAM, GPU, storage, fuente, gabinete y cooler.
- Interfaz guiada paso a paso con progreso visual, tarjetas de estado y diagnostico lateral.
- Filtros dinamicos para ocultar opciones incompatibles con lo ya seleccionado.
- Validacion explicada: socket, DDR, storage, gabinete, fuente, cooler y conectores de GPU.
- Adecuacion por tipo de uso: gaming, estudio, trabajo, edicion, CAD, simulacion, programacion y uso general.
- Recomendacion automatica de build dentro del presupuesto, con busqueda por backtracking y poda (la fuerza bruta queda como referencia para el experimento).
- Asistente simple por intenciones: faltantes, presupuesto, compatibilidad, siguiente paso y adecuacion.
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
src/prolog_bridge.py      Exportacion e integracion opcional PySwip
src/formal_models.py      Automata, Turing y experimento
tests/test_engine.py      Casos de prueba del motor experto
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
