#!/usr/bin/env python3
"""Theme readiness fixtures never invoke a shell or touch the live home."""
import importlib.util
import tempfile
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('theme',Path(__file__).with_name('theme.py'))
theme=importlib.util.module_from_spec(spec);spec.loader.exec_module(theme)
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp); config=home/'.config/hyde/themes'; state=home/'.local/state/hyde/staterc'
    def check(): return theme.check(home,system_data=[])
    def fails(text):
        try:check()
        except RuntimeError as error:assert text in str(error),error
        else:raise AssertionError('theme unexpectedly passed')
    fails('missing')
    base=config/'Catppuccin Mocha';base.mkdir(parents=True)
    fails('missing/empty')
    (base/'hypr.theme').write_text('$GTK_THEME = "Catppuccin-Mocha"\n$ICON_THEME = "Tela"\n')
    (base/'wallpapers').mkdir();(base/'wallpapers/empty.jpg').touch()
    fails('no usable wallpaper')
    (base/'wallpapers/forest.jpg').write_bytes(b'fixture-image')
    fails('GTK_THEME=')
    gtk=home/'.local/share/themes/Catppuccin-Mocha/gtk-3.0';gtk.mkdir(parents=True);(gtk/'gtk.css').write_text('/* fixture */')
    icons=home/'.local/share/icons/Tela';icons.mkdir(parents=True);(icons/'index.theme').write_text('[Icon Theme]\nName=Tela\n')
    fails('missing shared theme resource')
    for relative in ('themes/Wallbash-Gtk/gtk-4.0/gtk.css', 'icons/Wallbash-Icon/media/muted-speaker.svg'):
        shared=home/'.local/share'/relative;shared.parent.mkdir(parents=True,exist_ok=True);shared.write_text('fixture')
    assert check()=='Catppuccin Mocha'
    state.parent.mkdir(parents=True);state.write_text('HYDE_THEME="Missing selected theme"\n')
    fails('Missing selected theme')
    state.write_text('HYDE_THEME="Catppuccin Mocha"\n')
    assert check()=='Catppuccin Mocha'
    # Exercise live-home binary validation with mocked discovery, never the host.
    with patch.object(theme.Path, 'home', return_value=home), patch.dict(theme.os.environ, {}, clear=True):
        with patch.object(theme.shutil, 'which', return_value=None):
            fails('missing executable awww')
        with patch.object(theme.shutil, 'which', return_value='/fixture/bin/tool'):
            assert check()=='Catppuccin Mocha'
    state.write_text('HYDE_THEME="$(touch should-not-exist)"\n')
    fails('shell substitution');assert not (home/'should-not-exist').exists()
print('Theme readiness: PASS (missing, empty, stale selected, valid selected/default, assets, safe state parsing)')
