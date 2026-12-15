#!/usr/bin/env python3
"""Linux integration: desktop-only TOML exports backend without spurious errors."""
import os
from pathlib import Path
import subprocess
import tempfile
root = Path(__file__).resolve().parents[2]
version = subprocess.check_output(['lua', '-e', 'io.write(_VERSION:match("%d+%.%d+"))'], text=True)
managed = Path(os.environ.get('XDG_STATE_HOME', str(Path.home()/'.local/state'))) / 'hyde/lua_env'
env = os.environ.copy()
env['LUA_PATH'] = f'{managed}/share/lua/{version}/?.lua;{managed}/share/lua/{version}/?/init.lua;;'
env['LUA_CPATH'] = f'{managed}/lib/lua/{version}/?.so;;'
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    for variable in ('HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME', 'XDG_CACHE_HOME', 'XDG_RUNTIME_DIR'):
        path = temp/variable; path.mkdir(mode=0o700); env[variable] = str(path)
    env.pop('HYPRLAND_INSTANCE_SIGNATURE', None)
    config = temp/'settings.toml'
    config.write_text('[desktop.app]\nbrowser = "flatpak run com.vivaldi.Vivaldi"\n[wallpaper]\nbackend = "hyprpaper"\n')
    output = temp/'export'
    result = subprocess.run(['lua', str(root/'Configs/.local/lib/hyde/config.lua'), '--no-daemon',
                             '--input', str(config), '--env', str(output)],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'ERROR' not in result.stdout + result.stderr, result.stdout + result.stderr
    assert 'WALLPAPER_BACKEND=' in output.read_text() and 'hyprpaper' in output.read_text()
print('PASS: desktop-only TOML exports wallpaper backend without legacy Hyprlang errors')
