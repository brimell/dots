#!/usr/bin/env python3
"""Missing runtime assets must produce their cause, not a misleading IPC error.
Run with HyDE's managed Lua dependencies installed. Uses an isolated HOME/XDG tree.
"""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
lib = root / 'Configs/.local/lib/hyde'
version = subprocess.check_output(['lua', '-e', 'io.write(_VERSION:match("%d+%.%d+"))'], text=True)
managed = Path(os.environ.get('XDG_STATE_HOME', str(Path.home()/'.local/state'))) / 'hyde/lua_env'
env = os.environ.copy()
env['LUA_PATH'] = f'{managed}/share/lua/{version}/?.lua;{managed}/share/lua/{version}/?/init.lua;;'
env['LUA_CPATH'] = f'{managed}/lib/lua/{version}/?.so;{managed}/lib/lua/{version}/?/init.so;;'
with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    env['HOME'] = temp
    for key, directory in [('XDG_CONFIG_HOME', 'config'), ('XDG_DATA_HOME', 'data'),
                           ('XDG_STATE_HOME', 'state'), ('XDG_CACHE_HOME', 'cache'),
                           ('XDG_RUNTIME_DIR', 'runtime')]:
        path = home/directory
        path.mkdir(mode=0o700)
        env[key] = str(path)
    result = subprocess.run(['lua', str(lib/'shaders.lua'), '--reload'], env=env,
                            text=True, capture_output=True)
    assert result.returncode == 1, (result.returncode, result.stderr)
    assert 'shader reload failed: no current shader' in result.stderr, result.stderr
    assert not list((home/'state').rglob('*.lua')), 'Missing assets must not save invented shader state'
print('PASS: absent shader assets fail with exact cause and preserve state')
