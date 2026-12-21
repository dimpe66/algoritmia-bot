# Sistema experto para configurar PCs

Para usar la entrega sin instalar Python ni Prolog, descargá **algoritmia-bot-v2.0.3-Windows-portable.zip** desde [Releases](https://github.com/dimpe66/algoritmia-bot/releases/latest). Extraé todo el ZIP en una carpeta con permiso de escritura y abrí **INICIAR.cmd**. Se abre el navegador automáticamente; mantené la consola abierta y usá Ctrl+C para detener la app. Requiere Windows de 64 bits y un navegador moderno. El paquete incluye Python, SWI-Prolog, dependencias, fuentes e informe; el configurador funciona sin conexión. Los archivos automáticos «Source code» de GitHub requieren instalar las dependencias indicadas abajo.

Para preparar otro paquete desde Windows, con las dependencias instaladas: `python scripts/build_portable.py --version v2.0.3`. El script copia las fuentes versionadas, descarga Python embebido de python.org, resuelve las dependencias desde el entorno instalado y copia SWI-Prolog desde `C:\Program Files\swipl` (configurable con `--swipl`). El destino en `dist/` debe ser nuevo. Después de probarlo, comprimí la carpeta completa; `VERSION.json` registra el commit y las versiones incluidas.

Para **macOS**, el release también admite paquetes separados para **Apple Silicon (`arm64`, M1 y posteriores)** e **Intel (`x86_64`)**. Extraé todo el ZIP correspondiente y abrí **INICIAR.command**; se abre el navegador y Terminal debe permanecer abierto. Incluyen Python y SWI-Prolog, sin requerir Homebrew. El flujo de publicación prueba ambos paquetes en macOS 15 antes de adjuntarlos; las versiones anteriores del sistema no están verificadas. El lanzador del proyecto no tiene firma Developer ID ni notarización: si macOS bloquea su apertura, revisá Ajustes del Sistema → Privacidad y seguridad y autorizá sólo si confiás en esta descarga.

La compilación reproducible está en `.github/workflows/macos.yml`. En un Mac: `python3 scripts/build_macos.py --version v2.0.3`, comprimí con `ditto -c -k --keepParent --norsrc dist/algoritmia-bot-v2.0.3-macOS-arm64-portable dist/algoritmia-bot-v2.0.3-macOS-arm64-portable.zip` (cambiá `arm64` por `x86_64` para Intel) y ejecutá `python3 scripts/test_macos_package.py dist/algoritmia-bot-v2.0.3-macOS-arm64-portable.zip` con las dependencias de desarrollo y Chromium instalados. `VERSION.json` y los archivos `validacion-macOS-*.json` registran el commit, el sistema probado y las versiones incluidas; `MACOS-SHA256SUMS.txt` verifica esos ZIPs por separado del paquete Windows.

Trabajo final de Algoritmia y Lógica Computacional. Ayuda a elegir una PC compatible, evalúa su adecuación al uso y controla el presupuesto. Incluye asistencia gráfica paso a paso, motor Prolog, búsqueda con poda y modelos formales ejecutables.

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

En el modo experto, los selectores y el diagnóstico avisan si el presupuesto restante no alcanza para completar la PC o si alguna categoría queda sin opciones compatibles. El costo mínimo indicado es una cota inferior basada en las piezas compatibles más económicas de cada categoría pendiente; las advertencias permiten seguir explorando las selecciones.

El panel de contexto permite elegir el uso en un diálogo con actividades e iconos de programas de ejemplo, y definir el rango en **USD**. Las tarjetas del modo básico destacan el precio y explican la adecuación al perfil. Los indicadores distinguen rendimiento orientativo, capacidad, expansión y margen eléctrico/térmico; no son benchmarks ni una garantía sobre un programa concreto. Las referencias de los perfiles están en [perfiles de uso](docs/perfiles_de_uso.md).

El mínimo debe ser menor o igual al máximo cuando este es positivo; **máximo 0** conserva el modo sin tope. Un rango inválido se marca en ambos campos y bloquea el armado automático y la generación del resumen, conservando las piezas elegidas. La validación se aplica también en el servidor y al generar el PDF.

Si se supera el máximo, se ofrecen reemplazos más económicos y compatibles con la selección actual, indicando ahorro y posibles pérdidas de adecuación. Solo se aplican al elegirlos. El armado automático abre una confirmación en ambos modos; cancelar o no encontrar una solución conserva las elecciones previas.

Al completar los ocho pasos, **Revisar mi PC** abre el resumen del armado con precios, total, compatibilidad y advertencias. Desde ahí se descarga un PDF de esa selección, con atributos y diagnóstico. El reporte es una instantánea: posteriores cambios no sobrescriben el PDF anterior. Se genera con ReportLab, sin requerir un navegador instalado en el servidor.

La asistencia está integrada en el configurador: opciones compatibles, explicaciones de cada pieza, diagnóstico y recomendaciones de ahorro. Prolog y Teoría funcional siguen disponibles.

El encabezado del panel guiado muestra la categoría actual y ocho puntos conectados para navegar libremente entre etapas; las categorías con una pieza elegida se marcan como completas. **Quitar la pieza** aparece en la categoría seleccionada. **Cambiar Intel / AMD** se ofrece únicamente en CPU cuando hay componentes elegidos; requiere confirmar un reinicio completo de las ocho piezas y vuelve a CPU con costo cero. Así tampoco quedan restricciones heredadas del gabinete, almacenamiento, GPU o fuente. **Reiniciar armado** está dentro de «Opciones del armado», al pie del panel guiado, y entre las acciones del modo experto. Ambas acciones requieren confirmación; cancelar conserva la selección. El perfil y los límites de presupuesto se mantienen.

La cobertura del catálogo se verifica con `python scripts/check_catalog.py`: cada uno de los 57 componentes, incluidos los 10 CPUs, debe tener al menos un armado completo compatible. Se comprueba también con SWI-Prolog y se guarda un armado testigo por pieza en [cobertura del catálogo](docs/catalog_coverage.json). Esta comprobación no impone presupuesto ni exige adecuación a un uso particular; los costos de los testigos no se presentan como mínimos.

Three.js r160.1 está incluido en `web/vendor`, con su licencia MIT. La demo 3D funciona sin descargar recursos de terceros. Requiere WebGL; si no está disponible se informa y siguen funcionando los selectores y el modo experto. Respeta `prefers-reduced-motion` y pausa el render al ocultarse.

La vista incluye **Expandir/Contraer**, giro, zoom y centrado. El encendido alterna LEDs, iluminación interior y giro de los ventiladores; apagada, la PC mantiene apagadas las luces y detiene los ventiladores. Los controles usan SVG. Al pulsar una pieza se abre una tarjeta con su modelo; **Abrir selección** navega a esa categoría sin cambiar los componentes. La tarjeta se cierra al pulsar fuera, usar su botón de cierre o presionar Escape.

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

La simulación de Turing incluye una **cinta 3D** con el mismo tema oscuro del configurador. Reproduce las escrituras y los desplazamientos reales, muestra estado y transición, y permite pausar, avanzar o retroceder, cambiar velocidad y elegir cualquier paso de la línea de tiempo. La traza textual queda disponible en un desplegable. Ambas vistas provienen de una única ejecución en Python; la escena no vuelve a implementar las reglas. Las celdas se reutilizan para mostrar una ventana de la cinta, incluso con ejecuciones largas. Respeta movimiento reducido y conserva el canvas entre simulaciones.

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
.\.venv\Scripts\python.exe scripts/check_turing_ui.py
.\.venv\Scripts\python.exe scripts/check_scene_ux.py
```

Se puede elegir otra URL con `APP_URL`. Verifica WebGL, selección y navegación, despiece, zoom, escena persistente al cambiar de modo, armado completo, encendido, consultas Prolog con y sin soluciones, móvil y movimiento reducido. Guarda capturas en `.artifacts/`.

## Informe final

- [Informe HTML con gráficos](docs/informe_final.html): autónomo, se abre sin conexión y se puede imprimir.
- [Informe PDF](docs/informe_final.pdf).
- [Fuente Markdown](docs/informe_final.md).
- Diagramas SVG, tabla de transiciones y datos medidos en `docs/`.

Regenerar con evidencia actual (requiere dependencias de desarrollo, SWI-Prolog y la app en ejecución; `--pdf` usa Chromium):

```powershell
$env:RUN_SLOW_TESTS="1"
.\.venv\Scripts\python.exe -m pytest -q -rs --junitxml=docs/resultados_pruebas.xml
.\.venv\Scripts\python.exe scripts/check_catalog.py
.\.venv\Scripts\python.exe scripts/capture_report.py
.\.venv\Scripts\python.exe scripts/generate_report.py --pdf
```

El informe técnico contiene portada institucional, Times New Roman, índice paginado, desarrollo, figuras, conclusión, referencias y anexos de reproducibilidad. Los integrantes y el año de cursada se mantienen en `docs/report_metadata.json` (Facundo Nahuel Alonso y Bautista D’Imperio; cursada 2025). El índice se comprueba contra las páginas reales del PDF. El generador consulta SWI-Prolog en un archivo de hechos temporal y regenera las mediciones; exige una suite completa sin fallos ni omisiones. El HTML incorpora el logo y las capturas y se abre sin conexión.

Las capturas de la aplicación y el logo de la portada se conservan en `docs/assets/`. `scripts/capture_report.py` actualiza las figuras a través de la interfaz y registra sus parámetros en `docs/capturas_informe.json`; usa el puerto 7860 por defecto y permite cambiar la URL mediante `APP_URL`. Los módulos `scripts/report_content.py`, `scripts/report_template.py` y `scripts/report_figures.py` separan contenido, maquetación y diagramas. `docs/verificacion_informe.json` resume el entorno y los resultados actuales, y `docs/indice_paginas.json` conserva la paginación verificada. El informe no incorpora el historial de trabajo de `docs/validacion.txt` ni notas para la defensa.

## Estructura

```text
app.py                       Interfaz Gradio y eventos
src/expert_engine.py         Validación, perfiles, búsqueda y editor
src/prolog_bridge.py         Exportación y consultas SWI-Prolog/PySwip
src/formal_models.py         Autómata, MT y experimento
src/turing_ui.py             Ejecución estructurada y puente a la cinta 3D
src/guided_ui.py             Presentación del guiado y estado de la escena
src/theme.py                 Paleta oscura y tema de controles nativos
src/building_ux.py           Perfiles, tarjetas y sugerencias de ahorro
src/build_report.py          Resumen y PDF de una configuración concreta
web/builder.html             Estudio 3D y controles accesibles
web/turing.html              Vista y controles de la máquina de Turing
web/turing_scene.js          Animación de cinta, cabezal y reproducción
web/scene.js                 Geometrías, cámara, animaciones y sincronización
web/vendor/                 Three.js y licencia
web/building.css             Estilos de tarjetas, diálogos y selectores
web/icons/                   Iconos locales de programas y licencia
data/components.json         Catálogo editable
prolog/knowledge_base.pl     Reglas declarativas
prolog/generated_facts.pl    Hechos derivados del catálogo
tests/                      Pruebas del motor, modelos e integración
scripts/                    Informe reproducible y prueba visual
docs/                       Informe, diagramas, mediciones y validación
```

Los precios y puntajes son orientativos. Las reglas cubren una parte de la compatibilidad real: no certifican BIOS, todos los conectores ni encastres exactos. El prototipo está preparado para una demo local, con un catálogo compartido y sin control de acceso.
