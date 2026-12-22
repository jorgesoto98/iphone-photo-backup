"""
Sort what is already on the disk into Theme / Year / Event folders.

Clasifica lo que ya está en el disco: junta las fotos por momento, mes, año o carpeta y las
manda a Tema/Año/Evento, o a «Por borrar». Todo es mover dentro del mismo disco (renombrar),
cada acción queda en un registro que permite deshacerla, y el manifiesto del respaldo se
actualiza para que el siguiente respaldo reconozca lo movido y omita lo descartado.

Las miniaturas se hacen en memoria: aquí nada se guarda en la Mac.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unicodedata
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from . import cli

FOTOS = "Fotos"
CHATS = "Chats"
ENTRADA = "Fotos iPhone"
CAPTURAS = cli.SCREENSHOTS_FOLDER
POR_BORRAR = cli.DISCARD_DIR
DIARIO = "Día a día"
REGISTRO = "clasificacion.jsonl"

VIDEO = {'.mov', '.mp4', '.m4v', '.avi', '.3gp', '.mpg', '.mpeg', '.mts', '.wmv', '.mkv'}
IMAGEN = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.dng', '.webp', '.gif', '.tif', '.tiff', '.bmp'}
GRUPOS = {'grupos', 'groups'}           # a folder inside Chats that holds group chats
ANEXO = {'.aae'}                       # edit instructions: they travel with their photo

ANIO = re.compile(r'^\d{4}$')
ANIO_FINAL = re.compile(r'(?:^|\s)(19[89]\d|20\d{2})$')      # «Chicago 2004», «Abril 2004»
MES = re.compile(r'^(\d{2})-\w+$')
FECHA_NOMBRE = re.compile(r'(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})')   # WhatsApp export
NUMERADO = re.compile(r'^(.*)_\d+$')
EDITADAS = ('_editada', '_edited')
MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre')

HUECO = timedelta(hours=24)            # a longer pause starts a new moment
MINIMO = 10                            # smaller moments are shown together, by month


class ErrorClasificar(Exception):
    """Something the person can read and act on."""


def nfc(texto):
    """HFS+ hands names back decomposed («í» as two characters); compare them composed."""
    return unicodedata.normalize('NFC', texto)


def nombre_valido(nombre):
    nombre = nfc(re.sub(r'\s+', ' ', nombre or '')).strip()
    if not nombre or nombre.startswith('.') or '/' in nombre or ':' in nombre or len(nombre) > 80:
        raise ErrorClasificar("Escribe un nombre de hasta 80 letras, sin «/», «:» ni punto al inicio.")
    return nombre


def _id(rel):
    return hashlib.sha1(nfc(rel).encode()).hexdigest()[:14]


def _subcarpetas(ruta):
    try:
        with os.scandir(ruta) as it:
            return sorted((e.name for e in it if e.is_dir(follow_symlinks=False) and not e.name.startswith('.')),
                          key=lambda n: nfc(n).casefold())
    except OSError:
        return []


def _base(stem):
    for s in EDITADAS:
        if stem.lower().endswith(s):
            return stem[:-len(s)], s
    return stem, ''


def _fecha(rel, propia):
    """Date of a file: the one in WhatsApp's name, or `propia` (camera or file date) corrected
    by the year its folders state: Year/Month, or a name that ends in a year."""
    m = FECHA_NOMBRE.search(os.path.basename(rel))
    if m:
        try:
            return datetime(*map(int, m.groups()))
        except ValueError:
            pass
    fecha = propia
    partes = os.path.dirname(rel).split(os.sep)
    for i, p in enumerate(partes):
        if ANIO.match(p) and 1980 <= int(p) <= 2100:
            mes = MES.match(nfc(partes[i + 1])) if i + 1 < len(partes) else None
            mes = int(mes.group(1)) if mes and 1 <= int(mes.group(1)) <= 12 else None
            if fecha.year != int(p) or (mes and fecha.month != mes):
                return datetime(int(p), mes or 1, 1, 12)
            return fecha
    for p in reversed(partes):
        m = ANIO_FINAL.search(nfc(p))
        if m and int(m.group(1)) != fecha.year:
            mes = next((i for i, n in enumerate(MESES, 1) if n in nfc(p).lower().split()), 1)
            return datetime(int(m.group(1)), mes, 1, 12)
        if m:
            break
    return fecha


def carpeta_entrada(disco):
    """Where the iPhone backup lives on a disk: the folder that is there, or the one to create."""
    opciones = [os.path.join(disco, FOTOS, ENTRADA), os.path.join(disco, ENTRADA)]
    return next((o for o in opciones if os.path.isdir(o)), opciones[0])


def hay_que_clasificar(disco, entrada=None):
    return any(os.path.isdir(d) for d in (entrada or carpeta_entrada(disco), os.path.join(disco, FOTOS),
                                          os.path.join(disco, CHATS)))


def _es_chat(ruta):
    """An exported WhatsApp chat: its folder name says so, or it holds the text of the chat."""
    return 'whatsapp' in os.path.basename(ruta).lower() or os.path.isfile(os.path.join(ruta, '_chat.txt'))


def _nombre_chat(nombre):
    nombre = re.sub(r'\s*-?\s*WhatsApp Chat$', '', nfc(nombre), flags=re.I)
    return re.sub(r'^(WhatsApp Chat|Chat de WhatsApp)\s*(-|with|con)?\s+', '', nombre, flags=re.I) or nfc(nombre)


class Clasificador:
    """`entrada` is the folder of the iPhone backup; themes are the folders inside «Fotos»."""

    def __init__(self, disco, entrada=None):
        self.disco = disco
        self.fotos = os.path.join(disco, FOTOS)
        self.entrada = entrada or carpeta_entrada(disco)
        rel = os.path.relpath(self.entrada, disco)
        self._entrada = '' if rel == '.' else rel
        self._lock = threading.RLock()
        self._piezas = {}              # id -> piece, of the open source
        self._idas = {}                # the ones moved away, in case they come back
        self._fuente = None
        self._claves = None            # path on the disk -> manifest records
        self._minis = OrderedDict()

    # ---------- what is there ----------

    def _abs(self, rel):
        return os.path.join(self.disco, rel)

    def _vivo(self):
        if not os.path.isdir(self.disco):
            raise ErrorClasificar("El disco se desconectó. Conéctalo y vuelve a entrar.")

    def _escanear(self, rel, excluir=()):
        """Photos and videos under `rel`, one piece per photo (with its live video, its edited
        version and its .AAE). Files pair up only if they share folder, name and date."""
        excluir = {nfc(x) for x in excluir}
        por_nombre, anexos = {}, []
        for raiz, dirs, archivos in os.walk(self._abs(rel)):
            aqui = os.path.relpath(raiz, self.disco)
            aqui = '' if aqui == '.' else aqui
            dirs[:] = [d for d in dirs if not d.startswith('.')
                       and nfc(os.path.join(aqui, d)) not in excluir]
            for nombre in archivos:
                if nombre.startswith('.'):
                    continue
                stem, ext = os.path.splitext(nombre)
                ext = ext.lower()
                if ext not in IMAGEN and ext not in VIDEO and ext not in ANEXO:
                    continue
                try:
                    st = os.lstat(os.path.join(raiz, nombre))
                except OSError:
                    continue
                base, editada = _base(stem)
                f = dict(rel=os.path.join(aqui, nombre), base=base, editada=editada, ext=ext,
                         bytes=st.st_size, mtime=st.st_mtime)
                (anexos.append if ext in ANEXO else
                 por_nombre.setdefault((aqui, base.lower()), []).append)(f)

        piezas = []
        for (carpeta, _), archivos in por_nombre.items():
            archivos.sort(key=lambda f: f['mtime'])
            grupos = []
            for f in archivos:
                if grupos and abs(f['mtime'] - grupos[-1][0]['mtime']) <= 2:
                    grupos[-1].append(f)
                else:
                    grupos.append([f])
            for g in grupos:
                piezas.append(self._pieza(carpeta, g))

        por_clave = {}
        for p in piezas:
            por_clave.setdefault((p['carpeta'], p['base'].lower()), []).append(p)
        for a in anexos:
            carpeta = os.path.dirname(a['rel'])
            duenas = por_clave.get((carpeta, a['base'].lower()))
            if not duenas:
                m = NUMERADO.match(a['base'])
                duenas = m and por_clave.get((carpeta, m.group(1).lower()))
            if duenas:
                duena = min(duenas, key=lambda p: abs(p['mtime'] - a['mtime']))
                duena['archivos'].append(a['rel'])
                duena['bytes'] += a['bytes']
        piezas.sort(key=lambda p: (p['fecha'], p['rel']))
        return piezas

    def _pieza(self, carpeta, archivos):
        imagenes = [f for f in archivos if f['ext'] in IMAGEN]
        principal = min(imagenes or archivos, key=lambda f: (bool(f['editada']), f['rel']))
        muestra = next((f for f in imagenes if f['editada']), principal)
        return dict(id=_id(principal['rel']),
                    rel=principal['rel'], muestra=muestra['rel'], carpeta=carpeta, base=principal['base'],
                    archivos=[f['rel'] for f in archivos], bytes=sum(f['bytes'] for f in archivos),
                    mtime=principal['mtime'], video=not imagenes,
                    fecha=_fecha(principal['rel'], datetime.fromtimestamp(principal['mtime'])))

    def _fechas_de_camara(self, piezas):
        """Old folders were copied around and lost their file dates: ask the photos themselves."""
        fotos = [p for p in piezas if not p['video']]
        with ThreadPoolExecutor(max_workers=4) as pool:
            for p, tomada in zip(fotos, pool.map(lambda p: _fecha_camara(self._abs(p['rel'])), fotos)):
                if tomada:
                    p['fecha'] = _fecha(p['rel'], tomada)

    def _definir_fuentes(self):
        """(id, name, section, default grouping, suggested theme, folders left out)"""
        entrada = self._entrada
        capturas = os.path.join(entrada, CAPTURAS)
        fuera = [capturas, os.path.join(entrada, cli.STATE_DIR)]
        if entrada in ('', FOTOS):      # the backup shares its folder with others: only its years are its own
            fuera += [os.path.join(entrada, s) for s in _subcarpetas(self.entrada)
                      if not ANIO.match(s) and nfc(s) != nfc(cli.NO_DATE_FOLDER)]
        temas = {nfc(t).casefold(): nfc(t) for t in self._nombres_temas()}
        fuentes = [(entrada, nfc(os.path.basename(entrada)) if entrada not in ('', FOTOS) else ENTRADA,
                    'iPhone', 'momento', None, tuple(fuera)),
                   (capturas, CAPTURAS, 'iPhone', 'mes', None, ())]
        for c in _subcarpetas(self._abs(CHATS)):
            rel = os.path.join(CHATS, c)
            dentro = _subcarpetas(self._abs(rel))
            grupos = nfc(c).lower() in GRUPOS
            if grupos or (not _es_chat(self._abs(rel)) and any(_es_chat(self._abs(os.path.join(rel, d))) for d in dentro)):
                for d in dentro:
                    nombre = _nombre_chat(d) if grupos else f"{nfc(c)} › {_nombre_chat(d)}"
                    fuentes.append((os.path.join(rel, d), nombre, 'Grupos de WhatsApp' if grupos else 'Chats',
                                    'mes', None, ()))
            else:
                nombre = _nombre_chat(c)
                fuentes.append((rel, nombre, 'Chats', 'mes', temas.get(nombre.casefold()), ()))
        for t in self._nombres_temas():
            for s in _subcarpetas(os.path.join(self.fotos, t)):
                if not ANIO.match(s):
                    fuentes.append((os.path.join(FOTOS, t, s), f"{nfc(t)} › {nfc(s)}", 'Carpetas sueltas',
                                    'carpeta', nfc(t), ()))
        fuentes.append((os.path.join(FOTOS, POR_BORRAR), POR_BORRAR, 'Papelera', 'mes', None, ()))
        return fuentes

    def _nombres_temas(self):
        return [t for t in _subcarpetas(self.fotos) if not self._reservado(nfc(t))]

    def _reservado(self, nombre):
        """Folders inside «Fotos» that are not themes: the backup, its years and the trash."""
        fijos = {POR_BORRAR, ENTRADA, CAPTURAS, cli.STATE_DIR, cli.NO_DATE_FOLDER}
        if os.path.dirname(self._entrada) == FOTOS:
            fijos.add(nfc(os.path.basename(self._entrada)))
        return bool(ANIO.match(nombre)) or nombre.casefold() in {f.casefold() for f in fijos}

    def fuentes(self):
        self._vivo()
        salida, papelera = [], None
        for rel, nombre, seccion, modo, tema, excluir in self._definir_fuentes():
            if not os.path.isdir(self._abs(rel)):
                continue
            piezas = self._escanear(rel, excluir)
            dato = dict(id=rel or '.', nombre=nombre, seccion=seccion, modo=modo, tema=tema,
                        fotos=sum(not p['video'] for p in piezas), videos=sum(p['video'] for p in piezas),
                        bytes=sum(p['bytes'] for p in piezas))
            if seccion == 'Papelera':
                n, b = self._medir_papelera()
                papelera = dict(dato, archivos=n, bytes=b)
            elif piezas:
                salida.append(dato)
        return dict(fuentes=salida, papelera=papelera if papelera and papelera['archivos'] else None,
                    meses=self.meses(), **self._para_volver())

    def temas(self):
        """Themes with their events per year. A theme «uses events» if it already has some."""
        temas = []
        nombres = [t for t in self._nombres_temas() if nfc(t) != DIARIO]
        for t in nombres + [DIARIO]:
            eventos = {}
            for a in _subcarpetas(os.path.join(self.fotos, t)):
                if ANIO.match(a):
                    lista = [nfc(e) for e in _subcarpetas(os.path.join(self.fotos, t, a)) if not MES.match(e)]
                    if lista:
                        eventos[a] = lista
            temas.append(dict(nombre=nfc(t), eventos=eventos, usa_eventos=bool(eventos)))
        return temas

    def abrir(self, fuente, modo=None):
        """Every group of a source with its pieces, plus the themes."""
        self._vivo()
        fuente = '' if fuente == '.' else fuente
        definida = next((f for f in self._definir_fuentes() if f[0] == fuente), None)
        if not definida:
            raise ErrorClasificar("Esa carpeta ya no está en el disco.")
        rel, nombre, seccion, por_omision, tema, excluir = definida
        modo = modo or por_omision
        piezas = self._escanear(rel, excluir) if os.path.isdir(self._abs(rel)) else []
        if seccion == 'Carpetas sueltas':
            self._fechas_de_camara(piezas)
        with self._lock:
            self._fuente = rel
            self._piezas = {p['id']: p for p in piezas}
        return dict(fuente=dict(id=rel or '.', nombre=nombre, seccion=seccion, tema=tema), modo=modo,
                    modos=['momento', 'mes', 'anio'] + (['carpeta'] if seccion == 'Carpetas sueltas' else []),
                    grupos=agrupar(piezas, modo, rel), temas=self.temas(), **self._para_volver())

    # ---------- moving ----------

    def _elegidas(self, ids):
        faltan = [i for i in ids if i not in self._piezas]
        if not ids or faltan:
            raise ErrorClasificar("La lista cambió. Vuelve a abrir la carpeta.")
        return [self._piezas[i] for i in dict.fromkeys(ids)]

    def mover(self, ids, tema, evento=None):
        self._vivo()
        tema = nombre_valido(tema)
        if self._reservado(tema):
            raise ErrorClasificar("Usa otro nombre para la carpeta.")
        evento = nombre_valido(evento) if evento else None
        with self._lock:
            piezas = self._elegidas(ids)
            anio = Counter(p['fecha'].year for p in piezas).most_common(1)[0][0]
            def destino(p):
                partes = [FOTOS, tema, str(anio if evento else p['fecha'].year)] + ([evento] if evento else [])
                return os.path.join(*partes)
            anios = {p['fecha'].year for p in piezas}
            donde = [tema] + ([str(anio)] if evento or len(anios) == 1 else []) + ([evento] if evento else [])
            return self._mover(piezas, destino, 'mover', ' › '.join(donde))

    def borrar(self, ids):
        self._vivo()
        with self._lock:
            return self._mover(self._elegidas(ids),
                               lambda p: os.path.normpath(os.path.join(FOTOS, POR_BORRAR, p['carpeta'])),
                               'borrar', POR_BORRAR)

    def regresar(self, ids):
        """From «Por borrar» back to the folder each one came from."""
        self._vivo()
        prefijo = os.path.join(FOTOS, POR_BORRAR) + os.sep
        with self._lock:
            piezas = self._elegidas(ids)
            if any(not (p['carpeta'] + os.sep).startswith(prefijo) for p in piezas):
                raise ErrorClasificar("Solo se regresa lo que está en «Por borrar».")
            return self._mover(piezas, lambda p: p['carpeta'][len(prefijo):], 'regresar', "su carpeta")

    def meses(self):
        """Month folders inside a theme's year (Coro/2023/11-Nov), to merge into the year."""
        lista = []
        for t in self._nombres_temas():
            for a in _subcarpetas(os.path.join(self.fotos, t)):
                if ANIO.match(a):
                    n = sum(bool(MES.match(m)) for m in _subcarpetas(os.path.join(self.fotos, t, a)))
                    if n:
                        lista.append(dict(tema=nfc(t), anio=a, carpetas=n))
        return lista

    def juntar_meses(self):
        self._vivo()
        with self._lock:
            piezas = []
            for m in self.meses():
                base = os.path.join(FOTOS, m['tema'], m['anio'])
                for c in _subcarpetas(self._abs(base)):
                    if MES.match(c):
                        piezas += [dict(p, _anio=base) for p in self._escanear(os.path.join(base, c))]
            if not piezas:
                raise ErrorClasificar("Ya están juntas por año.")
            return self._mover(piezas, lambda p: p['_anio'], 'mover', "sus carpetas por año")

    def _libre(self, carpeta, pieza, ocupados):
        """Names for a piece in `carpeta`: its own, or _2, _3… for all its files at once."""
        n = 1
        while True:
            nombres = []
            for rel in pieza['archivos']:
                nombre = os.path.basename(rel)
                if n > 1:
                    corte = len(pieza['base'])
                    nombre = f"{nombre[:corte]}_{n}{nombre[corte:]}"
                nombres.append(os.path.join(carpeta, nombre))
            if not any(nfc(x).lower() in ocupados or os.path.lexists(self._abs(x)) for x in nombres):
                ocupados.update(nfc(x).lower() for x in nombres)
                return nombres
            n += 1

    def _mover(self, piezas, destino, accion, texto):
        movs, ids, ocupados = [], [], set()
        piezas = [p for p in piezas if nfc(destino(p)) != nfc(p['carpeta'])]
        for p in piezas:
            carpeta = destino(p)
            movs += zip(p['archivos'], self._libre(carpeta, p, ocupados))
        if not movs:
            raise ErrorClasificar("Ya están en esa carpeta.")
        self._apuntar(dict(id=f"{datetime.now():%Y%m%d%H%M%S%f}", accion=accion, texto=texto,
                           piezas=len(piezas), movs=[list(m) for m in movs]))
        hechos, error = self._ejecutar(movs)
        listos = {de for de, _ in hechos}
        for p in piezas:
            if all(a in listos for a in p['archivos']):
                ids.append(p['id'])
                self._idas[p['id']] = self._piezas.pop(p['id'], p)
        return dict(movidas=ids, texto=texto, accion=accion, error=error, temas=self.temas(),
                    **self._para_volver())

    def _ejecutar(self, movs):
        """Rename one by one; an occupied name is never overwritten. Returns (done, error)."""
        hechos, error = [], None
        for de, a in movs:
            origen, final = self._abs(de), self._abs(a)
            try:
                os.makedirs(os.path.dirname(final), exist_ok=True)
                if os.path.lexists(final):
                    raise FileExistsError(final)
                os.rename(origen, final)
                hechos.append((de, a))
            except OSError as e:
                error = f"Se detuvo en {os.path.basename(de)}: {e.strerror or e}. Lo anterior sí se movió."
                break
        self._actualizar_manifiesto(hechos)
        self._quitar_vacias({os.path.dirname(de) for de, _ in hechos})
        return hechos, error

    def _quitar_vacias(self, carpetas):
        """Remove the folders a move left empty, up to (and keeping) themes, chats and the inbox."""
        fijas = {'', nfc(FOTOS), nfc(CHATS)}
        for c in sorted(carpetas, key=len, reverse=True):
            while nfc(c) != nfc(self._entrada) and nfc(c) not in fijas and nfc(os.path.dirname(c)) not in fijas:
                ruta = self._abs(c)
                try:
                    if set(os.listdir(ruta)) - {'.DS_Store'}:
                        break
                    if os.path.exists(os.path.join(ruta, '.DS_Store')):
                        os.remove(os.path.join(ruta, '.DS_Store'))
                    os.rmdir(ruta)
                except OSError:
                    break
                c = os.path.dirname(c)

    # ---------- undo ----------

    @property
    def _ruta_registro(self):
        opciones = [os.path.join(b, cli.STATE_DIR, REGISTRO) for b in (self.entrada, self.fotos)]
        return next((o for o in opciones if os.path.exists(o)), opciones[not os.path.isdir(self.entrada)])

    def _apuntar(self, dato):
        os.makedirs(os.path.dirname(self._ruta_registro), exist_ok=True)
        with open(self._ruta_registro, 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict(dato, at=datetime.now().isoformat(timespec='seconds')), ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _historia(self):
        """(done, undone): actions that can be undone and redone, the next one last.

        What was emptied from the trash cannot come back, and a new action ends what could be redone.
        """
        hechas, deshechas = [], []
        try:
            with open(self._ruta_registro, encoding='utf-8') as f:
                for linea in f:
                    try:
                        r = json.loads(linea)
                    except ValueError:
                        continue
                    if r.get('accion') == 'vaciar':
                        hechas, deshechas = [x for x in hechas if x['accion'] != 'borrar'], []
                    elif r.get('deshace'):
                        deshechas += [x for x in hechas if x['id'] == r['deshace']]
                        hechas = [x for x in hechas if x['id'] != r['deshace']]
                    elif r.get('rehace'):
                        hechas += [x for x in deshechas if x['id'] == r['rehace']]
                        deshechas = [x for x in deshechas if x['id'] != r['rehace']]
                    elif r.get('movs'):
                        hechas.append(r)
                        deshechas = []
        except OSError:
            pass
        return hechas, deshechas

    def _resumen(self, u):
        """What the page says about an action before undoing or redoing it."""
        origen = os.path.commonpath([os.path.dirname(de) for de, _ in u['movs']])
        if nfc(origen + os.sep).startswith(nfc(os.path.join(self._entrada, ''))) and self._entrada not in ('', FOTOS):
            origen = self._entrada
        papelera = nfc(os.path.join(FOTOS, POR_BORRAR))
        de = POR_BORRAR if nfc(origen).startswith(papelera) else _nombre_chat(os.path.basename(origen) or ENTRADA)
        return dict(piezas=u['piezas'], texto=u['texto'], accion=u['accion'], de=de, at=u['at'])

    def _para_volver(self):
        hechas, deshechas = self._historia()
        return dict(deshacer=self._resumen(hechas[-1]) if hechas else None,
                    rehacer=self._resumen(deshechas[-1]) if deshechas else None)

    def deshacer(self):
        return self._volver('deshace')

    def rehacer(self):
        return self._volver('rehace')

    def _volver(self, sentido):
        self._vivo()
        with self._lock:
            pila = self._historia()[sentido == 'rehace']
            if not pila:
                raise ErrorClasificar("No hay nada que deshacer." if sentido == 'deshace' else "No hay nada que rehacer.")
            u = pila[-1]
            movs = [(a, de) if sentido == 'deshace' else (de, a) for de, a in u['movs']]
            movs = [(x, y) for x, y in movs if os.path.lexists(self._abs(x)) and not os.path.lexists(self._abs(y))]
            hechos, error = self._ejecutar(movs)
            if not error:
                self._apuntar({sentido: u['id']})
            de, a = (self._idas, self._piezas) if sentido == 'deshace' else (self._piezas, self._idas)
            for x, y in hechos:                  # the page can use the piece again without reading the folder
                i = _id(y if sentido == 'deshace' else x)
                if i in de:
                    a[i] = de.pop(i)
            return dict(self._resumen(u), archivos=len(hechos), error=error, ids=[_id(y) for _, y in hechos])

    # ---------- trash ----------

    def _archivos_papelera(self):
        raiz = os.path.join(self.fotos, POR_BORRAR)
        return [os.path.join(r, f) for r, _, fs in os.walk(raiz) for f in fs]

    def _medir_papelera(self):
        n = b = 0
        for ruta in self._archivos_papelera():
            if os.path.basename(ruta).startswith('.'):
                continue
            try:
                b += os.lstat(ruta).st_size
                n += 1
            except OSError:
                pass
        return n, b

    def vaciar(self, esperados):
        """Delete «Por borrar» for good. `esperados` is the count the person confirmed."""
        self._vivo()
        with self._lock:
            n, b = self._medir_papelera()
            if n != esperados:
                raise ErrorClasificar("«Por borrar» cambió desde que lo viste. Revisa el número y confirma otra vez.")
            borrados, error = 0, None
            for ruta in self._archivos_papelera():
                try:
                    os.remove(ruta)
                    borrados += not os.path.basename(ruta).startswith('.')
                except OSError as e:
                    error = f"No se pudo borrar {os.path.basename(ruta)}: {e.strerror or e}"
            for r, _, _ in os.walk(os.path.join(self.fotos, POR_BORRAR), topdown=False):
                try:
                    os.rmdir(r)
                except OSError:
                    pass
            self._minis.clear()
            self._apuntar(dict(accion='vaciar', archivos=borrados, bytes=b))
            return dict(archivos=borrados, bytes=b, error=error)

    # ---------- backup manifest ----------

    def _actualizar_manifiesto(self, hechos):
        """Tell the backup where each file lives now, or that the person let it go."""
        if not hechos or not os.path.isdir(self.entrada):
            return
        if self._claves is None:
            self._claves = {}
            for r in cli.load_manifest(self.entrada).values():
                ruta = os.path.normpath(os.path.join(self.entrada, r.get('path') or ''))
                self._claves.setdefault(nfc(os.path.relpath(ruta, self.disco)), []).append(r)
        papelera = os.path.join(FOTOS, POR_BORRAR) + os.sep
        with cli.open_manifest(self.entrada) as fh:
            for de, a in hechos:
                registros = self._claves.pop(nfc(de), None)
                if not registros:
                    continue
                nuevos = []
                for r in registros:
                    r = dict(r, path=os.path.relpath(self._abs(a), self.entrada))
                    r.pop('descartada', None)
                    if nfc(a).startswith(papelera):
                        r['descartada'] = True
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                    nuevos.append(r)
                self._claves[nfc(a)] = nuevos

    # ---------- pictures ----------

    def miniatura(self, pid, lado=320):
        """JPEG bytes of a piece, in memory. None if it can't be drawn."""
        pieza = self._piezas.get(pid)
        if not pieza:
            return None
        if lado <= 320 and pid in self._minis:
            return self._minis[pid]
        ruta = self._abs(pieza['muestra'])
        data = _cuadro_video(ruta, lado) if pieza['video'] else _imagen(ruta, lado)
        if lado <= 320 and data:
            with self._lock:
                self._minis[pid] = data
                while len(self._minis) > 1500:
                    self._minis.popitem(last=False)
        return data

    def ruta(self, pid):
        pieza = self._piezas.get(pid)
        return self._abs(pieza['rel']) if pieza else None


# ---------- grouping ----------

def _rango(a, b):
    if a.date() == b.date():
        return f"{a.day} de {MESES[a.month - 1]} de {a.year}"
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} de {MESES[a.month - 1]} de {a.year}"
    if a.year == b.year:
        return f"{a.day} de {MESES[a.month - 1]} – {b.day} de {MESES[b.month - 1]} de {a.year}"
    return f"{a.day} de {MESES[a.month - 1]} de {a.year} – {b.day} de {MESES[b.month - 1]} de {b.year}"


