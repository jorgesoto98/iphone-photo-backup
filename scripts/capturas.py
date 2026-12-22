"""Takes the pictures of the guide and the README from the real app, over the demo disk.

    python scripts/escenas.py /tmp/demo/"Mi disco" && python scripts/capturas.py /tmp/demo/"Mi disco"
"""
import base64
import glob
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import webview  # noqa: E402

from iphone_photo_backup import clasificar, nube, ventana  # noqa: E402

GB = 1024 ** 3
DISCO = sys.argv[1]
ventana.CONFIG = Path(tempfile.mkdtemp()) / "ventana.json"
ventana.CONFIG.write_text('{"bienvenida_vista": true}')
nube.rclone_bin = lambda: '/usr/bin/true'


class Demo(ventana.Api):
    def buscar(self):
        return self.estado()

    def poner(self, fase, **kw):
        carpeta = os.path.join(DISCO, 'Fotos', 'Fotos iPhone')
        ultimo = {'archivos': 4812, 'fecha': time.strftime('%Y-%m-%dT09:00:00')}
        self._set(fase=fase, bienvenida=False, carpeta=carpeta, separar_capturas=True, ultimo=ultimo, error=None,
                  iphone={'serial': 'x', 'nombre': 'iPhone de Ana', 'modelo': 'iPhone 15', 'ios': '26.2', 'total': 256 * GB, 'libre': 21 * GB},
                  nube={'rclone': True, 'remoto': 'onedrive', 'conectando': False},
                  destinos=[{'ruta': DISCO, 'tipo': 'disk', 'nombre': 'Mi disco', 'total': 931 * GB, 'libre': 640 * GB, 'mac_libre': 200 * GB,
                             'ultimo': ultimo, 'clasificable': True},
                            {'ruta': '/nube/OneDrive', 'tipo': 'cloud', 'nombre': 'OneDrive', 'total': 1024 * GB, 'libre': 890 * GB, 'cuenta': True,
                             'mac_libre': 200 * GB, 'ultimo': None}], **kw)


api = Demo()
w = webview.create_window("Capturas", url=str(ventana.HTML), js_api=api, width=1040, height=728, hidden=True)
api._window = w


def js(codigo, espera=12):
    listo, sale = threading.Event(), []
    w.evaluate_js("(async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms));try{" + codigo + ";return 'ok'}catch(e){return 'ERROR '+e.stack}})()",
                  lambda x: (sale.append(x), listo.set()))
    listo.wait(espera)
    if sale != ['ok']:
        print("aviso:", sale, codigo[:80])


def foto(destino, ancho=1400):
    from PyObjCTools import AppHelper
    import AppKit
    from webview.platforms.cocoa import BrowserView
    listo, png = threading.Event(), tempfile.mktemp(suffix='.png')

    def guardar(imagen, error):
        if imagen is not None:
            rep = AppKit.NSBitmapImageRep.imageRepWithData_(imagen.TIFFRepresentation())
            rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {}).writeToFile_atomically_(png, True)
        listo.set()
    vista = list(BrowserView.instances.values())[0].webview
    AppHelper.callAfter(lambda: vista.takeSnapshotWithConfiguration_completionHandler_(None, guardar))
    listo.wait(10)
    subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '80', '--resampleWidth', str(ancho), png, '--out', str(destino)],
                   check=True, stdout=subprocess.DEVNULL)
    print(destino.relative_to(RAIZ), round(destino.stat().st_size / 1024), 'KB')


def correr():
    guia, docs = RAIZ / 'iphone_photo_backup' / 'guia', RAIZ / 'docs'
    time.sleep(2)
    api.poner('inicio')
    time.sleep(1.4)
    foto(docs / 'inicio.jpg')
    mini = ["data:image/jpeg;base64," + base64.b64encode(clasificar._imagen(p, 320)).decode()
            for p in sorted(glob.glob(DISCO + '/Fotos/Fotos iPhone/2024/*/*.jpg'))[::11][:6]]
    api.poner('copiando', recientes=[{'src': m, 'nombre': f'IMG_{4210 + i}.HEIC', 'video': False} for i, m in enumerate(mini)],
              progreso={'hechos': 1204, 'total': 1890, 'bytes': 21.4 * GB, 'total_bytes': 33.8 * GB, 'velocidad': 38 * 1024 ** 2, 'restante': 340,
                        'actual': '2024/03-Mar/IMG_4215.HEIC', 'errores': 0, 'deteniendo': False})
    time.sleep(1.4)
    foto(guia / 'respaldar.jpg')
    anios = {'nuevos': 1890, 'reemplazados': 0, 'errores': 0, 'pendientes': 0, 'verificados': 6702, 'verificados_bytes': 128 * GB, 'sin_verificar': 0,
             'sin_verificar_bytes': 0, 'reporte': 'x', 'log': None, 'carpeta': DISCO, 'detenido': False, 'nube': False}
    api.poner('listo', resultado=anios)
    time.sleep(1.2)
    foto(guia / 'liberar.jpg')
    filas = [('Documentos', 1240, 6, 0), ('Fotos', 18230, 236, 0), ('Fotos/Conciertos', 2033, 134, 1), ('Fotos/Familia', 3110, 41, 1),
             ('Fotos/Viajes', 4781, 52, 1), ('Música', 3200, 22, 0)]
    api.poner('subida_carpetas', subida={'disco': DISCO, 'nombre': 'Mi disco', 'remoto': 'onedrive', 'seleccion': ['Fotos'], 'progreso': None, 'resultado': None,
              'velocidad_previa': None, 'filas': [{'rel': r, 'nombre': r.split('/')[-1], 'nivel': n, 'archivos': a, 'bytes': g * GB, 'bloqueada': None,
                                                   'nube': {'archivos': 0, 'bytes': 0}, 'tiene_hijos': r == 'Fotos', 'abierta': r == 'Fotos'} for r, a, g, n in filas]})
    time.sleep(1.2)
    foto(guia / 'onedrive.jpg')
    api.poner('inicio')
    api.ir_clasificar(DISCO)
    time.sleep(1.8)
    js("document.querySelector('.cla-lista').scrollTop=150;await w(200)")
    foto(guia / 'chats.jpg')
    js("await abrirFuente('Fotos/Fotos iPhone',null,0);await w(2500);tocarTema('Viajes');document.activeElement.blur();await w(300)")
    foto(guia / 'clasificar.jpg')
    js("C.abierto=null;pintarLado();const f=[...document.querySelectorAll('.foto')].find(x=>x.querySelector('.dato'));"
       "f.dispatchEvent(new MouseEvent('mouseover',{bubbles:true}));await w(900);irA(9);await w(1200)")
    foto(docs / 'video.jpg')
    sys.stdout.flush()
    os._exit(0)


threading.Timer(55, lambda: (print("tiempo agotado", flush=True), os._exit(1))).start()
webview.start(correr)
