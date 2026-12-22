#!/usr/bin/env python3
"""
iPhone Photo Backup / Respaldo de Fotos iPhone
- Single AFC connection, files streamed in chunks (large videos are safe)
- Keeps the iPhone's DCIM subfolders, so repeated names never collide
- A file counts as backed up only if the same name AND size already exist
- Each copy is written to a temp file, checked against the iPhone size and then moved in place
- Destination can be an external disk or a cloud folder (OneDrive, Dropbox, Google Drive...)
"""

import concurrent.futures
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from . import __version__
from . import fototeca
from . import reporte

# ============================================
# LANGUAGE DETECTION / DETECCIÓN DE IDIOMA
# ============================================

def get_language():
    """Detect system language / Detectar idioma del sistema.

    Terminal variables first; if they are unset or generic (C, POSIX), the macOS locale.
    """
    for var in ['LC_ALL', 'LC_MESSAGES', 'LANG', 'LANGUAGE']:
        lang = os.environ.get(var, '')
        if lang and not lang.startswith(('C', 'POSIX')):
            return "es" if lang.startswith("es") else "en"
    try:
        out = subprocess.run(['defaults', 'read', '-g', 'AppleLocale'],
                             capture_output=True, text=True, timeout=5).stdout
        return "es" if out.strip().startswith("es") else "en"
    except Exception:
        return "en"

LANG = get_language()

