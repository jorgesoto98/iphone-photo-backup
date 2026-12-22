# PyInstaller: «Respaldo iPhone.app». Lo llama scripts/crear-dmg.sh.
import os
import re

RAIZ = os.path.abspath(os.path.join(SPECPATH, '..', '..'))
VERSION = re.search(r'__version__ = "(.+?)"', open(os.path.join(RAIZ, 'iphone_photo_backup/__init__.py')).read()).group(1)

a = Analysis(
    ['principal.py'],
    pathex=[RAIZ],
    datas=[(os.path.join(RAIZ, 'iphone_photo_backup/ventana.html'), 'iphone_photo_backup'),
           (os.path.join(RAIZ, 'iphone_photo_backup/guia'), 'iphone_photo_backup/guia'),
           (os.environ['LICENCIAS'], '.')],
    binaries=[(os.environ['RCLONE'], '.')],
    excludes=['tkinter', 'numpy', 'PIL', 'pytest', 'matplotlib', 'PyQt5', 'PyQt6', 'PySide6', 'gi'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name='Respaldo iPhone', console=False,
          codesign_identity=os.environ.get('SIGN_IDENTITY'), entitlements_file=os.environ.get('ENTITLEMENTS') or None)
coll = COLLECT(exe, a.binaries, a.datas, name='Respaldo iPhone')
app = BUNDLE(coll, name='Respaldo iPhone.app', icon=os.path.join(RAIZ, 'icono/AppIcon.icns'),
             bundle_identifier='com.isdelnorte.respaldo-iphone', version=VERSION,
             info_plist={
                 'CFBundleDisplayName': 'Respaldo iPhone',
                 'CFBundleDevelopmentRegion': 'es',
                 'CFBundleLocalizations': ['es'],
                 'LSMinimumSystemVersion': '13.0',
                 'LSApplicationCategoryType': 'public.app-category.photography',
                 'NSHighResolutionCapable': True,
                 'NSHumanReadableCopyright': 'IS del Norte SA de CV. GPL-3.0; ver Licencias.',
                 'NSRemovableVolumesUsageDescription': 'Para copiar tus fotos al disco y clasificarlas.',
                 'NSNetworkVolumesUsageDescription': 'Para copiar tus fotos a un disco en red.',
                 'NSFileProviderDomainUsageDescription': 'Para copiar tus fotos a la carpeta de tu nube.',
             })
