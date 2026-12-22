"""Background of the disk image: «arrastra la app a Aplicaciones». python fondo.py <carpeta>"""
import sys

from PIL import Image, ImageDraw, ImageFont

LETRA = '/System/Library/Fonts/Helvetica.ttc'
for escala, nombre in ((1, 'fondo.png'), (2, 'fondo@2x.png')):
    im = Image.new('RGB', (600 * escala, 400 * escala), (245, 245, 244))
    d = ImageDraw.Draw(im)
    d.text((300 * escala, 62 * escala), "Arrastra la app a Aplicaciones", font=ImageFont.truetype(LETRA, 22 * escala, index=1), fill=(28, 28, 30), anchor='mm')
    d.text((300 * escala, 346 * escala), "Después ábrela desde Aplicaciones", font=ImageFont.truetype(LETRA, 14 * escala), fill=(87, 87, 92), anchor='mm')
    y, a, b = 200 * escala, 262 * escala, 338 * escala
    d.line((a, y, b, y), fill=(42, 111, 219), width=5 * escala)
    d.line([(b - 16 * escala, y - 15 * escala), (b, y), (b - 16 * escala, y + 15 * escala)], fill=(42, 111, 219), width=5 * escala, joint='curve')
    im.save(f"{sys.argv[1]}/{nombre}", dpi=(72 * escala, 72 * escala))
