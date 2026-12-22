<img src="icono/icono-1024.png" width="88" height="88" alt="">

# Respaldo iPhone

Respalda las fotos y videos de tu iPhone a un disco o a OneDrive desde tu Mac, y acomódalas por tema.
Gratis y de código abierto.

**[Descargar para Mac](https://github.com/jorgesoto98/iphone-photo-backup/releases/latest)** · [Tutoriales](#tutoriales) · [Dudas frecuentes](#dudas-frecuentes) · [English](#english)

![Pantalla de inicio](docs/inicio.jpg)

## Qué hace

- **Respalda el iPhone** a un disco externo, por año y mes, con la fecha en que se tomó cada foto. Cada archivo se verifica.
- **Clasifica** por momentos: haces clic en un tema y el grupo entero queda en `Viajes/2024/Playa`. Todo se puede deshacer.
- **Una por una:** decide con las flechas del teclado o deslizando, para grupos donde hay de todo.
- **Vista previa** de fotos y videos junto a la cuadrícula, con audio y barra de avance.
- **Junta las fotos de tus chats de WhatsApp** con las demás.
- **Sube carpetas a OneDrive** directo desde el disco y compara cada archivo al terminar.
- **Todo pasa en tu Mac.** Tus fotos solo salen de ella si tú las subes a tu OneDrive.

## Instalar

1. Baja el instalador de tu Mac desde [Descargas](https://github.com/jorgesoto98/iphone-photo-backup/releases/latest). Para saber cuál es, abre el menú Apple › **Acerca de esta Mac**:
   - Si dice **Chip Apple** (M1, M2, M3…): `Respaldo-iPhone-…-Apple-Silicon.dmg`
   - Si dice **Procesador Intel**: `Respaldo-iPhone-…-Intel.dmg`
2. Abre el archivo y arrastra **Respaldo iPhone** a **Aplicaciones**.
3. Ábrela desde Aplicaciones. La guía aparece la primera vez; después está en **Cómo se usa**.

Cuando macOS pida permiso para leer tu disco, toca **Permitir**. Requiere macOS 13 o posterior.

## Tutoriales

Los mismos que trae la app en **Cómo se usa**.

<!-- tutoriales -->
| | Tutorial | Para qué |
|---|---|---|
| 1 | [Respaldar el iPhone](#1-respaldar-el-iphone) | Tus fotos y videos pasan al disco, en carpetas por año y mes. |
| 2 | [Clasificar fotos](#2-clasificar-fotos) | Pasa cada grupo de fotos a su tema, por ejemplo Viajes › 2024 › Playa. |
| 3 | [Una por una](#3-una-por-una) | Decide con las flechas del teclado, para grupos donde hay de todo. |
| 4 | [Chats de WhatsApp](#4-chats-de-whatsapp) | Las fotos de tus chats se clasifican igual que las demás. |
| 5 | [Subir a OneDrive](#5-subir-a-onedrive) | Una segunda copia en la nube, directo desde el disco. |
| 6 | [Liberar el iPhone](#6-liberar-el-iphone) | Con dos copias verificadas, recuperas espacio en el teléfono. |

### 1. Respaldar el iPhone

Tus fotos y videos pasan al disco, en carpetas por año y mes.

![Respaldar el iPhone](iphone_photo_backup/guia/respaldar.jpg)

1. Conecta el iPhone con su cable y desbloquéalo. Si pregunta, toca **Confiar** y escribe tu código.
2. Conecta un disco externo a la Mac.
3. En **Fotos del iPhone** toca **Copiar** y luego **Revisar qué falta**.
4. Revisa el resumen y confirma. Cada archivo se compara con el original al terminar.

> La primera vez, macOS pide permiso para leer el disco: toca **Permitir**. La próxima copia solo lleva lo nuevo.

### 2. Clasificar fotos

Pasa cada grupo de fotos a su tema, por ejemplo Viajes › 2024 › Playa.

![Clasificar fotos](docs/clasificar.gif)

1. Toca **Clasificar** y elige una carpeta.
2. Mira el grupo. Si va completo a un tema, haz clic en el tema de la derecha y elige si queda junto con las de su año o en su propia carpeta.
3. Para mover solo algunas, haz clic en ellas primero. Con mayúsculas eliges un tramo.
4. Detén el cursor sobre una foto o un video para verlo en la vista previa. Los videos suenan y se pueden adelantar.
5. Lo que ya no quieras va a **Por borrar**. Se elimina cuando tocas **Vaciar**.

**Ver un video antes de decidir:** detén el cursor encima y aparece en la vista previa. Avanza con la barra o salta de 10 en 10 segundos.

![Un video en la vista previa](docs/video.gif)

> Teclas: `1`–`9` tema · `⌫` por borrar · `←` `→` grupo · espacio amplía · `⌘Z` deshace · `⇧⌘Z` rehace.

### 3. Una por una

Decide con las flechas del teclado, para grupos donde hay de todo.

![Una por una](docs/una.gif)

1. Abre un grupo en **Clasificar** y toca **Una por una**.
2. `→` la manda a la carpeta que se ve en el botón azul. `←` la manda a **Por borrar**.
3. `↑` elige otra carpeta. La que elijas queda para la siguiente `→`.
4. `↓` la deja donde está, para decidir después.
5. También puedes arrastrar la foto, o deslizar dos dedos en el trackpad.

> `⌘Z` regresa a la anterior. Al terminar un grupo sigue el que viene.

### 4. Chats de WhatsApp

Las fotos de tus chats se clasifican igual que las demás.

![Chats de WhatsApp](iphone_photo_backup/guia/chats.jpg)

1. En WhatsApp abre el chat, toca su nombre y elige **Exportar chat**, con todos los archivos.
2. Mándalo a tu Mac con AirDrop o guárdalo en Archivos.
3. En la Mac, haz doble clic en el archivo .zip para abrirlo.
4. Crea una carpeta **Chats** en tu disco y arrastra ahí la del chat. Los grupos van en **Chats › Grupos**.
5. Abre **Clasificar**: el chat aparece en la lista.

> Al clasificar se mueven las fotos y los videos. El texto y los audios se quedan en la carpeta del chat.

### 5. Subir a OneDrive

Una segunda copia en la nube, directo desde el disco.

![Subir a OneDrive](iphone_photo_backup/guia/onedrive.jpg)

1. Toca **Conectar OneDrive** e inicia sesión en el navegador con tu cuenta personal. Microsoft pide el permiso a nombre de **rclone**, el programa que hace la subida.
2. Toca **Elegir carpetas** y marca lo que quieres subir, por ejemplo **Fotos**.
3. Toca **Subir** y deja la Mac encendida con el disco conectado.
4. Al terminar, cada archivo se compara con el de la nube.

> Conviene clasificar primero: si mueves carpetas después de subirlas, se suben otra vez en su lugar nuevo.

### 6. Liberar el iPhone

Con dos copias verificadas, recuperas espacio en el teléfono.

![Liberar el iPhone](iphone_photo_backup/guia/liberar.jpg)

1. Ten tus fotos en dos lugares: el disco y OneDrive, u otro disco.
2. Haz una copia nueva y toca **Abrir reporte**: lista lo respaldado, de lo más pesado a lo más ligero.
3. En el iPhone, abre Fotos y borra lo que ya está en el reporte.
4. En Fotos, baja a **Utilidades** › **Eliminado**, toca **Más** y **Eliminar todo**. En ese momento se libera el espacio.

> Si usas Fotos en iCloud, lo que borras en el iPhone también se borra en iCloud y en tus otros dispositivos.
<!-- /tutoriales -->

## Dudas frecuentes

**La app no ve mi iPhone.** Desbloquéalo, revisa que hayas tocado **Confiar** y prueba con otro cable: algunos solo cargan.

**La app no ve mi disco.** Ábrelo en Finder. Si tiene contraseña o huella, desbloquéalo primero. Revisa el permiso en
Ajustes del Sistema › Privacidad y seguridad › Archivos y carpetas › Respaldo iPhone.

**Moví fotos por error.** Toca **Deshacer**, arriba a la derecha. Debajo del botón dice cuál fue el último cambio. Si lo hiciste en otra
carpeta u otro día, la app te pregunta antes. **Rehacer** lo vuelve a poner como estaba.

**¿Dónde quedan mis fotos?** En tu disco, en la carpeta `Fotos`. Son archivos normales: los abres con Finder en cualquier Mac.

**¿Qué permiso le doy a OneDrive?** Ver y guardar archivos en tu cuenta. El permiso se guarda en tu Mac, en la configuración de
[rclone](https://rclone.org/onedrive/), y las fotos van directo de tu disco a Microsoft. Lo quitas cuando quieras en
[tu cuenta de Microsoft](https://account.live.com/consent/Manage).

**¿Cuánto cuesta?** La app es gratis. El espacio de OneDrive es el de tu propia cuenta.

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

Las imágenes y animaciones salen de la app real con fotos inventadas: `scripts/escenas.py` y `scripts/capturas.py`.
Los tutoriales de esta página se copian de la guía de la app con `scripts/tutoriales.py`.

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
- **One by one**: decide with the arrow keys or by swiping
- **Preview** of photos and videos beside the grid, with sound and seeking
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
