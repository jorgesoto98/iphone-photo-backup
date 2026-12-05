"""
Reads the iPhone's Photos database (/PhotoData/Photos.sqlite over AFC) to know, for each
file in DCIM, which photo it belongs to: capture date, whether it is a screenshot, whether
it sits in "Recently Deleted", and whether it has an edited version.

Lee la base de la app Fotos del iPhone para saber de cada archivo de DCIM a qué foto
pertenece: fecha en que se tomó, si es captura de pantalla, si está en «Eliminados» y si
tiene versión editada.
"""

import os
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

APPLE_EPOCH = 978307200  # 2001-01-01 in Unix time
DB_FILES = ("Photos.sqlite", "Photos.sqlite-wal", "Photos.sqlite-shm")
EDIT_STEM = re.compile(r'^IMG_[EO](\d+)$')


@dataclass
class Asset:
    uuid: str
    directory: str          # "DCIM/106APPLE"
    filename: str           # "IMG_6951.JPG"
    date: Optional[datetime]
    is_video: bool
    screenshot: bool
    trashed: bool
    edited: bool
    duration: float
    files: List[dict] = field(default_factory=list)   # filled by the backup plan


def asset_key(directory: str, filename: str) -> Tuple[str, str]:
    """(DCIM folder, stem) in upper case. IMG_E1234 / IMG_O1234 belong to IMG_1234."""
    stem = os.path.splitext(os.path.basename(filename))[0].upper()
    m = EDIT_STEM.match(stem)
    if m:
        stem = f"IMG_{m.group(1)}"
    return directory.strip('/').upper(), stem


def download_db(afc, cache_dir: str) -> Optional[str]:
    """Copy Photos.sqlite (+ -wal, -shm) to cache_dir. Returns the local path or None."""
    os.makedirs(cache_dir, exist_ok=True)
    for name in DB_FILES:
        local = os.path.join(cache_dir, name)
        if os.path.exists(local):
            os.remove(local)
    try:
        for name in DB_FILES:
            try:
                afc.stat(f"/PhotoData/{name}")
            except Exception:
                if name == "Photos.sqlite":
                    raise
                continue
            afc.pull(f"/PhotoData/{name}", os.path.join(cache_dir, name), progress_bar=False)
    except Exception:
        return None
    return os.path.join(cache_dir, "Photos.sqlite")


def load_assets(db_path: str) -> Dict[Tuple[str, str], Asset]:
    """Read every asset of the library, keyed by asset_key()."""
    conn = sqlite3.connect(db_path)
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ZASSET)")}
        screenshot_col = "ZISDETECTEDSCREENSHOT" if "ZISDETECTEDSCREENSHOT" in cols else "0"
        rows = conn.execute(f"""
            SELECT ZUUID, ZDIRECTORY, ZFILENAME, ZDATECREATED, ZKIND,
                   {screenshot_col}, ZTRASHEDSTATE, ZADJUSTMENTSSTATE, ZDURATION
            FROM ZASSET
            WHERE ZDIRECTORY LIKE 'DCIM/%' AND ZFILENAME IS NOT NULL
        """).fetchall()
    finally:
        conn.close()

    assets = {}
    for uuid, directory, filename, created, kind, shot, trashed, adjusted, duration in rows:
        date = None
        if created is not None:
            try:
                date = datetime.fromtimestamp(created + APPLE_EPOCH)
            except (OverflowError, OSError, ValueError):
                date = None
        asset = Asset(
            uuid=uuid or "",
            directory=directory,
            filename=filename,
            date=date,
            is_video=(kind == 1),
            screenshot=bool(shot),
            trashed=bool(trashed),
            edited=bool(adjusted),
            duration=float(duration or 0),
        )
        assets[asset_key(directory, filename)] = asset
    return assets


def list_edits(afc, asset: Asset, suffix: str = "_editada") -> List[Tuple[str, str, int]]:
    """Edited renders of an asset: [(iphone_path, output_name, size)].

    iOS keeps them in /PhotoData/Mutations/<DCIM dir>/<stem>/Adjustments/FullSizeRender.*
    """
    stem = os.path.splitext(asset.filename)[0]
    folder = f"/PhotoData/Mutations/{asset.directory}/{stem}/Adjustments"
    try:
        names = afc.listdir(folder)
    except Exception:
        return []
    edits = []
    for name in names:
        if not name.startswith("FullSizeRender"):
            continue
        path = f"{folder}/{name}"
        try:
            info = afc.stat(path)
        except Exception:
            continue
        if info.get('st_ifmt') == 'S_IFDIR':
            continue
        ext = os.path.splitext(name)[1].lower()
        edits.append((path, f"{stem}{suffix}{ext}", int(info.get('st_size', 0))))
    return edits
