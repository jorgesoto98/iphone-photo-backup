"""The OneDrive connection, against a stand-in for rclone that keeps its settings in a file."""
import json
import sys
import time

import pytest

from iphone_photo_backup import nube, ventana

RCLONE = """#!{python}
import json, os, sys, time
ruta, args = os.environ['FALSO_CONF'], sys.argv[1:]
conf = json.load(open(ruta))
def guardar():
    json.dump(conf, open(ruta, 'w'))
if args[:2] == ['config', 'dump']:
    print(json.dumps(conf))
elif args[:2] == ['config', 'create']:
    conf[args[2]] = {{'type': args[3]}}             # like the real one: it replaces what was there
    guardar()
    tipo = os.environ.get('FALSO_CUENTA')
    if tipo == 'espera':
        time.sleep(60)
    if tipo:
        conf[args[2]].update(token='x', drive_type=tipo)
        guardar()
elif args[0] == 'about':
    if conf[args[1].rstrip(':')]['token'] == 'vencido':
        sys.exit("couldn't fetch token: invalid_grant: maybe token expired?")
    print('{{}}')
elif args[:2] == ['config', 'delete']:
    conf.pop(args[2], None)
    guardar()
"""


@pytest.fixture
def api(tmp_path, monkeypatch):
    rclone = tmp_path / 'rclone'
    rclone.write_text(RCLONE.format(python=sys.executable))
    rclone.chmod(0o755)
    conf = tmp_path / 'conf.json'
    conf.write_text('{}')
    monkeypatch.setenv('FALSO_CONF', str(conf))
    monkeypatch.setattr(nube, 'rclone_bin', lambda: str(rclone))
    monkeypatch.setattr(nube, '_cache_remoto', (0.0, None))
    monkeypatch.setattr(nube, '_vencidos', set())
    monkeypatch.setattr(ventana, 'CONFIG', tmp_path / 'ventana.json')
    a = ventana.Api()
    a.conf = conf
    return a


def conectar(api, monkeypatch, tipo):
    monkeypatch.setenv('FALSO_CUENTA', tipo)
    api.conectar_onedrive()
    api._hilo_conexion.join(20)
    return api.estado()


def test_cuenta_personal(api, monkeypatch):
    e = conectar(api, monkeypatch, 'personal')
    assert e['nube'] == {'rclone': True, 'remoto': 'onedrive', 'conectando': False} and e['error'] is None


def test_respeta_la_conexion_que_ya_existia(api, monkeypatch):
    trabajo = {'type': 'onedrive', 'token': 'suyo', 'drive_type': 'business'}
    api.conf.write_text(json.dumps({'onedrive': trabajo}))
    e = conectar(api, monkeypatch, 'personal')
    assert e['nube']['remoto'] == 'onedrive-2'
    assert json.loads(api.conf.read_text())['onedrive'] == trabajo


def test_cuenta_de_trabajo_avisa_y_no_deja_nada(api, monkeypatch):
    e = conectar(api, monkeypatch, 'business')
    assert 'trabajo o escuela' in e['error'] and e['nube']['remoto'] is None and not e['nube']['conectando']
    assert json.loads(api.conf.read_text()) == {}


def test_sin_terminar_avisa(api, monkeypatch):
    e = conectar(api, monkeypatch, '')
    assert 'sin conectar' in e['error'] and json.loads(api.conf.read_text()) == {}


def test_se_vence_la_espera(api, monkeypatch):
    monkeypatch.setattr(ventana, 'ESPERA_CUENTA', 1)
    e = conectar(api, monkeypatch, 'espera')
    assert 'sin conectar' in e['error'] and not e['nube']['conectando']


@pytest.mark.parametrize('pausa', [0, 0.6])
def test_cancelar(api, monkeypatch, pausa):
    monkeypatch.setenv('FALSO_CUENTA', 'espera')
    api.conectar_onedrive()
    assert api.estado()['nube']['conectando']
    time.sleep(pausa)
    api.cancelar_onedrive()
    api._hilo_conexion.join(20)
    e = api.estado()
    assert not e['nube']['conectando'] and e['error'] is None and json.loads(api.conf.read_text()) == {}


def test_permiso_vencido_se_renueva(api, monkeypatch, tmp_path):
    api.conf.write_text(json.dumps({'onedrive': {'type': 'onedrive', 'token': 'vencido', 'drive_type': 'personal'}}))
    e = api.ir_subida(str(tmp_path))
    assert 'venció' in e['error'] and e['nube']['remoto'] is None and e['fase'] == 'inicio'
    e = conectar(api, monkeypatch, 'personal')
    assert e['nube']['remoto'] == 'onedrive-2' and e['error'] is None
    nube._vencidos.clear()                              # the app was opened again
    assert api.ir_subida(str(tmp_path))['subida']['remoto'] == 'onedrive-2'


def test_buscar_mientras_termina_la_conexion(api, monkeypatch):
    """Looking for devices used to bring back the «conectando» it had read at the start."""
    monkeypatch.setattr(api, '_ultimo_respaldo', lambda c: (api._estado['nube'].update(conectando=False), None)[1])
    api._estado['nube']['conectando'] = True
    assert not api.buscar()['nube']['conectando']


def test_pide_solo_los_permisos_que_usa(api, monkeypatch):
    pedido = []
    monkeypatch.setattr(nube, '_remotos', dict)
    monkeypatch.setattr(nube.subprocess, 'Popen', lambda args, **kw: pedido.append(args))
    nube.conectar()
    assert 'disable_site_permission=true' in pedido[0]
