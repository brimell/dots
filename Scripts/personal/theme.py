#!/usr/bin/env python3
"""Read-only validation of the selected HyDE theme and its installed assets.

Never sources staterc or hypr.theme, and never selects or modifies a theme.
A missing selection permits Catppuccin Mocha as the initial default only.
"""
import os
import re
import shlex
import shutil
import tomllib
from pathlib import Path

DEFAULT_THEME = 'Catppuccin Mocha'
IMAGES = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}


def assignments(path):
    """Read literal shell/hypr assignments without executing any shell syntax."""
    result = {}
    if not path.is_file():
        return result
    for line in path.read_text(errors='replace').splitlines():
        match = re.match(r'^\s*(?:export\s+)?\$?([A-Za-z_][A-Za-z_0-9-]*)\s*=\s*(.*?)\s*$', line)
        if not match:
            continue
        key, raw = match.groups()
        # Substitution is not part of the literal state format. Fail closed for
        # selected theme state rather than resolving it via a shell.
        if '$' in raw or '`' in raw:
            if key == 'HYDE_THEME':
                raise RuntimeError('HYDE_THEME contains shell substitution; select a literal theme name')
            continue
        try:
            tokens = shlex.split(raw, comments=True)
        except ValueError as error:
            raise RuntimeError(f'Invalid literal assignment in {path.name}: {key}') from error
        result[key.replace('-', '_')] = ' '.join(tokens)
    return result


def nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def check(home, *, config_home=None, state_home=None, data_home=None, system_data=None):
    home = Path(home)
    # Explicit fixture/target homes must not accidentally inspect this process's
    # unrelated XDG directories. Normal runtime honours the XDG environment.
    live = home == Path.home()
    config = Path(config_home or (os.environ.get('XDG_CONFIG_HOME') if live else '') or home/'.config')
    state = Path(state_home or (os.environ.get('XDG_STATE_HOME') if live else '') or home/'.local/state')
    data = Path(data_home or (os.environ.get('XDG_DATA_HOME') if live else '') or home/'.local/share')
    system = [Path(p) for p in (system_data if system_data is not None else
                              os.environ.get('XDG_DATA_DIRS', '/usr/local/share:/usr/share').split(':')) if p]
    selected = assignments(state/'hyde/staterc').get('HYDE_THEME', '').strip()
    name = selected or DEFAULT_THEME
    if name in ('.', '..') or '/' in name or '\\' in name:
        raise RuntimeError('Invalid selected HyDE theme name')
    theme = config/'hyde/themes'/name
    errors = []
    if not theme.is_dir():
        errors.append(f'selected theme directory is missing: {theme}')
    if not nonempty(theme/'hypr.theme'):
        errors.append(f'missing/empty theme definition: {theme}/hypr.theme')
    walls = theme/'wallpapers'
    if not walls.is_dir() or not any(nonempty(p) for p in walls.rglob('*') if p.suffix.lower() in IMAGES):
        errors.append(f'no usable wallpaper files: {walls}')
    values = assignments(theme/'hypr.theme')
    # Some older gallery themes express these through literal gsettings calls.
    if (theme/'hypr.theme').is_file():
        for kind, value in re.findall(r'''gsettings\s+set\s+org\.gnome\.desktop\.interface\s+(gtk|icon|cursor)-theme\s+['"]([^'"]+)['"]''', (theme/'hypr.theme').read_text(errors='replace')):
            values.setdefault(kind.upper()+'_THEME', value)
    for key, directory, required in (
        ('GTK_THEME', 'themes', ('gtk-3.0/gtk.css', 'gtk-4.0/gtk.css')),
        ('ICON_THEME', 'icons', ('index.theme',)),
        ('CURSOR_THEME', 'icons', ('cursors',)),
    ):
        asset = values.get(key, '').strip()
        if not asset:
            continue
        if '/' in asset or asset in ('.', '..'):
            errors.append(f'invalid {key} asset name in hypr.theme')
            continue
        candidates = [data/directory/asset, home/('.themes' if directory == 'themes' else '.icons')/asset]
        candidates += [base/directory/asset for base in system]
        if not any(any((candidate/p).is_dir() if p == 'cursors' else nonempty(candidate/p) for p in required) for candidate in candidates):
            errors.append(f'{key}={asset}: installed {directory} asset is missing or empty')
    # Wallbash uses these shared archives independently of the selected theme.
    for directory, asset, resource in (
        ('themes', 'Wallbash-Gtk', 'gtk-4.0/gtk.css'),
        ('icons', 'Wallbash-Icon', 'media/muted-speaker.svg'),
    ):
        roots = [data, *system]
        if not any(nonempty(base/directory/asset/resource) for base in roots):
            errors.append(f'missing shared theme resource: {directory}/{asset}/{resource}')
    if live:
        # The wallpaper dispatcher defaults to awww; user TOML and exported
        # backend override it. Inspect literals only, without sourcing scripts.
        backend = 'awww'
        for path in (data/'hyde/config.toml', config/'hyde/config.toml'):
            if path.is_file():
                try:
                    backend = tomllib.loads(path.read_text()).get('wallpaper', {}).get('backend', backend)
                except (tomllib.TOMLDecodeError, TypeError) as error:
                    errors.append(f'cannot read wallpaper backend from {path}: {error}')
        backend = os.environ.get('WALLPAPER_BACKEND', backend)
        commands = {'awww': ('awww', 'awww-daemon'), 'swww': ('swww', 'swww-daemon'),
                    'hyprpaper': ('hyprpaper',), 'waydeeper': ('waydeeper',), 'kon': ('kon',)}
        required = commands.get(backend, ('wallpaper.' + str(backend) + '.sh',))
        for command in required:
            if not shutil.which(command):
                errors.append(f'wallpaper backend {backend}: missing executable {command}')
    if errors:
        raise RuntimeError('HyDE theme is not ready (run upstream theme restore/import before deployment):\n' + '\n'.join(errors))
    return name


if __name__ == '__main__':
    try:
        print('HyDE theme ready: ' + check(Path.home()))
    except (RuntimeError, OSError) as error:
        raise SystemExit(str(error))
