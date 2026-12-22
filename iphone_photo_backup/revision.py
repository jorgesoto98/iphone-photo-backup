"""
Checks that the window app has everything it needs: `ibackup-ventana --revisar`.

El script que arma la app descargable lo corre dentro de ella antes de publicarla: abre la
página en una ventana oculta, carga las imágenes de la guía, dibuja una miniatura y prueba
las piezas que hablan con el iPhone y con OneDrive.
"""

import os
import subprocess
import threading


def revisar(html):
    import webview

    from . import clasificar, nube
    fallas = []

    def prueba(nombre, hacer):
        try:
            dato = hacer()
            print(f"  bien   {nombre}: {dato}", flush=True)
        except Exception as e:
            fallas.append(nombre)
            print(f"  FALLA  {nombre}: {type(e).__name__}: {e}", flush=True)

    def iphone():
        from pymobiledevice3.lockdown import create_using_usbmux  # noqa: F401
        from pymobiledevice3.services.afc import AfcService  # noqa: F401
        from pymobiledevice3.usbmux import list_devices
        return f"{len(list_devices())} conectados"

    def onedrive():
        if not nube.rclone_bin():
            return "sin rclone (opcional)"
        r = subprocess.run([nube.rclone_bin(), 'version'], capture_output=True, text=True, timeout=30, check=True)
        return r.stdout.splitlines()[0]

    def miniatura():
        foto = clasificar._imagen(str(html.parent / 'guia' / 'clasificar.jpg'), 320)
        if not foto or foto[:2] != b'\xff\xd8':
            raise RuntimeError("no se dibujó")
        return f"{len(foto)} bytes"

    prueba("iPhone", iphone)
    prueba("OneDrive", onedrive)
    prueba("miniaturas", miniatura)

    ventana = webview.create_window("Revisión", url=str(html), hidden=True)
    pagina = """(async () => {
      for (const g of GUIA) { const i = new Image(); i.src = 'guia/' + g.id + '.jpg'; await i.decode(); }
      return GUIA.length + ' temas de la guía con su imagen';
    })()"""

    def correr():
        listo, sale = threading.Event(), []

        def en_pagina():
            ventana.evaluate_js(pagina, lambda x: (sale.append(x), listo.set()))
            if not listo.wait(20) or 'temas' not in str(sale[0]):
                raise RuntimeError(sale[0] if sale else "la página no respondió")
            return sale[0]
        ventana.events.loaded.wait(20)
        prueba("página", en_pagina)
        print("Todo bien." if not fallas else f"Con fallas: {', '.join(fallas)}", flush=True)
        os._exit(1 if fallas else 0)

    webview.start(correr)
