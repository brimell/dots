#!/usr/bin/env python3
"""Create the personal rimell theme from installed upstream Mocha assets.

Existing rimell assets are preserved; only managed cursor literals are updated
with a private backup. Theme selection is opt-in and
only initialises absent selection; updates preserve the user's current choice.
The gallery remains the source of GTK/icon/terminal/Waybar theme assets.
"""
import argparse
import fcntl
import datetime
import os
from pathlib import Path
import re
import shutil
import tempfile
import theme

NAME = 'rimell'
SUBSTRATE = 'Catppuccin Mocha'


def initialise_selection(state):
    state.mkdir(parents=True, exist_ok=True)
    path = state/'staterc'
    with (state/'staterc.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if theme.assignments(path).get('HYDE_THEME', '').strip():
            return False
        old = path.read_text() if path.is_file() else ''
        # Drop blank assignments so there is precisely one selected value.
        lines = [line for line in old.splitlines() if not re.match(r'^\s*(?:export\s+)?HYDE_THEME\s*=', line)]
        lines.append('HYDE_THEME="rimell"')
        fd, temporary = tempfile.mkstemp(prefix='.staterc.', dir=state)
        try:
            with os.fdopen(fd, 'w') as stream:
                stream.write('\n'.join(lines)+'\n')
            os.chmod(temporary, path.stat().st_mode & 0o777 if path.is_file() else 0o600)
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
    return True


def install(home, *, dry=False, select_if_unset=False, cursor_theme="Bibata-Modern-Ice", cursor_size=24):
    home = Path(home)
    if cursor_theme and not dry:
        roots = [home/'.local/share/icons', home/'.icons']
        roots += [Path(path)/'icons' for path in os.environ.get('XDG_DATA_DIRS', '/usr/local/share:/usr/share').split(':') if path]
        if not any(theme.nonempty(root/cursor_theme/'cursors/left_ptr') for root in roots):
            raise RuntimeError('Install the '+cursor_theme+' cursor asset through the upstream cursor dot before creating/updating rimell')
    themes = home/'.config/hyde/themes'
    target = themes/NAME
    created = False
    if not os.path.lexists(target):
        source = themes/SUBSTRATE
        if not theme.nonempty(source/'hypr.theme'):
            raise RuntimeError('Install upstream Catppuccin Mocha gallery assets before creating rimell')
        wallpaper = home/'.local/share/wallpapers/macos-mojave-night.jpg'
        if not theme.nonempty(wallpaper):
            raise RuntimeError('Deploy the personal Mojave wallpaper before creating rimell')
        if dry:
            print('would create rimell from installed '+SUBSTRATE)
        else:
            # Stage next to destination so the final directory rename is atomic.
            with tempfile.TemporaryDirectory(prefix='.rimell-', dir=themes) as directory:
                stage = Path(directory)/NAME
                shutil.copytree(source, stage, symlinks=True,
                                ignore=lambda directory, names: [name for name in names
                                    if name == 'wallpapers' or name.startswith('wall.')])
                (stage/'wallpapers').mkdir()
                for inherited in (source/'wallpapers').rglob('*'):
                    relative = inherited.relative_to(source/'wallpapers')
                    if inherited.is_file() and inherited.suffix.lower() in theme.IMAGES and str(relative) != 'macos-mojave-night.jpg':
                        linked = stage/'wallpapers'/relative
                        linked.parent.mkdir(parents=True, exist_ok=True)
                        linked.symlink_to(inherited)
                (stage/'wallpapers/macos-mojave-night.jpg').symlink_to(wallpaper)
                (stage/'wall.set').symlink_to(wallpaper)
                definition = stage/'hypr.theme'
                # Never follow a substrate's symlink when writing our definition.
                text = definition.read_text()
                if definition.is_symlink(): definition.unlink()
                text = '# rimell: personal theme derived from installed Catppuccin Mocha\n'+text
                for key, value in (('CURSOR_THEME', cursor_theme), ('CURSOR_SIZE', cursor_size)):
                    if value is None: continue
                    text = re.sub(r'^\s*\$'+key+r'\s*=.*$', '', text, flags=re.M)
                    text += f'\n${key} = {value}\n'
                definition.write_text(text)
                # A repeated invocation leaves the existing personal theme alone.
                if not os.path.lexists(target):
                    stage.rename(target)
                    created = True
    else:
        print('preserved existing rimell theme')
    # Keep the requested pointer appearance stable when an existing personal
    # theme was renamed from the old label. All other theme settings survive.
    definition = target/'hypr.theme'
    if theme.nonempty(definition):
        original = definition.read_text()
        values = theme.assignments(definition)
        desired = {'CURSOR_THEME': cursor_theme, 'CURSOR_SIZE': cursor_size}
        if any(value is not None and values.get(key) != str(value) for key, value in desired.items()):
            text = original
            for key, value in desired.items():
                if value is None: continue
                text = re.sub(r'^\s*\$'+key+r'\s*=.*$', '', text, flags=re.M)
                text += f'\n${key} = {value}\n'
            if dry:
                print('would enforce rimell cursor literals with a private backup')
            else:
                backup = home/'.local/state/dots-migration/theme-backups'
                backup.mkdir(parents=True, exist_ok=True, mode=0o700)
                stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                saved = backup/(stamp+'-rimell-hypr.theme')
                saved.write_text(original);saved.chmod(0o600)
                fd, temporary = tempfile.mkstemp(prefix='.hypr.theme.', dir=target)
                try:
                    with os.fdopen(fd, 'w') as stream: stream.write(text)
                    os.chmod(temporary, definition.stat().st_mode & 0o777)
                    os.replace(temporary, definition)
                finally:
                    Path(temporary).unlink(missing_ok=True)
    if select_if_unset:
        if not theme.nonempty(target/'hypr.theme') and not dry:
            raise RuntimeError('Existing rimell theme has no usable hypr.theme; preserved without selecting')
        if dry:
            print('would initialise rimell selection only if no theme is selected')
        else:
            initialise_selection(home/'.local/state/hyde')
    return created


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=Path.home())
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--select-if-unset', action='store_true')
    parser.add_argument('--cursor-theme', default='Bibata-Modern-Ice')
    parser.add_argument('--cursor-size', type=int, default=24)
    args=parser.parse_args()
    if args.cursor_theme and not re.fullmatch(r'[A-Za-z0-9 _.-]+', args.cursor_theme):
        parser.error('cursor theme must be a literal asset name')
    if args.cursor_size is not None and not 1 <= args.cursor_size <= 256:
        parser.error('cursor size must be between 1 and 256')
    install(args.home, dry=args.dry_run, select_if_unset=args.select_if_unset,
            cursor_theme=args.cursor_theme, cursor_size=args.cursor_size)
