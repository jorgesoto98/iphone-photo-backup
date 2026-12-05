#!/usr/bin/env python3
"""
Photo Deduplicator - Find and remove duplicate photos
Deduplicador de Fotos - Encuentra y elimina fotos duplicadas
"""

import os
import sys
import hashlib
from pathlib import Path

__version__ = "1.0.0"

# ============================================
# LANGUAGE DETECTION / DETECCIÓN DE IDIOMA
# ============================================

def get_system_language():
    """Detect system language"""
    lang = os.environ.get('LANG', '') or os.environ.get('LANGUAGE', '') or os.environ.get('LC_ALL', '')
    return 'es' if lang.startswith('es') else 'en'

LANG = get_system_language()

MESSAGES = {
    'en': {
        'title': 'PHOTO DEDUPLICATOR',
        'subtitle': 'Find and remove duplicate files',
        'searching_disks': 'Searching for external disks...',
        'no_disks': 'No external disks found.',
        'select_disk': 'Select disk',
        'select_clean': 'Select folder to CLEAN (remove duplicates from here)',
        'current_folder': 'Use this folder',
        'go_back': 'Go back',
        'no_subfolders': 'No subfolders',
        'scanning_disk': 'Indexing entire disk (this may take a while)...',
        'scanning_clean': 'Scanning folder for duplicates...',
        'found_files': 'Indexed {count} files',
        'found_duplicates': 'Found {count} duplicates ({size}) - exist elsewhere on disk',
        'no_duplicates': 'No duplicates found!',
        'confirm_delete': 'Delete {count} duplicate files?',
        'deleting': 'Deleting duplicates...',
        'done': 'Done!',
        'summary': 'Summary',
        'files_deleted': 'Files deleted',
        'space_freed': 'Space freed',
        'errors': 'Errors',
        'cancelled': 'Operation cancelled',
        'dry_run_mode': 'DRY RUN MODE - No files will be deleted',
        'would_delete': 'Would delete',
        'dry_run_done': 'Dry run complete. No files were deleted.',
        'invalid_option': 'Invalid option.',
        'yes_default': '[ENTER = Yes, n = No]',
        'exists_in': 'exists in',
        'copies_found': 'copies found',
        'verbose_mode': 'VERBOSE MODE - Showing all copy locations',
        'internal_dup': 'INTERNAL duplicate',
        'external_dup': 'exists elsewhere',
        'scanning_internal': 'Scanning for internal duplicates...',
        'found_internal': 'Found {count} internal duplicates',
        'found_external': 'Found {count} external duplicates',
    },
    'es': {
        'title': 'DEDUPLICADOR DE FOTOS',
        'subtitle': 'Encuentra y elimina archivos duplicados',
        'searching_disks': 'Buscando discos externos...',
        'no_disks': 'No se encontraron discos externos.',
        'select_disk': 'Selecciona disco',
        'select_clean': 'Selecciona carpeta a LIMPIAR (eliminar duplicados de aquí)',
        'current_folder': 'Usar esta carpeta',
        'go_back': 'Regresar',
        'no_subfolders': 'Sin subcarpetas',
        'scanning_disk': 'Indexando todo el disco (puede tardar)...',
        'scanning_clean': 'Buscando duplicados en la carpeta...',
        'found_files': 'Indexados {count} archivos',
        'found_duplicates': 'Encontrados {count} duplicados ({size}) - existen en otro lugar',
        'no_duplicates': '¡No se encontraron duplicados!',
        'confirm_delete': '¿Eliminar {count} archivos duplicados?',
        'deleting': 'Eliminando duplicados...',
        'done': '¡Listo!',
        'summary': 'Resumen',
        'files_deleted': 'Archivos eliminados',
        'space_freed': 'Espacio liberado',
        'errors': 'Errores',
        'cancelled': 'Operación cancelada',
        'dry_run_mode': 'MODO SIMULACIÓN - No se eliminarán archivos',
        'would_delete': 'Se eliminaría',
        'dry_run_done': 'Simulación completa. No se eliminaron archivos.',
        'invalid_option': 'Opción inválida.',
        'yes_default': '[ENTER = Sí, n = No]',
        'exists_in': 'existe en',
        'copies_found': 'copias encontradas',
        'verbose_mode': 'MODO DETALLADO - Mostrando todas las ubicaciones',
        'internal_dup': 'duplicado INTERNO',
        'external_dup': 'existe en otro lugar',
        'scanning_internal': 'Buscando duplicados internos...',
        'found_internal': 'Encontrados {count} duplicados internos',
        'found_external': 'Encontrados {count} duplicados externos',
    }
}

