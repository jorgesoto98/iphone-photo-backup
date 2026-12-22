# Respaldo iPhone

Respalda las fotos y videos de tu iPhone a un disco o a OneDrive desde tu Mac, y acomódalas por tema.
Gratis y de código abierto.

**[Descargar para Mac](https://github.com/jorgesoto98/iphone-photo-backup/releases/latest)** · [Cómo se usa](docs/guia.md) · [English](#english)

![Pantalla de inicio](docs/inicio.jpg)

## Qué hace

- **Respalda el iPhone** a un disco externo, por año y mes, con la fecha en que se tomó cada foto. Cada archivo se verifica.
- **Clasifica** por momentos: haces clic en un tema y el grupo entero queda en `Viajes/2024/Playa`. Todo se puede deshacer.
- **Muestra los videos en grande** al pasar el cursor, con audio y barra de avance.
- **Junta las fotos de tus chats de WhatsApp** con las demás.
- **Sube carpetas a OneDrive** directo desde el disco y compara cada archivo al terminar.
- **Todo pasa en tu Mac.** Tus fotos solo salen de ella si tú las subes a tu OneDrive.

| Clasificar | Ver un video |
|---|---|
| ![Clasificar](iphone_photo_backup/guia/clasificar.jpg) | ![Video en grande](docs/video.jpg) |

## Instalar

1. Baja el instalador de tu Mac desde [Descargas](https://github.com/jorgesoto98/iphone-photo-backup/releases/latest). Para saber cuál es, abre el menú  › **Acerca de esta Mac**:
   - Si dice **Chip Apple** (M1, M2, M3…): `Respaldo-iPhone-…-Apple-Silicon.dmg`
   - Si dice **Procesador Intel**: `Respaldo-iPhone-…-Intel.dmg`
2. Abre el archivo y arrastra **Respaldo iPhone** a **Aplicaciones**.
3. Ábrela desde Aplicaciones. La guía aparece la primera vez; después está en **Cómo se usa**.

Cuando macOS pida permiso para leer tu disco, toca **Permitir**. Requiere macOS 13 o posterior.

## Cómo se usa

La [guía con imágenes](docs/guia.md) explica paso a paso cómo respaldar el iPhone, clasificar, traer tus chats de WhatsApp,
subir a OneDrive y liberar espacio en el teléfono.

## Desde la Terminal

Las mismas funciones, con [uv](https://docs.astral.sh/uv/):

```bash
uv tool install --python 3.13 'iphone-photo-backup[ventana] @ git+https://github.com/jorgesoto98/iphone-photo-backup'
```

| Comando | Qué hace |
|---|---|
| `ibackup` | Respalda el iPhone, con preguntas en la Terminal |
| `ibackup-ventana` | Abre la ventana |
| `iorganize` | Acomoda fotos que ya tienes por año y mes |
| `idedup` | Encuentra y elimina duplicados |

Subir a OneDrive necesita [rclone](https://rclone.org) (`brew install rclone`); la app descargable ya lo incluye.

<details><summary>Detalle de <code>iorganize</code>, <code>idedup</code> y solución de problemas</summary>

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

</details>

## Desarrollo

```bash
git clone https://github.com/jorgesoto98/iphone-photo-backup.git && cd iphone-photo-backup
uv run --extra ventana --with pytest pytest          # pruebas
uv run --extra ventana ibackup-ventana               # la ventana
scripts/crear-dmg.sh                                 # los instaladores firmados
```

Las imágenes de la guía salen de la app real con fotos inventadas: `scripts/escenas.py` y `scripts/capturas.py`.

## Licencia

El código de este proyecto es [MIT](LICENSE). La app descargable incluye
[pymobiledevice3](https://github.com/doronz88/pymobiledevice3) (GPL-3.0), por lo que la app completa se distribuye bajo la GPL-3.0.
iPhone y macOS son marcas de Apple Inc.; este proyecto es independiente de Apple.

---

## English

Back up the photos and videos of your iPhone to an external disk or OneDrive from your Mac, then sort them by theme,
year and event. Free and open source.

**[Download for Mac](https://github.com/jorgesoto98/iphone-photo-backup/releases/latest)** (Apple Silicon or Intel, macOS 13+). Open the file, drag the app to Applications, and open it.
The window is in Spanish; the terminal commands follow your Mac's language.

- **Backup** by year and month, using the date each photo was taken; every file is verified and later runs copy only what is new
- **Sorting** by moments: one click sends a whole group to `Theme/Year/Event`, and every move can be undone
- **Video preview** on hover, with sound and seeking
- **WhatsApp chats**: the photos of exported chats are sorted with the rest
- **OneDrive**: folders go straight from the disk to the cloud

From the terminal, with [uv](https://docs.astral.sh/uv/):

```bash
uv tool install --python 3.13 'iphone-photo-backup[ventana] @ git+https://github.com/jorgesoto98/iphone-photo-backup'
ibackup            # backup, step by step
ibackup-ventana    # the window
```

<details><summary>Details of <code>iorganize</code>, <code>idedup</code> and troubleshooting</summary>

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

</details>

This project's code is [MIT](LICENSE). The downloadable app includes pymobiledevice3 (GPL-3.0), so the app as a whole is distributed under the GPL-3.0.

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
