"""
Free-up-space report: what is already backed up and verified, biggest first, so the
owner can delete it from the Photos app with confidence.

Reporte para liberar espacio: lo que ya está respaldado y verificado, de mayor a menor.
"""

import html
from collections import defaultdict
from datetime import datetime

MONTHS_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def human_size(num_bytes):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(num_bytes) < 1024 or unit == 'TB':
            return f"{num_bytes:.1f} {unit}" if unit != 'B' else f"{num_bytes} B"
        num_bytes /= 1024


def fmt_date(d):
    if not d:
        return "—"
    return f"{d.day} {MONTHS_ES[d.month - 1]} {d.year}"


def fmt_duration(seconds):
    if not seconds:
        return ""
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def build_report(rows, pending_count, pending_bytes, iphone_name, destination, top=150):
    """rows: verified assets as dicts with name, date, is_video, duration, size, folder."""
    total = sum(r['size'] for r in rows)
    videos = [r for r in rows if r['is_video']]
    rows_sorted = sorted(rows, key=lambda r: r['size'], reverse=True)

    by_year = defaultdict(lambda: [0, 0, 0])   # year -> [count, videos, bytes]
    for r in rows:
        year = r['date'].year if r['date'] else 0
        by_year[year][0] += 1
        by_year[year][1] += int(r['is_video'])
        by_year[year][2] += r['size']

    def cumulative(n):
        return human_size(sum(r['size'] for r in rows_sorted[:n]))

    biggest_rows = "\n".join(
        f"<tr><td>{i}</td><td>{html.escape(r['name'])}</td><td>{'Video' if r['is_video'] else 'Foto'}</td>"
        f"<td>{fmt_date(r['date'])}</td><td>{fmt_duration(r['duration']) if r['is_video'] else ''}</td>"
        f"<td class=n>{human_size(r['size'])}</td><td class=f>{html.escape(r['folder'])}</td></tr>"
        for i, r in enumerate(rows_sorted[:top], 1)
    )
    year_rows = "\n".join(
        f"<tr><td>{y or 'Sin fecha'}</td><td class=n>{c}</td><td class=n>{v}</td><td class=n>{human_size(b)}</td></tr>"
        for y, (c, v, b) in sorted(by_year.items(), reverse=True)
    )
    pending_note = ""
    if pending_count:
        pending_note = (f"<p class=warn>Faltan {pending_count} elementos ({human_size(pending_bytes)}) por respaldar. "
                        "No aparecen en este reporte: corre <code>ibackup</code> otra vez antes de borrarlos.</p>")

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>Respaldo de {html.escape(iphone_name)} · {datetime.now():%Y-%m-%d}</title>
<style>
body{{font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:1000px;margin:40px auto;padding:0 20px;color:#1d1d1f}}
h1{{font-size:26px;margin-bottom:4px}} h2{{font-size:19px;margin-top:36px}}
.sub{{color:#6e6e73;margin-top:0}}
.kpis{{display:flex;gap:16px;flex-wrap:wrap;margin:24px 0}}
.kpi{{background:#f5f5f7;border-radius:12px;padding:14px 18px;min-width:150px}}
.kpi b{{display:block;font-size:22px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid #e5e5ea}}
th{{color:#6e6e73;font-weight:600}} td.n{{text-align:right;font-variant-numeric:tabular-nums}}
td.f{{color:#6e6e73;font-size:12px}}
.steps{{background:#eef6ee;border-radius:12px;padding:12px 20px}}
.warn{{background:#fff4e5;border-radius:12px;padding:12px 20px}}
</style></head><body>
<h1>Respaldo de {html.escape(iphone_name)}</h1>
<p class=sub>{datetime.now():%d/%m/%Y %H:%M} · {html.escape(destination)}</p>

<div class=kpis>
<div class=kpi><b>{len(rows):,}</b>elementos respaldados y verificados</div>
<div class=kpi><b>{human_size(total)}</b>que puedes liberar del iPhone</div>
<div class=kpi><b>{len(videos):,} videos</b>{human_size(sum(r['size'] for r in videos))}</div>
<div class=kpi><b>{cumulative(50)}</b>en los 50 más pesados</div>
</div>
{pending_note}
<div class=steps>
<p><b>Antes de borrar del iPhone</b></p>
<ol>
<li>Confirma que OneDrive terminó de subir: en Finder, la carpeta del respaldo debe tener la palomita de «subido».</li>
<li>Borra desde la app Fotos del iPhone.</li>
<li>Vacía el álbum «Eliminado» (Fotos → Utilidades → Eliminado): ahí el espacio sigue ocupado 30 días.</li>
</ol>
</div>

<h2>Lo que más espacio ocupa</h2>
<p class=sub>Todo lo de esta lista ya está en el respaldo con el mismo tamaño que en el iPhone. Busca por fecha en la app Fotos.</p>
<table><tr><th>#</th><th>Archivo</th><th>Tipo</th><th>Fecha</th><th>Duración</th><th>Tamaño</th><th>Carpeta del respaldo</th></tr>
{biggest_rows}
</table>

<h2>Por año</h2>
<table><tr><th>Año</th><th>Elementos</th><th>Videos</th><th>Tamaño</th></tr>
{year_rows}
</table>
</body></html>
"""
