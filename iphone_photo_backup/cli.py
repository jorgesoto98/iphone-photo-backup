#!/usr/bin/env python3
"""
iPhone Photo Backup / Respaldo de Fotos iPhone
- Single AFC connection, files streamed in chunks (large videos are safe)
- Keeps the iPhone's DCIM subfolders, so repeated names never collide
- A file counts as backed up only if the same name AND size already exist
- Each copy is written to a temp file, checked against the iPhone size and then moved in place
- Destination can be an external disk or a cloud folder (OneDrive, Dropbox, Google Drive...)
"""

import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import __version__

# ============================================
# LANGUAGE DETECTION / DETECCIÓN DE IDIOMA
# ============================================

def get_language():
    """Detect system language / Detectar idioma del sistema"""
    for var in ['LC_ALL', 'LC_MESSAGES', 'LANG', 'LANGUAGE']:
        lang = os.environ.get(var, '')
        if lang:
            return "es" if lang.startswith("es") else "en"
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
        "en": "Step 1/4: Indexing existing files in {}...",
        "es": "Paso 1/4: Indexando archivos existentes en {}..."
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
        "en": "Step 2/4: Listing iPhone files...",
        "es": "Paso 2/4: Listando archivos del iPhone..."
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
        "en": "Step 3/4: Comparing files...",
        "es": "Paso 3/4: Comparando archivos..."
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
        "en": "Step 4/4: Copying files...",
        "es": "Paso 4/4: Copiando archivos..."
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
PART_SUFFIX = '.ibackup-part'
CLOUD_ROOT = Path.home() / "Library" / "CloudStorage"
CLOUD_SPACE_MARGIN = 15 * 1024**3     # keep 15 GB free on the Mac when the destination is a cloud folder
DISK_SPACE_MARGIN = 200 * 1024**2     # 200 MB on an external disk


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
    """Index media files under root_path as a set of (name_lowercase, size).

    In a cloud folder, files that are online-only still report their real size,
    so a second run recognizes them without downloading anything.
    """
    print(f"{BLUE}{msg('step1_indexing', root_path)}{NC}")

    index = set()
    for root, dirs, filenames in os.walk(root_path):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for file in filenames:
            if file.endswith(PART_SUFFIX):
                continue
            if Path(file).suffix.lower() in MEDIA_EXTENSIONS:
                try:
                    index.add((file.lower(), os.stat(os.path.join(root, file)).st_size))
                except OSError:
                    pass

    print(f"   {msg('found_files_ssd', f'{GREEN}{len(index)}{NC}')}")
    print()
    return index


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


def unique_target(target, taken):
    """IMG_1234.HEIC → IMG_1234_2.HEIC, _3... until the name is free."""
    stem, ext = os.path.splitext(target)
    n = 2
    candidate = f"{stem}_{n}{ext}"
    while os.path.exists(candidate) or candidate in taken:
        n += 1
        candidate = f"{stem}_{n}{ext}"
    return candidate


def plan_copies(iphone_files, index, destination):
    """Decide what to copy and where.

    - Same name and same size already at the destination → backed up, skip.
    - The target path holds a smaller file → incomplete copy, replace it.
    - The target path holds a different file → copy under a new name (_2, _3...).
    """
    print(f"{BLUE}{msg('step3_comparing')}{NC}")

    to_copy = []          # (iphone_path, target, size, mtime, kind) kind: 'new' | 'replace'
    existing = 0
    renamed = 0
    taken = set()

    for iphone_path, subfolder, name, size, mtime in iphone_files:
        if (name.lower(), size) in index:
            existing += 1
            continue

        target = os.path.join(destination, subfolder, name)
        kind = 'new'
        if os.path.exists(target) or target in taken:
            current_size = os.path.getsize(target) if os.path.exists(target) else None
            if current_size is not None and current_size < size and target not in taken:
                kind = 'replace'
            else:
                target = unique_target(target, taken)
                renamed += 1

        taken.add(target)
        to_copy.append((iphone_path, target, size, mtime, kind))

    new_count = sum(1 for c in to_copy if c[4] == 'new')
    replace_count = len(to_copy) - new_count
    total = sum(c[2] for c in to_copy)

    print(f"   {msg('new_files_to_copy', f'{GREEN}{new_count}{NC}', human_size(total))}")
    if renamed:
        print(f"   {msg('renamed_note', renamed)}")
    print(f"   {msg('incomplete_to_replace', f'{YELLOW}{replace_count}{NC}')}")
    print(f"   {msg('already_exist', existing)}")
    print()

    return to_copy


