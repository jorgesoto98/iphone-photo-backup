"""Sorting never loses a file, never overwrites one, and can be undone."""

import os
import unicodedata
from datetime import datetime

import pytest

from iphone_photo_backup import cli, nube
from iphone_photo_backup.clasificar import Clasificador, ErrorClasificar, agrupar

ENTRADA = "Fotos/Fotos iPhone"


def nfc(x):
    return unicodedata.normalize('NFC', x)


@pytest.fixture
def disco(tmp_path):
    for d in (ENTRADA, "Fotos/Conciertos/2024/Festival 2024", "Fotos/Amigos", "Chats"):
        (tmp_path / d).mkdir(parents=True)
    return tmp_path


def crear(disco, rel, cuando="2024-04-12 20:00:00", contenido=None):
    ruta = disco / rel
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes((contenido or rel).encode())
    ts = datetime.fromisoformat(cuando).timestamp()
    os.utime(ruta, (ts, ts))
    return ruta


def foto_de(disco):
    """Every visible file with its content, whatever the folder."""
    return {nfc(os.path.relpath(os.path.join(r, f), disco)): open(os.path.join(r, f), 'rb').read()
            for r, _, fs in os.walk(disco) for f in fs if '_respaldo' not in os.path.relpath(r, disco)}


def ids(vista):
    return [p['id'] for g in vista['grupos'] for p in g['piezas']]


def test_una_foto_viaja_con_su_video_su_edicion_y_su_aae(disco):
    for n in ("IMG_1.HEIC", "IMG_1.MOV", "IMG_1.AAE", "IMG_1_editada.jpg", "IMG_1_2.AAE"):
        crear(disco, f"{ENTRADA}/2024/04-Abr/{n}")
    c = Clasificador(str(disco))
    v = c.abrir(ENTRADA)
    assert len(ids(v)) == 1
    c.mover(ids(v), "Conciertos", "Festival 2024")
    assert sorted(os.listdir(disco / "Fotos/Conciertos/2024/Festival 2024")) == [
        "IMG_1.AAE", "IMG_1.HEIC", "IMG_1.MOV", "IMG_1_2.AAE", "IMG_1_editada.jpg"]
    assert not (disco / ENTRADA / "2024").exists() and (disco / ENTRADA).is_dir()


def test_mismo_nombre_con_otra_fecha_son_dos_fotos(disco):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC", "2024-04-01 10:00:00")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.JPG", "2024-04-20 10:00:00")
    assert len(ids(Clasificador(str(disco)).abrir(ENTRADA))) == 2


def test_un_nombre_ocupado_no_se_sobrescribe(disco):
    crear(disco, "Fotos/Amigos/2024/IMG_1.HEIC", contenido="la que ya estaba")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC", contenido="nueva")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.MOV", contenido="nueva mov")
    c = Clasificador(str(disco))
    c.mover(ids(c.abrir(ENTRADA)), "Amigos")
    f = foto_de(disco)
    assert f["Fotos/Amigos/2024/IMG_1.HEIC"] == b"la que ya estaba"
    assert f["Fotos/Amigos/2024/IMG_1_2.HEIC"] == b"nueva"
    assert f["Fotos/Amigos/2024/IMG_1_2.MOV"] == b"nueva mov"


def test_dos_que_chocan_entre_si_en_el_mismo_viaje(disco):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.JPG", "2024-04-01 10:00:00", "a")
    crear(disco, f"{ENTRADA}/2024/05-May/img_1.jpg", "2024-05-01 10:00:00", "b")
    c = Clasificador(str(disco))
    c.mover(ids(c.abrir(ENTRADA)), "Amigos")
    assert sorted(foto_de(disco).values()) == [b"a", b"b"]


def test_deshacer_deja_todo_igual_en_cadena(disco):
    for i in range(12):
        crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_{i}.HEIC", f"2024-04-12 20:{i:02}:00")
    crear(disco, "Fotos/Amigos/2024/IMG_3.HEIC", contenido="otra")
    antes = foto_de(disco)
    c = Clasificador(str(disco))
    todas = ids(c.abrir(ENTRADA))
    c.mover(todas[:5], "Amigos")
    c.borrar(todas[5:8])
    c.mover(todas[8:], "Día a día")
    assert foto_de(disco) != antes and len(foto_de(disco)) == len(antes)
    c = Clasificador(str(disco))                     # also after reopening the app
    vueltas = [c.deshacer() for _ in range(3)]
    assert not any(v['error'] for v in vueltas)
    assert [v['ids'] for v in vueltas] == [todas[8:], todas[5:8], todas[:5]]     # same ids: the page finds them again
    assert foto_de(disco) == antes
    with pytest.raises(ErrorClasificar):
        c.deshacer()