MESSAGES = {
    "header_title": {
        "en": "   iPHONE PHOTO BACKUP",
        "es": "   RESPALDO DE FOTOS iPHONE"
    },
    "searching_iphone": {
        "en": "Searching for iPhone...",
        "es": "Buscando iPhone..."
    },
    "iphone_detected": {
        "en": "iPhone detected: {}",
        "es": "iPhone detectado: {}"
    },
    "iphone_not_found": {
        "en": "No iPhone found connected",
        "es": "No se encontró ningún iPhone conectado"
    },
    "iphone_instructions": {
        "en": [
            "Make sure that:",
            "1. iPhone is connected via USB",
            "2. iPhone is unlocked",
            "3. You selected 'Trust' on the iPhone"
        ],
        "es": [
            "Asegúrate de que:",
            "1. El iPhone está conectado por USB",
            "2. El iPhone está desbloqueado",
            "3. Has seleccionado 'Confiar' en el iPhone"
        ]
    },
    "iphone_connect_error": {
        "en": "Error connecting to iPhone: {}",
        "es": "Error conectando al iPhone: {}"
    },
    "searching_disks": {
        "en": "Searching for destinations (external disks and cloud folders)...",
        "es": "Buscando destinos (discos externos y carpetas de la nube)..."
    },
    "disk_not_found": {
        "en": "No external disk or cloud folder found",
        "es": "No se encontró ningún disco externo ni carpeta de la nube"
    },
    "select_disk": {
        "en": "Select destination:",
        "es": "Selecciona el destino:"
    },
    "cloud_free": {
        "en": "cloud · {:.1f} GB free on this Mac",
        "es": "nube · {:.1f} GB libres en esta Mac"
    },
    "disk_free": {
        "en": "{:.1f} GB free / {:.1f} GB total",
        "es": "{:.1f} GB libres / {:.1f} GB en total"
    },
    "invalid_selection": {
        "en": "Invalid selection",
        "es": "Selección inválida"
    },
    "select_folder_option": {
        "en": "Select destination folder:",
        "es": "Selecciona carpeta destino:"
    },
    "create_new_folder": {
        "en": "Create new folder",
        "es": "Crear carpeta nueva"
    },
    "enter_folder_name": {
        "en": "Enter folder name: ",
        "es": "Ingresa el nombre de la carpeta: "
    },
    "select_this_folder": {
        "en": "Select THIS folder",
        "es": "Seleccionar ESTA carpeta"
    },
    "go_back": {
        "en": "Go back",
        "es": "Volver atrás"
    },
    "current_path": {
        "en": "Current path:",
        "es": "Ruta actual:"
    },
    "subfolders": {
        "en": "Subfolders:",
        "es": "Subcarpetas:"
    },
    "no_subfolders": {
        "en": "No subfolders",
        "es": "Sin subcarpetas"
    },
    "origin": {
        "en": "Origin:",
        "es": "Origen:"
    },
    "destination": {
        "en": "Destination:",
        "es": "Destino:"
    },
    "continue_backup": {
        "en": "Continue with backup? [Y/n]: ",
        "es": "¿Continuar con el respaldo? [S/n]: "
    },
    "operation_cancelled": {
        "en": "Operation cancelled.",
        "es": "Operación cancelada."
    },
    "step1_indexing": {
        "en": "Step 1/6: Indexing existing files in {}...",
        "es": "Paso 1/6: Indexando archivos existentes en {}..."
    },
    "found_files_ssd": {
        "en": "Found {} media files at the destination",
        "es": "Se encontraron {} archivos multimedia en el destino"
    },
    "connecting_iphone": {
        "en": "Connecting to iPhone...",
        "es": "Conectando al iPhone..."
    },
    "step2_listing": {
        "en": "Step 3/6: Listing iPhone files...",
        "es": "Paso 3/6: Listando archivos del iPhone..."
    },
    "found_files_iphone": {
        "en": "Found {} files on iPhone ({})",
        "es": "Se encontraron {} archivos en el iPhone ({})"
    },
    "listing_errors": {
        "en": "{} files or folders on the iPhone could not be read. The list may be incomplete.",
        "es": "No se pudieron leer {} archivos o carpetas del iPhone. La lista puede estar incompleta."
    },
    "continue_anyway": {
        "en": "Continue anyway? [Y/n]: ",
        "es": "¿Continuar de todos modos? [S/n]: "
    },
    "no_files_iphone": {
        "en": "No files found on iPhone",
        "es": "No se encontraron archivos en el iPhone"
    },
    "unlock_reminder": {
        "en": "Make sure iPhone is unlocked",
        "es": "Asegúrate de que el iPhone esté desbloqueado"
    },
    "iphone_locked": {
        "en": "iPhone is locked. Please unlock it.",
        "es": "El iPhone está bloqueado. Desbloquéalo."
    },
    "press_enter_retry": {
        "en": "Press ENTER to retry...",
        "es": "Presiona ENTER para reintentar..."
    },
    "step3_comparing": {
        "en": "Step 4/6: Comparing files...",
        "es": "Paso 4/6: Comparando archivos..."
    },
    "new_files_to_copy": {
        "en": "New files to copy:           {} ({})",
        "es": "Archivos nuevos a copiar:           {} ({})"
    },
    "incomplete_to_replace": {
        "en": "Incomplete files to replace: {}",
        "es": "Archivos incompletos a reemplazar:  {}"
    },
    "renamed_note": {
        "en": "(Of which {} share a name with a different file and get a _2, _3... suffix)",
        "es": "(De los cuales {} se llaman igual que otro archivo distinto y llevan sufijo _2, _3...)"
    },
    "already_exist": {
        "en": "Already backed up (same name and size): {}",
        "es": "Ya respaldados (mismo nombre y tamaño): {}"
    },
    "discarded_skipped": {
        "en": "Skipped (discarded while sorting):   {}",
        "es": "Omitidos (descartados al clasificar): {}",
    },
    "all_backed_up": {
        "en": "No new files to copy. Everything is backed up.",
        "es": "No hay archivos nuevos que copiar. Todo está respaldado."
    },
    "space_warning_cloud": {
        "en": "This Mac has {} free and the backup needs {}. It will pause when space runs low so you can free it.",
        "es": "Esta Mac tiene {} libres y el respaldo necesita {}. Se pausará cuando falte espacio para que lo liberes."
    },
    "space_warning_disk": {
        "en": "The disk has {} free and the backup needs {}. Copying will stop when it fills up.",
        "es": "El disco tiene {} libres y el respaldo necesita {}. La copia se detendrá cuando se llene."
    },
    "confirm_copy": {
        "en": "Copy {} files? [Y/n]: ",
        "es": "¿Copiar {} archivos? [S/n]: "
    },
    "step4_copying": {
        "en": "Step 5/6: Copying files...",
        "es": "Paso 5/6: Copiando archivos..."
    },
    "copying": {
        "en": "Copying",
        "es": "Copiando"
    },
    "low_space_cloud": {
        "en": [
            "Paused: only {} free on this Mac.",
            "1. Wait until the cloud app finishes uploading (check the icons in Finder).",
            "2. In Finder, right-click the destination folder → \"Free Up Space\".",
        ],
        "es": [
            "Pausa: solo quedan {} libres en esta Mac.",
            "1. Espera a que la app de la nube termine de subir (revisa los íconos en Finder).",
            "2. En Finder, clic derecho en la carpeta destino → «Liberar espacio».",
        ]
    },
    "low_space_disk": {
        "en": "The disk is full ({} free). Copying stops here.",
        "es": "El disco se llenó ({} libres). La copia se detiene aquí."
    },
    "press_enter_continue": {
        "en": "Press ENTER to continue (or type q to stop)... ",
        "es": "Presiona ENTER para continuar (o escribe q para detener)... "
    },
    "reconnecting": {
        "en": "Connection lost, reconnecting to iPhone...",
        "es": "Se perdió la conexión, reconectando al iPhone..."
    },
    "summary": {
        "en": "SUMMARY",
        "es": "RESUMEN"
    },
    "files_on_iphone": {
        "en": "Files on iPhone:",
        "es": "Archivos en iPhone:"
    },
    "new_files_copied": {
        "en": "New files copied:",
        "es": "Archivos nuevos copiados:"
    },
    "files_replaced": {
        "en": "Files replaced:",
        "es": "Archivos reemplazados:"
    },
    "pending_files": {
        "en": "Not copied yet:",
        "es": "Pendientes de copiar:"
    },
    "errors": {
        "en": "Errors:",
        "es": "Errores:"
    },
    "error_log": {
        "en": "List of files with errors: {}",
        "es": "Lista de archivos con error: {}"
    },
    "run_again": {
        "en": "Run ibackup again to copy what is missing; it skips what is already backed up.",
        "es": "Corre ibackup otra vez para copiar lo que falta; salta lo que ya está respaldado."
    },
    "backup_complete": {
        "en": "Backup completed",
        "es": "Respaldo completado"
    },
    "backup_incomplete": {
        "en": "Backup incomplete",
        "es": "Respaldo incompleto"
    },
    "step_library": {
        "en": "Step 2/6: Reading the iPhone Photos library...",
        "es": "Paso 2/6: Leyendo la fototeca del iPhone..."
    },
    "library_summary": {
        "en": "{} photos and {} videos · {} in Recently Deleted · {} screenshots · {} edited",
        "es": "{} fotos y {} videos · {} en Eliminados · {} capturas de pantalla · {} editadas"
    },
    "library_failed": {
        "en": "Could not read the Photos library. Files will be sorted by file date and Recently Deleted will be copied too.",
        "es": "No se pudo leer la fototeca. Se acomodará por fecha del archivo y se copiará también lo que está en Eliminados."
    },
    "separate_screenshots": {
        "en": "Put screenshots in their own folder? [Y/n]: ",
        "es": "¿Poner las capturas de pantalla en su propia carpeta? [S/n]: "
    },
    "looking_edits": {
        "en": "Looking for edited versions...",
        "es": "Buscando versiones editadas..."
    },
    "trashed_skipped": {
        "en": "Skipped (in Recently Deleted):   {} ({})",
        "es": "Omitidos (están en Eliminados):    {} ({})"
    },
    "edits_found": {
        "en": "Edited versions:                 {}",
        "es": "Versiones editadas:                 {}"
    },
    "unmatched_files": {
        "en": "Files not found in the library (sorted by file date): {}",
        "es": "Archivos que no están en la fototeca (se acomodan por fecha del archivo): {}"
    },
    "step_report": {
        "en": "Step 6/6: Free-up-space report...",
        "es": "Paso 6/6: Reporte para liberar espacio..."
    },
    "report_verified": {
        "en": "Backed up and verified: {} items ({}). You can free that from the iPhone.",
        "es": "Respaldados y verificados: {} elementos ({}). Eso es lo que puedes liberar del iPhone."
    },
    "report_biggest": {
        "en": "Biggest ones:",
        "es": "Los más pesados:"
    },
    "report_pending": {
        "en": "{} items ({}) are not backed up yet and are left out of the report.",
        "es": "{} elementos ({}) aún no están respaldados y quedan fuera del reporte."
    },
    "report_saved": {
        "en": "Report: {}",
        "es": "Reporte: {}"
    },

}