def _mes(f):
    return f"{MESES[f.month - 1].capitalize()} de {f.year}"


def _es_mes(nombre):
    """«Agosto 2003», «08-Ago» or «2003»: a date, not the name of an event."""
    palabras = [p for p in re.split(r'[\s\-_.]+', nfc(nombre).lower()) if p not in ('', 'de', 'del')]
    return bool(palabras) and all(p.isdigit() or p in MESES or (len(palabras) > 1 and p in {m[:3] for m in MESES}) for p in palabras)


def agrupar(piezas, modo, fuente=''):
    """Groups to decide on, oldest first. Each: titulo, anio, evento (suggested) and piezas."""
    piezas = sorted(piezas, key=lambda p: (p['fecha'], p['rel']))
    grupos = OrderedDict()
    if modo == 'momento':
        momentos = []
        for p in piezas:
            if momentos and p['fecha'] - momentos[-1][-1]['fecha'] <= HUECO:
                momentos[-1].append(p)
            else:
                momentos.append([p])
        for m in momentos:
            if len(m) >= MINIMO:
                grupos[('m', m[0]['id'])] = [_rango(m[0]['fecha'], m[-1]['fecha']), None, m]
            else:
                f = m[0]['fecha']
                grupos.setdefault(('s', f.year, f.month), [f"Sueltas de {_mes(f).lower()}", None, []])[2].extend(m)
    elif modo == 'carpeta':
        for p in piezas:
            resto = os.path.relpath(p['carpeta'], fuente).split(os.sep)
            nombre = nfc(resto[0]) if resto[0] != '.' else None
            evento = None if nombre and _es_mes(nombre) else nombre
            grupos.setdefault(('c', nombre), [nombre or "Fotos directas", evento, []])[2].append(p)
    elif modo == 'anio':
        for p in piezas:
            grupos.setdefault(p['fecha'].year, [str(p['fecha'].year), None, []])[2].append(p)
    else:
        for p in piezas:
            f = p['fecha']
            grupos.setdefault((f.year, f.month), [_mes(f), None, []])[2].append(p)
    salida = []
    for titulo, evento, ps in grupos.values():
        salida.append(dict(titulo=titulo, evento=evento, desde=ps[0]['fecha'].isoformat(),
                           anio=str(Counter(p['fecha'].year for p in ps).most_common(1)[0][0]),
                           piezas=[dict(id=p['id'], n=nfc(os.path.basename(p['rel'])), b=p['bytes'],
                                        v=p['video'], f=p['fecha'].isoformat(timespec='minutes')) for p in ps]))
    salida.sort(key=lambda g: g['desde'])
    return salida