def test_rehacer_devuelve_lo_deshecho(disco):
    for i in range(6):
        crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_{i}.HEIC", f"2024-04-12 20:{i:02}:00")
    c = Clasificador(str(disco))
    todas = ids(c.abrir(ENTRADA))
    c.mover(todas[:3], "Amigos")
    c.borrar(todas[3:])
    final = foto_de(disco)
    c.deshacer(), c.deshacer()
    c = Clasificador(str(disco))
    v = c.fuentes()
    assert v['deshacer'] is None and (v['rehacer']['texto'], v['rehacer']['piezas'], v['rehacer']['de']) == ("Amigos › 2024", 3, "Fotos iPhone")
    assert not c.rehacer()['error'] and not c.rehacer()['error']
    assert foto_de(disco) == final and c.fuentes()['rehacer'] is None
    with pytest.raises(ErrorClasificar):
        c.rehacer()
    c.deshacer()
    assert c.fuentes()['deshacer']['texto'] == "Amigos › 2024"


def test_lo_deshecho_se_puede_volver_a_mover_sin_releer_la_carpeta(disco):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    c = Clasificador(str(disco))
    a, = ids(c.abrir(ENTRADA))
    c.mover([a], "Amigos")
    c.deshacer()
    assert c.ruta(a) and c.borrar([a])['movidas'] == [a]
    c.deshacer(), c.rehacer()
    with pytest.raises(ErrorClasificar):
        c.mover([a], "Amigos")
    c.deshacer()
    assert c.mover([a], "Día a día")['movidas'] == [a] and len(foto_de(disco)) == 1


def test_una_accion_nueva_cierra_lo_que_se_podia_rehacer(disco):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_2.HEIC", "2024-04-12 21:00:00")
    c = Clasificador(str(disco))
    a, b = ids(c.abrir(ENTRADA))
    c.mover([a], "Amigos")
    c.deshacer()
    c.abrir(ENTRADA)
    assert c.mover([b], "Día a día")['rehacer'] is None


def test_el_resumen_dice_de_donde_salio(disco):
    crear(disco, "Fotos/Familia/Fotos USB/a.jpg")
    crear(disco, "Chats/WhatsApp Chat - Ana/00000001-PHOTO-2023-05-06-12-33-11.jpg")
    c = Clasificador(str(disco))
    c.mover(ids(c.abrir("Fotos/Familia/Fotos USB")), "Familia")
    assert c.fuentes()['deshacer']['de'] == "Fotos USB"
    c.borrar(ids(c.abrir("Chats/WhatsApp Chat - Ana")))
    assert c.fuentes()['deshacer']['de'] == "Ana"
    c.regresar(ids(c.abrir("Fotos/Por borrar")))
    assert c.fuentes()['deshacer']['de'] == "Por borrar"


@pytest.mark.parametrize("nombre,evento", [("Agosto 2003", None), ("Agosto de 2003", None), ("08-Ago", None), ("2003", None),
                                           ("Mar", "Mar"), ("Agosto en la playa", "Agosto en la playa"), ("Boda 2003", "Boda 2003")])
def test_un_mes_no_se_propone_como_evento(disco, nombre, evento):
    crear(disco, f"Fotos/Familia/Viejas/{nombre}/a.jpg")
    c = Clasificador(str(disco))
    assert c.abrir("Fotos/Familia/Viejas", 'carpeta')['grupos'][0]['evento'] == evento


def test_por_borrar_regresa_a_su_carpeta_y_vaciar_pide_el_numero(disco):
    crear(disco, "Chats/Grupos/Amigos - WhatsApp Chat/00000001-PHOTO-2023-05-06-12-33-11.jpg")
    crear(disco, "Chats/Grupos/Amigos - WhatsApp Chat/00000002-PHOTO-2023-05-06-12-34-11.jpg")
    crear(disco, "Chats/Grupos/Amigos - WhatsApp Chat/_chat.txt")
    crear(disco, "Chats/Grupos/Amigos - WhatsApp Chat/00000003-AUDIO-2023-05-06-12-35-11.opus")
    c = Clasificador(str(disco))
    fuente = next(f for f in c.fuentes()['fuentes'] if f['seccion'] == 'Grupos de WhatsApp')
    assert (fuente['nombre'], fuente['fotos']) == ("Amigos", 2)
    v = c.abrir(fuente['id'])
    assert v['grupos'][0]['titulo'] == "Mayo de 2023"
    a, b = ids(v)
    c.borrar([a, b])
    papelera = c.abrir("Fotos/Por borrar")
    c.regresar(ids(papelera)[:1])
    assert len([k for k in foto_de(disco) if k.startswith("Chats/") and k.endswith(".jpg")]) == 1
    with pytest.raises(ErrorClasificar):
        c.vaciar(2)
    assert c.vaciar(1)['archivos'] == 1
    assert not (disco / "Fotos/Por borrar").exists()
    quedan = foto_de(disco)
    assert sum(k.endswith(".jpg") for k in quedan) == 1
    assert any(k.endswith("_chat.txt") for k in quedan) and any(k.endswith(".opus") for k in quedan)