def msg(key):
    return MESSAGES[LANG].get(key, key)

# Colors
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
BLUE = '\033[0;34m'
RED = '\033[0;31m'
CYAN = '\033[0;36m'
NC = '\033[0m'

# Media extensions
MEDIA_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif',
    '.heic', '.heif', '.webp', '.raw', '.cr2', '.nef', '.arw',
    '.mov', '.mp4', '.avi', '.mkv', '.m4v', '.3gp', '.wmv',
    '.aae'
}


def format_size(size_bytes):
    """Format bytes as human readable"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def detect_ssds():
    """Detect external SSDs/HDDs"""
    volumes = Path('/Volumes')
    ssds = []

    if not volumes.exists():
        return ssds

    for vol in volumes.iterdir():
        if vol.name in ['Macintosh HD', 'Recovery', 'Preboot', 'VM', 'Data', 'Update']:
            continue
        if vol.is_dir() and not vol.is_symlink():
            try:
                stat = os.statvfs(vol)
                total = stat.f_blocks * stat.f_frsize
                free = stat.f_bavail * stat.f_frsize
                if total > 0:
                    ssds.append({
                        'path': str(vol),
                        'name': vol.name,
                        'total': total,
                        'free': free
                    })
            except (OSError, PermissionError):
                continue

    cloud_root = Path.home() / 'Library' / 'CloudStorage'
    if cloud_root.is_dir():
        for folder in sorted(cloud_root.iterdir()):
            if folder.is_dir() and not folder.name.startswith('.'):
                try:
                    stat = os.statvfs(folder)
                    ssds.append({
                        'path': str(folder),
                        'name': folder.name,
                        'total': stat.f_blocks * stat.f_frsize,
                        'free': stat.f_bavail * stat.f_frsize
                    })
                except OSError:
                    continue

    return ssds


def select_disk():
    """Let user select a disk"""
    print(f"\n{CYAN}🔍 {msg('searching_disks')}{NC}")

    ssds = detect_ssds()

    if not ssds:
        print(f"{RED}❌ {msg('no_disks')}{NC}")
        return None

    print(f"{CYAN}{msg('select_disk')}:{NC}\n")

    for i, ssd in enumerate(ssds, 1):
        free = format_size(ssd['free'])
        total = format_size(ssd['total'])
        print(f"   {i}. {ssd['path']} ({free} free / {total} total)")

    print()

    while True:
        try:
            choice = input(f"   [1-{len(ssds)}]: ").strip()
            if not choice:
                continue
            idx = int(choice) - 1
            if 0 <= idx < len(ssds):
                return ssds[idx]['path']
            print(f"{YELLOW}   {msg('invalid_option')}{NC}")
        except ValueError:
            print(f"{YELLOW}   {msg('invalid_option')}{NC}")


def select_folder(base_path):
    """Navigate and select a folder"""
    current = Path(base_path)

    while True:
        print(f"\n{CYAN}{msg('select_clean')}:{NC}")
        print(f"   📁 {current}\n")

        try:
            subfolders = sorted([d for d in current.iterdir() if d.is_dir() and not d.name.startswith('.')])
        except PermissionError:
            subfolders = []

        options = []

        print(f"   {GREEN}1. ✓ {msg('current_folder')}{NC}")
        options.append(('current', current))

        if current != Path(base_path):
            print(f"   {YELLOW}2. ← {msg('go_back')}{NC}")
            options.append(('back', current.parent))
            start_idx = 3
        else:
            start_idx = 2

        if subfolders:
            for i, folder in enumerate(subfolders, start_idx):
                print(f"   {i}. 📁 {folder.name}/")
                options.append(('folder', folder))
        else:
            if len(options) <= 2:
                print(f"   {YELLOW}({msg('no_subfolders')}){NC}")

        print()

        while True:
            try:
                choice = input(f"   [1-{len(options)}]: ").strip()
                if not choice:
                    continue
                idx = int(choice) - 1
                if 0 <= idx < len(options):
                    action, path = options[idx]
                    if action == 'current':
                        return path
                    elif action == 'back':
                        current = path
                        break
                    else:
                        current = path
                        break
                print(f"{YELLOW}   {msg('invalid_option')}{NC}")
            except ValueError:
                print(f"{YELLOW}   {msg('invalid_option')}{NC}")


def get_file_signature(filepath):
    """Get file signature: name + size + partial hash"""
    try:
        stat = filepath.stat()
        size = stat.st_size

        # Read first and last 32KB for quick comparison
        with open(filepath, 'rb') as f:
            head = f.read(32768)
            if size > 65536:
                f.seek(-32768, 2)
                tail = f.read(32768)
            else:
                tail = b''

        content_hash = hashlib.md5(head + tail + str(size).encode()).hexdigest()
        return {
            'name': filepath.name.lower(),
            'size': size,
            'hash': content_hash
        }
    except (OSError, PermissionError):
        return None


_hash_cache = {}


def content_hash(filepath):
    """Partial content hash (first and last 32 KB), cached per path."""
    key = str(filepath)
    if key not in _hash_cache:
        sig = get_file_signature(Path(filepath))
        _hash_cache[key] = sig['hash'] if sig else None
    return _hash_cache[key]


def index_disk(disk_path, exclude_folder):
    """Index all media files on disk, excluding the folder to clean"""
    print(f"\n{CYAN}💾 {msg('scanning_disk')}{NC}")

    disk = Path(disk_path)
    exclude = Path(exclude_folder).resolve()

    # Index by: name -> list of {path, size, hash}
    index = {}
    count = 0

    for root, dirs, filenames in os.walk(disk):
        # Skip hidden directories
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        root_path = Path(root).resolve()

        # Skip the folder we're cleaning
        if root_path == exclude or exclude in root_path.parents:
            continue

        for filename in filenames:
            if filename.startswith('.'):
                continue

            filepath = Path(root) / filename
            ext = filepath.suffix.lower()

            if ext in MEDIA_EXTENSIONS:
                try:
                    size = filepath.stat().st_size
                except OSError:
                    continue
                # Only name and size here: reading content would download every
                # online-only file of a cloud folder. Content is read later, and only
                # for files whose name and size already match.
                index.setdefault(filename.lower(), []).append({'path': filepath, 'size': size})
                count += 1

                if count % 500 == 0:
                    print(f"\r   {CYAN}...{count} archivos{NC}", end='', flush=True)

    print(f"\r   {GREEN}✓ {msg('found_files').format(count=count)}{NC}   ")
    return index


def find_duplicates_in_folder(folder, disk_index):
    """Find files in folder that exist elsewhere on disk OR are duplicated internally"""
    folder = Path(folder)
    duplicates = []
    total_size = 0

    # ===== PHASE 1: Find INTERNAL duplicates (within the folder) =====
    print(f"\n{CYAN}🔍 {msg('scanning_internal')}{NC}")

    # Build index of files in the folder
    folder_files = {}  # hash_size -> list of files
    by_size = {}       # size -> paths
    count = 0

    for root, dirs, filenames in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        for filename in filenames:
            if filename.startswith('.'):
                continue

            filepath = Path(root) / filename
            ext = filepath.suffix.lower()

            if ext in MEDIA_EXTENSIONS:
                try:
                    size = filepath.stat().st_size
                except OSError:
                    continue
                by_size.setdefault(size, []).append(filepath)
                count += 1

                if count % 200 == 0:
                    print(f"\r   {CYAN}...{count} archivos{NC}", end='', flush=True)

    # Read content only where two files share the same size
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        for filepath in paths:
            h = content_hash(filepath)
            if h:
                folder_files.setdefault(f"{h}_{size}", []).append({
                    'path': filepath, 'size': size, 'name': filepath.name.lower()
                })

    print(f"\r   {' ' * 40}\r", end='')

    # Find internal duplicates (same hash, multiple files)
    internal_duplicates = set()  # Track paths already marked as internal duplicates
    internal_count = 0

    for hash_key, files in folder_files.items():
        if len(files) > 1:
            # Keep the first file, mark the rest as duplicates
            original = files[0]
            for dup_file in files[1:]:
                duplicates.append({
                    'path': dup_file['path'],
                    'size': dup_file['size'],
                    'locations': [original['path']],
                    'is_internal': True  # Mark as internal duplicate
                })
                total_size += dup_file['size']
                internal_duplicates.add(str(dup_file['path']))
                internal_count += 1

    if internal_count > 0:
        print(f"   {YELLOW}⚠️  {msg('found_internal').format(count=internal_count)}{NC}")

    # ===== PHASE 2: Find EXTERNAL duplicates (exist elsewhere on disk) =====
    print(f"\n{CYAN}🔍 {msg('scanning_clean')}{NC}")

    external_count = 0
    count = 0

    for root, dirs, filenames in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        for filename in filenames:
            if filename.startswith('.'):
                continue

            filepath = Path(root) / filename

            # Skip if already marked as internal duplicate
            if str(filepath) in internal_duplicates:
                continue

            ext = filepath.suffix.lower()

            if ext in MEDIA_EXTENSIONS:
                try:
                    size = filepath.stat().st_size
                except OSError:
                    continue
                candidates = [f for f in disk_index.get(filename.lower(), []) if f['size'] == size]
                if candidates:
                    own = content_hash(filepath)
                    matching_locations = [f['path'] for f in candidates
                                          if own and content_hash(f['path']) == own]
                    if matching_locations:
                        duplicates.append({
                            'path': filepath,
                            'size': size,
                            'locations': matching_locations,
                            'is_internal': False  # External duplicate
                        })
                        total_size += size
                        external_count += 1

                count += 1
                if count % 200 == 0:
                    print(f"\r   {CYAN}...{count} archivos revisados{NC}", end='', flush=True)

    print(f"\r   {' ' * 40}\r", end='')

    if external_count > 0:
        print(f"   {GREEN}✓ {msg('found_external').format(count=external_count)}{NC}")

    return duplicates, total_size


def ask_confirm(message):
    """Ask for confirmation"""
    while True:
        response = input(f"\n{YELLOW}{message} {msg('yes_default')}: {NC}").strip().lower()
        if response == '' or response in ['y', 'yes', 's', 'si', 'sí']:
            return True
        elif response in ['n', 'no']:
            return False
        print(f"{YELLOW}   {msg('invalid_option')}{NC}")


def delete_duplicates(duplicates, dry_run=False, verbose=False):
    """Delete duplicate files"""
    deleted = 0
    errors = 0
    total = len(duplicates)

    # In verbose mode, show more items
    max_show = 100 if verbose else 30

    for i, dup in enumerate(duplicates, 1):
        filepath = dup['path']
        locations = dup['locations']
        is_internal = dup.get('is_internal', False)

        if dry_run:
            if i <= max_show:
                num_copies = len(locations) + 1  # +1 for the file being deleted

                # Show different label for internal vs external duplicates
                if is_internal:
                    dup_type = f"{YELLOW}[{msg('internal_dup')}]{NC}"
                else:
                    dup_type = f"{CYAN}[{msg('external_dup')}]{NC}"

                print(f"   {RED}✗ {filepath.name}{NC} {dup_type} ({num_copies} {msg('copies_found')})")

                if verbose:
                    # Show ALL locations
                    print(f"      {CYAN}→ {filepath.parent}{NC} {RED}← SE ELIMINA{NC}")
                    for loc in locations:
                        print(f"      {GREEN}→ {loc.parent}{NC}")
                else:
                    # Show just the first location
                    print(f"      {CYAN}→ {msg('exists_in')}: {locations[0].parent}{NC}")

            elif i == max_show + 1:
                print(f"   {YELLOW}... (+{total - max_show} más){NC}")
            deleted += 1
        else:
            try:
                filepath.unlink()
                deleted += 1
                pct = int((i / total) * 100)
                print(f"\r   {CYAN}{msg('deleting')}... {pct}% ({i}/{total}){NC}", end='', flush=True)
            except Exception:
                errors += 1

    if not dry_run:
        print()

    return deleted, errors


def show_help():
    """Show help message"""
    help_text = f"""
{BLUE}══════════════════════════════════════════════{NC}
{BLUE}   DEDUPLICADOR DE FOTOS / PHOTO DEDUPLICATOR{NC}
{CYAN}   IS del Norte - isdelnorte.com{NC}
{BLUE}══════════════════════════════════════════════{NC}

