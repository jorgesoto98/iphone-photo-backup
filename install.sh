#!/bin/bash

# ============================================
# iPhone Photo Backup - Installer
# Respaldo de Fotos iPhone - Instalador
# ============================================

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m'

INSTALL_DIR="$HOME/.local/share/iphone-photo-backup"
SCRIPT_NAME="iphone_photo_backup.py"
COMMAND_NAME="ibackup"

echo -e "${BLUE}══════════════════════════════════════════════${NC}"
echo -e "${BLUE}   iPhone Photo Backup - Installer            ${NC}"
echo -e "${BLUE}   Respaldo de Fotos iPhone - Instalador      ${NC}"
echo -e "${BLUE}══════════════════════════════════════════════${NC}"
echo ""

# Check Python 3
echo -e "${CYAN}[1/4] Checking Python 3... / Verificando Python 3...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found / Python 3 no encontrado${NC}"
    echo ""
    echo "   Install from / Instala desde: https://www.python.org/downloads/"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo -e "${GREEN}   ✓ $PYTHON_VERSION${NC}"
echo ""

# Check/Install pymobiledevice3
echo -e "${CYAN}[2/4] Checking pymobiledevice3... / Verificando pymobiledevice3...${NC}"
if python3 -c "import pymobiledevice3" 2>/dev/null; then
    echo -e "${GREEN}   ✓ pymobiledevice3 installed / instalado${NC}"
else
    echo -e "${YELLOW}   Installing pymobiledevice3... / Instalando...${NC}"
    pip3 install pymobiledevice3 --quiet

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}   ✓ pymobiledevice3 installed / instalado${NC}"
    else
        echo -e "${RED}❌ Failed to install pymobiledevice3${NC}"
        echo "   Try manually / Intenta manualmente: pip3 install pymobiledevice3"
        exit 1
    fi
fi
echo ""

# Install script to permanent location
echo -e "${CYAN}[3/4] Installing script... / Instalando script...${NC}"

# Get the directory where install.sh is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

if [ ! -f "$SCRIPT_DIR/$SCRIPT_NAME" ]; then
    echo -e "${RED}❌ $SCRIPT_NAME not found in $SCRIPT_DIR${NC}"
    exit 1
fi

# Create install directory
mkdir -p "$INSTALL_DIR"

# Copy script
cp "$SCRIPT_DIR/$SCRIPT_NAME" "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/$SCRIPT_NAME"

echo -e "${GREEN}   ✓ Installed to / Instalado en: $INSTALL_DIR${NC}"
echo ""

# Create global command
echo -e "${CYAN}[4/4] Creating 'ibackup' command... / Creando comando 'ibackup'...${NC}"

# Check if /usr/local/bin exists
if [ ! -d "/usr/local/bin" ]; then
    sudo mkdir -p /usr/local/bin
fi

# Create symlink (requires sudo)
echo -e "${YELLOW}   Admin password required / Se requiere contraseña de admin${NC}"
sudo ln -sf "$INSTALL_DIR/$SCRIPT_NAME" "/usr/local/bin/$COMMAND_NAME"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}   ✓ Command created / Comando creado: $COMMAND_NAME${NC}"
else
    echo -e "${YELLOW}   ⚠ Could not create global command / No se pudo crear comando global${NC}"
    echo -e "   You can still run / Aún puedes ejecutar:"
    echo -e "   ${CYAN}python3 $INSTALL_DIR/$SCRIPT_NAME${NC}"
fi

echo ""
echo -e "${BLUE}══════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ Installation complete! / ¡Instalación completa!${NC}"
echo ""
echo -e "   Run with / Ejecuta con:"
echo -e "   ${CYAN}ibackup${NC}"
echo ""
echo -e "${BLUE}══════════════════════════════════════════════${NC}"