def msg(key, *args):
    """Get message in current language / Obtener mensaje en idioma actual"""
    text = MESSAGES.get(key, {}).get(LANG, key)
    if args and isinstance(text, str):
        return text.format(*args)
    return text

# Colors / Colores
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
BLUE = '\033[0;34m'
RED = '\033[0;31m'
CYAN = '\033[0;36m'
NC = '\033[0m'

MEDIA_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.heic', '.heif', '.dng', '.webp', '.gif',
    '.mov', '.mp4', '.m4v', '.aae',
}

CHUNK_SIZE = 8 * 1024 * 1024          # 8 MiB per AFC read
COPY_WORKERS = 3                      # AFC connections copying at the same time
PART_SUFFIX = '.ibackup-part'
CLOUD_ROOT = Path.home() / "Library" / "CloudStorage"
CLOUD_SPACE_MARGIN = 15 * 1024**3     # keep 15 GB free on the Mac when the destination is a cloud folder
DISK_SPACE_MARGIN = 200 * 1024**2     # 200 MB on an external disk
STATE_DIR = '_respaldo'                # manifest and reports, inside the destination folder
DISCARD_DIR = "Por borrar"          # what the person let go while sorting; not a backup
MANIFEST_NAME = 'manifiesto.jsonl'

# Same month folders as iorganize ("2024/03-Mar"), so every folder on the disk matches
MONTH_FOLDERS = {
    'es': ['01-Ene', '02-Feb', '03-Mar', '04-Abr', '05-May', '06-Jun',
           '07-Jul', '08-Ago', '09-Sep', '10-Oct', '11-Nov', '12-Dic'],
    'en': ['01-Jan', '02-Feb', '03-Mar', '04-Apr', '05-May', '06-Jun',
           '07-Jul', '08-Aug', '09-Sep', '10-Oct', '11-Nov', '12-Dec'],
}
SCREENSHOTS_FOLDER = {'es': 'Capturas de pantalla', 'en': 'Screenshots'}[LANG]
NO_DATE_FOLDER = {'es': 'Sin fecha', 'en': 'No date'}[LANG]
EDIT_SUFFIX = {'es': '_editada', 'en': '_edited'}[LANG]
VIDEO_EXTENSIONS = {'.mov', '.mp4', '.m4v'}


def human_size(num_bytes):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(num_bytes) < 1024 or unit == 'TB':
            return f"{num_bytes:.1f} {unit}" if unit != 'B' else f"{num_bytes} B"
        num_bytes /= 1024


def free_bytes(path):
    stat = os.statvfs(path)
    return stat.f_bavail * stat.f_frsize


def ask_confirm(prompt_key, *args):
    """User-friendly confirmation: Enter=Yes, only 'n'=No, retry on invalid"""
    prompt_text = msg(prompt_key, *args) if args else msg(prompt_key)

    while True:
        response = input(prompt_text).strip().lower()
        if response == '' or response in ['y', 's', 'yes', 'si', 'sí']:
            return True
        elif response in ['n', 'no']:
            return False
        else:
            hint = "(ENTER=Sí, n=No)" if LANG == 'es' else "(ENTER=Yes, n=No)"
            print(f"{YELLOW}   {hint}{NC}")


