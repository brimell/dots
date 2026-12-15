#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import sys
import tempfile
import tomllib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent))
spec=importlib.util.spec_from_file_location('personal_theme',Path(__file__).with_name('personal-theme.py'))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
with tempfile.TemporaryDirectory() as directory:
    home=Path(directory)
    source=home/'.config/hyde/themes/Catppuccin Mocha';source.mkdir(parents=True)
    (source/'hypr.theme').write_text('$GTK_THEME = Catppuccin-Mocha\n$CURSOR_THEME = old\n$CURSOR_SIZE = 48\n')
    (source/'kitty.theme').write_text('source colors')
    (source/'wallpapers').mkdir(); (source/'wallpapers/inherited.png').write_bytes(b'image fixture')
    wallpaper=home/'.local/share/wallpapers/macos-mojave-night.jpg';wallpaper.parent.mkdir(parents=True);wallpaper.write_bytes(b'fixture')
    assert not p.install(home,dry=True,select_if_unset=True)
    target=source.parent/'rimell';assert not target.exists()
    with patch.dict(p.os.environ, {'XDG_DATA_DIRS': str(home/'missing-system')}):
        try: p.install(home)
        except RuntimeError as error: assert 'cursor asset' in str(error)
        else: raise AssertionError('Missing cursor pack was accepted')
    assert not target.exists()
    cursor = home/'.local/share/icons/Bibata-Modern-Ice/cursors/left_ptr'
    cursor.parent.mkdir(parents=True); cursor.write_bytes(b'cursor fixture')
    assert p.install(home,select_if_unset=True,cursor_theme='Bibata-Modern-Ice',cursor_size=24)
    assert p.theme.assignments(home/'.local/state/hyde/staterc')['HYDE_THEME']=='rimell'
    assert '$CURSOR_SIZE = 24' in (target/'hypr.theme').read_text()
    assert (target/'wall.set').resolve()==wallpaper.resolve()
    assert (target/'kitty.theme').read_text()=='source colors'
    assert (target/'wallpapers/inherited.png').is_symlink()
    assert (target/'wallpapers/inherited.png').read_bytes()==b'image fixture'
    (target/'hypr.theme').write_text('# user edits\n')
    state=home/'.local/state/hyde/staterc';state.write_text('HYDE_THEME="Other"\nUNCHANGED="value"\n')
    assert not p.install(home,select_if_unset=True,cursor_size=32)
    assert (target/'hypr.theme').read_text().startswith('# user edits\n')
    assert '$CURSOR_SIZE = 32' in (target/'hypr.theme').read_text()
    backups=list((home/'.local/state/dots-migration/theme-backups').glob('*'));assert len(backups)==1
    assert backups[0].read_text()=='# user edits\n'
    assert backups[0].stat().st_mode & 0o777 == 0o600
    assert state.read_text()=='HYDE_THEME="Other"\nUNCHANGED="value"\n'
    assert not p.install(home,select_if_unset=True,cursor_size=32)
    assert len(list((home/'.local/state/dots-migration/theme-backups').glob('*')))==1
    assert '$CURSOR_SIZE = 48' in (source/'hypr.theme').read_text()
print('Personal rimell theme: PASS (derived assets, wallpaper link, dry-run, cursor literals, preserve edits and selected theme)')

manifest=tomllib.loads((Path(__file__).resolve().parents[2]/'Scripts/dots/archives.toml').read_text())
assert all(entry['target_root'].startswith('${XDG_DATA_HOME}/icons/') for entry in manifest['cursor-bibata-modern-ice']['files']), 'Cursor repair must not require a duplicate system-wide installation'
