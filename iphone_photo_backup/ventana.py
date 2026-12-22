"""
Window app for ibackup: the same backup as the terminal command, shown step by step in a
native macOS window (pywebview + WKWebView).

Ventana de ibackup: el mismo respaldo que el comando de terminal, paso a paso en una
ventana de Mac. Usa las mismas funciones de cli.py; aquí solo se guarda el estado que la
página consulta cada medio segundo.
"""

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import __version__, cli, nube
from .clasificar import Clasificador, ErrorClasificar, carpeta_entrada, hay_que_clasificar
from .videos import ServidorVideos

HTML = Path(__file__).with_name("ventana.html")
CONFIG = Path.home() / "Library" / "Application Support" / "ibackup" / "ventana.json"
ESPERA_CUENTA = 300        # seconds to finish the Microsoft sign-in in the browser
THUMBS = Path.home() / "Library" / "Caches" / "ibackup" / "miniaturas"
PLAN_NUBE = 1024**4          # OneDrive personal: 1 TB. Cambia en ventana.json → "plan_nube_gb"
IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.dng', '.webp', '.gif'}

MODELOS = {
    "iPhone12,1": "iPhone 11", "iPhone12,3": "iPhone 11 Pro", "iPhone12,5": "iPhone 11 Pro Max",
    "iPhone12,8": "iPhone SE (2.ª gen.)", "iPhone13,1": "iPhone 12 mini", "iPhone13,2": "iPhone 12",
    "iPhone13,3": "iPhone 12 Pro", "iPhone13,4": "iPhone 12 Pro Max", "iPhone14,4": "iPhone 13 mini",
    "iPhone14,5": "iPhone 13", "iPhone14,2": "iPhone 13 Pro", "iPhone14,3": "iPhone 13 Pro Max",
    "iPhone14,6": "iPhone SE (3.ª gen.)", "iPhone14,7": "iPhone 14", "iPhone14,8": "iPhone 14 Plus",
    "iPhone15,2": "iPhone 14 Pro", "iPhone15,3": "iPhone 14 Pro Max", "iPhone15,4": "iPhone 15",
    "iPhone15,5": "iPhone 15 Plus", "iPhone16,1": "iPhone 15 Pro", "iPhone16,2": "iPhone 15 Pro Max",
    "iPhone17,3": "iPhone 16", "iPhone17,4": "iPhone 16 Plus", "iPhone17,1": "iPhone 16 Pro",
    "iPhone17,2": "iPhone 16 Pro Max", "iPhone17,5": "iPhone 16e",
}

PASOS = [
    ('destino', "Leer lo que ya hay en el destino"),
    ('conectar', "Conectar con el iPhone"),
    ('fototeca', "Leer la fototeca (fechas, capturas, ediciones)"),
    ('listar', "Listar las fotos y videos del iPhone"),
    ('ediciones', "Buscar las versiones editadas"),
    ('comparar', "Comparar con el respaldo"),
]


class Detenido(Exception):
    pass


def _leer_config():
    try:
        return json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def _guardar_config(data):
    """Write the whole configuration; to change some keys, use _cambiar_config."""
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def _cambiar_config(**cambios):
    _guardar_config(dict(_leer_config(), **cambios))


def _grupo(reldir):
    """'2024/03-Mar' → '2024'; screenshots and undated files get their own row."""
    first = reldir.split(os.sep)[0]
    if first == cli.SCREENSHOTS_FOLDER:
        return "Capturas"
    if first == cli.NO_DATE_FOLDER:
        return "Sin fecha"
    return first


