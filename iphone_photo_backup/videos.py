"""
Plays the videos of the open folder inside the window.

La página pide cada video a este servidor, que solo escucha en la propia Mac (127.0.0.1), con
una clave nueva en cada arranque, y solo entrega los videos de la carpeta abierta en Clasificar.
WebKit exige poder pedir un archivo por partes (Range), así que un video de varios GB empieza
de inmediato y se lee solo lo que se ve.
"""

import os
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TIPOS = {'.mov': 'video/quicktime', '.mp4': 'video/mp4', '.m4v': 'video/mp4'}   # what WebKit plays
TRAMO = 256 * 1024
RANGO = re.compile(r'^bytes=(\d*)-(\d*)$')


def tramo_pedido(cabecera, total):
    """(first, last) bytes of a Range header; None for the whole file, False if it can't be met."""
    m = RANGO.match((cabecera or '').strip())
    if not m or not any(m.groups()):
        return None
    a, b = m.groups()
    if a:
        inicio, fin = int(a), min(int(b), total - 1) if b else total - 1
    else:
        inicio, fin = max(total - int(b), 0), total - 1
    return (inicio, fin) if inicio <= fin and inicio < total else False


class _Servidor(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        """The page drops a video as soon as it goes to the next one: that is not worth a trace."""


class ServidorVideos:
    """`ruta_de(id)` gives the file of a piece, or None. `url` is ready to append an id to."""

    def __init__(self, ruta_de):
        clave = secrets.token_urlsafe(18)

        class Pedido(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *args):
                pass

            def do_HEAD(self):
                self._responder(cuerpo=False)

            def do_GET(self):
                self._responder(cuerpo=True)

            def _error(self, codigo, **cabeceras):
                self.send_response(codigo)
                for k, v in cabeceras.items():
                    self.send_header(k.replace('_', '-'), v)
                self.send_header('Content-Length', '0')
                self.end_headers()

            def _responder(self, cuerpo):
                partes = self.path.split('/')
                ruta = None
                if len(partes) == 3 and secrets.compare_digest(partes[1].encode(), clave.encode()):
                    ruta = ruta_de(partes[2])
                tipo = ruta and TIPOS.get(os.path.splitext(ruta)[1].lower())
                if not tipo:
                    return self._error(404)
                try:
                    with open(ruta, 'rb') as f:
                        total = os.fstat(f.fileno()).st_size
                        tramo = tramo_pedido(self.headers.get('Range'), total)
                        if tramo is False:
                            return self._error(416, Content_Range=f'bytes */{total}')
                        inicio, fin = tramo or (0, total - 1)
                        self.send_response(206 if tramo else 200)
                        self.send_header('Content-Type', tipo)
                        self.send_header('Accept-Ranges', 'bytes')
                        self.send_header('Cache-Control', 'no-store')
                        self.send_header('Content-Length', str(fin - inicio + 1))
                        if tramo:
                            self.send_header('Content-Range', f'bytes {inicio}-{fin}/{total}')
                        self.end_headers()
                        if not cuerpo:
                            return
                        f.seek(inicio)
                        falta = fin - inicio + 1
                        while falta > 0:
                            datos = f.read(min(TRAMO, falta))
                            if not datos:
                                break
                            self.wfile.write(datos)
                            falta -= len(datos)
                        if falta:
                            self.close_connection = True
                except (BrokenPipeError, ConnectionResetError):
                    self.close_connection = True      # the page stopped watching
                except OSError:
                    self.close_connection = True

        self._http = _Servidor(('127.0.0.1', 0), Pedido)
        self._http.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._http.server_address[1]}/{clave}/"
        threading.Thread(target=self._http.serve_forever, daemon=True).start()

    def cerrar(self):
        self._http.shutdown()
        self._http.server_close()
