# Sistema experto para configurar PCs

Trabajo final de Algorítmica y Lógica Computacional. Ayuda a elegir una PC compatible, evalúa su adecuación al uso y controla el presupuesto. Incluye bot por intenciones, motor Prolog, búsqueda con poda y modelos formales ejecutables.

## Iniciar

Entorno verificado: Windows, Python 3.12, dependencias fijadas en `requirements.txt` y SWI-Prolog 11.0.3 de 64 bits.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
winget install --id SWI-Prolog.SWI-Prolog --exact --silent --accept-package-agreements --accept-source-agreements
.\.venv\Scripts\python.exe app.py
```

Abrir **http://127.0.0.1:7860**. Para detener: Ctrl+C. Si ya existe `.venv`, alcanza con el último comando. El bridge detecta la instalación habitual de SWI-Prolog aunque la terminal tenga el PATH anterior.

Otro puerto: `$env:APP_PORT="7861"` antes de iniciar. Para compartir con un compañero por Live Share, compartir el puerto de la aplicación. También existe `GRADIO_SHARE=1` para solicitar un enlace temporal público de Gradio; no hace falta para usarla localmente.

## Dos modos, una configuración

- **Básico · guiado 3D:** ocho pasos con explicaciones cortas, opciones ordenadas por precio y compatibilidad, avance habilitado al elegir y presupuesto visible. La PC incorpora cada componente con una animación. Permite arrastrar, zoom, despiece, centrar, pausar el giro y encender la iluminación cuando está completa. Los modelos son ilustrativos; cambian según atributos como formato de motherboard, longitud de GPU, cantidad de módulos y tamaño de cooler. No son modelos CAD de fabricantes.
- **Experto · todos los datos:** ocho selectores directos, atributos completos, diagnóstico de compatibilidad, adecuación y presupuesto, navegación por componente y recomendación automática.

Se puede cambiar de modo sin perder selecciones ni reiniciar la escena. El modo experto permite explorar selecciones incompatibles y ver por qué fallan. En el guiado las opciones se filtran por las restricciones relacionadas. El estado de selección es por sesión; el catálogo editable es compartido.

La interfaz usa una paleta oscura unificada, independiente del tema del sistema: fondos carbón, superficies pizarra, texto claro y acentos lima. Los colores semánticos distinguen compatibilidad, advertencias y errores. La paleta y el tema nativo de Gradio se centralizan en `src/theme.py`.

Three.js r160.1 está incluido en `web/vendor`, con su licencia MIT. La demo 3D funciona sin descargar recursos de terceros. Requiere WebGL; si no está disponible se informa y siguen funcionando los selectores y el modo experto. Respeta `prefers-reduced-motion` y pausa el render al ocultarse.

## Prolog y respaldo

Al iniciar, `app.py` conecta PySwip con SWI-Prolog, exporta el JSON a `prolog/generated_facts.pl` y adjunta el bridge al motor. **Las validaciones interactivas consultan las reglas Prolog cuando está disponible.** La búsqueda intensiva usa la implementación Python para evitar el costo de consultas entre lenguajes en cada nodo. La configuración resultante se valida al mostrarse.

Si una consulta de inferencia falla, se activa el respaldo Python y se muestra el error; el indicador de la pestaña Prolog se actualiza periódicamente. El botón **Reconectar motor Prolog** permite recuperarlo. El editor regenera hechos después de guardar o borrar. El bridge serializa las consultas de los hilos de Gradio.

En la pestaña Prolog, botón Consultar o Enter:

```prolog
compatible_cpu_mb('ryzen_7_7700', MB)
compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m')
potencia_requerida('i9_13900k', 'rtx_4090', W)
```

La primera devuelve varias motherboards; la segunda, `false`. Se muestran hasta 100 soluciones para evitar volcar catálogos completos en pantalla. La consola está pensada para uso educativo local con consultas de confianza.

## Búsqueda y teoría

El catálogo tiene 57 componentes: `10 × 10 × 6 × 10 × 5 × 6 × 5 × 5 = 4.500.000` combinaciones. Se elige un componente de cada categoría; si alguna está vacía no se devuelve una PC parcial.

La recomendación maximiza el puntaje ponderado por uso menos 80 por cada criterio de adecuación incumplido. La poda descarta incompatibilidades ya decididas y ramas cuyo costo mínimo posible supera el presupuesto. Presupuesto ≤ 0 significa sin tope. La pestaña teórica compara **cantidad de soluciones y mejor objetivo incluyendo penalizaciones**, sin exigir la misma selección cuando hay empates. Por encima de 400.000 combinaciones no se mide fuerza bruta en la interfaz.

Con ocho categorías fijas y n opciones, la enumeración es O(n⁸), bajo costo acotado de reglas. El experimento no demuestra NP-completitud. El informe explica una generalización con cantidad variable de categorías y compatibilidades arbitrarias, y la distingue del programa implementado.

El autómata modela secuencias del proceso y se simula aparte de la navegación. La MT compara cadenas del lenguaje `{w#w}` con cinta, cabezal y transición explícita. Para un catálogo finito de sockets alcanzaría un autómata finito: la MT es didáctica. Su corte de 10.000 pasos se informa; no es una prueba de rechazo matemático.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Las pruebas Prolog se omiten si SWI-Prolog no está disponible. Para correr **todas**, incluida la comparación a escala completa:

```powershell
$env:RUN_SLOW_TESTS="1"
.\.venv\Scripts\python.exe -m pytest -q -rs
```

La prueba completa puede tardar varios minutos. El registro de la entrega está en `docs/validacion.txt`.

Prueba visual reproducible, con la app iniciada en el puerto 7861:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts/check_ui.py
```

Se puede elegir otra URL con `APP_URL`. Verifica WebGL, selección y navegación, despiece, zoom, escena persistente al cambiar de modo, armado completo, encendido, consultas Prolog con y sin soluciones, móvil y movimiento reducido. Guarda capturas en `.artifacts/`.

## Informe final

- [Informe HTML con gráficos](docs/informe_final.html): autónomo, se abre sin conexión y se puede imprimir.
- [Informe PDF](docs/informe_final.pdf).
- [Fuente Markdown](docs/informe_final.md).
- Diagramas SVG, tabla de transiciones y datos medidos en `docs/`.

Regenerar (requiere dependencias de desarrollo; `--pdf` usa Chromium):

```powershell
.\.venv\Scripts\python.exe scripts/generate_report.py --pdf
```

## Estructura

```text
app.py                       Interfaz Gradio y eventos
src/expert_engine.py         Validación, perfiles, búsqueda y editor
src/prolog_bridge.py         Exportación y consultas SWI-Prolog/PySwip
src/formal_models.py         Autómata, MT y experimento
src/guided_ui.py             Presentación del guiado y estado de la escena
src/theme.py                 Paleta oscura y tema de controles nativos
web/builder.html             Estudio 3D y controles accesibles
web/scene.js                 Geometrías, cámara, animaciones y sincronización
web/vendor/                 Three.js y licencia
data/components.json         Catálogo editable
prolog/knowledge_base.pl     Reglas declarativas
prolog/generated_facts.pl    Hechos derivados del catálogo
tests/                      Pruebas del motor, modelos e integración
scripts/                    Informe reproducible y prueba visual
docs/                       Informe, diagramas, mediciones y validación
```

Los precios y puntajes son orientativos. Las reglas cubren una parte de la compatibilidad real: no certifican BIOS, todos los conectores ni encastres exactos. El bot reconoce un conjunto acotado de intenciones. El prototipo está preparado para una demo local, con un catálogo compartido y sin control de acceso.
