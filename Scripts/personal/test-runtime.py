#!/usr/bin/env python3
"""Fail closed for incomplete runtime, bad permissions, broken imports and I/O failure."""
import importlib.util
from pathlib import Path
import tempfile
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('deployment', Path(__file__).with_name('deploy.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
with tempfile.TemporaryDirectory() as directory:
    home = Path(directory)
    target = home/'.config/hypr/hyprland.lua'
    target.parent.mkdir(parents=True)
    target.write_text('do not replace my desktop')
    state = home/'backups'
    def refused():
        try: d.deploy(home, state, False)
        except RuntimeError: pass
        else: raise AssertionError('unsafe deployment succeeded')
        assert target.read_text() == 'do not replace my desktop'
    refused()
    d.deploy(home, state, False, runtime_only=True)
    for name in ('.local/state/hyde/python_env/bin/python', '.local/state/hyde/lua_env/share/lua/5.5/dkjson.lua'):
        path = home/name; path.parent.mkdir(parents=True, exist_ok=True); path.touch(); path.chmod(0o755)
    # Installed gallery fixture: the overlay must not create or select themes.
    theme_dir = home/'.config/hyde/themes/Catppuccin Mocha'
    (theme_dir/'wallpapers').mkdir(parents=True)
    (theme_dir/'hypr.theme').write_text('# fixture installed theme\n')
    (theme_dir/'wallpapers/fixture.png').write_bytes(b'fixture image')
    for relative in ('.local/lib/hyde/app2unit', '.local/bin/xdg-terminal-exec', '.local/lib/hyde/screenshot/grimblast'):
        executable = home/relative
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text('#!/bin/sh\nexit 0\n'); executable.chmod(0o755)
    for relative in ('.config/hypr/shaders/disable.frag', '.config/hypr/themes/colors.conf', '.local/state/hyde/lua_state/colors.lua', '.local/state/hyde/lua_state/ui.lua'):
        artifact = home/relative
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text('fixture')
    for relative in ('themes/Wallbash-Gtk/gtk-4.0/gtk.css', 'icons/Wallbash-Icon/media/muted-speaker.svg'):
        shared=home/'.local/share'/relative;shared.parent.mkdir(parents=True,exist_ok=True);shared.write_text('fixture')
    for relative in ('.local/share/hypr/lua/hyde/path.lua', '.local/lib/hyde/luautils/global/state.lua',
                     '.local/share/waybar/modules/cpu.jsonc', '.local/bin/hyde-shell', '.local/lib/hyde/app2unit', '.local/bin/xdg-terminal-exec', '.config/hypr/shaders/disable.frag', '.local/state/hyde/lua_state/colors.lua', '.config/hyde/themes/Catppuccin Mocha/hypr.theme', '.local/share/themes/Wallbash-Gtk/gtk-4.0/gtk.css'):
        path = home/relative
        data, mode = path.read_bytes(), path.stat().st_mode
        path.unlink(); refused()
        path.write_bytes(data); path.chmod(mode)
    launcher = home/'.local/bin/hyde-shell'
    mode = launcher.stat().st_mode
    launcher.chmod(0o600); refused(); launcher.chmod(mode)
    imported = home/'.local/share/hypr/lua/hyde/path.lua'
    saved = imported.read_bytes()
    imported.write_text('invalid lua but not an empty file'); refused(); imported.write_bytes(saved)
    with patch.object(d.runtime, 'verify_candidate', side_effect=RuntimeError('bad API/import')):
        refused()
    original_copy = d.shutil.copy2
    calls = 0
    def broken_copy(source, destination, *args, **kwargs):
        global calls
        if '.dots-' in Path(destination).name:
            calls += 1
            if calls == 2: raise OSError('injected disk failure')
        return original_copy(source, destination, *args, **kwargs)
    with patch.object(d.runtime, 'verify_candidate'), patch.object(d.shutil, 'copy2', side_effect=broken_copy):
        try: d.deploy(home, state, False)
        except OSError: pass
        else: raise AssertionError('disk failure swallowed')
    assert target.read_text() == 'do not replace my desktop'
print('PASS: missing trees/imports, corrupted code, executable permission, API failure and rollback on I/O error')