def to_timestamp(mtime):
    if mtime is None:
        return None
    try:
        return mtime.timestamp() if hasattr(mtime, 'timestamp') else float(mtime)
    except (TypeError, ValueError):
        return None


def copy_one(afc, iphone_path, target, size, mtime, tmp_dir=None):
    """Stream one file to a temp file, check its size, then move it in place.

    tmp_dir: where the temp file lives. For cloud folders it is outside the synced
    folder (same volume), so the cloud app never sees a half-written file.
    """
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = os.path.join(tmp_dir or os.path.dirname(target), f".{os.path.basename(target)}{PART_SUFFIX}")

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

        ts = to_timestamp(mtime)
        if ts is not None:
            os.utime(tmp, (ts, ts))

        os.replace(tmp, target)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def wait_for_space(destination, needed, is_cloud):
    """Return True when there is room for `needed` bytes, False if the user stops."""
    margin = CLOUD_SPACE_MARGIN if is_cloud else DISK_SPACE_MARGIN
    while free_bytes(destination) < needed + margin:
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


def connect_afc(serial):
    """Open lockdown + AFC, waiting for the user to unlock the iPhone if needed."""
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.afc import AfcService

    while True:
        print(f"{CYAN}{msg('connecting_iphone')}{NC}")
        try:
            lockdown = create_using_usbmux(serial=serial)
            return AfcService(lockdown=lockdown)
        except Exception as e:
            error_str = f"{type(e).__name__} {e}"
            if 'PasswordRequired' in error_str or 'PasswordProtected' in error_str:
                print(f"{YELLOW}🔒 {msg('iphone_locked')}{NC}")
                input(f"{CYAN}   {msg('press_enter_retry')}{NC}")
                print()
            else:
                raise


def copy_files(afc, serial, to_copy, destination, is_cloud):
    """Copy every planned file. Returns (copied_new, copied_replaced, errors, pending, afc)."""
    total = len(to_copy)
    tmp_dir = None
    if is_cloud:
        tmp_dir = str(Path.home() / "Library" / "Caches" / "ibackup")
        os.makedirs(tmp_dir, exist_ok=True)
    copied_new = copied_replaced = 0
    errors = []
    pending = 0

    for i, (iphone_path, target, size, mtime, kind) in enumerate(to_copy, 1):
        if not wait_for_space(destination, size, is_cloud):
            pending = total - i + 1
            break

        name = os.path.relpath(target, destination)
        print(f"\r{CYAN}[{i}/{total}]{NC} {msg('copying')}: {name[:45]:45} {human_size(size):>10}", end="", flush=True)

        for attempt in (1, 2):
            try:
                copy_one(afc, iphone_path, target, size, mtime, tmp_dir)
                if kind == 'new':
                    copied_new += 1
                else:
                    copied_replaced += 1
                break
            except KeyboardInterrupt:
                raise
            except Exception as e:
                if attempt == 1:
                    print()
                    print(f"{YELLOW}   {msg('reconnecting')}{NC}")
                    try:
                        afc = connect_afc(serial)
                    except Exception:
                        pass
                else:
                    errors.append((iphone_path, target, f"{type(e).__name__}: {e}"))

    print()
    return copied_new, copied_replaced, errors, pending, afc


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

{CYAN}Cómo decide qué copiar / How it decides:{NC}
   • Respeta las subcarpetas del iPhone (100APPLE, 101APPLE...)
   • Ya respaldado = mismo nombre y mismo tamaño en el destino
   • Cada archivo se verifica por tamaño antes de darlo por copiado
   • En la nube, se pausa si falta espacio en la Mac para que lo liberes
   • Si se corta, vuelve a correrlo: solo copia lo que falta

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

    iphone_files, listing_errors = list_iphone(afc)

    if not iphone_files:
        print(f"{YELLOW}⚠️ {msg('no_files_iphone')}{NC}")
        print(f"   {msg('unlock_reminder')}")
        return 1

    if listing_errors and not ask_confirm('continue_anyway'):
        print(msg('operation_cancelled'))
        return 1

    to_copy = plan_copies(iphone_files, index, destination)

    if not to_copy:
        print(f"{GREEN}✅ {msg('all_backed_up')}{NC}")
        return 0

    needed = sum(c[2] for c in to_copy)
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

    copied_new, copied_replaced, errors, pending, afc = copy_files(afc, serial, to_copy, destination, is_cloud)

    print()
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
