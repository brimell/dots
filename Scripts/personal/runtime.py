#!/usr/bin/env python3
"""Inventory the complete shipped HyDE runtime, independently of user settings."""
import os
import subprocess
import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
TREES = ('.local/lib/hyde', '.local/share/hypr', '.local/share/hyde',
         '.local/share/wallbash', '.local/share/waybar')
BINS = ('.local/bin/hyde-shell', '.local/bin/hydectl')
DATA_FILES = ('.local/share/xdg-desktop-portal/hyprland-portals.conf',)

def files():
    for tree in TREES:
        base = ROOT/'Configs'/tree
        if not base.is_dir(): raise RuntimeError(f'Missing source runtime tree: {base}')
        found = False
        for source in sorted(base.rglob('*')):
            relative = source.relative_to(base)
            if not source.is_file() or '__pycache__' in relative.parts or source.suffix == '.pyc': continue
            # Match hyde.toml's ignored paths: development metadata and schema
            # documentation are deliberately not part of installed runtime.
            if any(part.startswith('.') for part in relative.parts): continue
            if tree == '.local/share/hyde' and relative.parts[0] == 'schema': continue
            found = True
            if tree == '.local/share/hypr' and source.name == 'hyde.lua': continue
            yield source, Path(tree)/source.relative_to(base)
        if not found: raise RuntimeError(f'Empty source runtime tree: {base}')
    for name in BINS:
        source = ROOT/'Configs'/name
        if not source.is_file(): raise RuntimeError(f'Missing runtime launcher source: {source}')
        yield source, Path(name)
    for relative in DATA_FILES:
        yield ROOT/'Configs'/relative, Path(relative)
    yield ROOT/'Configs/.local/share/hypr/hyde.lua', Path('.local/share/hypr/hyde.lua')

def check(home):
    errors = []
    for source, relative in files():
        target = home/relative
        if not target.is_file() or not os.access(target, os.R_OK):
            errors.append(f'missing/unreadable {relative}')
        elif target.stat().st_size == 0 and source.stat().st_size:
            errors.append(f'empty {relative}')
        elif source.read_bytes() != target.read_bytes():
            errors.append(f'runtime version/content mismatch {relative}')
        elif source.stat().st_mode & 0o111 and source.read_bytes().startswith(b'#!') and not os.access(target, os.X_OK):
            errors.append(f'not executable {relative}')
    # These are downloaded by upstream manifests, not stored in Configs/.
    for relative in ('.local/lib/hyde/app2unit', '.local/bin/xdg-terminal-exec', '.local/lib/hyde/screenshot/grimblast'):
        if not os.access(home/relative, os.X_OK):
            errors.append(f'missing executable external runtime {relative}; restore the corresponding upstream dot')
    # These environments are prepared by upstream BEFORE restoring dotfiles.
    if not os.access(home/'.local/state/hyde/python_env/bin/python', os.X_OK):
        errors.append('missing HyDE Python environment; run upstream restore successfully first')
    if not (home/'.local/state/hyde/lua_env/share/lua/5.5/dkjson.lua').is_file():
        errors.append('missing Lua 5.5 bootstrap rocks; run upstream Lua environment setup first')
    shader_candidates = [home/'.config/hypr/shaders/disable.frag', home/'.local/share/hypr/shaders/disable.frag', Path('/usr/share/hypr/shaders/disable.frag')]
    if not any(path.is_file() and path.stat().st_size for path in shader_candidates):
        errors.append('missing default shader assets; restore the upstream shader seeds before theme generation')
    for relative in ('.config/hypr/themes/colors.conf', '.local/state/hyde/lua_state/colors.lua', '.local/state/hyde/lua_state/ui.lua'):
        path = home/relative
        if not path.is_file() or not path.stat().st_size:
            errors.append(f'missing generated theme state {relative}; apply the selected theme before personal deployment')
    import theme
    try:
        theme.check(home)
    except (RuntimeError, OSError) as error:
        errors.append(str(error))
    if errors:
        raise RuntimeError('Incomplete HyDE runtime; personal configuration was NOT replaced:\n' + '\n'.join(errors[:30]) + f'\n({len(errors)} failures)')


def dependency_command(command, **kwargs):
    result = subprocess.run(command, capture_output=True, text=True, timeout=30, **kwargs)
    if result.returncode:
        raise RuntimeError('Managed runtime dependency check failed:\n' + result.stdout + result.stderr)


def verify_candidate(home):
    """Parse the candidate against DEPLOYED imports before replacing user settings.
    Startup execution is disabled; runtime sockets/config/cache are isolated.
    """
    dependency_command([str(home/'.local/state/hyde/python_env/bin/python'), '-c',
                    'import loguru, pulsectl, requests, inotify_simple, websockets'],
                   )
    rock = home/'.local/state/hyde/lua_env'
    env_lua = dict(os.environ, LUA_PATH=f'{rock}/share/lua/5.5/?.lua;{rock}/share/lua/5.5/?/init.lua;;',
                   LUA_CPATH=f'{rock}/lib/lua/5.5/?.so;;')
    dependency_command(['lua', '-e', 'require("argparse"); require("dkjson"); require("lfs"); require("socket"); require("ssl")'],
                   env=env_lua)
    with tempfile.TemporaryDirectory(prefix='dots-preflight-') as directory:
        stage = Path(directory)
        config = stage/'config'
        import shutil
        shutil.copytree(ROOT/'Configs/.config/hypr', config/'hypr')
        shutil.copytree(ROOT/'Configs/.config/hyde', config/'hyde')
        fixture = stage/'verify.lua'
        entry = str(config/'hypr/hyprland.lua')
        import json
        fixture.write_text('hl.exec_cmd = function() end\n' +
                           'package.path = package.path .. ";" .. os.getenv("XDG_CONFIG_HOME") .. "/hypr/?.lua"\n' +
                           'dofile(' + json.dumps(entry) + ')\n' +
                           'assert(hyde.binds._active, "HyDE bindings did not initialise")\n' +
                           'assert(hyde.config.app.browser == "flatpak run com.vivaldi.Vivaldi", "Personal TOML browser override did not load")\n')
        (stage/'runtime').mkdir(mode=0o700)
        env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(config),
                   XDG_DATA_HOME=str(home/'.local/share'),
                   XDG_STATE_HOME=str(home/'.local/state'),
                   XDG_CACHE_HOME=str(stage/'cache'), XDG_RUNTIME_DIR=str(stage/'runtime'))
        result = subprocess.run(['Hyprland', '--verify-config', '--config', str(fixture)],
                                env=env, capture_output=True, text=True, timeout=45)
        output = result.stdout + result.stderr
        if result.returncode or 'config ok' not in output:
            raise RuntimeError('Candidate Hyprland configuration failed before deployment:\n' + output)


if __name__ == '__main__':
    import sys
    check(Path.home())
    verify_candidate(Path.home())
    print('Complete installed runtime and candidate configuration verified')