# ---------- drawing ----------

_mac = None
_mac_lock = threading.Lock()


def _macos():
    """(objc, Quartz names, NSURL, NSMutableData). pyobjc looks names up on first use and that
    is not thread-safe, so they are all resolved here, once. False where it isn't installed."""
    global _mac
    with _mac_lock:
        if _mac is None:
            try:
                import objc
                import Quartz
                from Foundation import NSURL, NSMutableData
                nombres = ('CGImageSourceCreateWithURL', 'CGImageSourceCreateThumbnailAtIndex',
                           'CGImageSourceCopyPropertiesAtIndex', 'kCGImagePropertyExifDictionary',
                           'kCGImagePropertyExifDateTimeOriginal',
                           'CGImageDestinationCreateWithData', 'CGImageDestinationAddImage',
                           'CGImageDestinationFinalize', 'kCGImageSourceCreateThumbnailFromImageAlways',
                           'kCGImageSourceCreateThumbnailWithTransform', 'kCGImageSourceShouldCache',
                           'kCGImageSourceThumbnailMaxPixelSize', 'kCGImageDestinationLossyCompressionQuality')
                _mac = (objc, SimpleNamespace(**{n: getattr(Quartz, n) for n in nombres}), NSURL, NSMutableData)
            except ImportError:
                _mac = False
    return _mac


