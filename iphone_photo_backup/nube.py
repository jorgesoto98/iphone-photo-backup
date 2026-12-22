"""
Upload folders from a disk to OneDrive with rclone, straight to the cloud.

Subir carpetas de un disco a OneDrive con rclone, directo a la nube: nada se guarda en la
Mac. rclone sube, compara cada archivo con su huella en OneDrive y, si se corta, al volver
a correr solo manda lo que falta.
"""

import json
import os
import shutil
import subprocess
import sys
import time

# Hidden files (.DS_Store, ._x, .Spotlight-V100, .Trashes…) and «Por borrar» stay on the disk.
POR_BORRAR = 'Por borrar'
EXCLUIR = ['--exclude', '.*', '--exclude', '.*/**', '--exclude', f'{POR_BORRAR}/**']
COMUNES = ['--use-json-log', '--stats', '1s', '--stats-log-level', 'NOTICE', '--log-level', 'NOTICE']

_cache_remoto = (0.0, None)


def rclone_bin():
    incluido = os.path.join(getattr(sys, '_MEIPASS', ''), 'rclone')      # the downloadable app brings its own
    if getattr(sys, 'frozen', False) and os.path.exists(incluido):
        return incluido
    return shutil.which('rclone') or next(
        (p for p in ('/opt/homebrew/bin/rclone', '/usr/local/bin/rclone') if os.path.exists(p)), None)


def remoto(fresco=False):
    """Name of the rclone remote for a personal OneDrive account, or None. Cached 30 s."""
    global _cache_remoto
    if not fresco and time.time() - _cache_remoto[0] < 30:
        return _cache_remoto[1]
    nombre = None
    rc = rclone_bin()
    if rc:
        try:
            out = subprocess.run([rc, 'config', 'dump'], capture_output=True, text=True, timeout=10).stdout
            remotos = json.loads(out or '{}')
            nombre = next((k for k, v in remotos.items()
                           if v.get('type') == 'onedrive' and v.get('drive_type') == 'personal'), None)
        except (OSError, ValueError, subprocess.SubprocessError):
            nombre = None
    _cache_remoto = (time.time(), nombre)
    return nombre


def conectar():
    """Start the Microsoft sign-in (rclone opens the browser). Returns the process."""
    rc = rclone_bin()
    return subprocess.Popen([rc, 'config', 'create', 'onedrive', 'onedrive', 'config_type=onedrive'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def no_subible(ruta):
    """Why a folder can't go to the cloud (its files only work on the disk), or None."""
    nombre = os.path.basename(ruta)
    if 'Time Machine' in nombre or nombre.endswith(('.backupbundle', '.sparsebundle')):
        return 'solo funciona en el disco'
    if os.path.isdir(os.path.join(ruta, 'Backups.backupdb')):
        return 'solo funciona en el disco'
    return None


def subcarpetas(ruta):
    """Visible folders directly inside `ruta`, sorted by name."""
    try:
        with os.scandir(ruta) as it:
            nombres = [e.name for e in it if e.is_dir(follow_symlinks=False) and not e.name.startswith('.')]
    except OSError:
        return []
    return sorted(nombres, key=str.casefold)


def medir(ruta, sigue=lambda: True):
    """(bytes, files) under `ruta`, hidden files left out like the upload does."""
    total = archivos = 0
    pila = [ruta]
    while pila and sigue():
        actual = pila.pop()
        try:
            with os.scandir(actual) as it:
                for e in it:
                    if e.name.startswith('.') or e.name == POR_BORRAR:
                        continue
                    try:
                        if e.is_dir(follow_symlinks=False):
                            pila.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            total += e.stat(follow_symlinks=False).st_size
                            archivos += 1
                    except OSError:
                        pass
        except OSError:
            pass
    return total, archivos


def en_nube(rem, rel):
    """(bytes, files) already in OneDrive at `rel`; (0, 0) when the folder isn't there."""
    rc = rclone_bin()
    try:
        out = subprocess.run([rc, 'size', f'{rem}:{rel}', '--json'] + EXCLUIR,
                             capture_output=True, text=True, timeout=600)
        if out.returncode != 0:
            return 0, 0
        info = json.loads(out.stdout)
        return int(info.get('bytes') or 0), int(info.get('count') or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def copiar(origen, rem, rel):
    """rclone copy of one folder; its stderr is JSON lines with stats every second."""
    rc = rclone_bin()
    return subprocess.Popen(
        [rc, 'copy', origen, f'{rem}:{rel}', '--check-first', '--transfers', '4', '--checkers', '8',
         '--retries', '10', '--low-level-retries', '20'] + EXCLUIR + COMUNES,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, bufsize=1)


def verificar(origen, rem, rel, combinado):
    """rclone check one way: every file on the disk against its hash in OneDrive."""
    rc = rclone_bin()
    return subprocess.Popen(
        [rc, 'check', origen, f'{rem}:{rel}', '--one-way', '--combined', combinado,
         '--checkers', '8'] + EXCLUIR + COMUNES,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, bufsize=1)


def lineas(proc):
    """Parsed JSON log lines from a running rclone process."""
    for linea in proc.stderr:
        linea = linea.strip()
        if not linea.startswith('{'):
            continue
        try:
            yield json.loads(linea)
        except ValueError:
            continue
