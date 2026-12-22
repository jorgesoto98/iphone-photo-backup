"""Writes the licenses of everything the downloadable app carries inside.

    python scripts/app/licencias.py <salida.txt>      (with the Python that builds the app)
"""
import importlib.metadata as md
import sys

INICIO = """Respaldo iPhone
https://github.com/jorgesoto98/iphone-photo-backup

El código de este proyecto es de uso libre bajo la licencia MIT. La app descargable incluye
pymobiledevice3, que usa la GPL versión 3; por eso la app completa se distribuye bajo la GPL-3.0
y su código fuente está en la página de arriba.

This project's own code is MIT. The downloadable app includes pymobiledevice3 (GPL-3.0), so the app
as a whole is distributed under the GPL-3.0; its source code is at the address above.

Incluye rclone (https://rclone.org), licencia MIT, Copyright (C) 2019 by Nick Craig-Wood.
"""
FUERA = {'pip', 'setuptools', 'wheel', 'pyinstaller', 'pyinstaller-hooks-contrib', 'altgraph', 'macholib', 'iphone-photo-backup'}

partes = [INICIO]
for d in sorted(md.distributions(), key=lambda d: d.metadata['Name'].lower()):
    m = d.metadata
    if m['Name'].lower() in FUERA:
        continue
    nombre = m.get('License-Expression') or ', '.join(c.split('::')[-1].strip() for c in m.get_all('Classifier', []) if c.startswith('License')) \
        or (m.get('License') or 'ver su página').splitlines()[0][:80]
    partes.append(f"\n{'=' * 80}\n{m['Name']} {m['Version']} — {nombre}\n{m.get('Home-page') or next((u.split(',')[-1].strip() for u in m.get_all('Project-URL', [])), '')}\n")
    for f in d.files or []:
        if f.name.upper().startswith(('LICENSE', 'LICENCE', 'COPYING', 'NOTICE')) and f.locate().is_file():
            partes.append(f.locate().read_text(errors='replace'))
open(sys.argv[1], 'w', encoding='utf-8').write('\n'.join(partes))
