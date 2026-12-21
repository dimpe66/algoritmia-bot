import base64
import argparse
import shutil
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import ssl
import subprocess
import urllib.request
import zipfile

import certifi



def main():
    parser = argparse.ArgumentParser(description='Empaqueta las fuentes y los instaladores oficiales para macOS.')
    parser.add_argument('--version', required=True)
    parser.add_argument('--installer-cache', type=Path)
    parser.add_argument('--validation-url', default='https://github.com/dimpe66/algoritmia-bot/actions/runs/50915641382')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    name = f'algoritmia-bot-{args.version}-macOS-instaladores'
    output = root / 'dist' / name
    output.mkdir(exist_ok=False)
    installers = output / 'instaladores'
    installers.mkdir()
    context = ssl.create_default_context(cafile=certifi.where())
    python_url = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-macos11.pkg'
    swipl_url = 'https://www.swi-prolog.org/download/stable/bin/swipl-11.0.3-1.fat.pkg'
    with urllib.request.urlopen(python_url + '.sigstore', timeout=60, context=context) as response:
        digest = json.load(response)['messageSignature']['messageDigest']
    assert digest['algorithm'] == 'SHA2_256'
    python_sha = base64.b64decode(digest['digest']).hex()

    def download(item):
        url, checksum = item
        destination = installers / url.rsplit('/', 1)[1]
        print('Descargando:', destination.name, flush=True)
        cached = args.installer_cache / destination.name if args.installer_cache else None
        if cached and cached.is_file():
            shutil.copy2(cached, destination)
        else:
            with urllib.request.urlopen(url, timeout=60, context=context) as response, destination.open('wb') as target:
                while block := response.read(1024 * 1024):
                    target.write(block)
        with destination.open('rb') as source:
            assert hashlib.file_digest(source, 'sha256').hexdigest() == checksum, destination.name
        print('SHA-256 correcto:', destination.name, flush=True)
        return {'name': destination.name, 'url': url, 'sha256': checksum}

    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(download, [(python_url, python_sha), (swipl_url, '31cd98e5dca30c55144ef5c986c9ee6b1b6ca7871c52a2f87db6ae35e2bc87cf')]))

    tracked = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
    excluded = {'INICIAR.cmd', 'INICIAR.command', 'launch.py', 'README.md'}
    sources = []
    for entry in filter(None, tracked):
        if entry in excluded or entry.startswith(('.github/', '.claude/')) or entry.startswith('.'):
            continue
        source = root / entry
        if source.is_file():
            destination = output / entry
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
            sources.append(entry)

    instructions = '''CONFIGURADOR DE PC — INICIO PARA MAC

    1. Extraé TODO este ZIP en una carpeta con permiso de escritura.
    2. Abrí la carpeta instaladores e instalá:
       - python-3.12.10-macos11.pkg
       - swipl-11.0.3-1.fat.pkg
       Ambos son instaladores oficiales firmados y notarizados.
    3. Volvé a esta carpeta (donde están app.py e INICIAR_MAC.py).
    4. Clic derecho sobre la carpeta en Finder > Servicios > Nuevo terminal en la carpeta.
    5. En Terminal ejecutá esta línea:

    /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 -I INICIAR_MAC.py

    La primera ejecución necesita internet para instalar las dependencias en
    .venv-macos. Las siguientes reutilizan ese entorno. Se abre el navegador.
    Mantené Terminal abierto mientras usás la aplicación. Ctrl+C la detiene.
    Si Terminal muestra un error, conservá el mensaje para poder diagnosticarlo.

    Este paquete incluye los instaladores oficiales, el inicio alternativo, las
    fuentes, el catálogo, las pruebas, el informe técnico y las licencias de los
    recursos incluidos. No necesita una cuenta Apple Developer del usuario.

    Validación del inicio alternativo en Apple Silicon / Tahoe:
    - Los instaladores fueron aceptados como Notarized Developer ID.
    - Se verificó una consulta real a SWI-Prolog.
    - 196 pruebas aprobadas sin omisiones.
    - Arranque HTTP de la aplicación aprobado.
    https://github.com/dimpe66/algoritmia-bot/actions/runs/50915641382

    Las pruebas anteriores corresponden al mismo código de la aplicación y al
    inicio INICIAR_MAC.py. Este ZIP vuelve a empaquetarlos con los instaladores;
    se comprueban los hashes de los instaladores y la integridad del ZIP.

    Instaladores originales:
    https://www.python.org/downloads/release/python-31210/
    https://www.swi-prolog.org/download/stable?show=all
    '''
    (output / 'LEEME-PRIMERO.txt').write_text(instructions.replace('https://github.com/dimpe66/algoritmia-bot/actions/runs/50915641382', args.validation_url), encoding='utf-8')
    (output / 'README.md').write_text('# Configurador de PC para Mac\n\nLeé **LEEME-PRIMERO.txt** para instalar e iniciar.\n\nIncluye los instaladores oficiales en `instaladores/`. La primera ejecución requiere internet para las dependencias.\n', encoding='utf-8')
    (output / 'INSTALADORES-SHA256SUMS.txt').write_text(''.join(f"{item['sha256']}  instaladores/{item['name']}\n" for item in records), encoding='utf-8')
    manifest = {'version': args.version, 'distribution': 'macOS con instaladores oficiales',
                'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                'functional_validation': args.validation_url,
                'installers': records}
    (output / 'VERSION.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    archive = output.parent / (name + '.zip')
    assert not archive.exists()
    with zipfile.ZipFile(archive, 'w') as package:
        for path in sorted(output.rglob('*')):
            if path.is_file():
                compression = zipfile.ZIP_STORED if path.suffix == '.pkg' else zipfile.ZIP_DEFLATED
                package.write(path, path.relative_to(output.parent), compress_type=compression)
    with zipfile.ZipFile(archive) as package:
        assert package.testzip() is None
        paths = package.namelist()
        assert not any('/runtime/' in path or path.endswith(('.command', '.cmd')) for path in paths)
        for entry in sources:
            assert package.read(name + '/' + entry) == (root / entry).read_bytes(), entry
        for item in records:
            assert hashlib.sha256(package.read(name + '/instaladores/' + item['name'])).hexdigest() == item['sha256']
    with archive.open('rb') as source:
        checksum = hashlib.file_digest(source, 'sha256').hexdigest()
    checksum_path = archive.with_name(archive.name + '.sha256')
    checksum_path.write_text(f'{checksum}  {archive.name}\n', encoding='utf-8')
    print('ZIP listo y verificado:', archive, archive.stat().st_size, flush=True)
    print('SHA-256:', checksum, flush=True)


if __name__ == '__main__':
    main()