def print_header():
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}{msg('header_title')}{NC}")
    print(f"{CYAN}   IS del Norte - isdelnorte.com · v{__version__}{NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print()


def keep_mac_awake():
    """Prevent idle sleep while this process runs (macOS caffeinate)."""
    try:
        subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def detect_destinations():
    """External disks in /Volumes plus cloud folders in ~/Library/CloudStorage.

    Returns a list of (path, kind) where kind is 'disk' or 'cloud'.
    """
    ignore = ["Macintosh HD", "Recovery", "Preboot", "VM", "Update", "com.apple"]
    found = []

    for vol in sorted(Path("/Volumes").iterdir()):
        try:
            if not vol.is_dir() or vol.is_symlink():
                continue
        except OSError:
            continue
        name = vol.name
        if "iPhone" in name or "iPad" in name:
            continue
        if any(ign in name for ign in ignore):
            continue
        if os.access(vol, os.W_OK):
            found.append((str(vol), 'disk'))

    if CLOUD_ROOT.is_dir():
        for folder in sorted(CLOUD_ROOT.iterdir()):
            if folder.is_dir() and not folder.name.startswith('.') and os.access(folder, os.W_OK):
                found.append((str(folder), 'cloud'))

    return found


def select_disk(destinations):
    """Interactive destination selection / Selección interactiva de destino"""
    print(f"{CYAN}{msg('select_disk')}{NC}")
    print()
    for i, (path, kind) in enumerate(destinations, 1):
        try:
            stat = os.statvfs(path)
            total_gb = (stat.f_blocks * stat.f_frsize) / (1024**3)
            free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
            detail = msg('cloud_free', free_gb) if kind == 'cloud' else msg('disk_free', free_gb, total_gb)
            print(f"   {i}. {path} ({detail})")
        except OSError:
            print(f"   {i}. {path}")
    print()

    while True:
        try:
            sel = input(f"   [{LANG == 'es' and 'Selecciona' or 'Select'} 1-{len(destinations)}]: ")
            idx = int(sel) - 1
            if 0 <= idx < len(destinations):
                return destinations[idx]
        except ValueError:
            pass
        print(f"{RED}   {msg('invalid_selection')}{NC}")


def select_folder(root_path):
    """Interactive folder selection with navigation / Selección interactiva con navegación"""
    current_path = root_path

    while True:
        print()
        print(f"{CYAN}{msg('select_folder_option')}{NC}")
        print()

        relative_path = current_path.replace(root_path, "") or "/"
        print(f"   {msg('current_path')} {BLUE}{relative_path}{NC}")
        print()

        options = []
        option_num = 1

        print(f"   {option_num}. {GREEN}✓ {msg('select_this_folder')}{NC}")
        options.append(('select', current_path))
        option_num += 1

        print(f"   {option_num}. {GREEN}+ {msg('create_new_folder')}{NC}")
        options.append(('create', None))
        option_num += 1

        if current_path != root_path:
            print(f"   {option_num}. {YELLOW}← {msg('go_back')}{NC}")
            options.append(('back', None))
            option_num += 1

        subfolders = []
        try:
            for item in sorted(Path(current_path).iterdir()):
                if item.is_dir() and not item.name.startswith('.'):
                    subfolders.append(item)
        except OSError:
            pass

        if subfolders:
            print()
            print(f"   {msg('subfolders')}")
            for folder in subfolders:
                try:
                    items = list(folder.iterdir())
                    count = len(items)
                    has_subfolders = any(i.is_dir() for i in items if not i.name.startswith('.'))
                    subfolder_indicator = " 📁" if has_subfolders else ""
                    print(f"   {option_num}. {folder.name}/ ({count} items){subfolder_indicator}")
                except OSError:
                    print(f"   {option_num}. {folder.name}/")
                options.append(('navigate', str(folder)))
                option_num += 1
        else:
            print()
            print(f"   {YELLOW}({msg('no_subfolders')}){NC}")

        print()
        max_option = len(options)

        while True:
            try:
                sel = input(f"   [{LANG == 'es' and 'Selecciona' or 'Select'} 1-{max_option}]: ")
                idx = int(sel) - 1

                if 0 <= idx < len(options):
                    action, value = options[idx]

                    if action == 'select':
                        return value
                    elif action == 'create':
                        print()
                        folder_name = input(f"   {msg('enter_folder_name')}").strip()
                        if folder_name and '/' not in folder_name:
                            return os.path.join(current_path, folder_name)
                        print(f"{RED}   {msg('invalid_selection')}{NC}")
                        continue
                    elif action == 'back':
                        current_path = str(Path(current_path).parent)
                        break
                    elif action == 'navigate':
                        current_path = value
                        break
            except ValueError:
                pass
            print(f"{RED}   {msg('invalid_selection')}{NC}")


def index_destination(root_path):
    """Index media files under root_path: (name_lowercase, size) -> path.

    In a cloud folder, files that are online-only still report their real size,
    so a second run recognizes them without downloading anything.
    """
    print(f"{BLUE}{msg('step1_indexing', root_path)}{NC}")

    index = {}
    for root, dirs, filenames in os.walk(root_path):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != DISCARD_DIR]
        for file in filenames:
            if file.endswith(PART_SUFFIX):
                continue
            if Path(file).suffix.lower() in MEDIA_EXTENSIONS:
                path = os.path.join(root, file)
                try:
                    index.setdefault((file.lower(), os.stat(path).st_size), path)
                except OSError:
                    pass

    print(f"   {msg('found_files_ssd', f'{GREEN}{len(index)}{NC}')}")
    print()
    return index


def read_library(afc, serial):
    """Download and read the Photos database. Returns {asset_key: Asset} or None."""
    print(f"{BLUE}{msg('step_library')}{NC}")
    cache_dir = str(Path.home() / "Library" / "Caches" / "ibackup" / serial)
    assets = None
    db_path = fototeca.download_db(afc, cache_dir)
    if db_path:
        try:
            assets = fototeca.load_assets(db_path)
        except Exception:
            assets = None
        finally:
            for name in fototeca.DB_FILES:
                try:
                    os.remove(os.path.join(cache_dir, name))
                except OSError:
                    pass

    if not assets:
        print(f"   {YELLOW}⚠️ {msg('library_failed')}{NC}")
        print()
        return None

    values = list(assets.values())
    print("   " + msg('library_summary',
                       sum(1 for a in values if not a.is_video),
                       sum(1 for a in values if a.is_video),
                       sum(1 for a in values if a.trashed),
                       sum(1 for a in values if a.screenshot and not a.trashed),
                       sum(1 for a in values if a.edited and not a.trashed)))
    print()
    return assets


