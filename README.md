# Sistema Experto para Configuracion de PCs

Primera iteracion funcional del TP de Logica y Algoritmia. La app permite seleccionar componentes de PC, validar compatibilidad, explicar incompatibilidades, evaluar presupuesto, recomendar una configuracion y probar modelos teoricos minimos.

## Funcionalidades

- Configurador libre de CPU, motherboard, RAM, GPU, storage, fuente, gabinete y cooler.
- Interfaz guiada paso a paso con progreso visual, tarjetas de estado y diagnostico lateral.
- Filtros dinamicos para ocultar opciones incompatibles con lo ya seleccionado.
- Validacion explicada: socket, DDR, storage, gabinete, fuente, cooler y conectores de GPU.
- Adecuacion por tipo de uso: gaming, estudio, trabajo, edicion, CAD, simulacion, programacion y uso general.
- Recomendacion automatica de build dentro del presupuesto.
- Asistente simple por intenciones: faltantes, presupuesto, compatibilidad, siguiente paso y adecuacion.
- Editor de componentes sobre `data/components.json`.
- Simulacion del automata del proceso y de una Maquina de Turing real (cinta, cabezal y funcion de transicion explicita) que decide L = {w#w}.
- Experimento basico de complejidad contando combinaciones y tiempos.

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

## Prolog opcional

```powershell
.\.venv\Scripts\python -m src.prolog_bridge
```

Ese comando genera `prolog/generated_facts.pl` desde el JSON. Si SWI-Prolog esta instalado, tambien prueba una consulta con PySwip.

## Estructura

```text
app.py                    Interfaz Gradio
data/components.json      Dataset inicial editable
prolog/knowledge_base.pl  Reglas Prolog base
prolog/generated_facts.pl Hechos generados desde JSON
src/expert_engine.py      Motor experto funcional
src/prolog_bridge.py      Exportacion e integracion opcional PySwip
src/formal_models.py      Automata, Turing y experimento
tests/test_engine.py      Casos de prueba iniciales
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
