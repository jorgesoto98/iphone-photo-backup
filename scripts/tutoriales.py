"""Copies the guide of the app into the README, between its marks. Run it after changing the guide.

    python scripts/tutoriales.py          (needs node, to read the guide from ventana.html)
"""
import json
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IMAGEN = {'clasificar': 'docs/clasificar.gif', 'una': 'docs/una.gif'}
EXTRA = {'clasificar': "\n**Ver un video antes de decidir:** detén el cursor encima y aparece en la vista previa. Avanza con la barra o salta de 10 en 10 segundos.\n\n"
                       "![Un video en la vista previa](docs/video.gif)\n"}


def md(texto):
    return re.sub(r'<kbd[^>]*>(.*?)</kbd>', r'`\1`', re.sub(r'<b>(.*?)</b>', r'**\1**', texto))


html = (RAIZ / 'iphone_photo_backup/ventana.html').read_text()
inicio = html.index("const GUIA = [")
codigo = html[inicio:html.index("];", inicio) + 2] + "console.log(JSON.stringify(GUIA))"
guia = json.loads(subprocess.run(['node', '-e', codigo], capture_output=True, text=True, check=True).stdout)

partes = ["| | Tutorial | Para qué |\n|---|---|---|\n" + '\n'.join(
    f"| {i} | [{g['titulo']}](#{i}-{g['titulo'].lower().replace(' ', '-')}) | {g['lead']} |" for i, g in enumerate(guia, 1))]
for i, g in enumerate(guia, 1):
    pasos = '\n'.join(f"{n}. {md(p)}" for n, p in enumerate(g['pasos'], 1))
    partes.append(f"### {i}. {g['titulo']}\n\n{g['lead']}\n\n![{g['titulo']}]({IMAGEN.get(g['id'], 'iphone_photo_backup/guia/' + g['id'] + '.jpg')})\n\n"
                  f"{pasos}\n{EXTRA.get(g['id'], '')}\n> {md(g['nota'])}")
readme = RAIZ / 'README.md'
antes, resto = readme.read_text().split('<!-- tutoriales -->\n')
readme.write_text(antes + '<!-- tutoriales -->\n' + '\n\n'.join(partes) + '\n<!-- /tutoriales -->\n' + resto.split('<!-- /tutoriales -->\n')[1])