def list_iphone(afc):
    """List all media files under /DCIM.

    Returns (files, errors) where files is a list of
    (iphone_path, subfolder, name, size, mtime) and errors the paths that could not be read.
    """
    print(f"{BLUE}{msg('step2_listing')}{NC}")

    files = []
    errors = []

    def list_recursive(path, subfolder):
        try:
            items = afc.listdir(path)
        except Exception:
            errors.append(path)
            return
        for item in items:
            if item in ('.', '..'):
                continue
            item_path = f"{path}/{item}"
            try:
                info = afc.stat(item_path)
            except Exception:
                errors.append(item_path)
                continue
            if info.get('st_ifmt') == 'S_IFDIR':
                if not item.startswith('.'):
                    list_recursive(item_path, f"{subfolder}/{item}" if subfolder else item)
            elif Path(item).suffix.lower() in MEDIA_EXTENSIONS:
                files.append((item_path, subfolder, item, int(info.get('st_size', 0)), info.get('st_mtime')))

    list_recursive('/DCIM', '')

    total = sum(f[3] for f in files)
    print(f"   {msg('found_files_iphone', f'{GREEN}{len(files)}{NC}', human_size(total))}")
    if errors:
        print(f"   {YELLOW}⚠️ {msg('listing_errors', len(errors))}{NC}")
    print()
    return files, errors


def to_timestamp(mtime):
    if mtime is None:
        return None
    try:
        return mtime.timestamp() if hasattr(mtime, 'timestamp') else float(mtime)
    except (TypeError, ValueError):
        return None


def date_folder(date, screenshot):
    """'2024/03-Mar', or under 'Capturas de pantalla/' for screenshots."""
    if date is None:
        parts = [NO_DATE_FOLDER]
    else:
        parts = [str(date.year), MONTH_FOLDERS[LANG][date.month - 1]]
    if screenshot:
        parts.insert(0, SCREENSHOTS_FOLDER)
    return os.path.join(*parts)


def build_items(afc, iphone_files, assets, separate_screenshots):
    """Turn the DCIM listing (plus edited renders) into copy items.

    Item: dict(src, size, name, reldir, ts, asset). Files of assets in Recently Deleted are left out.
    Files the library does not know are still copied, sorted by their file date.
    """
    items = []
    trashed = [0, 0]
    unmatched = 0
    with_files = {}

    for iphone_path, subfolder, name, size, mtime in iphone_files:
        asset = None
        if assets is not None:
            asset = assets.get(fototeca.asset_key(f"DCIM/{subfolder}", name))
            if asset is None:
                unmatched += 1
        if asset is not None and asset.trashed:
            trashed[0] += 1
            trashed[1] += size
            continue

        file_ts = to_timestamp(mtime)
        if asset is not None and asset.date is not None:
            date = asset.date
        else:
            date = datetime.fromtimestamp(file_ts) if file_ts else None
        screenshot = bool(asset and asset.screenshot and separate_screenshots)
        reldir = date_folder(date, screenshot)
        ts = date.timestamp() if date else None

        item = dict(src=iphone_path, size=size, name=name, reldir=reldir, ts=ts, asset=asset)
        items.append(item)
        if asset is not None:
            asset.files.append(item)
            with_files[id(asset)] = asset

    edits = 0
    edited_assets = [a for a in with_files.values() if a.edited]
    if edited_assets:
        print(f"   {msg('looking_edits')}", end="", flush=True)
        for asset in edited_assets:
            first = asset.files[0]
            for path, out_name, size in fototeca.list_edits(afc, asset, EDIT_SUFFIX):
                item = dict(src=path, size=size, name=out_name, reldir=first['reldir'],
                            ts=first['ts'], asset=asset)
                items.append(item)
                asset.files.append(item)
                edits += 1
        print("\r" + " " * 50 + "\r", end="")

    if trashed[0]:
        print(f"   {msg('trashed_skipped', trashed[0], human_size(trashed[1]))}")
    if edits:
        print(f"   {msg('edits_found', edits)}")
    if unmatched:
        print(f"   {YELLOW}{msg('unmatched_files', unmatched)}{NC}")
    if trashed[0] or edits or unmatched:
        print()
    return items


# ---------- Manifest: what this destination already holds ----------

def item_key(item):
    return f"{item['src']}|{item['size']}"


def load_manifest(destination):
    path = os.path.join(destination, STATE_DIR, MANIFEST_NAME)
    records = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    records[rec['key']] = rec
                except (ValueError, KeyError):
                    continue
    return records


def open_manifest(destination):
    folder = os.path.join(destination, STATE_DIR)
    os.makedirs(folder, exist_ok=True)
    return open(os.path.join(folder, MANIFEST_NAME), 'a', encoding='utf-8')


def record(fh, item, destination):
    asset = item.get('asset')
    fh.write(json.dumps({
        'key': item_key(item),
        'src': item['src'],
        'size': item['size'],
        'path': os.path.relpath(item['path'], destination),
        'uuid': asset.uuid if asset else None,
        'at': datetime.now().isoformat(timespec='seconds'),
    }, ensure_ascii=False) + "\n")
    fh.flush()


def has_size(path, size):
    try:
        return os.stat(path).st_size == size
    except OSError:
        return False


def unique_target(target, taken):
    """IMG_1234.HEIC → IMG_1234_2.HEIC, _3... until the name is free."""
    stem, ext = os.path.splitext(target)
    n = 2
    candidate = f"{stem}_{n}{ext}"
    while os.path.exists(candidate) or candidate in taken:
        n += 1
        candidate = f"{stem}_{n}{ext}"
    return candidate


