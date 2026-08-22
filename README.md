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
- Simulacion de automata del proceso y maquina de Turing para comparar sockets.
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

La primera iteracion deja reglas Prolog y exportacion de hechos desde JSON, pero la app usa un motor Python equivalente para que la demo funcione aunque la maquina no tenga SWI-Prolog instalado.
