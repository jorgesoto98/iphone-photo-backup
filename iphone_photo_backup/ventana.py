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
from pathlib import Path

from . import __version__, cli

HTML = Path(__file__).with_name("ventana.html")
CONFIG = Path.home() / "Library" / "Application Support" / "ibackup" / "ventana.json"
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
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2))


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
        self._estado = self._inicial()
        THUMBS.mkdir(parents=True, exist_ok=True)

    # ---------- state ----------

    def _inicial(self):
        cfg = _leer_config()
        return {
            'version': __version__,
            'fase': 'inicio',          # inicio · analizando · plan · copiando · listo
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
            destinos.append(destino)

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
        self._set(iphone=iphone, aviso_iphone=aviso, destinos=destinos, carpeta=carpeta,
                  ultimo=self._ultimo_respaldo(carpeta))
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
        rclone = shutil.which('rclone') or next(
            (p for p in ('/opt/homebrew/bin/rclone', '/usr/local/bin/rclone') if os.path.exists(p)), None)
        if rclone:
            try:
                remotos = json.loads(subprocess.run([rclone, 'config', 'dump'], capture_output=True,
                                                    text=True, timeout=10).stdout or '{}')
                nombre = next((k for k, v in remotos.items()
                               if v.get('type') == 'onedrive' and v.get('drive_type') == 'personal'), None)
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
        hit = getattr(self, '_cache_ultimo', None)
        if hit and hit[0] == (path, mtime):
            return hit[1]
        registros = cli.load_manifest(carpeta)
        fechas = [r.get('at') for r in registros.values() if r.get('at')]
        dato = {'archivos': len(registros), 'fecha': max(fechas) if fechas else None}
        self._cache_ultimo = ((path, mtime), dato)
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
        for d in destinos:
            for sub in ("Fotos/Fotos iPhone", "Fotos iPhone"):
                if os.path.isdir(os.path.join(d['ruta'], sub)):
                    return os.path.join(d['ruta'], sub)
        if destinos:
            return os.path.join(destinos[0]['ruta'], "Fotos iPhone")
        return None

    def usar_destino(self, ruta):
        carpeta = self._carpeta_sugerida([{'ruta': ruta}]) if ruta else None
        self._set(carpeta=carpeta, ultimo=self._ultimo_respaldo(carpeta))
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
        _guardar_config({'carpeta': carpeta, 'separar_capturas': self._estado['separar_capturas']})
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
        if self._worker and self._worker.is_alive():
            self._stop.set()
            self._worker.join(timeout=5)
        self._cerrar_manifest()
        base = self._inicial()
        base.update(iphone=self._estado['iphone'], destinos=self._estado['destinos'],
                    carpeta=self._estado['carpeta'], separar_capturas=self._estado['separar_capturas'])
        with self._lock:
            self._estado = base
        return self.buscar()

    def _al_cerrar(self):
        self._stop.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=20)
        self._cerrar_manifest()


def main():
    if '-V' in sys.argv or '--version' in sys.argv:
        print(f"ibackup-ventana {__version__}")
        return 0
    try:
        import webview
    except ImportError:
        print("Falta pywebview. Instálalo con:  pip3 install --user 'pywebview>=6.2'")
        return 1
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