def plan_copies(items, index, manifest, destination, manifest_fh):
    """Decide what to copy and where.

    - The manifest says the person discarded it while sorting → skip.
    - The manifest says it was copied and the file is still there with that size → skip.
    - Same name and same size anywhere in the destination → skip (and remember where).
    - The target path holds a smaller file → incomplete copy, replace it.
    - The target path holds a different file → copy under a new name (_2, _3...).
    """
    print(f"{BLUE}{msg('step3_comparing')}{NC}")

    to_copy = []
    existing = 0
    renamed = 0
    discarded = 0
    taken = set()

    for item in items:
        rec = manifest.get(item_key(item))
        if rec and rec.get('descartada'):
            item['discarded'] = True
            discarded += 1
            continue
        if rec:
            path = os.path.join(destination, rec['path'])
            if has_size(path, item['size']):
                item['path'] = path
                existing += 1
                continue

        found = index.get((item['name'].lower(), item['size']))
        if found:
            item['path'] = found
            record(manifest_fh, item, destination)
            existing += 1
            continue

        target = os.path.join(destination, item['reldir'], item['name'])
        item['kind'] = 'new'
        if os.path.exists(target) or target in taken:
            current_size = os.path.getsize(target) if os.path.exists(target) else None
            if current_size is not None and current_size < item['size'] and target not in taken:
                item['kind'] = 'replace'
            else:
                target = unique_target(target, taken)
                renamed += 1

        taken.add(target)
        item['target'] = target
        to_copy.append(item)

    new_count = sum(1 for c in to_copy if c['kind'] == 'new')
    replace_count = len(to_copy) - new_count
    total = sum(c['size'] for c in to_copy)

    print(f"   {msg('new_files_to_copy', f'{GREEN}{new_count}{NC}', human_size(total))}")
    if renamed:
        print(f"   {msg('renamed_note', renamed)}")
    print(f"   {msg('incomplete_to_replace', f'{YELLOW}{replace_count}{NC}')}")
    print(f"   {msg('already_exist', existing)}")
    if discarded:
        print(f"   {msg('discarded_skipped', discarded)}")
    print()

    return to_copy


# ---------- Copy ----------

def copy_one(afc, iphone_path, target, size, ts, tmp_dir=None):
    """Stream one file to a temp file, check its size, then move it in place.

    tmp_dir: where the temp file lives. For cloud folders it is outside the synced
    folder (same volume), so the cloud app never sees a half-written file.
    """
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = os.path.join(tmp_dir or os.path.dirname(target),
                       f".{os.path.basename(target)}.{threading.get_ident()}{PART_SUFFIX}")

    try:
        handle = afc.fopen(iphone_path)
        try:
            with open(tmp, 'wb') as out:
                remaining = size
                while remaining > 0:
                    chunk = afc.fread(handle, min(CHUNK_SIZE, remaining))
                    if not chunk:
                        break
                    out.write(chunk)
                    remaining -= len(chunk)
        finally:
            try:
                afc.fclose(handle)
            except Exception:
                pass

        written = os.path.getsize(tmp)
        if written != size:
            raise IOError(f"size mismatch: iPhone {size} bytes, copied {written} bytes")

        if ts is not None:
            os.utime(tmp, (ts, ts))

        os.replace(tmp, target)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def wait_for_space(destination, needed, is_cloud, on_low_space=None):
    """Return True when there is room for `needed` bytes, False if the user stops.

    on_low_space(free_bytes, is_cloud) -> bool replaces the terminal prompt (the window app
    uses it): True checks the space again, False stops.
    """
    margin = CLOUD_SPACE_MARGIN if is_cloud else DISK_SPACE_MARGIN
    while free_bytes(destination) < needed + margin:
        if on_low_space is not None:
            if not on_low_space(free_bytes(destination), is_cloud):
                return False
            continue
        free = human_size(free_bytes(destination))
        print()
        if not is_cloud:
            print(f"{RED}❌ {msg('low_space_disk', free)}{NC}")
            return False
        lines = msg('low_space_cloud')
        print(f"{YELLOW}⏸  {lines[0].format(free)}{NC}")
        for line in lines[1:]:
            print(f"   {line}")
        answer = input(f"{CYAN}   {msg('press_enter_continue')}{NC}").strip().lower()
        if answer == 'q':
            return False
    return True


def connect_afc(serial, quiet=False, on_locked=None):
    """Open lockdown + AFC, waiting for the user to unlock the iPhone if needed.

    on_locked() replaces the terminal prompt: it returns once the user may have unlocked
    the phone, or raises to give up.
    """
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.afc import AfcService

    while True:
        if not quiet:
            print(f"{CYAN}{msg('connecting_iphone')}{NC}")
        try:
            lockdown = create_using_usbmux(serial=serial)
            return AfcService(lockdown=lockdown)
        except Exception as e:
            error_str = f"{type(e).__name__} {e}"
            if 'PasswordRequired' in error_str or 'PasswordProtected' in error_str:
                if on_locked is not None:
                    on_locked()
                    continue
                print(f"{YELLOW}🔒 {msg('iphone_locked')}{NC}")
                input(f"{CYAN}   {msg('press_enter_retry')}{NC}")
                print()
            else:
                raise


