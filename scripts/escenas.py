"""Draws the made-up photos and videos of the demo disk used in the guide's pictures.

    python scripts/escenas.py <carpeta>        (needs Pillow, numpy and ffmpeg)
"""
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1200, 900


def cielo(a, b, alto=H):
    t = np.linspace(0, 1, alto)[:, None, None]
    fondo = np.zeros((H, W, 3)) + np.array(b)
    fondo[:alto] = np.array(a) * (1 - t) + np.array(b) * t
    return Image.fromarray(fondo.astype('uint8'))


def loma(r, base, amplitud, rugosa=1.0):
    x = np.arange(W + 1)
    y = sum(amplitud / k * np.sin(x * k * rugosa / r.uniform(170, 260) + r.uniform(0, 6)) for k in (1, 2, 3, 5))
    return [(int(i), int(base + v)) for i, v in zip(x, y)] + [(W, H), (0, H)]


def sol(im, x, y, radio, color):
    halo = Image.new('RGB', im.size)
    ImageDraw.Draw(halo).ellipse((x - radio * 3, y - radio * 3, x + radio * 3, y + radio * 3), fill=tuple(c // 3 for c in color))
    im = Image.fromarray(np.clip(np.asarray(im).astype(int) + np.asarray(halo.filter(ImageFilter.GaussianBlur(radio))), 0, 255).astype('uint8'))
    ImageDraw.Draw(im).ellipse((x - radio, y - radio, x + radio, y + radio), fill=color)
    return im


def playa(r):
    tarde = r.random() < .5
    im = cielo(*(((250, 176, 120), (252, 226, 190)) if tarde else ((92, 168, 214), (206, 232, 240))), 460)
    im = sol(im, r.randint(200, 1000), r.randint(150, 380), r.randint(40, 62), (255, 244, 214))
    d = ImageDraw.Draw(im)
    for i in range(460, 700):
        k = (i - 460) / 240
        d.line((0, i, W, i), fill=(int(38 + 60 * k), int(112 + 70 * k), int(140 + 50 * k)))
    for _ in range(70):
        x, y = r.randint(0, W), r.randint(470, 690)
        d.line((x, y, x + r.randint(20, 120), y), fill=(190, 222, 226), width=2)
    d.polygon(loma(r, 700, 14), fill=(232, 208, 164))
    if r.random() < .7:
        x = r.randint(150, 1050)
        d.line((x, 560, x + 26, 800), fill=(120, 84, 58), width=10)
        d.pieslice((x - 150, 480, x + 150, 720), 180, 360, fill=r.choice([(204, 72, 60), (240, 180, 60), (52, 122, 128)]))
    return im


def montana(r):
    im = sol(cielo((120, 160, 196), (244, 222, 200)), r.randint(200, 1000), r.randint(140, 300), 46, (255, 240, 210))
    d = ImageDraw.Draw(im)
    for i, c in enumerate(((164, 178, 196), (120, 142, 164), (78, 106, 122), (44, 74, 78), (28, 50, 48))):
        d.polygon(loma(r, 380 + i * 105, 110 - i * 16, 1 + i * .2), fill=c)
    return im


def bosque(r):
    im = cielo((196, 214, 204), (232, 236, 220))
    d = ImageDraw.Draw(im)
    for fila, c in enumerate(((134, 164, 144), (84, 124, 100), (44, 84, 66), (24, 54, 44))):
        for x in range(-40, W + 40, 90 - fila * 6):
            x += r.randint(-24, 24)
            y, h = 420 + fila * 130 + r.randint(-20, 20), 230 + fila * 60
            for k in range(3):
                d.polygon([(x, y - h + k * h // 4), (x - 34 - k * 17, y - h // 2 + k * h // 4), (x + 34 + k * 17, y - h // 2 + k * h // 4)], fill=c)
        d.rectangle((0, 420 + fila * 130, W, H), fill=c)
    return im


def ciudad(r):
    im = cielo((18, 24, 52), (92, 70, 104))
    d = ImageDraw.Draw(im)
    for c, alto in (((44, 46, 78), 420), ((26, 28, 50), 560)):
        x = -20
        while x < W:
            a, y = r.randint(70, 150), alto + r.randint(-190, 90)
            d.rectangle((x, y, x + a, H), fill=c)
            for wy in range(y + 16, H, 30):
                for wx in range(x + 12, x + a - 14, 24):
                    if r.random() < .38:
                        d.rectangle((wx, wy, wx + 10, wy + 14), fill=r.choice([(250, 214, 140), (244, 236, 200)]))
            x += a + r.randint(4, 16)
    return im


def concierto(r):
    base = np.asarray(cielo((14, 12, 26), (40, 22, 48))).astype(float)
    for _ in range(7):
        luz = Image.new('RGB', (W, H))
        x, x2 = r.randint(100, 1100), r.randint(-100, 1300)
        ImageDraw.Draw(luz).polygon([(x, 60), (x2 - 90, H), (x2 + 90, H)], fill=r.choice([(190, 60, 120), (50, 110, 210), (220, 140, 50), (60, 170, 160)]))
        base += np.asarray(luz.filter(ImageFilter.GaussianBlur(14))) * .55
    im = Image.fromarray(np.clip(base, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 40, W, 66), fill=(12, 10, 18))
    for _ in range(110):
        x, y, t = r.randint(-20, W), r.randint(690, 900), r.randint(24, 40)
        d.ellipse((x - t, y - t, x + t, y + t), fill=(10, 8, 16))
        if r.random() < .3:
            d.line((x, y, x + r.randint(-40, 40), y - 130), fill=(10, 8, 16), width=16)
    return im


def mesa(r):
    im = cielo(*r.choice([((176, 128, 92), (150, 104, 72)), ((222, 214, 200), (204, 194, 178))]))
    d = ImageDraw.Draw(im)
    for _ in range(r.randint(2, 4)):
        x, y, t = r.randint(200, 1000), r.randint(200, 700), r.randint(130, 220)
        d.ellipse((x - t, y - t, x + t, y + t), fill=(246, 244, 238))
        d.ellipse((x - t * .8, y - t * .8, x + t * .8, y + t * .8), fill=(236, 232, 224))
        for _ in range(16):
            a, b, s = x + r.randint(-t // 2, t // 2), y + r.randint(-t // 2, t // 2), r.randint(18, 40)
            d.ellipse((a - s, b - s, a + s, b + s), fill=r.choice([(196, 70, 52), (92, 142, 74), (232, 178, 70), (150, 84, 54)]))
    return im


def guardar(tarea):
    ruta, cuando, escena, semilla, video = tarea
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    r = random.Random(semilla)
    im = escena(r).filter(ImageFilter.GaussianBlur(.8))
    if video:
        jpg = ruta + '.jpg'
        im.resize((1920, 1440)).save(jpg, quality=90)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', jpg, '-f', 'lavfi', '-i', 'sine=frequency=220:duration=24', '-t', '24',
                        '-vf', "crop=1600:900:'(iw-ow)*t/24':'(ih-oh)/2',fps=24", '-pix_fmt', 'yuv420p', '-c:v', 'h264_videotoolbox', '-b:v', '2M', ruta], check=True)
        os.remove(jpg)
    else:
        if r.random() < .25:
            im = im.crop((262, 0, 937, 900))
        im.save(ruta, quality=82)
    os.utime(ruta, (cuando.timestamp(),) * 2)


def main(raiz):
    r, tareas, n = random.Random(7), [], 0
    meses = ('Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic')
    for inicio, cuantas, escenas in (("2024-03-28 09:00", 34, (playa, playa, playa, mesa)), ("2024-06-15 19:00", 18, (concierto, concierto, ciudad)),
                                     ("2024-10-05 08:00", 26, (montana, bosque)), ("2025-02-01 12:00", 14, (mesa, ciudad))):
        t = datetime.fromisoformat(inicio)
        for i in range(cuantas):
            t += timedelta(minutes=r.randint(5, 190))
            n += 1
            video = i % 9 == 5
            tareas.append((f"{raiz}/Fotos/Fotos iPhone/{t.year}/{t.month:02}-{meses[t.month - 1]}/IMG_{2100 + n}.{'mov' if video else 'jpg'}",
                           t, r.choice(escenas), n, video))
    for i in range(9):
        n += 1
        tareas.append((f"{raiz}/Fotos/Fotos iPhone/Capturas de pantalla/2024/05-May/IMG_{2100 + n}.png", datetime(2024, 5, 3, 9, i), ciudad, n, False))
    for carpeta, e in (("Viajes/2024/Oaxaca", bosque), ("Viajes/2024/Semana Santa", playa), ("Viajes/2024/La sierra", montana), ("Conciertos/2024/Festival de junio", concierto),
                       ("Familia/2024", mesa), ("Mascotas/2024", bosque)):
        n += 1
        tareas.append((f"{raiz}/Fotos/{carpeta}/IMG_{2100 + n}.jpg", datetime(2024, 1, 5), e, n, False))
    for chat, cuantas in (("WhatsApp Chat - Ana", 42), ("WhatsApp Chat - Mamá", 27), ("Grupos/WhatsApp Chat - Primos", 63)):
        for i in range(cuantas):
            n += 1
            t = datetime(2024, 1 + i % 9, 1 + i % 27, 12, i % 60)
            tareas.append((f"{raiz}/Chats/{chat}/{i:08}-PHOTO-{t:%Y-%m-%d-%H-%M-%S}.jpg", t, r.choice((mesa, playa, ciudad)), n, False))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(guardar, tareas))
    print(len(tareas), "archivos en", raiz)


if __name__ == '__main__':
    main(sys.argv[1])