def test_vaciar_solo_toca_por_borrar_y_ya_no_se_deshace(disco):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_2.HEIC", "2024-04-12 21:00:00")
    c = Clasificador(str(disco))
    a, b = ids(c.abrir(ENTRADA))
    c.mover([a], "Amigos")
    c.borrar([b])
    c.vaciar(1)
    assert list(foto_de(disco)) == ["Fotos/Amigos/2024/IMG_1.HEIC"]
    assert c.fuentes()['deshacer']['accion'] == 'mover'


def test_el_respaldo_reconoce_lo_movido_y_omite_lo_descartado(disco):
    entrada = str(disco / ENTRADA)
    items = []
    for i, n in enumerate(("IMG_1.HEIC", "IMG_2.HEIC", "IMG_3.HEIC")):
        ruta = crear(disco, f"{ENTRADA}/2024/04-Abr/{n}", f"2024-04-12 20:0{i}:00")
        items.append(dict(src=f"/DCIM/100APPLE/{n}", size=ruta.stat().st_size, name=n, reldir="2024/04-Abr",
                          ts=None, asset=None, path=str(ruta)))
    crear(disco, "Fotos/Amigos/2024/IMG_1.HEIC", contenido="ocupa el nombre")
    with cli.open_manifest(entrada) as fh:
        for i in items:
            cli.record(fh, i, entrada)
    fecha = cli.load_manifest(entrada)[cli.item_key(items[0])]['at']
    c = Clasificador(str(disco))
    a, b, _ = ids(c.abrir(ENTRADA))
    c.mover([a], "Amigos")
    c.borrar([b])
    c.vaciar(1)

    def plan():
        nuevos = [{k: v for k, v in i.items() if k != 'path'} for i in items]
        with cli.open_manifest(entrada) as fh:
            copiar = cli.plan_copies(nuevos, cli.index_destination(str(disco)), cli.load_manifest(entrada), entrada, fh)
        return nuevos, copiar

    nuevos, copiar = plan()
    assert copiar == []
    assert os.path.basename(nuevos[0]['path']) == "IMG_1_2.HEIC" and nuevos[1]['discarded']
    verificados, pendientes, _ = cli.verify_items(nuevos, entrada)
    assert (len(verificados), pendientes) == (2, 0)
    assert cli.load_manifest(entrada)[cli.item_key(items[0])]['at'] == fecha


def test_deshacer_un_descarte_lo_devuelve_al_respaldo(disco):
    entrada = str(disco / ENTRADA)
    ruta = crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    item = dict(src="/DCIM/100APPLE/IMG_1.HEIC", size=ruta.stat().st_size, asset=None, path=str(ruta))
    with cli.open_manifest(entrada) as fh:
        cli.record(fh, item, entrada)
    c = Clasificador(str(disco))
    c.borrar(ids(c.abrir(ENTRADA)))
    assert cli.load_manifest(entrada)[cli.item_key(item)]['descartada']
    c.mover(ids(c.abrir("Fotos/Por borrar")), "Amigos")
    assert 'descartada' not in cli.load_manifest(entrada)[cli.item_key(item)]
    c.deshacer()
    assert cli.load_manifest(entrada)[cli.item_key(item)]['descartada']
    c.deshacer()
    reg = cli.load_manifest(entrada)[cli.item_key(item)]
    assert 'descartada' not in reg and os.path.samefile(os.path.join(entrada, reg['path']), ruta)


