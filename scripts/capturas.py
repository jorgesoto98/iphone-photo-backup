"""Takes the pictures of the guide and the README from the real app, over the demo disk.

    python scripts/escenas.py /tmp/demo/"Mi disco"
    python scripts/capturas.py /tmp/demo/"Mi disco"                  # the pictures
    python scripts/capturas.py /tmp/demo/"Mi disco" animaciones      # the animations (needs ffmpeg)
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


def imagenes():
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
    js("cerrarTema();entrarUna();await w(900);decidir('queda',{tema:'Viajes',evento:'Semana Santa'});await C.una.cola;await w(900)")
    foto(guia / 'una.jpg')
    js("await unaVuelta(true);await w(300)")


CURSOR = '''<svg id="cursor" width="26" height="34" viewBox="0 0 13 17" style="position:fixed;z-index:99;pointer-events:none;left:620px;top:600px;filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))"><path d="M1 1v12.2l3-2.8 2 4.7 2.2-.9-2-4.6h4.1z" fill="#111" stroke="#fff"/></svg>'''

TECLA = ('<div id="tecla" style="position:fixed;left:344px;top:520px;width:88px;height:72px;display:grid;place-items:center;z-index:99;opacity:0;'
         'border-radius:14px;background:rgba(17,17,17,.82);color:#fff;font:600 34px -apple-system"></div>')


class Animacion:
    """Frames of the page with a drawn cursor, put together as a GIF."""

    def __init__(self):
        self.dir, self.cuadros, self.en = Path(tempfile.mkdtemp()), [], (620, 600)
        js(f"document.getElementById('cursor')?.remove();document.body.insertAdjacentHTML('beforeend',{CURSOR!r})")

    def cuadro(self, segundos):
        from PyObjCTools import AppHelper
        import AppKit
        import WebKit
        from webview.platforms.cocoa import BrowserView
        listo, png = threading.Event(), self.dir / f"{len(self.cuadros):04}.png"

        def guardar(imagen, error):
            if imagen is not None:
                rep = AppKit.NSBitmapImageRep.imageRepWithData_(imagen.TIFFRepresentation())
                rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {}).writeToFile_atomically_(str(png), True)
            listo.set()

        def pedir():
            como = WebKit.WKSnapshotConfiguration.alloc().init()
            como.setSnapshotWidth_(480)
            list(BrowserView.instances.values())[0].webview.takeSnapshotWithConfiguration_completionHandler_(como, guardar)
        AppHelper.callAfter(pedir)
        listo.wait(10)
        self.cuadros.append((png, segundos))

    def ir(self, selector, pasos=7):
        caja = w.evaluate_js(f"(()=>{{const r=document.querySelector({selector!r}).getBoundingClientRect();return [r.left+Math.min(r.width/2,90),r.top+r.height/2]}})()")
        x0, y0 = self.en
        for i in range(1, pasos + 1):
            t = i / pasos
            t = t * t * (3 - 2 * t)
            self.en = (x0 + (caja[0] - x0) * t, y0 + (caja[1] - y0) * t)
            w.evaluate_js(f"document.getElementById('cursor').style.left='{self.en[0]}px';document.getElementById('cursor').style.top='{self.en[1]}px'")
            self.cuadro(.05)

    def clic(self, selector, espera=700):
        self.ir(selector)
        w.evaluate_js("document.getElementById('cursor').style.scale='.82'")
        self.cuadro(.16)
        js(f"document.querySelector({selector!r}).click();document.getElementById('cursor').style.scale='1';await w({espera})")

    def guardar(self, destino):
        lista = self.dir / 'lista.txt'
        lista.write_text(''.join(f"file '{p}'\nduration {s}\n" for p, s in self.cuadros) + f"file '{self.cuadros[-1][0]}'\n")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lista), '-vf',
                        'scale=960:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
                        '-fps_mode', 'vfr', str(destino)], check=True)
        print(destino.relative_to(RAIZ), round(destino.stat().st_size / 1024), 'KB,', len(self.cuadros), 'cuadros')


def animaciones():
    docs = RAIZ / 'docs'
    time.sleep(2)
    api.poner('inicio')
    api.ir_clasificar(DISCO)
    time.sleep(1.8)
    js("await abrirFuente('Fotos/Fotos iPhone',null,0);await w(2300)")

    a = Animacion()                                  # a video under the cursor, and seeking
    a.cuadro(1)
    js("[...document.querySelectorAll('.foto')].find(x=>x.querySelector('.dato')).id='uno'")
    a.ir('#uno')
    a.cuadro(.3)
    js("verPrevia(document.getElementById('uno').dataset.id,true);ponerSobre(previa.id);await w(1100);previa.video.pause();irA(1);await w(250);"
       "document.querySelector('[data-previa=pausa]').innerHTML=ic('pause')")
    a.cuadro(.8)
    for t in range(1, 7):
        js(f"irA({1 + t * .9});await w(110);pintarMandos()")
        a.cuadro(.12)
    a.ir('#pv-medio input')
    for t in range(1, 11):
        js(f"irA({6.4 + t * 1.4});await w(110);pintarMandos();const b=document.querySelector('#pv-medio input').getBoundingClientRect();"
           f"document.getElementById('cursor').style.left=(b.left+b.width*{(6.4 + t * 1.4) / 24})+'px'")
        a.cuadro(.12)
    a.cuadro(1.6)
    a.guardar(docs / 'video.gif')
    js("document.getElementById('uno').removeAttribute('id');ponerSobre(null);verPrevia(grupo().piezas[0].id);await w(300)")

    a = Animacion()                                  # a whole group to its folder, and undo
    a.cuadro(1.4)
    a.clic('[data-tema="Viajes"]')
    js("document.activeElement.blur()")
    a.cuadro(2.6)
    a.clic('.eventos [data-evento="Semana Santa"]', 1800)
    a.cuadro(2.8)
    a.clic('.par [data-deshacer]', 2200)
    a.cuadro(2.4)
    a.guardar(docs / 'clasificar.gif')

    js("entrarUna();await w(1200);C.una.destino={tema:'Viajes',evento:'Semana Santa'};pintarDestino();pintarLado()")
    a = Animacion()                                  # one by one, with the arrows
    js(f"document.getElementById('cursor').remove();document.body.insertAdjacentHTML('beforeend',{TECLA!r})")
    a.cuadro(1.6)
    for tecla, que, lado in (('→', 'queda', 1), ('→', 'queda', 1), ('←', 'borrar', -1), ('→', 'queda', 1), ('⌘Z', None, 0)):
        js(f"const t=document.getElementById('tecla');t.textContent='{tecla}';t.style.opacity=1")
        a.cuadro(.35)
        for x in (70, 190, 360) if que else ():
            js(f"moverCarta({x * lado},0)")
            a.cuadro(.06)
        js((f"decidir('{que}')" if que else "await unaVuelta(true)") + ";document.querySelectorAll('.carta.sale').forEach(x=>x.remove());await w(420)")
        a.cuadro(.25)
        js("document.getElementById('tecla').style.opacity=0")
        a.cuadro(.75)
    a.cuadro(.8)
    a.guardar(docs / 'una.gif')
    js("while(C.una.pasos.length)await unaVuelta(true)")


def correr():
    (animaciones if sys.argv[2:] == ['animaciones'] else imagenes)()
    sys.stdout.flush()
    os._exit(0)


threading.Timer(55, lambda: (print("tiempo agotado", flush=True), os._exit(1))).start()
from webview.platforms.cocoa import BrowserView  # noqa: E402
BrowserView.app.setActivationPolicy_(1)          # works without showing in the Dock
webview.start(correr)
