import http.client
import urllib.error
import urllib.request

import pytest

from iphone_photo_backup.videos import ServidorVideos, tramo_pedido

DATOS = bytes(range(256)) * 4000


@pytest.fixture
def servidor(tmp_path):
    (tmp_path / "a.mov").write_bytes(DATOS)
    (tmp_path / "notas.txt").write_bytes(b"privado")
    rutas = {'uno': str(tmp_path / "a.mov"), 'txt': str(tmp_path / "notas.txt"), 'ido': str(tmp_path / "ido.mov")}
    s = ServidorVideos(rutas.get)
    yield s
    s.cerrar()


def pedir(url, rango=None):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={'Range': rango} if rango else {}), timeout=5)
    return r.status, r.headers.get('Content-Range'), r.read()


@pytest.mark.parametrize("cabecera,esperado", [
    (None, None), ("bytes=0-1", (0, 1)), ("bytes=10-", (10, 99)), ("bytes=-5", (95, 99)),
    ("bytes=90-500", (90, 99)), ("bytes=100-", False), ("bytes=5-2", False), ("bytes=-", None), ("otra", None)])
def test_tramos(cabecera, esperado):
    assert tramo_pedido(cabecera, 100) == esperado


def test_entrega_por_partes(servidor):
    assert pedir(servidor.url + "uno") == (200, None, DATOS)
    assert pedir(servidor.url + "uno", "bytes=0-1") == (206, f"bytes 0-1/{len(DATOS)}", DATOS[:2])
    assert pedir(servidor.url + "uno", "bytes=500000-")[2] == DATOS[500000:]


@pytest.mark.parametrize("ruta", ["txt", "ido", "nada", "../a.mov", "uno/uno"])
def test_solo_videos_de_la_carpeta(servidor, ruta):
    with pytest.raises((urllib.error.HTTPError, http.client.HTTPException, OSError)):
        pedir(servidor.url + ruta)


def test_pide_la_clave_y_solo_escucha_en_la_mac(servidor):
    base = servidor.url.split('/')
    assert base[2].startswith("127.0.0.1:")
    with pytest.raises(urllib.error.HTTPError):
        pedir(f"http://{base[2]}/clave-falsa/uno")
