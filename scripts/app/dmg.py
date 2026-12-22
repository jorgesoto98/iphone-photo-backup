# dmgbuild: ventana del instalador.
app = defines['app']  # noqa: F821
format = 'UDZO'
files = [app]
symlinks = {'Aplicaciones': '/Applications'}
icon = defines['icono']  # noqa: F821
background = defines['fondo']  # noqa: F821
window_rect = ((240, 200), (600, 400))
icon_size = 112
text_size = 13
icon_locations = {app.split('/')[-1]: (150, 200), 'Aplicaciones': (450, 200)}
show_status_bar = show_tab_view = show_toolbar = show_pathbar = show_sidebar = False