def _miniatura(path, salida):
    """JPEG thumbnail with sips (photos) or Quick Look (videos). Returns a data: URL or None."""
    ext = Path(path).suffix.lower()
    try:
        if ext in IMAGE_EXT:
            subprocess.run(['sips', '-s', 'format', 'jpeg', '-Z', '320', path, '--out', str(salida)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=True)
            archivo = salida
        else:
            carpeta = Path(tempfile.mkdtemp(dir=THUMBS))
            subprocess.run(['qlmanage', '-t', '-s', '320', '-o', str(carpeta), path],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            hechas = list(carpeta.glob('*.png'))
            if not hechas:
                return None
            archivo = hechas[0]
        data = base64.b64encode(Path(archivo).read_bytes()).decode()
        mime = 'image/jpeg' if archivo == salida else 'image/png'
        return f"data:{mime};base64,{data}"
    except Exception:
        return None
    finally:
        for f in THUMBS.iterdir():
            shutil.rmtree(f, ignore_errors=True) if f.is_dir() else f.unlink(missing_ok=True)


def _data_url(jpeg):
    return f"data:image/jpeg;base64,{base64.b64encode(jpeg).decode()}" if jpeg else None


class Api:
    """Methods the page calls as pywebview.api.<name>(). Each runs in its own thread."""

    def __init__(self):
        self._window = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._worker = None
        self._run = 0
        self._manifest_fh = None
        self._items = None
        self._to_copy = None
        self._afc = None
        self._serial_info = None
        self._thumb_busy = False
        self._last_thumb = 0
        self._speed = deque(maxlen=40)
        self._proc = None              # running rclone, if any
        self._conexion = None          # rclone waiting for the Microsoft sign-in
        self._conexion_cancelada = False
        self._hilo_conexion = None
        self._caffeinate = None
        self._cla = None               # Clasificador of the open disk
        self._videos = None            # local server the page plays videos from
        self._estado = self._inicial()
        THUMBS.mkdir(parents=True, exist_ok=True)

    # ---------- state ----------

    def _inicial(self):
        cfg = _leer_config()
        return {
            'version': __version__,
            # inicio (copias) · preparar · analizando · plan · copiando · listo
            # carpetas · subiendo · subida_lista · clasificar
            'fase': 'inicio',
            'iphone': None,
            'aviso_iphone': None,
            'destinos': [],
            'carpeta': cfg.get('carpeta'),
            'separar_capturas': cfg.get('separar_capturas', True),
            'pasos': [{'id': k, 'texto': t, 'estado': 'espera', 'detalle': ''} for k, t in PASOS],
            'plan': None,
            'progreso': None,
            'recientes': [],
            'bloqueado': 0,
            'sin_espacio': None,
            'resultado': None,
            'error': None,
            'ultimo': None,
            'bloqueados': [],
            'nube': {'rclone': False, 'remoto': None, 'conectando': False},
            'subidas': cfg.get('subidas', {}),
            'pendiente': cfg.get('subida_pendiente'),
            'subida': None,
            'clasificar': None,
            'bienvenida': not cfg.get('bienvenida_vista'),
        }

    def _set(self, **kw):
        with self._lock:
            self._estado.update(kw)

    def _paso(self, pid, estado, detalle=None):
        with self._lock:
            for p in self._estado['pasos']:
                if p['id'] == pid:
                    p['estado'] = estado
                    if detalle is not None:
                        p['detalle'] = detalle

    def estado(self):
        with self._lock:
            return json.loads(json.dumps(self._estado, default=str))

    def bienvenida_vista(self):
        _cambiar_config(bienvenida_vista=True)
        self._set(bienvenida=False)
        return self.estado()

    # ---------- start screen ----------

    def buscar(self):
        """Refresh the iPhone and the destinations. Called every few seconds on the start screen."""
        destinos = []
        for path, kind in cli.detect_destinations():
            try:
                st = os.statvfs(path)
                total, libre = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
            except OSError:
                total = libre = 0
            nombre = os.path.basename(path)
            if kind == 'cloud':
                nombre = nombre.replace('OneDrive-Personal', 'OneDrive').replace('-', ' ')
            destino = {'ruta': path, 'tipo': kind, 'nombre': nombre, 'total': total, 'libre': libre,
                       'mac_libre': libre}
            if kind == 'cloud':
                cuenta = self._cuenta_nube(path)
                if cuenta:
                    destino.update(total=cuenta['total'], libre=cuenta['free'], usado=cuenta['used'], cuenta=True)
                else:
                    usado = self._usado_nube(path)
                    plan = int(_leer_config().get('plan_nube_gb', PLAN_NUBE / 1024**3) * 1024**3)
                    destino.update(total=plan, libre=max(plan - usado, 0), usado=usado, cuenta=False)
            destino['clasificable'] = kind == 'disk' and hay_que_clasificar(path, self._carpeta_en(path))
            destino['ultimo'] = self._ultimo_respaldo(self._carpeta_sugerida([destino]))
            destinos.append(destino)

        bloqueados = []
        for vol in sorted(Path('/Volumes').iterdir()):
            try:
                if (vol / 'This is Read Only partition.txt').exists() and not os.access(vol, os.W_OK):
                    bloqueados.append({'ruta': str(vol), 'nombre': vol.name})
            except OSError:
                pass

        iphone, aviso = None, None
        try:
            from pymobiledevice3.usbmux import list_devices
            devices = [d for d in list_devices() if getattr(d, 'connection_type', 'USB') == 'USB'] or list_devices()
            if devices:
                serial = devices[0].serial
                if self._serial_info and self._serial_info['serial'] == serial:
                    iphone = self._serial_info
                else:
                    iphone = self._info_iphone(serial)
                    self._serial_info = iphone
            else:
                self._serial_info = None
        except Exception as e:
            self._serial_info = None
            texto = f"{type(e).__name__} {e}"
            if 'Pair' in texto or 'Trust' in texto:
                aviso = "En el iPhone, toca «Confiar» y escribe tu código."
            else:
                aviso = "No se pudo leer el iPhone. Desbloquéalo y vuelve a conectar el cable."

        carpeta = self._estado['carpeta']
        if not carpeta or not any(carpeta.startswith(d['ruta']) for d in destinos):
            carpeta = self._carpeta_sugerida(destinos)
        cfg = _leer_config()
        rem = nube.remoto()
        self._set(iphone=iphone, aviso_iphone=aviso, destinos=destinos, carpeta=carpeta,
                  ultimo=self._ultimo_respaldo(carpeta), bloqueados=bloqueados,
                  subidas=cfg.get('subidas', {}), pendiente=cfg.get('subida_pendiente'))
        with self._lock:        # «conectando» is read here: the sign-in may end while this looks around
            self._estado['nube'] = {'rclone': bool(nube.rclone_bin()), 'remoto': rem,
                                    'conectando': self._estado['nube']['conectando']}
        return self.estado()

    def _cuenta_nube(self, raiz):
        """Real quota of the account when rclone is connected to it (rclone about).

        Only OneDrive personal for now: the folder OneDrive-Personal maps to an rclone remote
        of type onedrive / drive_type personal. Cached for five minutes; None if unavailable.
        """
        if 'OneDrive' not in os.path.basename(raiz):
            return None
        cache = getattr(self, '_cache_cuenta', None)
        if cache and time.time() - cache[0] < 300:
            return cache[1]
        dato = None
        rclone = nube.rclone_bin()
        if rclone:
            try:
                nombre = nube.remoto()
                if nombre:
                    out = subprocess.run([rclone, 'about', f'{nombre}:', '--json'], capture_output=True,
                                         text=True, timeout=20)
                    info = json.loads(out.stdout)
                    if info.get('total'):
                        dato = {'total': int(info['total']), 'free': int(info['free']), 'used': int(info['used'])}
            except (OSError, ValueError, subprocess.SubprocessError):
                dato = None
        self._cache_cuenta = (time.time(), dato)
        return dato

    def _usado_nube(self, raiz):
        """Bytes in the cloud folder. Online-only files report their real size, so this is
        what the account holds (minus its recycle bin). Cached for a minute."""
        cache = getattr(self, '_cache_nube', {})
        hit = cache.get(raiz)
        if hit and time.time() - hit[0] < 60:
            return hit[1]
        total = 0
        for root, dirs, files in os.walk(raiz):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in files:
                try:
                    total += os.lstat(os.path.join(root, f)).st_size
                except OSError:
                    pass
        cache[raiz] = (time.time(), total)
        self._cache_nube = cache
        return total

    def _ultimo_respaldo(self, carpeta):
        """Files recorded in this folder's manifest and the date of the last one."""
        if not carpeta:
            return None
        path = os.path.join(carpeta, cli.STATE_DIR, cli.MANIFEST_NAME)
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return None
        cache = getattr(self, '_cache_ultimo', {})
        hit = cache.get(path)
        if hit and hit[0] == mtime:
            return hit[1]
        registros = cli.load_manifest(carpeta)
        fechas = [r.get('at') for r in registros.values() if r.get('at')]
        dato = {'archivos': len(registros), 'fecha': max(fechas) if fechas else None}
        cache[path] = (mtime, dato)
        self._cache_ultimo = cache
        return dato

    def _info_iphone(self, serial):
        from pymobiledevice3.lockdown import create_using_usbmux
        lockdown = create_using_usbmux(serial=serial)
        valores = lockdown.all_values
        info = {
            'serial': serial,
            'nombre': lockdown.display_name,
            'modelo': MODELOS.get(valores.get('ProductType'), valores.get('ProductType', 'iPhone')),
            'ios': valores.get('ProductVersion', ''),
            'total': 0, 'libre': 0,
        }
        try:
            uso = lockdown.get_value(domain='com.apple.disk_usage')
            info['total'] = int(uso.get('TotalDataCapacity') or uso.get('TotalDiskCapacity') or 0)
            info['libre'] = int(uso.get('TotalDataAvailable') or 0)
        except Exception:
            pass
        return info

    def _carpeta_sugerida(self, destinos):
        """The backup folder that already exists on one of these, or the one to create."""
        opciones = [carpeta_entrada(d['ruta']) for d in destinos]
        return next((c for c in opciones if os.path.isdir(c)), opciones[0] if opciones else None)

    def _carpeta_en(self, ruta):
        """The backup folder on this disk: the one the person chose last, if it lives there."""
        guardada = _leer_config().get('carpeta')
        if guardada and (guardada == ruta or guardada.startswith(ruta + os.sep)):
            return guardada
        return self._carpeta_sugerida([{'ruta': ruta}])

    def ir_copia(self, ruta):
        """Open the iPhone → `ruta` copy: keep the saved folder if it lives there."""
        carpeta = self._carpeta_en(ruta)
        self._set(fase='preparar', carpeta=carpeta, ultimo=self._ultimo_respaldo(carpeta), error=None)
        return self.estado()

    def elegir_carpeta(self):
        import webview
        inicio = self._estado['carpeta'] or "/Volumes"
        while inicio and not os.path.isdir(inicio):
            inicio = os.path.dirname(inicio)
        elegida = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=inicio or "/Volumes")
        if elegida:
            ruta = elegida[0] if isinstance(elegida, (list, tuple)) else elegida
            self._set(carpeta=ruta, ultimo=self._ultimo_respaldo(ruta))
        return self.estado()

    def separar_capturas(self, valor):
        self._set(separar_capturas=bool(valor))
        return self.estado()

    # ---------- analysis ----------

    def _raiz(self, carpeta):
        """The detected disk or cloud folder that holds `carpeta` (the whole of it is indexed)."""
        mejor = None
        for d in self._estado['destinos']:
            if carpeta == d['ruta'] or carpeta.startswith(d['ruta'] + os.sep):
                if mejor is None or len(d['ruta']) > len(mejor['ruta']):
                    mejor = d
        return mejor

    def analizar(self):
        if self._worker and self._worker.is_alive():
            return self.estado()
        carpeta = self._estado['carpeta']
        raiz = self._raiz(carpeta) if carpeta else None
        if not raiz or not self._estado['iphone']:
            self._set(error="Elige un iPhone conectado y una carpeta en un disco o en la nube.")
            return self.estado()
        _cambiar_config(carpeta=carpeta, separar_capturas=self._estado['separar_capturas'])
        self._stop.clear()
        base = self._inicial()
        self._set(fase='analizando', pasos=base['pasos'], plan=None, progreso=None, recientes=[],
                  resultado=None, error=None, sin_espacio=None)
        self._run += 1
        self._worker = threading.Thread(target=self._analizar, args=(carpeta, raiz, self._run), daemon=True)
        self._worker.start()
        return self.estado()

    def _on_locked(self):
        self._set(bloqueado=time.time())
        for _ in range(30):
            if self._stop.is_set():
                raise Detenido()
            time.sleep(0.1)

    def _sigue(self, run):
        """Stop between steps when the user cancelled or went back."""
        if self._stop.is_set() or run != self._run:
            raise Detenido()

    def _analizar(self, carpeta, raiz, run):
        try:
            cli.keep_mac_awake()
            serial = self._estado['iphone']['serial']
            os.makedirs(carpeta, exist_ok=True)

            self._paso('destino', 'activo')
            index = cli.index_destination(raiz['ruta'])
            self._paso('destino', 'hecho', f"{len(index):,} archivos en {raiz['nombre']}")

            self._sigue(run)
            self._paso('conectar', 'activo')
            self._afc = cli.connect_afc(serial, quiet=True, on_locked=self._on_locked)
            self._set(bloqueado=0)
            self._paso('conectar', 'hecho', self._estado['iphone']['nombre'])

            self._sigue(run)
            self._paso('fototeca', 'activo')
            assets = cli.read_library(self._afc, serial)
            if assets:
                vivos = [a for a in assets.values() if not a.trashed]
                self._paso('fototeca', 'hecho',
                           f"{sum(not a.is_video for a in vivos):,} fotos · {sum(a.is_video for a in vivos):,} videos")
            else:
                self._paso('fototeca', 'aviso', "Sin fototeca: se usará la fecha de cada archivo")

            self._sigue(run)
            self._paso('listar', 'activo')
            files, listing_errors = cli.list_iphone(self._afc)
            if not files:
                raise RuntimeError("El iPhone no mostró fotos. Desbloquéalo y vuelve a intentar.")
            detalle = f"{len(files):,} archivos · {cli.human_size(sum(f[3] for f in files))}"
            self._paso('listar', 'aviso' if listing_errors else 'hecho',
                       detalle + (f" · {len(listing_errors)} sin leer" if listing_errors else ""))
            self._listing_errors = listing_errors

            self._sigue(run)
            self._paso('ediciones', 'activo')
            separar = bool(self._estado['separar_capturas'] and assets)
            items = cli.build_items(self._afc, files, assets, separar)
            ediciones = sum(1 for i in items if cli.EDIT_SUFFIX in i['name'])
            self._paso('ediciones', 'hecho', f"{ediciones:,} editadas" if ediciones else "Ninguna")

            self._sigue(run)
            self._paso('comparar', 'activo')
            manifest = cli.load_manifest(carpeta)
            self._manifest_fh = cli.open_manifest(carpeta)
            to_copy = cli.plan_copies(items, index, manifest, carpeta, self._manifest_fh)
            self._items, self._to_copy = items, to_copy
            self._carpeta, self._is_cloud = carpeta, raiz['tipo'] == 'cloud'
            self._paso('comparar', 'hecho', f"{len(to_copy):,} por copiar")

            self._sigue(run)
            self._set(fase='plan', plan=self._resumen_plan(items, to_copy, carpeta))
        except Detenido:
            if run == self._run:
                self._cerrar_manifest()
        except Exception as e:
            if run != self._run:
                return
            self._cerrar_manifest()
            for p in self._estado['pasos']:
                if p['estado'] == 'activo':
                    self._paso(p['id'], 'error', str(e))
            self._set(error=self._explicar(e))

    def _explicar(self, e):
        texto = f"{type(e).__name__} {e}"
        if 'PasswordProtected' in texto or 'PasswordRequired' in texto:
            return "El iPhone está bloqueado. Desbloquéalo y vuelve a revisar."
        if 'NoDevice' in texto or 'ConnectionFailed' in texto or 'not found' in texto.lower():
            return "Se perdió la conexión con el iPhone. Revisa el cable y vuelve a revisar."
        return str(e) or type(e).__name__

    def _resumen_plan(self, items, to_copy, carpeta):
        por_copiar = {id(i) for i in to_copy}
        anios = {}
        descartadas = sum(1 for i in items if i.get('discarded'))
        items = [i for i in items if not i.get('discarded')]
        for i in items:
            g = _grupo(i['reldir'])
            fila = anios.setdefault(g, {'grupo': g, 'resp': 0, 'resp_bytes': 0, 'copiar': 0, 'copiar_bytes': 0})
            if id(i) in por_copiar:
                fila['copiar'] += 1
                fila['copiar_bytes'] += i['size']
            else:
                fila['resp'] += 1
                fila['resp_bytes'] += i['size']
        orden = sorted(anios.values(), key=lambda f: (not f['grupo'].isdigit(), f['grupo']), reverse=False)
        numericos = sorted([f for f in orden if f['grupo'].isdigit()], key=lambda f: f['grupo'], reverse=True)
        otros = [f for f in orden if not f['grupo'].isdigit()]
        bytes_copiar = sum(i['size'] for i in to_copy)
        libre = cli.free_bytes(carpeta)
        tipos = Counter(Path(i['name']).suffix.lower() in cli.VIDEO_EXTENSIONS for i in to_copy)
        return {
            'total': len(items),
            'total_bytes': sum(i['size'] for i in items),
            'copiar': len(to_copy),
            'copiar_bytes': bytes_copiar,
            'reemplazar': sum(1 for i in to_copy if i.get('kind') == 'replace'),
            'ya': len(items) - len(to_copy),
            'descartadas': descartadas,
            'fotos': tipos[False],
            'videos': tipos[True],
            'libre': libre,
            'cabe': libre > bytes_copiar + (cli.CLOUD_SPACE_MARGIN if self._is_cloud else cli.DISK_SPACE_MARGIN),
            'nube': self._is_cloud,
            'minutos': round(bytes_copiar / (35 * 1024**2) / 60) if bytes_copiar else 0,
            'anios': numericos + otros,
            'carpeta': carpeta,
        }

    # ---------- copy ----------

    def copiar(self):
        if self._estado['fase'] != 'plan' or not self._to_copy:
            return self.estado()
        self._stop.clear()
        self._speed.clear()
        total = sum(i['size'] for i in self._to_copy)
        self._set(fase='copiando', progreso={
            'hechos': 0, 'total': len(self._to_copy), 'bytes': 0, 'total_bytes': total,
            'velocidad': 0, 'restante': None, 'actual': '', 'errores': 0, 'deteniendo': False,
            'inicio': time.time(),
        })
        self._worker = threading.Thread(target=self._copiar, daemon=True)
        self._worker.start()
        return self.estado()

    def _on_progress(self, stats, item):
        ahora = time.time()
        self._speed.append((ahora, stats['bytes']))
        t0, b0 = self._speed[0]
        velocidad = (stats['bytes'] - b0) / (ahora - t0) if ahora - t0 > 1 else 0
        with self._lock:
            p = self._estado['progreso']
            p.update(hechos=stats['done'], bytes=stats['bytes'], errores=stats['errors'])
            if velocidad:
                p['velocidad'] = velocidad
                p['restante'] = (p['total_bytes'] - stats['bytes']) / velocidad
            if item is not None:
                p['actual'] = os.path.relpath(item['target'], self._carpeta)
            self._estado['bloqueado'] = 0
            self._estado['sin_espacio'] = None
        if item is not None and not self._thumb_busy and ahora - self._last_thumb > 1.2:
            self._thumb_busy = True
            self._last_thumb = ahora
            threading.Thread(target=self._hacer_miniatura, args=(item,), daemon=True).start()

    def _hacer_miniatura(self, item):
        try:
            url = _miniatura(item['target'], THUMBS / "m.jpg")
            if url:
                es_video = Path(item['name']).suffix.lower() in cli.VIDEO_EXTENSIONS
                with self._lock:
                    rec = self._estado['recientes']
                    rec.insert(0, {'src': url, 'nombre': item['name'], 'video': es_video})
                    del rec[10:]
        finally:
            self._thumb_busy = False

    def _on_low_space(self, libre, is_cloud):
        if not is_cloud:
            self._set(sin_espacio={'libre': libre, 'nube': False})
            return False
        self._set(sin_espacio={'libre': libre, 'nube': True})
        for _ in range(100):
            if self._stop.is_set():
                return False
            time.sleep(0.1)
        return True

    def _copiar(self):
        errores, pendientes, nuevos, reemplazados = [], 0, 0, 0
        try:
            nuevos, reemplazados, errores, pendientes, self._afc = cli.copy_files(
                self._afc, self._estado['iphone']['serial'], self._to_copy, self._carpeta,
                self._is_cloud, self._manifest_fh, on_progress=self._on_progress, stop=self._stop,
                on_locked=self._on_locked, on_low_space=self._on_low_space)
        except Exception as e:
            self._set(error=self._explicar(e))
        finally:
            self._cerrar_manifest()
        self._terminar(nuevos, reemplazados, errores, pendientes)

    def _terminar(self, nuevos, reemplazados, errores, pendientes):
        verified, pend_count, pend_bytes = cli.verify_items(self._items, self._carpeta)
        reporte = cli.make_report(self._items, self._carpeta, self._estado['iphone']['nombre'], open_report=False)
        log = None
        listing_errors = getattr(self, '_listing_errors', [])
        if errores or listing_errors:
            log = str(cli.write_error_log(errores, listing_errors))
        anios = Counter()
        for r in verified:
            anios[str(r['date'].year) if r['date'] else 'Sin fecha'] += r['size']
        self._set(fase='listo', sin_espacio=None, bloqueado=0, resultado={
            'nuevos': nuevos, 'reemplazados': reemplazados, 'errores': len(errores),
            'pendientes': pendientes, 'verificados': len(verified),
            'verificados_bytes': sum(r['size'] for r in verified),
            'sin_verificar': pend_count, 'sin_verificar_bytes': pend_bytes,
            'reporte': reporte, 'log': log, 'carpeta': self._carpeta,
            'detenido': self._stop.is_set(), 'nube': self._is_cloud,
        })

    def detener(self):
        self._stop.set()
        with self._lock:
            if self._estado.get('progreso'):
                self._estado['progreso']['deteniendo'] = True
        return self.estado()

    def _cerrar_manifest(self):
        if self._manifest_fh:
            try:
                self._manifest_fh.close()
            except OSError:
                pass
            self._manifest_fh = None

    # ---------- OneDrive account ----------

    def conectar_onedrive(self):
        """Microsoft sign-in in the browser; rclone keeps the permission on this Mac only."""
        if not nube.rclone_bin():
            return self.estado()
        with self._lock:
            if self._estado['nube']['conectando']:
                return self.estado()
            self._estado['nube'] = dict(self._estado['nube'], conectando=True)
            self._estado['error'] = None
            self._conexion_cancelada = False

        def esperar():
            aviso = None
            try:
                proc, nombre = nube.conectar()
                self._conexion = proc
                if self._conexion_cancelada:
                    self._parar_conexion()
                try:
                    proc.wait(timeout=ESPERA_CUENTA)
                except subprocess.TimeoutExpired:
                    self._parar_conexion()
                tipo = nube.cuenta(nombre)
                if tipo != 'personal':
                    nube.olvidar(nombre)
                    if tipo:
                        aviso = "Esa cuenta es de trabajo o escuela. Conecta una cuenta personal de OneDrive."
                    elif not self._conexion_cancelada:
                        aviso = "OneDrive quedó sin conectar. Toca «Conectar OneDrive» para intentarlo otra vez."
            except (OSError, subprocess.SubprocessError):
                aviso = "No se pudo abrir el inicio de sesión de OneDrive. Inténtalo otra vez."
            self._conexion = None
            self._cache_cuenta = None
            rem = nube.remoto(fresco=True)
            with self._lock:
                self._estado['nube'] = {'rclone': True, 'remoto': rem, 'conectando': False}
                if aviso:
                    self._estado['error'] = aviso

        self._hilo_conexion = threading.Thread(target=esperar, daemon=True)
        self._hilo_conexion.start()
        return self.estado()

    def cancelar_onedrive(self):
        self._conexion_cancelada = True
        self._parar_conexion()
        return self.estado()

    def _parar_conexion(self):
        proc = self._conexion
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    # ---------- disk → OneDrive ----------

    def ir_subida(self, disco):
        """Folder picker for uploading `disco` to OneDrive. Sizes fill in as they are measured."""
        if self._worker and self._worker.is_alive():
            return self.estado()
        rem, vencio = nube.remoto(), False
        while rem and nube.vencida(rem):
            rem, vencio = nube.remoto(fresco=True), True
        if not rem or not os.path.isdir(disco):
            with self._lock:
                self._estado['nube'] = dict(self._estado['nube'], remoto=rem)
            self._set(error="El permiso de OneDrive venció. Toca «Conectar OneDrive» para renovarlo." if vencio and not rem
                      else "Conecta el disco y tu cuenta de OneDrive.")
            return self.estado()
        pend = _leer_config().get('subida_pendiente') or {}
        seleccion = pend.get('seleccion', []) if pend.get('disco') == disco else []
        filas = [self._fila(disco, n, 0) for n in nube.subcarpetas(disco)]
        if not seleccion:
            seleccion = [f['rel'] for f in filas if f['rel'] == 'Fotos']
        self._set(fase='subida_carpetas', error=None, subida={
            'disco': disco, 'nombre': os.path.basename(disco), 'remoto': rem,
            'filas': filas, 'seleccion': seleccion, 'progreso': None, 'resultado': None,
            'velocidad_previa': _leer_config().get('velocidad_subida')})
        self._run += 1
        threading.Thread(target=self._medir, args=([f['rel'] for f in filas], self._run), daemon=True).start()
        # a saved selection of subfolders: open their parents so they show in the list
        for rel in seleccion:
            partes = rel.split('/')
            for k in range(1, len(partes)):
                padre = '/'.join(partes[:k])
                fila = self._fila_get(padre)
                if fila and not fila['abierta']:
                    self.abrir_carpeta(padre)
        return self.estado()

    def _fila(self, disco, rel, nivel):
        ruta = os.path.join(disco, rel)
        return {'rel': rel, 'nombre': os.path.basename(rel), 'nivel': nivel,
                'bytes': None, 'archivos': None, 'nube': None,
                'bloqueada': nube.no_subible(ruta),
                'tiene_hijos': bool(nube.subcarpetas(ruta)), 'abierta': False}

    def _medir(self, rels, run):
        """Local size first (fast, from the disk), then what OneDrive already has."""
        sub = self._estado['subida']
        disco, rem = sub['disco'], sub['remoto']
        sigue = lambda: self._run == run
        for rel in rels:
            if not sigue():
                return
            b, n = nube.medir(os.path.join(disco, rel), sigue)
            self._fila_set(rel, bytes=b, archivos=n)
        for rel in rels:
            if not sigue():
                return
            fila = self._fila_get(rel)
            if fila and not fila['bloqueada']:
                r = nube.en_nube(rem, rel)
                if r is not None:
                    self._fila_set(rel, nube={'bytes': r[0], 'archivos': r[1]})

    def _fila_get(self, rel):
        with self._lock:
            sub = self._estado.get('subida') or {}
            return next((f for f in sub.get('filas', []) if f['rel'] == rel), None)

    def _fila_set(self, rel, **kw):
        with self._lock:
            sub = self._estado.get('subida') or {}
            for f in sub.get('filas', []):
                if f['rel'] == rel:
                    f.update(kw)

    def abrir_carpeta(self, rel):
        """Show or hide the folders inside `rel` in the list."""
        with self._lock:
            sub = self._estado['subida']
            filas = sub['filas']
            i = next(k for k, f in enumerate(filas) if f['rel'] == rel)
            padre = filas[i]
            if padre['abierta']:
                padre['abierta'] = False
                sub['filas'] = [f for f in filas if not f['rel'].startswith(rel + '/')]
                return json.loads(json.dumps(self._estado, default=str))
            padre['abierta'] = True
            hijos = [self._fila(sub['disco'], f"{rel}/{n}", padre['nivel'] + 1)
                     for n in nube.subcarpetas(os.path.join(sub['disco'], rel))]
            sub['filas'] = filas[:i + 1] + hijos + filas[i + 1:]
            run = self._run
        threading.Thread(target=self._medir, args=([h['rel'] for h in hijos], run), daemon=True).start()
        return self.estado()

    def seleccionar(self, rels):
        with self._lock:
            self._estado['subida']['seleccion'] = list(rels)
        return self.estado()

    def elegir_disco(self, disco):
        return self.ir_subida(disco)

    def subir(self):
        if self._worker and self._worker.is_alive():
            return self.estado()
        sub = self._estado['subida']
        filas = {f['rel']: f for f in sub['filas']}
        rels = [r for r in sub['seleccion'] if r in filas and not filas[r]['bloqueada']]
        if not rels or any(filas[r]['bytes'] is None for r in rels):
            return self.estado()
        cfg = _leer_config()
        cfg['subida_pendiente'] = {'disco': sub['disco'], 'seleccion': rels}
        _guardar_config(cfg)
        carpetas = [{'rel': r, 'nombre': r.replace('/', ' › '), 'bytes': filas[r]['bytes'],
                     'archivos': filas[r]['archivos'], 'hecho': 0, 'hechos': 0, 'estado': 'espera'}
                    for r in rels]
        with self._lock:
            sub['progreso'] = {'carpetas': carpetas, 'fase': 'subiendo', 'velocidad': 0, 'actual': '',
                               'errores': 0, 'ultimo_error': '', 'pausado': False,
                               'bytes': 0, 'total_bytes': sum(c['bytes'] for c in carpetas),
                               'archivos': 0, 'total_archivos': sum(c['archivos'] for c in carpetas)}
            self._estado['fase'] = 'subiendo'
            self._estado['error'] = None
        self._stop.clear()
        self._run += 1
        self._worker = threading.Thread(target=self._subir, args=(self._run,), daemon=True)
        self._worker.start()
        return self.estado()

    def pausar(self):
        self._stop.set()
        self._parar_rclone()
        return self.estado()

    def seguir(self):
        """Resume a paused upload: finished folders stay done, the rest picks up where it was."""
        if self._worker and self._worker.is_alive():
            return self.estado()
        with self._lock:
            prog = (self._estado.get('subida') or {}).get('progreso')
            if not prog:
                return json.loads(json.dumps(self._estado, default=str))
            prog.update(pausado=False, errores=0, ultimo_error='')
            self._estado['error'] = None
        self._stop.clear()
        self._run += 1
        self._worker = threading.Thread(target=self._subir, args=(self._run,), daemon=True)
        self._worker.start()
        return self.estado()

    def _parar_rclone(self):
        proc = self._proc
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def _prog(self, **kw):
        with self._lock:
            self._estado['subida']['progreso'].update(kw)

    def _carpeta_prog(self, i, **kw):
        with self._lock:
            prog = self._estado['subida']['progreso']
            prog['carpetas'][i].update(kw)
            prog['bytes'] = sum(c['hecho'] for c in prog['carpetas'])
            prog['archivos'] = sum(c['hechos'] for c in prog['carpetas'])

    def _subir(self, run):
        sub = self._estado['subida']
        disco, rem = sub['disco'], sub['remoto']
        carpetas = sub['progreso']['carpetas']
        self._caffeinate = subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
        inicio, verificados, problemas = time.time(), 0, []
        try:
            for i, c in enumerate(carpetas):
                if c['estado'] == 'listo':
                    continue
                origen = os.path.join(disco, c['rel'])
                if not os.path.isdir(origen):
                    raise RuntimeError(f"Se desconectó {sub['nombre']}. Conéctalo y toca «Seguir».")
                # 1. upload what is missing
                self._carpeta_prog(i, estado='comparando')
                self._proc = nube.copiar(origen, rem, c['rel'])
                comparado = False
                for ev in nube.lineas(self._proc):
                    if self._run != run:
                        break
                    if 'now starting transfers' in ev.get('msg', ''):
                        comparado = True
                        self._carpeta_prog(i, estado='subiendo')
                    if ev.get('level') == 'error':
                        with self._lock:
                            prog = self._estado['subida']['progreso']
                            prog['errores'] += 1
                            prog['ultimo_error'] = f"{ev.get('object', '')}: {ev.get('msg', '')}".strip(': ')
                    st = ev.get('stats')
                    if st and not comparado and (st.get('transferring') or st.get('transfers')):
                        comparado = True
                        self._carpeta_prog(i, estado='subiendo')
                    if st and comparado:
                        falta = max(0, st.get('totalBytes', 0) - st.get('bytes', 0))
                        faltan = max(0, st.get('totalTransfers', 0) - st.get('transfers', 0))
                        ahora = (st.get('transferring') or [{}])[0].get('name', '')
                        self._carpeta_prog(i, hecho=max(0, c['bytes'] - falta), hechos=max(0, c['archivos'] - faltan))
                        self._prog(velocidad=st.get('speed') or 0,
                                   actual=f"{c['rel']}/{ahora}" if ahora else '')
                codigo = self._proc.wait()
                if self._stop.is_set() or self._run != run:
                    self._carpeta_prog(i, estado='pausado')
                    self._prog(pausado=True, velocidad=0, actual='')
                    return
                if codigo != 0:
                    if not os.path.isdir(origen):
                        raise RuntimeError(f"Se desconectó {sub['nombre']}. Conéctalo y toca «Seguir».")
                    ultimo = self._estado['subida']['progreso']['ultimo_error']
                    raise RuntimeError("La subida se cortó" + (f" ({ultimo})" if ultimo else "")
                                       + ". Revisa internet y toca «Seguir»: sigue donde se quedó.")
                self._carpeta_prog(i, hecho=c['bytes'], hechos=c['archivos'], estado='verificando')
                # 2. compare every file with its hash in OneDrive
                self._prog(actual='')
                combinado = os.path.join(tempfile.gettempdir(), f"ibackup-check-{os.getpid()}.txt")
                self._proc = nube.verificar(origen, rem, c['rel'], combinado)
                for ev in nube.lineas(self._proc):
                    st = ev.get('stats')
                    if st and st.get('totalChecks'):
                        self._prog(actual=f"Verificando {st.get('checks', 0):,} de {st.get('totalChecks', 0):,}")
                self._proc.wait()
                if self._stop.is_set() or self._run != run:
                    self._carpeta_prog(i, estado='pausado')
                    self._prog(pausado=True, actual='')
                    return
                malos = 0
                try:
                    with open(combinado, encoding='utf-8', errors='replace') as fh:
                        for linea in fh:
                            marca, _, nombre = linea.rstrip('\n').partition(' ')
                            if marca == '=':
                                verificados += 1
                            elif marca in '-*!':
                                malos += 1
                                if len(problemas) < 50:
                                    problemas.append(f"{c['rel']}/{nombre}")
                    os.unlink(combinado)
                except OSError:
                    pass
                self._carpeta_prog(i, estado='listo' if not malos else 'con_problemas', malos=malos)
        except RuntimeError as e:
            self._prog(pausado=True, velocidad=0, actual='')
            self._set(error=str(e))
            return
        finally:
            self._proc = None
            if self._caffeinate:
                self._caffeinate.terminate()
                self._caffeinate = None

        prog = self._estado['subida']['progreso']
        segundos = max(1, time.time() - inicio)
        cfg = _leer_config()
        if not problemas:
            cfg.pop('subida_pendiente', None)
        subidas = cfg.setdefault('subidas', {})
        subidas[sub['nombre']] = {'fecha': time.strftime('%Y-%m-%dT%H:%M:%S'),
                                  'bytes': prog['total_bytes'], 'archivos': prog['total_archivos'],
                                  'carpetas': [c['rel'] for c in carpetas]}
        if prog['total_bytes'] > 2 * 1024**3:
            cfg['velocidad_subida'] = prog['total_bytes'] / segundos
        _guardar_config(cfg)
        with self._lock:
            self._estado['subida']['resultado'] = {
                'verificados': verificados, 'problemas': problemas,
                'bytes': prog['total_bytes'], 'archivos': prog['total_archivos'],
                'carpetas': [{'nombre': c['nombre'], 'bytes': c['bytes'], 'archivos': c['archivos'],
                              'malos': c.get('malos', 0)} for c in carpetas]}
            self._estado['fase'] = 'subida_lista'
            self._estado['subidas'] = cfg.get('subidas', {})
            self._estado['pendiente'] = cfg.get('subida_pendiente')

    def abrir_onedrive(self):
        """The uploaded folders on onedrive.live.com."""
        subprocess.Popen(['open', 'https://onedrive.live.com/?id=root'])

    # ---------- sort into folders ----------

    def ir_clasificar(self, disco):
        if self._worker and self._worker.is_alive():
            return self.estado()
        if not os.path.isdir(disco):
            self._set(error="Conecta el disco donde están tus fotos.")
            return self.estado()
        self._cla = Clasificador(disco, self._carpeta_en(disco))
        if self._videos is None:
            self._videos = ServidorVideos(lambda pid: self._cla.ruta(pid) if self._cla else None)
        self._set(fase='clasificar', error=None,
                  clasificar={'disco': disco, 'nombre': os.path.basename(disco), 'videos': self._videos.url})
        return self.estado()

    def _clasificar(self, hacer):
        """Run one sorting action; what goes wrong comes back as {'error': text}."""
        if not self._cla:
            return {'error': "Vuelve a abrir Clasificar."}
        try:
            return hacer(self._cla)
        except ErrorClasificar as e:
            return {'error': str(e)}
        except OSError as e:
            return {'error': f"El disco no respondió: {e.strerror or e}"}

    def cla_fuentes(self):
        return self._clasificar(lambda c: c.fuentes())

    def cla_abrir(self, fuente, modo=None):
        return self._clasificar(lambda c: c.abrir(fuente, modo))

    def cla_mover(self, ids, tema, evento=None):
        return self._clasificar(lambda c: c.mover(ids, tema, evento))

    def cla_borrar(self, ids):
        return self._clasificar(lambda c: c.borrar(ids))

    def cla_regresar(self, ids):
        return self._clasificar(lambda c: c.regresar(ids))

    def cla_deshacer(self):
        return self._clasificar(lambda c: c.deshacer())

    def cla_rehacer(self):
        return self._clasificar(lambda c: c.rehacer())

    def cla_meses(self):
        return self._clasificar(lambda c: c.juntar_meses())

    def cla_vaciar(self, esperados):
        return self._clasificar(lambda c: c.vaciar(esperados))

    def cla_miniaturas(self, ids):
        """{id: data URL or None}, four at a time."""
        c = self._cla
        if not c:
            return {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            return dict(zip(ids, pool.map(lambda i: _data_url(c.miniatura(i)), ids)))

    def cla_vista(self, pid):
        return _data_url(self._cla.miniatura(pid, 1600)) if self._cla else None

    def cla_reproducir(self, pid):
        """Play a video in a Quick Look window."""
        ruta = self._cla.ruta(pid) if self._cla else None
        if ruta and os.path.isfile(ruta):
            subprocess.Popen(['qlmanage', '-p', ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def abrir_licencias(self):
        """The licenses that travel inside the downloadable app, or the project page."""
        incluidas = Path(getattr(sys, '_MEIPASS', '')) / 'Licencias.txt'
        if getattr(sys, 'frozen', False) and incluidas.exists():
            subprocess.Popen(['open', '-e', str(incluidas)])
        else:
            subprocess.Popen(['open', 'https://github.com/jorgesoto98/iphone-photo-backup#licencia'])

    # ---------- end screen ----------

    def abrir_reporte(self):
        r = self._estado.get('resultado') or {}
        if r.get('reporte'):
            subprocess.Popen(['open', r['reporte']])

    def mostrar_en_finder(self):
        carpeta = (self._estado.get('resultado') or {}).get('carpeta') or self._estado.get('carpeta')
        if carpeta and os.path.isdir(carpeta):
            subprocess.Popen(['open', carpeta])

    def abrir_log(self):
        r = self._estado.get('resultado') or {}
        if r.get('log'):
            subprocess.Popen(['open', r['log']])

    def volver(self):
        self._run += 1
        self._parar_rclone()
        if self._worker and self._worker.is_alive():
            self._stop.set()
            self._worker.join(timeout=5)
        self._cerrar_manifest()
        self._cla = None
        base = self._inicial()
        base.update(iphone=self._estado['iphone'], destinos=self._estado['destinos'],
                    carpeta=self._estado['carpeta'], separar_capturas=self._estado['separar_capturas'],
                    bloqueados=self._estado['bloqueados'], nube=self._estado['nube'])
        with self._lock:
            self._estado = base
        return self.buscar()

    def _al_cerrar(self):
        self._stop.set()
        self._parar_rclone()
        if self._hilo_conexion and self._hilo_conexion.is_alive():
            self.cancelar_onedrive()
            self._hilo_conexion.join(timeout=15)
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=20)
        self._cerrar_manifest()
        if self._videos:
            self._videos.cerrar()
            self._videos = None


def main():
    if '-V' in sys.argv or '--version' in sys.argv:
        print(f"ibackup-ventana {__version__}")
        return 0
    try:
        import webview
    except ImportError:
        print("Falta pywebview. Instálalo con:  pip3 install --user 'pywebview>=6.2'")
        return 1
    if '--revisar' in sys.argv:
        from .revision import revisar
        return revisar(HTML)
    api = Api()
    window = webview.create_window(
        "Respaldo de fotos del iPhone", url=str(HTML), js_api=api,
        width=980, height=720, min_size=(820, 600), background_color='#F5F5F4')
    api._window = window
    window.events.closing += api._al_cerrar
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
