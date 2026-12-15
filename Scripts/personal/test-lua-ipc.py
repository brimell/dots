#!/usr/bin/env python3
"""Read-only smoke test of actual Lua IPC in an existing Hyprland session.
Requires HYPRLAND_INSTANCE_SIGNATURE/XDG_RUNTIME_DIR and managed Lua dependencies.
No dispatch, eval, reload or compositor mutation is performed.
"""
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
version = subprocess.check_output(['lua', '-e', 'io.write(_VERSION:match("%d+%.%d+"))'], text=True)
managed = Path(os.environ.get('XDG_STATE_HOME', str(Path.home()/'.local/state'))) / 'hyde/lua_env'
env = os.environ.copy()
lib = root/'Configs/.local/lib/hyde'
env['LUA_PATH'] = f'{lib}/?.lua;{lib}/?/init.lua;{managed}/share/lua/{version}/?.lua;{managed}/share/lua/{version}/?/init.lua;;'
env['LUA_CPATH'] = f'{managed}/lib/lua/{version}/?.so;{managed}/lib/lua/{version}/?/init.so;;'
script = '''
local h = require('luautils.hypr.hyprctl')
local monitors, err = h.monitors()
assert(type(monitors) == 'table' and #monitors > 0, tostring(err))
local damage, damage_err = h.get_option('debug:damage_tracking')
assert(type(damage) == 'table' and type(damage.int) == 'number', tostring(damage_err))
local shader, shader_err = h.get_option('decoration:screen_shader')
assert(type(shader) == 'table' and type(shader.str or shader.string) == 'string', tostring(shader_err))
print('PASS: actual Lua IPC monitors and shader-option reads')
'''
subprocess.run(['lua', '-e', script], env=env, check=True, timeout=10)
