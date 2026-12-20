@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist "runtime\python\python.exe" (
    echo Falta el runtime portable. Descargá el ZIP Windows-portable desde Releases.
    echo El ZIP Source code contiene solamente las fuentes.
    pause
    exit /b 1
)
"runtime\python\python.exe" -X utf8 "launch.py"
if errorlevel 1 (
    echo.
    echo La aplicación terminó con un error. Revisá el mensaje anterior.
    pause
    exit /b 1
)
