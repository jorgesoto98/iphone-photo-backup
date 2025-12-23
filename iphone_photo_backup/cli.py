#!/usr/bin/env python3
"""
iPhone Photo Backup / Respaldo de Fotos iPhone
- Fast single connection (5-10x faster)
- Validates incomplete files and replaces them
- Only copies new files
"""

import os
import sys
from pathlib import Path

__version__ = "1.0.0"

# ============================================
# LANGUAGE DETECTION / DETECCIÓN DE IDIOMA
# ============================================

def get_language():
    """Detect system language / Detectar idioma del sistema"""
    try:
        for var in ['LANG', 'LC_ALL', 'LC_MESSAGES', 'LANGUAGE']:
            lang = os.environ.get(var, '')
            if lang:
                return "es" if lang.startswith("es") else "en"
        return "en"
    except:
        return "en"

LANG = get_language()

# Bilingual messages / Mensajes bilingües
MESSAGES = {
    "header_title": {
        "en": "   iPHONE PHOTO BACKUP TO SSD",
        "es": "   RESPALDO DE FOTOS iPHONE A SSD"
    },
    "header_subtitle": {
        "en": "   (Optimized version - 5-10x faster)",
        "es": "   (Versión optimizada - 5-10x más rápido)"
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
        "en": "Searching for external disks...",
        "es": "Buscando discos externos..."
    },
    "disk_not_found": {
        "en": "No external disk found",
        "es": "No se encontró ningún disco externo"
    },
    "select_disk": {
        "en": "Select destination disk:",
        "es": "Selecciona el disco destino:"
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
    "existing_folders": {
        "en": "Existing folders:",
        "es": "Carpetas existentes:"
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
        "en": "Step 1/4: Indexing existing files on the entire SSD...",
        "es": "Paso 1/4: Indexando archivos existentes en TODO el SSD..."
    },
    "found_files_ssd": {
        "en": "Found {} media files on SSD",
        "es": "Se encontraron {} archivos multimedia en el SSD"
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
        "en": "Found {} files on iPhone",
        "es": "Se encontraron {} archivos en el iPhone"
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
        "en": "New files to copy:           {}",
        "es": "Archivos nuevos a copiar:           {}"
    },
    "incomplete_to_replace": {
        "en": "Incomplete files to replace: {}",
        "es": "Archivos incompletos a reemplazar:  {}"
    },
    "already_exist": {
        "en": "Files already exist:         {}",
        "es": "Archivos ya existentes:             {}"
    },
    "converted_note": {
        "en": "(Of which {} have different size, probably HEIC→JPG conversion)",
        "es": "(De los cuales {} tienen tamaño diferente, probablemente conversión HEIC→JPG)"
    },
    "all_backed_up": {
        "en": "No new files to copy. Everything is backed up.",
        "es": "No hay archivos nuevos que copiar. Todo está respaldado."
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
    "new": {
        "en": "new",
        "es": "nuevo"
    },
    "replacement": {
        "en": "replacement",
        "es": "reemplazo"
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
    "errors": {
        "en": "Errors:",
        "es": "Errores:"
    },
    "backup_complete": {
        "en": "Backup completed",
        "es": "Respaldo completado"
    }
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

def ask_confirm(prompt_key, *args):
    """User-friendly confirmation: Enter=Yes, only 'n'=No, retry on invalid"""
    prompt_text = msg(prompt_key, *args) if args else msg(prompt_key)

    while True:
        response = input(prompt_text).strip().lower()

        # Enter or y/s/yes/si = confirm
        if response == '' or response in ['y', 's', 'yes', 'si', 'sí']:
            return True
        # n/no = cancel
        elif response in ['n', 'no']:
            return False
        # Invalid input - show hint and retry
        else:
            hint = "(ENTER=Sí, n=No)" if LANG == 'es' else "(ENTER=Yes, n=No)"
            print(f"{YELLOW}   {hint}{NC}")

def print_header():
    from . import __version__
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}{msg('header_title')}{NC}")
    print(f"{BLUE}{msg('header_subtitle')}{NC}")
    print(f"{CYAN}   IS del Norte - isdelnorte.com{NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print()

def detect_ssds():
    """Detect external SSDs / Detectar SSDs externos"""
    ignore = ["Macintosh HD", "Macintosh HD - Data", "Recovery", "Preboot", "VM", "Update", "com.apple", "Data"]
    ssds = []

    volumes = Path("/Volumes")
    for vol in volumes.iterdir():
        if vol.is_dir():
            name = vol.name
            if "iPhone" in name or "iPad" in name:
                continue
            if any(ign in name for ign in ignore):
                continue
            if os.access(vol, os.W_OK):
                ssds.append(str(vol))

    return ssds

def select_disk(ssds):
    """Interactive disk selection / Selección interactiva de disco"""
    print(f"{CYAN}{msg('select_disk')}{NC}")
    print()
    for i, ssd in enumerate(ssds, 1):
        # Get disk size
        try:
            stat = os.statvfs(ssd)
            total_gb = (stat.f_blocks * stat.f_frsize) / (1024**3)
            free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
            print(f"   {i}. {ssd} ({free_gb:.1f} GB free / {total_gb:.1f} GB total)")
        except:
            print(f"   {i}. {ssd}")
    print()

    while True:
        try:
            sel = input(f"   [{LANG == 'es' and 'Selecciona' or 'Select'} 1-{len(ssds)}]: ")
            idx = int(sel) - 1
            if 0 <= idx < len(ssds):
                return ssds[idx]
        except ValueError:
            pass
        print(f"{RED}   {msg('invalid_selection')}{NC}")

def select_folder(ssd_path):
    """Interactive folder selection with navigation / Selección interactiva con navegación"""
    current_path = ssd_path
    root_path = ssd_path

    while True:
        print()
        print(f"{CYAN}{msg('select_folder_option')}{NC}")
        print()

        # Show current path
        relative_path = current_path.replace(root_path, "") or "/"
        print(f"   {msg('current_path')} {BLUE}{relative_path}{NC}")
        print()

        # Build options
        options = []
        option_num = 1

        # Option 1: Select this folder
        print(f"   {option_num}. {GREEN}✓ {msg('select_this_folder')}{NC}")
        options.append(('select', current_path))
        option_num += 1

        # Option 2: Create new folder here
        print(f"   {option_num}. {GREEN}+ {msg('create_new_folder')}{NC}")
        options.append(('create', None))
        option_num += 1

        # Option 3: Go back (if not at root)
        if current_path != root_path:
            print(f"   {option_num}. {YELLOW}← {msg('go_back')}{NC}")
            options.append(('back', None))
            option_num += 1

        # List subfolders
        subfolders = []
        try:
            for item in sorted(Path(current_path).iterdir()):
                if item.is_dir() and not item.name.startswith('.'):
                    subfolders.append(item)
        except:
            pass

        if subfolders:
            print()
            print(f"   {msg('subfolders')}")
            for folder in subfolders:
                # Count items and check for subfolders
                try:
                    items = list(folder.iterdir())
                    count = len(items)
                    has_subfolders = any(i.is_dir() for i in items if not i.name.startswith('.'))
                    subfolder_indicator = " 📁" if has_subfolders else ""
                    print(f"   {option_num}. {folder.name}/ ({count} items){subfolder_indicator}")
                except:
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
                        folder_name = input(f"   {msg('enter_folder_name')}")
                        if folder_name.strip():
                            return os.path.join(current_path, folder_name.strip())
                        print(f"{RED}   {msg('invalid_selection')}{NC}")
                    elif action == 'back':
                        current_path = str(Path(current_path).parent)
                        break  # Refresh menu
                    elif action == 'navigate':
                        current_path = value
                        break  # Refresh menu
            except ValueError:
                pass
            print(f"{RED}   {msg('invalid_selection')}{NC}")

def index_ssd(ssd_path):
    """Index all media files on SSD with sizes"""
    print(f"{BLUE}{msg('step1_indexing')}{NC}")

    extensions = {'.jpg', '.jpeg', '.png', '.heic', '.mov', '.mp4', '.aae', '.gif'}
    files = {}  # name_lowercase -> (full_path, size)

    for root, dirs, filenames in os.walk(ssd_path):
        for file in filenames:
            if Path(file).suffix.lower() in extensions:
                path = os.path.join(root, file)
                try:
                    size = os.path.getsize(path)
                    files[file.lower()] = (path, size)
                except:
                    pass

    print(f"   {msg('found_files_ssd', f'{GREEN}{len(files)}{NC}')}")
    print()
    return files

def list_iphone(afc):
    """List all files in iPhone DCIM with sizes and timestamps"""
    print(f"{BLUE}{msg('step2_listing')}{NC}")

    extensions = {'.jpg', '.jpeg', '.png', '.heic', '.mov', '.mp4', '.aae', '.gif'}
    files = []  # list of (path, name, size, mtime)

    def list_recursive(path):
        try:
            items = afc.listdir(path)
            for item in items:
                if item in ['.', '..']:
                    continue
                item_path = f"{path}/{item}"
                try:
                    info = afc.stat(item_path)
                    if info.get('st_ifmt') == 'S_IFDIR':
                        list_recursive(item_path)
                    else:
                        if Path(item).suffix.lower() in extensions:
                            size = info.get('st_size', 0)
                            mtime = info.get('st_mtime', None)  # Original timestamp
                            files.append((item_path, item, int(size), mtime))
                except:
                    pass
        except:
            pass

    list_recursive('/DCIM')

    print(f"   {msg('found_files_iphone', f'{GREEN}{len(files)}{NC}')}")
    print()
    return files

def compare_files(iphone_files, ssd_files):
    """Compare and find new or incomplete files"""
    print(f"{BLUE}{msg('step3_comparing')}{NC}")

    new_files = []
    incomplete = []
    existing = 0
    converted = 0

    # Threshold for incomplete/corrupt files
    IMAGE_THRESHOLD = 10 * 1024      # 10 KB for photos
    VIDEO_THRESHOLD = 100 * 1024     # 100 KB for videos

    video_extensions = {'.mov', '.mp4'}

    for path, name, iphone_size, mtime in iphone_files:
        name_lower = name.lower()
        name_no_ext = Path(name_lower).stem
        extension = Path(name_lower).suffix

        # Search by exact name
        found = False
        if name_lower in ssd_files:
            ssd_path, ssd_size = ssd_files[name_lower]
            found = True
        else:
            # Search variants (e.g., IMG_1234.heic vs IMG_1234.jpg)
            for ext in ['.heic', '.jpg', '.jpeg', '.png']:
                variant = name_no_ext + ext
                if variant in ssd_files:
                    ssd_path, ssd_size = ssd_files[variant]
                    found = True
                    break

        if found:
            # Determine threshold by file type
            threshold = VIDEO_THRESHOLD if extension in video_extensions else IMAGE_THRESHOLD

            # Only mark as incomplete if VERY small (probably corrupt)
            if ssd_size < threshold and iphone_size > threshold:
                incomplete.append((path, name, iphone_size, mtime, ssd_path))
            elif ssd_size != iphone_size:
                # Different size but reasonable = probably HEIC→JPG conversion
                converted += 1
                existing += 1
            else:
                existing += 1
        else:
            new_files.append((path, name, iphone_size, mtime))

    print(f"   {msg('new_files_to_copy', f'{GREEN}{len(new_files)}{NC}')}")
    print(f"   {msg('incomplete_to_replace', f'{YELLOW}{len(incomplete)}{NC}')}")
    print(f"   {msg('already_exist', existing)}")
    if converted > 0:
        print(f"   {msg('converted_note', converted)}")
    print()

    return new_files, incomplete

def copy_files(afc, files, destination, file_type="new"):
    """Copy files from iPhone to destination, preserving original timestamps"""
    total = len(files)
    copied = 0
    errors = 0

    type_msg = msg('new') if file_type == "new" else msg('replacement')

    for i, item in enumerate(files, 1):
        if len(item) == 4:
            # New file: (path, name, size, mtime)
            path, name, _, mtime = item
        else:
            # Incomplete file: (path, name, size, mtime, ssd_path)
            path, name, _, mtime, ssd_path = item
            # Delete incomplete file
            try:
                os.remove(ssd_path)
            except:
                pass

        dest_file = os.path.join(destination, name)

        # Show progress
        print(f"\r{CYAN}[{i}/{total}]{NC} {msg('copying')} ({type_msg}): {name[:40]:40}", end="", flush=True)

        try:
            # Read from iPhone
            content = afc.get_file_contents(path)

            # Write to SSD
            with open(dest_file, 'wb') as f:
                f.write(content)

            # Preserve original timestamp
            if mtime is not None:
                try:
                    # Convert datetime to timestamp if needed
                    if hasattr(mtime, 'timestamp'):
                        ts = mtime.timestamp()
                    else:
                        ts = float(mtime)
                    os.utime(dest_file, (ts, ts))  # (atime, mtime)
                except:
                    pass  # Keep current time if conversion fails

            copied += 1
        except Exception as e:
            errors += 1

    print()  # New line after progress
    return copied, errors

def show_help():
    """Show help message"""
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
   • iPhone conectado por USB
   • iPhone desbloqueado y con "Confiar" aceptado
   • Disco externo SSD/HDD conectado

{CYAN}Características / Features:{NC}
   • 5-10x más rápido que métodos tradicionales
   • Solo copia archivos nuevos
   • Detecta y reemplaza transferencias incompletas
   • Reconoce conversiones HEIC → JPG como duplicados
   • Escanea todo el disco para evitar duplicados

{BLUE}══════════════════════════════════════════════{NC}
"""
    print(help_text)


def main():
    """Main entry point for the CLI"""
    # Check for help flag first
    if '-h' in sys.argv or '--help' in sys.argv:
        show_help()
        sys.exit(0)

    # Check for version flag
    if '-V' in sys.argv or '--version' in sys.argv:
        print(f"ibackup {__version__}")
        sys.exit(0)

    print_header()

    # Detect iPhone
    print(f"{CYAN}🔍 {msg('searching_iphone')}{NC}")

    try:
        from pymobiledevice3.usbmux import list_devices
        from pymobiledevice3.lockdown import create_using_usbmux
        from pymobiledevice3.services.afc import AfcService

        devices = list_devices()
        if not devices:
            print(f"{RED}❌ {msg('iphone_not_found')}{NC}")
            print()
            for instruction in msg('iphone_instructions'):
                print(f"   {instruction}")
            sys.exit(1)

        lockdown = create_using_usbmux(serial=devices[0].serial)
        iphone_name = lockdown.display_name
        print(f"{GREEN}✓ {msg('iphone_detected', iphone_name)}{NC}")
        print()

    except ImportError:
        print(f"{RED}❌ pymobiledevice3 not installed{NC}")
        print(f"   Run: pip install pymobiledevice3")
        sys.exit(1)
    except Exception as e:
        print(f"{RED}❌ {msg('iphone_connect_error', e)}{NC}")
        sys.exit(1)

    # Detect SSD
    print(f"{CYAN}🔍 {msg('searching_disks')}{NC}")
    ssds = detect_ssds()

    if not ssds:
        print(f"{RED}❌ {msg('disk_not_found')}{NC}")
        sys.exit(1)

    # Interactive disk selection (always show menu)
    ssd = select_disk(ssds)
    print(f"{GREEN}✓ {ssd}{NC}")

    # Interactive folder selection
    destination = select_folder(ssd)
    os.makedirs(destination, exist_ok=True)

    print()
    print(f"{BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{NC}")
    print(f"{CYAN}📱 {msg('origin')}{NC}  {iphone_name}")
    print(f"{CYAN}💾 {msg('destination')}{NC} {destination}")
    print(f"{BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{NC}")
    print()

    if not ask_confirm('continue_backup'):
        print(msg('operation_cancelled'))
        sys.exit(0)

    print()

    # Index SSD
    ssd_files = index_ssd(ssd)

    # Connect to AFC service (single connection!) with retry on lock
    afc = None
    while afc is None:
        print(f"{CYAN}{msg('connecting_iphone')}{NC}")
        try:
            afc = AfcService(lockdown=lockdown)
        except Exception as e:
            error_str = str(e)
            if 'PasswordRequired' in error_str or 'PasswordProtected' in error_str:
                print(f"{YELLOW}🔒 {msg('iphone_locked')}{NC}")
                input(f"{CYAN}   {msg('press_enter_retry')}{NC}")
                print()
                # Reconnect lockdown
                try:
                    lockdown = create_using_usbmux(serial=devices[0].serial)
                except:
                    pass
            else:
                print(f"{RED}❌ {msg('iphone_connect_error', e)}{NC}")
                sys.exit(1)

    # List iPhone
    iphone_files = list_iphone(afc)

    if not iphone_files:
        print(f"{YELLOW}⚠️ {msg('no_files_iphone')}{NC}")
        print(f"   {msg('unlock_reminder')}")
        sys.exit(0)

    # Compare
    new_files, incomplete = compare_files(iphone_files, ssd_files)

    total_to_copy = len(new_files) + len(incomplete)

    if total_to_copy == 0:
        print(f"{GREEN}✅ {msg('all_backed_up')}{NC}")
        sys.exit(0)

    if not ask_confirm('confirm_copy', total_to_copy):
        print(msg('operation_cancelled'))
        sys.exit(0)

    print()
    print(f"{BLUE}{msg('step4_copying')}{NC}")
    print()

    # Copy new files
    copied_new = 0
    errors_new = 0
    if new_files:
        copied_new, errors_new = copy_files(afc, new_files, destination, "new")

    # Copy/replace incomplete files
    copied_incomplete = 0
    errors_incomplete = 0
    if incomplete:
        print()
        copied_incomplete, errors_incomplete = copy_files(afc, incomplete, destination, "replacement")

    # Summary
    print()
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}               {msg('summary')}                        {NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print()
    print(f"{msg('files_on_iphone')}         {len(iphone_files)}")
    print(f"{msg('new_files_copied')}   {GREEN}{copied_new}{NC}")
    print(f"{msg('files_replaced')}      {YELLOW}{copied_incomplete}{NC}")

    total_errors = errors_new + errors_incomplete
    if total_errors > 0:
        print(f"{msg('errors')}                    {RED}{total_errors}{NC}")

    print()
    print(f"💾 {msg('destination')} {destination}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{GREEN}✅ {msg('backup_complete')}{NC}")

    return 0

if __name__ == "__main__":
    sys.exit(main())
