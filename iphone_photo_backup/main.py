#!/usr/bin/env python3
"""
iPhone Photo Backup Suite - Main CLI Entry Point
Suite de Respaldo de Fotos iPhone - Punto de entrada principal

IS del Norte - isdelnorte.com
"""

import sys
import argparse

# Version
__version__ = "1.0.0"

# Colors
BLUE = '\033[0;34m'
CYAN = '\033[0;36m'
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
NC = '\033[0m'


def get_version():
    """Return version string"""
    return f"iphone-photo-backup {__version__}"


def show_banner():
    """Show main banner"""
    banner = f"""
{BLUE}══════════════════════════════════════════════{NC}
{BLUE}   iPHONE PHOTO BACKUP SUITE{NC}
{CYAN}   IS del Norte - isdelnorte.com{NC}
{BLUE}══════════════════════════════════════════════{NC}

{CYAN}Comandos disponibles / Available commands:{NC}

   {GREEN}ibackup{NC}      Respaldar fotos del iPhone al SSD
                Backup photos from iPhone to SSD

   {GREEN}iorganize{NC}    Organizar fotos en carpetas Año/Mes
                Organize photos into Year/Month folders

   {GREEN}idedup{NC}       Encontrar y eliminar duplicados
                Find and remove duplicate files

{CYAN}Uso / Usage:{NC}

   iphoto backup       Ejecutar respaldo / Run backup
   iphoto organize     Organizar fotos / Organize photos
   iphoto dedup        Eliminar duplicados / Remove duplicates

   iphoto --version    Ver versión / Show version
   iphoto --help       Esta ayuda / This help

{CYAN}Comandos directos / Direct commands:{NC}

   ibackup -h          Ayuda de respaldo
   iorganize -h        Ayuda de organizador
   idedup -h           Ayuda de deduplicador

{BLUE}══════════════════════════════════════════════{NC}
"""
    print(banner)


def main():
    """Main entry point for the unified CLI"""
    parser = argparse.ArgumentParser(
        prog='iphoto',
        description='iPhone Photo Backup Suite - IS del Norte (isdelnorte.com)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  backup      Backup photos from iPhone to SSD
  organize    Organize photos into Year/Month folders
  dedup       Find and remove duplicate files

Examples:
  iphoto backup              Run iPhone backup
  iphoto organize --dry-run  Preview organization
  iphoto dedup -v            Remove duplicates (verbose)

Direct commands also available:
  ibackup, iorganize, idedup
"""
    )

    parser.add_argument(
        '-V', '--version',
        action='version',
        version=get_version()
    )

    parser.add_argument(
        'command',
        nargs='?',
        choices=['backup', 'organize', 'dedup'],
        help='Command to run'
    )

    parser.add_argument(
        '-n', '--dry-run',
        action='store_true',
        help='Simulate without making changes'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed output'
    )

    # If no arguments, show banner
    if len(sys.argv) == 1:
        show_banner()
        sys.exit(0)

    args = parser.parse_args()

    # Route to appropriate command
    if args.command == 'backup':
        from iphone_photo_backup.cli import main as backup_main
        # Remove 'backup' from argv so the subcommand doesn't see it
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        backup_main()

    elif args.command == 'organize':
        from iphone_photo_backup.organizer import main as organize_main
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        organize_main()

    elif args.command == 'dedup':
        from iphone_photo_backup.dedup import main as dedup_main
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        dedup_main()

    else:
        show_banner()


if __name__ == "__main__":
    main()