{CYAN}Uso / Usage:{NC}
   idedup [opciones]

{CYAN}Opciones / Options:{NC}
   {GREEN}-n, --dry-run{NC}    Simula sin eliminar archivos
                     Simulate without deleting files

   {GREEN}-v, --verbose{NC}    Muestra todas las ubicaciones de cada duplicado
                     Show all locations of each duplicate

   {GREEN}-h, --help{NC}       Muestra esta ayuda
                     Show this help message

   {GREEN}-V, --version{NC}    Muestra la versión
                     Show version

{CYAN}Ejemplos / Examples:{NC}
   idedup                    # Ejecutar normalmente
   idedup --dry-run          # Simular (recomendado primero)
   idedup -n -v              # Simular con detalles
   idedup --dry-run --verbose

{CYAN}Características / Features:{NC}
   • Detecta duplicados internos (dentro de la misma carpeta)
   • Detecta duplicados externos (en otras carpetas del disco)
   • Compara por nombre + tamaño; solo lee el contenido de los que coinciden
   • Escanea subcarpetas recursivamente

{BLUE}══════════════════════════════════════════════{NC}
"""
    print(help_text)


def main():
    """Main function"""
    # Check for help flag first
    if '-h' in sys.argv or '--help' in sys.argv:
        show_help()
        sys.exit(0)

    # Check for version flag
    if '-V' in sys.argv or '--version' in sys.argv:
        print(f"idedup {__version__}")
        sys.exit(0)

    dry_run = '--dry-run' in sys.argv or '-n' in sys.argv
    verbose = '--verbose' in sys.argv or '-v' in sys.argv

    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}   {msg('title')}{NC}")
    print(f"{BLUE}   {msg('subtitle')}{NC}")
    print(f"{CYAN}   IS del Norte - isdelnorte.com{NC}")
    if dry_run:
        print(f"{YELLOW}   ⚠️  {msg('dry_run_mode')}{NC}")
    if verbose:
        print(f"{CYAN}   📋 {msg('verbose_mode')}{NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")

    # Select disk
    disk = select_disk()
    if not disk:
        sys.exit(1)

    # Select folder to CLEAN
    clean_folder = select_folder(disk)
    if not clean_folder:
        sys.exit(1)

    # Index entire disk (excluding folder to clean)
    disk_index = index_disk(disk, clean_folder)

    # Find duplicates in the folder to clean
    duplicates, total_size = find_duplicates_in_folder(clean_folder, disk_index)

    if not duplicates:
        print(f"\n{GREEN}✓ {msg('no_duplicates')}{NC}")
        print(f"\n{BLUE}══════════════════════════════════════════════{NC}")
        sys.exit(0)

    print(f"\n{YELLOW}⚠️  {msg('found_duplicates').format(count=len(duplicates), size=format_size(total_size))}{NC}")

    # Show duplicates or confirm deletion
    if dry_run:
        print(f"\n{CYAN}📋 {msg('would_delete')}:{NC}\n")
    else:
        if not ask_confirm(msg('confirm_delete').format(count=len(duplicates))):
            print(f"\n{YELLOW}{msg('cancelled')}{NC}")
            sys.exit(0)
        print(f"\n{CYAN}🗑️  {msg('deleting')}{NC}")

    deleted, errors = delete_duplicates(duplicates, dry_run, verbose)

    # Summary
    if dry_run:
        print(f"\n{YELLOW}⚠️  {msg('dry_run_done')}{NC}")
    else:
        print(f"\n{GREEN}✅ {msg('done')}{NC}")

    print(f"\n{CYAN}{msg('summary')}:{NC}")
    if dry_run:
        print(f"   {CYAN}→ {msg('would_delete')}: {deleted}{NC}")
    else:
        print(f"   {GREEN}✓ {msg('files_deleted')}: {deleted}{NC}")
    print(f"   {GREEN}✓ {msg('space_freed')}: {format_size(total_size)}{NC}")
    if errors > 0:
        print(f"   {RED}✗ {msg('errors')}: {errors}{NC}")

    print(f"\n{BLUE}══════════════════════════════════════════════{NC}")


if __name__ == "__main__":
    main()