def test_momentos_juntan_dias_seguidos_y_las_sueltas_van_por_mes(disco):
    for i in range(12):
        crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_{i}.HEIC", f"2024-04-{12 + i // 6} {20 - 8 * (i // 6)}:{i:02}:00")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_90.HEIC", "2024-04-02 10:00:00")
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_91.HEIC", "2024-04-25 10:00:00")
    v = Clasificador(str(disco)).abrir(ENTRADA)
    assert [(g['titulo'], len(g['piezas'])) for g in v['grupos']] == [
        ("Sueltas de abril de 2024", 2), ("12–13 de abril de 2024", 12)]


def test_un_evento_queda_en_un_solo_anio(disco):
    crear(disco, f"{ENTRADA}/2023/12-Dic/IMG_1.HEIC", "2023-12-31 23:50:00")
    crear(disco, f"{ENTRADA}/2023/12-Dic/IMG_2.HEIC", "2023-12-31 23:55:00")
    crear(disco, f"{ENTRADA}/2024/01-Ene/IMG_3.HEIC", "2024-01-01 00:10:00")
    c = Clasificador(str(disco))
    c.mover(ids(c.abrir(ENTRADA)), "Familia", "Año Nuevo")
    assert len(os.listdir(disco / "Fotos/Familia/2023/Año Nuevo")) == 3


def test_carpetas_sueltas_y_meses(disco):
    crear(disco, "Fotos/Coro/2023/11-Nov/a.jpg", "2023-11-02 10:00:00")
    crear(disco, "Fotos/Coro/2023/12-Dic/a.jpg", "2023-12-02 10:00:00")
    crear(disco, "Fotos/Familia/Fotos Familia/Chicago 2004/b.jpg", "2004-07-02 10:00:00")
    c = Clasificador(str(disco))
    assert c.meses() == [dict(tema="Coro", anio="2023", carpetas=2)]
    c.juntar_meses()
    assert sorted(os.listdir(disco / "Fotos/Coro/2023")) == ["a.jpg", "a_2.jpg"]
    v = c.abrir("Fotos/Familia/Fotos Familia")
    assert (v['modo'], v['grupos'][0]['evento'], v['grupos'][0]['anio']) == ("carpeta", "Chicago 2004", "2004")
    c.mover(ids(v), "Familia", "Chicago 2004")
    assert (disco / "Fotos/Familia/2004/Chicago 2004/b.jpg").exists()


@pytest.mark.parametrize("nombre", ["", "  ", "../fuera", "a/b", ".oculta", "a:b", "x" * 81])
def test_nombres_que_no_sirven(disco, nombre):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    c = Clasificador(str(disco))
    with pytest.raises(ErrorClasificar):
        c.mover(ids(c.abrir(ENTRADA)), nombre)
    assert len(foto_de(disco)) == 1


def test_si_falla_a_la_mitad_lo_movido_se_puede_deshacer(disco, monkeypatch):
    for i in range(4):
        crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_{i}.HEIC", f"2024-04-12 20:0{i}:00")
    antes = foto_de(disco)
    c = Clasificador(str(disco))
    todas = ids(c.abrir(ENTRADA))
    real, llamadas = os.rename, []

    def falla(a, b):
        llamadas.append(a)
        if len(llamadas) == 3:
            raise OSError(5, "Input/output error")
        return real(a, b)
    monkeypatch.setattr(os, "rename", falla)
    r = c.mover(todas, "Amigos")
    assert len(r['movidas']) == 2 and r['error']
    assert len(foto_de(disco)) == 4
    monkeypatch.setattr(os, "rename", real)
    c.deshacer()
    assert foto_de(disco) == antes


def test_los_acentos_del_disco_no_duplican_carpetas(disco):
    (disco / "Fotos" / unicodedata.normalize('NFD', "Día a día") / "2024").mkdir(parents=True)
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    c = Clasificador(str(disco))
    assert [t['nombre'] for t in c.temas()].count("Día a día") == 1
    c.mover(ids(c.abrir(ENTRADA)), "Día a día")
    assert sum(nfc(x) == "Día a día" for x in os.listdir(disco / "Fotos")) == 1


def test_el_anio_de_la_carpeta_corrige_una_fecha_perdida(disco):
    crear(disco, "Fotos/Familia/Fotos Familia/Chicago 2004/a.jpg", "2026-01-05 10:00:00")
    crear(disco, "Fotos/Familia/Fotos Familia/Diciembre 2003/b.jpg", "2026-01-05 10:00:00")
    crear(disco, "Fotos/Familia/Fotos Familia/varios/c.jpg", "2005-03-05 10:00:00")
    v = Clasificador(str(disco)).abrir("Fotos/Familia/Fotos Familia")
    assert {g['titulo']: (g['anio'], g['desde'][:7]) for g in v['grupos']} == {
        "Chicago 2004": ("2004", "2004-01"), "Diciembre 2003": ("2003", "2003-12"), "varios": ("2005", "2005-03")}


def test_por_borrar_no_se_sube_a_la_nube(disco):
    crear(disco, "Fotos/Por borrar/Chats/x.jpg")
    crear(disco, "Fotos/Amigos/2024/y.jpg")
    assert nube.medir(str(disco / "Fotos"))[1] == 1


def abrir_todo(c):
    return {f['nombre']: f['fotos'] for f in c.fuentes()['fuentes']}


def test_respaldo_en_la_raiz_del_disco_y_sin_carpeta_fotos(tmp_path):
    crear(tmp_path, "Fotos iPhone/2024/04-Abr/IMG_1.HEIC")
    crear(tmp_path, "Documentos/factura.jpg")
    c = Clasificador(str(tmp_path))
    assert abrir_todo(c) == {"Fotos iPhone": 1}
    assert [t['nombre'] for t in c.temas()] == ["Día a día"]
    c.mover(ids(c.abrir("Fotos iPhone")), "Viajes", "Playa")
    assert sorted(foto_de(tmp_path)) == ["Documentos/factura.jpg", "Fotos/Viajes/2024/Playa/IMG_1.HEIC"]
    assert (tmp_path / "Fotos iPhone").is_dir()
    c.deshacer()
    assert "Fotos iPhone/2024/04-Abr/IMG_1.HEIC" in foto_de(tmp_path)


@pytest.mark.parametrize("carpeta", ["", "Fotos"])
def test_respaldo_que_comparte_carpeta_con_otras_cosas(tmp_path, carpeta):
    base = f"{carpeta}/" if carpeta else ""
    crear(tmp_path, f"{base}2024/04-Abr/IMG_1.HEIC")
    crear(tmp_path, f"{base}Trabajo/logo.png")
    c = Clasificador(str(tmp_path), str(tmp_path / carpeta) if carpeta else str(tmp_path))
    fuente = c.fuentes()['fuentes'][0]
    assert (fuente['nombre'], fuente['fotos']) == ("Fotos iPhone", 1)
    c.borrar(ids(c.abrir(fuente['id'])))
    c.regresar(ids(c.abrir("Fotos/Por borrar")))
    assert f"{base}2024/04-Abr/IMG_1.HEIC" in foto_de(tmp_path)
    assert "2024" not in [t['nombre'] for t in c.temas()]


def test_carpeta_elegida_por_la_persona(tmp_path):
    crear(tmp_path, "Respaldos/Mi iPhone/2024/04-Abr/IMG_1.HEIC")
    c = Clasificador(str(tmp_path), str(tmp_path / "Respaldos/Mi iPhone"))
    assert abrir_todo(c) == {"Mi iPhone": 1}
    c.mover(ids(c.abrir("Respaldos/Mi iPhone")), "Familia")
    assert (tmp_path / "Respaldos/Mi iPhone").is_dir() and c.deshacer()['error'] is None


def test_chats_como_los_exporta_whatsapp(tmp_path):
    for carpeta in ("WhatsApp Chat - Ana", "Chat de WhatsApp con Luis", "Primos/WhatsApp Chat - Boda", "Grupos/Vecinos"):
        crear(tmp_path, f"Chats/{carpeta}/00000001-PHOTO-2023-05-06-12-33-11.jpg")
        crear(tmp_path, f"Chats/{carpeta}/_chat.txt")
    (tmp_path / "Fotos/Ana").mkdir(parents=True)
    fuentes = Clasificador(str(tmp_path)).fuentes()['fuentes']
    assert {(f['nombre'], f['seccion'], f['tema']) for f in fuentes} == {
        ("Ana", "Chats", "Ana"), ("Luis", "Chats", None), ("Primos › Boda", "Chats", None),
        ("Vecinos", "Grupos de WhatsApp", None)}


def test_solo_chats_en_el_disco(tmp_path):
    crear(tmp_path, "Chats/WhatsApp Chat - Ana/00000001-PHOTO-2023-05-06-12-33-11.jpg")
    c = Clasificador(str(tmp_path))
    c.mover(ids(c.abrir("Chats/WhatsApp Chat - Ana")), "Amigos")
    assert c.deshacer()['error'] is None and not (tmp_path / "Fotos/Fotos iPhone").exists()


@pytest.mark.parametrize("nombre", ["Por borrar", "por borrar", "Fotos iPhone", "_respaldo", "2024"])
def test_nombres_reservados(disco, nombre):
    crear(disco, f"{ENTRADA}/2024/04-Abr/IMG_1.HEIC")
    c = Clasificador(str(disco))
    with pytest.raises(ErrorClasificar):
        c.mover(ids(c.abrir(ENTRADA)), nombre)


def test_agrupar_vacio():
    assert agrupar([], 'momento') == []