def copy_files(afc, serial, to_copy, destination, is_cloud, manifest_fh, workers=None,
               on_progress=None, stop=None, on_locked=None, on_low_space=None):
    """Copy every planned item over several AFC connections at once.

    The iPhone's USB 2.0 link tops out near 40 MB/s, but one connection copying one
    file at a time leaves it idle between files (open, stat, close round trips).
    Several connections keep it busy. Returns (copied_new, copied_replaced, errors, pending, afc).

    The window app passes on_progress(stats, item) after each file, and stop, an Event that
    ends the run cleanly (files in flight finish, the rest stays pending for the next run).
    """
    workers = workers or COPY_WORKERS
    total = len(to_copy)
    tmp_dir = None
    if is_cloud:
        tmp_dir = str(Path.home() / "Library" / "Caches" / "ibackup")
        os.makedirs(tmp_dir, exist_ok=True)

    lock = threading.Lock()
    local = threading.local()
    spare = [afc]                 # the connection we already have goes to the first worker
    stop = stop or threading.Event()
    stats = {'new': 0, 'replaced': 0, 'done': 0, 'bytes': 0, 'errors': 0}
    errors = []
    started = time.time()

    def get_afc():
        if getattr(local, 'afc', None) is None:
            with lock:
                local.afc = spare.pop() if spare else None
            if local.afc is None:
                local.afc = connect_afc(serial, quiet=True, on_locked=on_locked)
        return local.afc

    def work(item):
        if stop.is_set():
            return
        target = item['target']
        for attempt in (1, 2):
            try:
                copy_one(get_afc(), item['src'], target, item['size'], item['ts'], tmp_dir)
                item['path'] = target
                with lock:
                    record(manifest_fh, item, destination)
                    stats['new' if item['kind'] == 'new' else 'replaced'] += 1
                    stats['done'] += 1
                    stats['bytes'] += item['size']
                    elapsed = max(time.time() - started, 0.001)
                    speed = stats['bytes'] / elapsed / 1024**2
                    name = os.path.relpath(target, destination)
                    print(f"\r{CYAN}[{stats['done']}/{total}]{NC} {name[-42:]:42} "
                          f"{human_size(item['size']):>10} · {speed:4.1f} MB/s", end="", flush=True)
                    if on_progress is not None:
                        on_progress(dict(stats), item)
                return
            except Exception as e:
                if stop.is_set():
                    return
                if attempt == 1:
                    with lock:
                        print()
                        print(f"{YELLOW}   {msg('reconnecting')}{NC}")
                    try:
                        local.afc = connect_afc(serial, quiet=True, on_locked=on_locked)
                    except Exception:
                        local.afc = None
                else:
                    with lock:
                        errors.append((item['src'], target, f"{type(e).__name__}: {e}"))
                        stats['done'] += 1
                        stats['errors'] += 1
                        if on_progress is not None:
                            on_progress(dict(stats), None)

    pending = 0
    in_flight = {}                # future -> size
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
    try:
        for i, item in enumerate(to_copy):
            if stop.is_set():
                pending = total - i
                break
            while len(in_flight) >= workers * 2:
                done, _ = concurrent.futures.wait(in_flight, return_when=concurrent.futures.FIRST_COMPLETED)
                for f in done:
                    in_flight.pop(f)
            if not wait_for_space(destination, item['size'] + sum(in_flight.values()), is_cloud, on_low_space):
                pending = total - i
                break
            in_flight[pool.submit(work, item)] = item['size']
        concurrent.futures.wait(in_flight)
    except KeyboardInterrupt:
        stop.set()
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    if stop.is_set():
        pending = total - stats['done']

    print()
    return stats['new'], stats['replaced'], errors, pending, afc


def write_error_log(errors, listing_errors):
    log_dir = Path.home() / "Library" / "Logs" / "ibackup"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"errores-{datetime.now():%Y%m%d-%H%M%S}.txt"
    with open(log_path, 'w', encoding='utf-8') as f:
        for path in listing_errors:
            f.write(f"LISTADO\t{path}\n")
        for iphone_path, target, err in errors:
            f.write(f"COPIA\t{iphone_path}\t{target}\t{err}\n")
    return log_path


# ---------- Report ----------

def verify_items(items, destination):
    """Group items by photo and keep the ones whose every file is at the destination with
    the right size. Returns (verified rows, pending_count, pending_bytes)."""
    groups = {}
    for item in items:
        key = id(item['asset']) if item['asset'] is not None else item['src']
        groups.setdefault(key, []).append(item)

    verified, pending_count, pending_bytes = [], 0, 0
    for group in groups.values():
        group = [i for i in group if not i.get('discarded')]
        if not group:
            continue
        size = sum(i['size'] for i in group)
        ok = all(i.get('path') and has_size(i['path'], i['size']) for i in group)
        if not ok:
            pending_count += 1
            pending_bytes += size
            continue
        asset = group[0]['asset']
        first = group[0]
        verified.append({
            'name': asset.filename if asset else first['name'],
            'date': asset.date if asset and asset.date else (datetime.fromtimestamp(first['ts']) if first['ts'] else None),
            'is_video': asset.is_video if asset else Path(first['name']).suffix.lower() in VIDEO_EXTENSIONS,
            'duration': asset.duration if asset else 0,
            'size': size,
            'folder': os.path.relpath(os.path.dirname(first['path']), destination),
        })
    return verified, pending_count, pending_bytes