def _imagen(ruta, lado):
    """Thumbnail with macOS ImageIO, in memory. Reads HEIC, JPEG, PNG, WebP and DNG."""
    mac = _macos()
    if not mac:
        return None
    objc, Q, NSURL, NSMutableData = mac
    with objc.autorelease_pool():
        fuente = Q.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(ruta), None)
        if fuente is None:
            return None
        imagen = Q.CGImageSourceCreateThumbnailAtIndex(fuente, 0, {
            Q.kCGImageSourceCreateThumbnailFromImageAlways: True,
            Q.kCGImageSourceCreateThumbnailWithTransform: True,
            Q.kCGImageSourceShouldCache: False,
            Q.kCGImageSourceThumbnailMaxPixelSize: lado})
        if imagen is None:
            return None
        datos = NSMutableData.data()
        salida = Q.CGImageDestinationCreateWithData(datos, 'public.jpeg', 1, None)
        Q.CGImageDestinationAddImage(salida, imagen, {Q.kCGImageDestinationLossyCompressionQuality: 0.78})
        return bytes(datos) if Q.CGImageDestinationFinalize(salida) else None


def _fecha_camara(ruta):
    """When the camera took it (EXIF), or None. Reads only the header."""
    mac = _macos()
    if not mac:
        return None
    objc, Q, NSURL, _ = mac
    with objc.autorelease_pool():
        fuente = Q.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(ruta), None)
        datos = fuente is not None and Q.CGImageSourceCopyPropertiesAtIndex(fuente, 0, None)
        texto = datos and (datos.get(Q.kCGImagePropertyExifDictionary) or {}).get(Q.kCGImagePropertyExifDateTimeOriginal)
        try:
            fecha = datetime.strptime(str(texto), '%Y:%m:%d %H:%M:%S') if texto else None
        except ValueError:
            return None
        return fecha if fecha and 1980 <= fecha.year <= datetime.now().year else None


def _ffmpeg():
    return shutil.which('ffmpeg') or next(
        (p for p in ('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg') if os.path.exists(p)), None)


def _cuadro_video(ruta, lado):
    """A frame of the video: ffmpeg straight to memory, or Quick Look through a temporary folder."""
    ff = _ffmpeg()
    if ff:
        for segundo in ('1', '0'):
            try:
                r = subprocess.run([ff, '-v', 'error', '-ss', segundo, '-i', ruta, '-frames:v', '1', '-vf',
                                    f"scale='if(gt(iw,ih),{lado},-2)':'if(gt(iw,ih),-2,{lado})'",
                                    '-f', 'image2pipe', '-c:v', 'mjpeg', '-q:v', '5', '-'],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            except (OSError, subprocess.SubprocessError):
                break
            if r.stdout:
                return r.stdout
    with tempfile.TemporaryDirectory() as tmp:
        try:
            subprocess.run(['qlmanage', '-t', '-s', str(lado), '-o', tmp, ruta],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        except (OSError, subprocess.SubprocessError):
            return None
        hecha = next(Path(tmp).glob('*.png'), None)
        return _imagen(str(hecha), lado) if hecha else None
