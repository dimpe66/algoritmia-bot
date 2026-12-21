# Estado de la distribución para macOS

Los ZIP de v2.0.3 pasaron 196 pruebas y tres recorridos visuales por arquitectura
en macOS 15.8.3. Esas pruebas ejecutaron `INICIAR.command` como proceso desde
Terminal; **no validaron la apertura desde Finder de una descarga marcada por
macOS**. Hay un bloqueo de apertura reportado en Apple Silicon con Tahoe 26.5.2.

La auditoría posterior descarga el adjunto publicado, comprueba SHA-256, extrae
el ZIP y verifica firmas y la política de macOS. La primera comprobación en
Tahoe confirmó:

- El ZIP coincide con el SHA-256 publicado y se extrae correctamente.
- `INICIAR.command` no está firmado; `spctl` lo rechaza con
  `source=no usable signature`.
- La firma del Python incluido es íntegra, pero `spctl` rechaza su ejecución.
- La app SWI-Prolog conserva su firma y es aceptada como `Notarized Developer ID`.

Esto confirma una limitación de distribución del paquete. No demuestra que la
copia descargada por cada usuario esté íntegra; su hash debe coincidir también.

## Qué hacer con el aviso

Si macOS ofrece una excepción para este archivo en **Configuración del Sistema
→ Privacidad y seguridad → Seguridad**, la opción se llama **Abrir de todos
modos** o **Abrir igualmente**. Apple documenta esta opción para determinados
bloqueos de desarrollador o notarización; puede no estar disponible ante un
aviso de archivo dañado. Si el aviso persiste o no hay esa opción, la apertura
del paquete actual desde Finder queda pendiente de resolver.

La corrección de distribución consiste en entregar una aplicación o instalador
con firma Developer ID y notarización, y probar la descarga desde Finder en un
Mac limpio. Se necesitan el certificado de distribución y las credenciales de
notarización del titular de una cuenta Apple Developer. No deben compartirse
contraseñas, certificados privados ni claves por el chat.

## Reproducir la auditoría

El workflow `.github/workflows/macos-distribution.yml` usa un runner Tahoe y
publica `distribution-audit.json` como artefacto de diagnóstico. Que este job
termine correctamente significa que pudo generar el diagnóstico; la aceptación
de cada archivo está en `policy_assessment.returncode` (0 significa aceptado).

La prueba funcional del paquete y esta auditoría son comprobaciones distintas.

Referencias oficiales:

- [Apple: abrir apps de forma segura](https://support.apple.com/es-lamr/102445).
- [Apple: resolver problemas de Gatekeeper, incluido el bloqueo de herramientas
  al abrirlas desde Finder](https://developer.apple.com/forums/thread/706379).