def make_report(items, destination, iphone_name, open_report=True):
    """Write the free-up-space report with every verified photo. Returns the report path."""
    print(f"{BLUE}{msg('step_report')}{NC}")
    verified, pending_count, pending_bytes = verify_items(items, destination)

    total = sum(r['size'] for r in verified)
    print(f"   {GREEN}{msg('report_verified', len(verified), human_size(total))}{NC}")
    if pending_count:
        print(f"   {YELLOW}{msg('report_pending', pending_count, human_size(pending_bytes))}{NC}")
    biggest = sorted(verified, key=lambda r: r['size'], reverse=True)[:5]
    if biggest:
        print(f"   {msg('report_biggest')}")
        for r in biggest:
            print(f"     {r['name']:16} {reporte.fmt_date(r['date']):12} {human_size(r['size']):>10}")

    folder = os.path.join(destination, STATE_DIR)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"reporte-{datetime.now():%Y%m%d-%H%M}.html")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(reporte.build_report(verified, pending_count, pending_bytes, iphone_name, destination))
    print(f"   {msg('report_saved', path)}")
    print()
    if open_report:
        try:
            subprocess.Popen(['open', path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    return path


def show_help():
    help_text = f"""
{BLUE}══════════════════════════════════════════════{NC}
{BLUE}   RESPALDO DE FOTOS iPHONE / iPHONE PHOTO BACKUP{NC}
{CYAN}   IS del Norte - isdelnorte.com{NC}
{BLUE}══════════════════════════════════════════════{NC}

{CYAN}Uso / Usage:{NC}
   ibackup [opciones]

{CYAN}Opciones / Options:{NC}
   {GREEN}-h, --help{NC}       Muestra esta ayuda
                     Show this help message

   {GREEN}-V, --version{NC}    Muestra la versión
                     Show version

{CYAN}Requisitos / Requirements:{NC}
   • iPhone conectado por USB, desbloqueado y con "Confiar" aceptado
   • Disco externo o carpeta de la nube (OneDrive, Dropbox, Google Drive)

{CYAN}Cómo funciona / How it works:{NC}
   • Lee la fototeca del iPhone para saber la fecha real de cada foto
   • Acomoda en Año/Mes; las capturas de pantalla pueden ir aparte
   • Omite lo que está en «Eliminados» y copia también las versiones editadas
   • Ya respaldado = mismo nombre y mismo tamaño en el destino
   • Cada archivo se verifica por tamaño antes de darlo por copiado
   • En la nube, se pausa si falta espacio en la Mac para que lo liberes
   • Si se corta, vuelve a correrlo: solo copia lo que falta
   • Al final abre un reporte con lo que ya puedes borrar del iPhone

{BLUE}══════════════════════════════════════════════{NC}
"""
    print(help_text)


def main():
    """Main entry point for the CLI"""
    if '-h' in sys.argv or '--help' in sys.argv:
        show_help()
        return 0

    if '-V' in sys.argv or '--version' in sys.argv:
        print(f"ibackup {__version__}")
        return 0

    print_header()

    print(f"{CYAN}🔍 {msg('searching_iphone')}{NC}")
    try:
        from pymobiledevice3.usbmux import list_devices
        from pymobiledevice3.lockdown import create_using_usbmux
    except ImportError:
        print(f"{RED}❌ pymobiledevice3 not installed{NC}")
        print("   Run: pip install pymobiledevice3")
        return 1

    try:
        devices = list_devices()
        if not devices:
            print(f"{RED}❌ {msg('iphone_not_found')}{NC}")
            print()
            for instruction in msg('iphone_instructions'):
                print(f"   {instruction}")
            return 1
        serial = devices[0].serial
        iphone_name = create_using_usbmux(serial=serial).display_name
        print(f"{GREEN}✓ {msg('iphone_detected', iphone_name)}{NC}")
        print()
    except Exception as e:
        print(f"{RED}❌ {msg('iphone_connect_error', e)}{NC}")
        return 1

    print(f"{CYAN}🔍 {msg('searching_disks')}{NC}")
    destinations = detect_destinations()
    if not destinations:
        print(f"{RED}❌ {msg('disk_not_found')}{NC}")
        return 1

    root, kind = select_disk(destinations)
    is_cloud = kind == 'cloud'
    print(f"{GREEN}✓ {root}{NC}")

    destination = select_folder(root)
    os.makedirs(destination, exist_ok=True)

    print()
    print(f"{BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{NC}")
    print(f"{CYAN}📱 {msg('origin')}{NC}  {iphone_name}")
    print(f"{CYAN}💾 {msg('destination')}{NC} {destination}")
    print(f"{BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{NC}")
    print()

    if not ask_confirm('continue_backup'):
        print(msg('operation_cancelled'))
        return 0

    print()
    keep_mac_awake()

    index = index_destination(root)

    try:
        afc = connect_afc(serial)
    except Exception as e:
        print(f"{RED}❌ {msg('iphone_connect_error', e)}{NC}")
        return 1

    assets = read_library(afc, serial)

    iphone_files, listing_errors = list_iphone(afc)

    if not iphone_files:
        print(f"{YELLOW}⚠️ {msg('no_files_iphone')}{NC}")
        print(f"   {msg('unlock_reminder')}")
        return 1

    if listing_errors and not ask_confirm('continue_anyway'):
        print(msg('operation_cancelled'))
        return 1

    separate_screenshots = False
    if assets and any(a.screenshot and not a.trashed for a in assets.values()):
        separate_screenshots = ask_confirm('separate_screenshots')
        print()

    items = build_items(afc, iphone_files, assets, separate_screenshots)

    manifest = load_manifest(destination)
    with open_manifest(destination) as manifest_fh:
        to_copy = plan_copies(items, index, manifest, destination, manifest_fh)

        copied_new = copied_replaced = pending = 0
        errors = []

        if not to_copy:
            print(f"{GREEN}✅ {msg('all_backed_up')}{NC}")
            print()
        else:
            needed = sum(c['size'] for c in to_copy)
            free = free_bytes(destination)
            if needed > free:
                key = 'space_warning_cloud' if is_cloud else 'space_warning_disk'
                print(f"{YELLOW}⚠️ {msg(key, human_size(free), human_size(needed))}{NC}")
                print()

            if not ask_confirm('confirm_copy', len(to_copy)):
                print(msg('operation_cancelled'))
                return 0

            print()
            print(f"{BLUE}{msg('step4_copying')}{NC}")
            print()

            copied_new, copied_replaced, errors, pending, afc = copy_files(
                afc, serial, to_copy, destination, is_cloud, manifest_fh)
            print()

    make_report(items, destination, iphone_name)

    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}               {msg('summary')}                        {NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print()
    print(f"{msg('files_on_iphone')}         {len(iphone_files)}")
    print(f"{msg('new_files_copied')}   {GREEN}{copied_new}{NC}")
    print(f"{msg('files_replaced')}      {YELLOW}{copied_replaced}{NC}")
    if pending:
        print(f"{msg('pending_files')}       {YELLOW}{pending}{NC}")
    if errors:
        print(f"{msg('errors')}                    {RED}{len(errors)}{NC}")
    if errors or listing_errors:
        print(msg('error_log', write_error_log(errors, listing_errors)))

    print()
    print(f"💾 {msg('destination')} {destination}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")

    if errors or pending or listing_errors:
        print(f"{YELLOW}⚠️ {msg('backup_incomplete')}{NC}")
        print(f"   {msg('run_again')}")
        return 1

    print(f"{GREEN}✅ {msg('backup_complete')}{NC}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
