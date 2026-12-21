#!/bin/bash
cd -- "$(dirname -- "$0")" || exit 1
if [ ! -x "runtime/python/bin/python3" ]; then
    echo "Falta el runtime de macOS. Extraé todo el ZIP macOS-portable antes de iniciar."
    read -r -p "Presioná Enter para cerrar. "
    exit 1
fi
"runtime/python/bin/python3" -I -X utf8 "launch.py"
result=$?
if [ "$result" -ne 0 ]; then
    echo "La aplicación terminó con un error. Revisá el mensaje anterior."
    read -r -p "Presioná Enter para cerrar. "
fi
exit "$result"
