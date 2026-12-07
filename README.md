# iPhone Photo Backup / Respaldo de Fotos iPhone

[English](#english) | [Español](#español)

---

## English

### Description

A fast, reliable tool to backup and organize photos from your iPhone to an external disk or a cloud folder (OneDrive, Dropbox, Google Drive) on macOS. Uses `pymobiledevice3` for direct device communication - no jailbreak required.

**Three commands included:**
- `ibackup` - Backup photos from iPhone to SSD
- `iorganize` - Organize existing photos into Year/Month folders
- `idedup` - Find and remove duplicate files

### Features

- **Real capture dates**: reads the iPhone Photos library and sorts everything into Year/Month by the date each photo was taken
- **Edited versions**: copies the edited photo or video next to the original (`IMG_1234_edited.jpg`)
- **Skips Recently Deleted**: what you already deleted stays out of the backup
- **Screenshots apart** (optional): in their own folder
- **Safe copy**: streamed in chunks, size-checked, then moved in place; names that repeat get `_2`, `_3`
- **Resumable**: a manifest in `_respaldo/` remembers what was copied; run it again and it copies only what is missing
- **Cloud folders**: pauses when the Mac runs low on space so you can free it
- **Free-up-space report**: an HTML page with what is backed up and verified, biggest first

### Requirements

- macOS (tested on Ventura, Sonoma, Sequoia)
- Python 3.8+
- iPhone with USB connection
- External disk, or a cloud folder synced to the Mac (OneDrive, Dropbox, Google Drive)

### Installation

#### Option 1: pip (Recommended)

```bash
pip install iphone-photo-backup
```

That's it! Now you can run `ibackup` from anywhere.

#### Option 2: From Source

```bash
# Clone the repository
git clone https://github.com/jorgesoto98/iphone-photo-backup.git
cd iphone-photo-backup

# Install in development mode
pip install -e .
```

### Usage

1. Connect your iPhone via USB
2. Unlock your iPhone and tap "Trust" if prompted
3. Connect your external SSD
4. Run:

```bash
ibackup
```

5. Select your destination disk
6. Choose to create a new folder or use an existing one
7. Confirm and wait for the backup to complete

### Window App

The same backup in a native macOS window: the iPhone and the destination side by side, what is
missing per year, live progress with speed and time left, and thumbnails of the photos as they are copied.

```bash
pip3 install --user -e '.[ventana]'   # adds pywebview
./crear-app.sh                        # creates ~/Applications/Respaldo iPhone.app
```

Open **Respaldo iPhone** from Applications, or run `ibackup-ventana`. The window is in Spanish.

### Organizing Photos (iorganize)

Organize your existing photos into folders by year and month:

```bash
iorganize
```

**Test mode (no files moved):**
```bash
iorganize --dry-run
```

The organizer will:
1. Ask which disk to use
2. Ask which folder to organize (with navigation)
3. Ask organization mode: Year only or Year/Month
4. Show preview and ask for confirmation
5. Move files into date folders

**Result structure (Year → Month):**
```
Photos/
├── 2024/          ← Year folder
│   ├── Jan/       ← Month folders inside
│   ├── Feb/
│   └── Dec/
├── 2023/
│   ├── Jan/
│   └── ...
└── 2022/
```

### Removing Duplicates (idedup)

Find and remove duplicate files that exist elsewhere on your disk:

```bash
idedup
```

**Test mode (no files deleted):**
```bash
idedup --dry-run
```

**Verbose mode (show all copy locations):**
```bash
idedup --dry-run --verbose
```

The deduplicator will:
1. Ask which disk to use
2. Ask which folder to CLEAN (remove duplicates from)
3. Index the entire disk for existing files
4. Find files in your folder that exist elsewhere on disk
5. Show what would be deleted and ask for confirmation
6. Delete only the duplicates (originals remain safe)

**How it works:**
- Scans the entire disk to build an index of all media files
- Compares files in your selected folder against the index
- Uses filename + size + partial content hash for accurate matching
- Only deletes files that have identical copies elsewhere

### How It Works (ibackup)

1. **Indexing**: lists the media files already at the destination (name and size only)
2. **Library**: reads `Photos.sqlite` from the iPhone for capture dates, screenshots, Recently Deleted and edits
3. **Listing**: reads every file in the iPhone's DCIM folder
4. **Comparing**: same name and size at the destination = already backed up
5. **Copying**: copies what is missing into Year/Month
6. **Report**: opens the free-up-space report

### Troubleshooting

**"No iPhone found"**
- Ensure iPhone is unlocked
- Tap "Trust" on the iPhone when prompted
- Try a different USB cable/port

**"No external disk found"**
- Check if the disk is mounted in Finder
- Ensure you have write permissions

---

## Español

### Descripción

Una herramienta rápida y confiable para respaldar y organizar fotos de tu iPhone a un SSD externo en macOS. Usa `pymobiledevice3` para comunicación directa con el dispositivo - no requiere jailbreak.

**Tres comandos incluidos:**
- `ibackup` - Respaldar fotos del iPhone al SSD
- `iorganize` - Organizar fotos existentes en carpetas Año/Mes
- `idedup` - Encontrar y eliminar archivos duplicados

### Características

- **Fecha real de cada foto**: lee la fototeca del iPhone y acomoda todo en Año/Mes según la fecha en que se tomó
- **Versiones editadas**: copia la foto o video editado junto al original (`IMG_1234_editada.jpg`)
- **Omite «Eliminados»**: lo que ya borraste se queda fuera del respaldo
- **Capturas de pantalla aparte** (opcional): en su propia carpeta
- **Copia segura**: por partes, verificada por tamaño y luego movida a su lugar; los nombres repetidos llevan `_2`, `_3`
- **Se puede retomar**: un registro en `_respaldo/` guarda lo copiado; al volver a correrlo solo copia lo que falta
- **Carpetas de la nube**: se pausa cuando falta espacio en la Mac para que lo liberes
- **Reporte para liberar espacio**: una página HTML con lo respaldado y verificado, de mayor a menor

### Requisitos

- macOS (probado en Ventura, Sonoma, Sequoia)
- Python 3.8+
- iPhone con conexión USB
- Disco externo, o una carpeta de la nube sincronizada en la Mac (OneDrive, Dropbox, Google Drive)

### Instalación

#### Opción 1: pip (Recomendado)

```bash
pip install iphone-photo-backup
```

¡Eso es todo! Ahora puedes ejecutar `ibackup` desde cualquier lugar.

#### Opción 2: Desde el Código Fuente

```bash
# Clonar el repositorio
git clone https://github.com/jorgesoto98/iphone-photo-backup.git
cd iphone-photo-backup

# Instalar en modo desarrollo
pip install -e .
```

### Uso

1. Conecta tu iPhone por USB
2. Desbloquea tu iPhone y toca "Confiar" si aparece
3. Conecta tu SSD externo
4. Ejecuta:

```bash
ibackup
```

5. Selecciona el disco destino
6. Elige crear una carpeta nueva o usar una existente
7. Confirma y espera a que termine el respaldo

### Ventana

El mismo respaldo en una ventana de Mac: el iPhone y el destino lado a lado, lo que falta por año,
el avance en vivo con velocidad y tiempo restante, y las miniaturas de las fotos conforme se copian.

```bash
pip3 install --user -e '.[ventana]'   # instala pywebview
./crear-app.sh                        # crea ~/Applications/Respaldo iPhone.app
```

Abre **Respaldo iPhone** desde Aplicaciones, o corre `ibackup-ventana`.

### Organizar Fotos (iorganize)

Organiza tus fotos existentes en carpetas por año y mes:

```bash
iorganize
```

**Modo prueba (sin mover archivos):**
```bash
iorganize --dry-run
```

El organizador:
1. Pregunta qué disco usar
2. Pregunta qué carpeta organizar (con navegación)
3. Pregunta modo: Solo año o Año/Mes
4. Muestra vista previa y pide confirmación
5. Mueve archivos a carpetas por fecha

**Estructura resultante (Año → Mes):**
```
Fotos/
├── 2024/          ← Carpeta del año
│   ├── Ene/       ← Carpetas de mes adentro
│   ├── Feb/
│   └── Dic/
├── 2023/
│   ├── Ene/
│   └── ...
└── 2022/
```

### Eliminar Duplicados (idedup)

Encuentra y elimina archivos duplicados que existen en otro lugar del disco:

```bash
idedup
```

**Modo prueba (sin eliminar archivos):**
```bash
idedup --dry-run
```

**Modo detallado (mostrar todas las ubicaciones):**
```bash
idedup --dry-run --verbose
```

El deduplicador:
1. Pregunta qué disco usar
2. Pregunta qué carpeta LIMPIAR (eliminar duplicados de aquí)
3. Indexa todo el disco buscando archivos existentes
4. Encuentra archivos en tu carpeta que existen en otro lugar
5. Muestra qué se eliminaría y pide confirmación
6. Elimina solo los duplicados (los originales quedan seguros)

**Cómo funciona:**
- Escanea todo el disco para crear un índice de archivos multimedia
- Compara archivos de la carpeta seleccionada contra el índice
- Usa nombre + tamaño + hash parcial para comparación precisa
- Solo elimina archivos que tienen copias idénticas en otro lugar

### Cómo Funciona (ibackup)

1. **Indexado**: lista los archivos multimedia que ya están en el destino (solo nombre y tamaño)
2. **Fototeca**: lee `Photos.sqlite` del iPhone para saber fechas, capturas, «Eliminados» y ediciones
3. **Listado**: lee todos los archivos de la carpeta DCIM del iPhone
4. **Comparación**: mismo nombre y tamaño en el destino = ya respaldado
5. **Copia**: copia lo que falta en Año/Mes
6. **Reporte**: abre el reporte para liberar espacio

### Solución de Problemas

**"No se encontró ningún iPhone"**
- Asegúrate de que el iPhone esté desbloqueado
- Toca "Confiar" en el iPhone cuando aparezca
- Prueba con otro cable/puerto USB

**"No se encontró ningún disco externo"**
- Verifica que el disco esté montado en Finder
- Asegúrate de tener permisos de escritura

---

## License / Licencia

MIT License - See [LICENSE](LICENSE) file

---

## Contributing / Contribuir

Contributions are welcome! Please feel free to submit a Pull Request.

¡Las contribuciones son bienvenidas! No dudes en enviar un Pull Request.

---

## Made by / Hecho por

<p align="center">
  <strong>IS del Norte</strong><br>
  Soluciones Tecnológicas / Technology Solutions<br>
  <a href="https://isdelnorte.com">isdelnorte.com</a>
</p>
