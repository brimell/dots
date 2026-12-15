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
    for relative in ('.local/share/hypr/lua/hyde/path.lua', '.local/lib/hyde/luautils/global/state.lua',
                     '.local/share/waybar/modules/cpu.jsonc', '.local/bin/hyde-shell'):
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
