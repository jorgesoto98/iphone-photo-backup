#!/usr/bin/env python3
"""
Photo Organizer - Organize photos by year and month
Organizador de Fotos - Organiza fotos por año y mes
"""

import os
import sys
import shutil
from datetime import datetime
from pathlib import Path

__version__ = "1.0.0"

# ============================================
# LANGUAGE DETECTION / DETECCIÓN DE IDIOMA
# ============================================

def get_system_language():
    """Detect system language / Detectar idioma del sistema"""
    lang = os.environ.get('LANG', '') or os.environ.get('LANGUAGE', '') or os.environ.get('LC_ALL', '')
    return 'es' if lang.startswith('es') else 'en'

LANG = get_system_language()

MESSAGES = {
    'en': {
        'title': 'PHOTO ORGANIZER BY DATE',
        'subtitle': 'Organize your photos into Year/Month folders',
        'searching_disks': 'Searching for external disks...',
        'no_disks': 'No external disks found. Connect an SSD/HDD and try again.',
        'select_disk': 'Select disk to organize',
        'select_folder': 'Select folder to organize',
        'current_folder': 'Organize this folder',
        'go_back': 'Go back',
        'no_subfolders': 'No subfolders in this directory',
        'select_mode': 'How do you want to organize?',
        'mode_year': 'By year only (2024/, 2023/, ...)',
        'mode_year_month': 'By year → month (2024/01-Jan/, 2024/02-Feb/, ...)',
        'scanning': 'Scanning files...',
        'found_files': 'Found {count} media files to organize',
        'no_files': 'No media files found in this folder',
        'confirm': 'Organize {count} files into date folders?',
        'organizing': 'Organizing files...',
        'moving': 'Moving',
        'done': 'Done! Files organized',
        'summary': 'Summary',
        'moved': 'Files moved',
        'skipped': 'Already organized',
        'errors': 'Errors',
        'cancelled': 'Operation cancelled',
        'enter_continue': 'Press ENTER to continue...',
        'invalid_option': 'Invalid option. Please try again.',
        'yes_default': '[ENTER = Yes, n = No]',
        'dry_run_mode': 'DRY RUN MODE - No files will be moved',
        'would_move': 'Would move',
        'dry_run_done': 'Dry run complete. No files were moved.',
        'to_folder': 'to',
    },
    'es': {
        'title': 'ORGANIZADOR DE FOTOS POR FECHA',
        'subtitle': 'Organiza tus fotos en carpetas Año/Mes',
        'searching_disks': 'Buscando discos externos...',
        'no_disks': 'No se encontraron discos externos. Conecta un SSD/HDD e intenta de nuevo.',
        'select_disk': 'Selecciona el disco a organizar',
        'select_folder': 'Selecciona la carpeta a organizar',
        'current_folder': 'Organizar esta carpeta',
        'go_back': 'Regresar',
        'no_subfolders': 'No hay subcarpetas en este directorio',
        'select_mode': '¿Cómo quieres organizar?',
        'mode_year': 'Solo por año (2024/, 2023/, ...)',
        'mode_year_month': 'Por año → mes (2024/01-Ene/, 2024/02-Feb/, ...)',
        'scanning': 'Escaneando archivos...',
        'found_files': 'Se encontraron {count} archivos multimedia para organizar',
        'no_files': 'No se encontraron archivos multimedia en esta carpeta',
        'confirm': '¿Organizar {count} archivos en carpetas por fecha?',
        'organizing': 'Organizando archivos...',
        'moving': 'Moviendo',
        'done': '¡Listo! Archivos organizados',
        'summary': 'Resumen',
        'moved': 'Archivos movidos',
        'skipped': 'Ya organizados',
        'errors': 'Errores',
        'cancelled': 'Operación cancelada',
        'enter_continue': 'Presiona ENTER para continuar...',
        'invalid_option': 'Opción inválida. Intenta de nuevo.',
        'yes_default': '[ENTER = Sí, n = No]',
        'dry_run_mode': 'MODO SIMULACIÓN - No se moverán archivos',
        'would_move': 'Se movería',
        'dry_run_done': 'Simulación completa. No se movieron archivos.',
        'to_folder': 'a',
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
    '.aae'  # iPhone sidecar files
}

MONTH_ABBREV = {
    'en': ['01-Jan', '02-Feb', '03-Mar', '04-Apr', '05-May', '06-Jun',
           '07-Jul', '08-Aug', '09-Sep', '10-Oct', '11-Nov', '12-Dec'],
    'es': ['01-Ene', '02-Feb', '03-Mar', '04-Abr', '05-May', '06-Jun',
           '07-Jul', '08-Ago', '09-Sep', '10-Oct', '11-Nov', '12-Dic']
}

# Old format for migration
MONTH_OLD = {
    'Ene': '01-Ene', 'Feb': '02-Feb', 'Mar': '03-Mar', 'Abr': '04-Abr',
    'May': '05-May', 'Jun': '06-Jun', 'Jul': '07-Jul', 'Ago': '08-Ago',
    'Sep': '09-Sep', 'Oct': '10-Oct', 'Nov': '11-Nov', 'Dic': '12-Dic',
    'Jan': '01-Jan', 'Apr': '04-Apr', 'Aug': '08-Aug', 'Dec': '12-Dec'
}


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

    return ssds


def format_size(size_bytes):
    """Format bytes as human readable"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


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
            choice = input(f"   [{msg('select_disk')} 1-{len(ssds)}]: ").strip()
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
        print(f"\n{CYAN}{msg('select_folder')}:{NC}")
        print(f"   📁 {current}\n")

        # Get subfolders
        try:
            subfolders = sorted([d for d in current.iterdir() if d.is_dir() and not d.name.startswith('.')])
        except PermissionError:
            subfolders = []

        options = []

        # Option to select current folder
        print(f"   {GREEN}1. ✓ {msg('current_folder')}{NC}")
        options.append(('current', current))

        # Option to go back (if not at base)
        if current != Path(base_path):
            print(f"   {YELLOW}2. ← {msg('go_back')}{NC}")
            options.append(('back', current.parent))
            start_idx = 3
        else:
            start_idx = 2

        # List subfolders
        if subfolders:
            for i, folder in enumerate(subfolders, start_idx):
                print(f"   {i}. 📁 {folder.name}/")
                options.append(('folder', folder))
        else:
            if len(options) == 1 or (len(options) == 2 and options[1][0] == 'back'):
                print(f"   {YELLOW}({msg('no_subfolders')}){NC}")

        print()

        while True:
            try:
                choice = input(f"   [{msg('select_folder')} 1-{len(options) + len(subfolders) - 1}]: ").strip()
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


def select_mode():
    """Select organization mode: year only or year+month"""
    print(f"\n{CYAN}{msg('select_mode')}{NC}\n")
    print(f"   1. 📅 {msg('mode_year')}")
    print(f"   2. 📅 {msg('mode_year_month')}")
    print()

    while True:
        try:
            choice = input(f"   [1-2]: ").strip()
            if choice == '1':
                return 'year'
            elif choice == '2':
                return 'year_month'
            print(f"{YELLOW}   {msg('invalid_option')}{NC}")
        except ValueError:
            print(f"{YELLOW}   {msg('invalid_option')}{NC}")


def ask_confirm(message):
    """Ask for confirmation with ENTER=Yes"""
    while True:
        response = input(f"\n{YELLOW}{message} {msg('yes_default')}: {NC}").strip().lower()
        if response == '' or response in ['y', 'yes', 's', 'si', 'sí']:
            return True
        elif response in ['n', 'no']:
            return False
        print(f"{YELLOW}   {msg('invalid_option')}{NC}")


def get_file_date(filepath):
    """Get file date from modification time"""
    try:
        mtime = os.path.getmtime(filepath)
        return datetime.fromtimestamp(mtime)
    except (OSError, ValueError):
        return None


def scan_files(folder):
    """Scan for media files in folder (not in subfolders that look like year/month)"""
    files = []
    folder = Path(folder)

    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith('.'):
            if item.suffix.lower() in MEDIA_EXTENSIONS:
                date = get_file_date(item)
                if date:
                    files.append({
                        'path': item,
                        'date': date,
                        'name': item.name
                    })

    return files


def organize_files(files, folder, mode, dry_run=False):
    """Move files into year/month folders"""
    folder = Path(folder)
    moved = 0
    skipped = 0
    errors = 0

    total = len(files)

    # For dry run, show first 20 examples
    examples_shown = 0
    max_examples = 20

    for i, file_info in enumerate(files, 1):
        filepath = file_info['path']
        date = file_info['date']

        # Determine destination folder
        if mode == 'year':
            dest_folder = folder / str(date.year)
        else:  # year_month
            month_name = MONTH_ABBREV[LANG][date.month - 1]
            dest_folder = folder / str(date.year) / month_name

        dest_file = dest_folder / filepath.name

        # Skip if already in correct folder
        if filepath.parent == dest_folder:
            skipped += 1
            continue

        # Skip if destination exists
        if dest_file.exists():
            skipped += 1
            continue

        if dry_run:
            # Just count and show examples
            moved += 1
            if examples_shown < max_examples:
                rel_dest = dest_folder.relative_to(folder)
                print(f"   {CYAN}→ {filepath.name} {msg('to_folder')} {rel_dest}/{NC}")
                examples_shown += 1
            elif examples_shown == max_examples:
                print(f"   {YELLOW}... (+{total - max_examples} more){NC}")
                examples_shown += 1
        else:
            try:
                # Create destination folder
                dest_folder.mkdir(parents=True, exist_ok=True)

                # Move file
                shutil.move(str(filepath), str(dest_file))
                moved += 1

                # Progress
                pct = int((i / total) * 100)
                print(f"\r   {CYAN}{msg('moving')}... {pct}% ({i}/{total}){NC}", end='', flush=True)

            except Exception as e:
                errors += 1

    if not dry_run:
        print()  # New line after progress
    return moved, skipped, errors


def show_help():
    """Show help message"""
    help_text = f"""
{BLUE}══════════════════════════════════════════════{NC}
{BLUE}   ORGANIZADOR DE FOTOS / PHOTO ORGANIZER{NC}
{CYAN}   IS del Norte - isdelnorte.com{NC}
{BLUE}══════════════════════════════════════════════{NC}

{CYAN}Uso / Usage:{NC}
   iorganize [opciones]

{CYAN}Opciones / Options:{NC}
   {GREEN}-n, --dry-run{NC}    Simula sin mover archivos
                     Simulate without moving files

   {GREEN}-h, --help{NC}       Muestra esta ayuda
                     Show this help message

   {GREEN}-V, --version{NC}    Muestra la versión
                     Show version

{CYAN}Ejemplos / Examples:{NC}
   iorganize              # Ejecutar normalmente
   iorganize --dry-run    # Simular primero (recomendado)
   iorganize -n

{CYAN}Modos de organización / Organization modes:{NC}
   • Por año: 2024/, 2023/, 2022/...
   • Por año y mes: 2024/01-Ene/, 2024/02-Feb/...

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
        print(f"iorganize {__version__}")
        sys.exit(0)

    # Check for --dry-run flag
    dry_run = '--dry-run' in sys.argv or '-n' in sys.argv

    print(f"{BLUE}══════════════════════════════════════════════{NC}")
    print(f"{BLUE}   {msg('title')}{NC}")
    print(f"{BLUE}   {msg('subtitle')}{NC}")
    print(f"{CYAN}   IS del Norte - isdelnorte.com{NC}")
    if dry_run:
        print(f"{YELLOW}   ⚠️  {msg('dry_run_mode')}{NC}")
    print(f"{BLUE}══════════════════════════════════════════════{NC}")

    # Select disk
    disk = select_disk()
    if not disk:
        sys.exit(1)

    # Select folder
    folder = select_folder(disk)
    if not folder:
        sys.exit(1)

    # Select organization mode
    mode = select_mode()

    # Scan files
    print(f"\n{CYAN}🔍 {msg('scanning')}{NC}")
    files = scan_files(folder)

    if not files:
        print(f"{YELLOW}⚠️  {msg('no_files')}{NC}")
        sys.exit(0)

    print(f"{GREEN}✓ {msg('found_files').format(count=len(files))}{NC}")

    # Confirm (skip in dry-run mode)
    if not dry_run:
        if not ask_confirm(msg('confirm').format(count=len(files))):
            print(f"\n{YELLOW}{msg('cancelled')}{NC}")
            sys.exit(0)

    # Organize
    if dry_run:
        print(f"\n{CYAN}📁 {msg('would_move')}:{NC}")
    else:
        print(f"\n{CYAN}📁 {msg('organizing')}{NC}")

    moved, skipped, errors = organize_files(files, folder, mode, dry_run)

    # Summary
    if dry_run:
        print(f"\n{YELLOW}⚠️  {msg('dry_run_done')}{NC}")
    else:
        print(f"\n{GREEN}✅ {msg('done')}{NC}")

    print(f"\n{CYAN}{msg('summary')}:{NC}")
    if dry_run:
        print(f"   {CYAN}→ {msg('would_move')}: {moved}{NC}")
    else:
        print(f"   {GREEN}✓ {msg('moved')}: {moved}{NC}")
    if skipped > 0:
        print(f"   {YELLOW}○ {msg('skipped')}: {skipped}{NC}")
    if errors > 0:
        print(f"   {RED}✗ {msg('errors')}: {errors}{NC}")

    print(f"\n{BLUE}══════════════════════════════════════════════{NC}")


if __name__ == "__main__":
    main()
