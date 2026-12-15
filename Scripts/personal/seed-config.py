#!/usr/bin/env python3
"""Restore missing upstream application theme scaffolding without overwrites.

Run before theme.switch, after restoring the gallery theme and runtime. Existing
files, directories and symlinks always remain untouched, including dangling links.
No applications or theme selection commands are executed.
"""
import argparse
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
FILES = (
    '.config/waybar/user-style.css', '.gtkrc-2.0', '.config/gtk-3.0/settings.ini', '.config/kdeglobals',
    '.config/xsettingsd/xsettingsd.conf', '.config/qt5ct/qt5ct.conf',
    '.config/qt6ct/qt6ct.conf', '.config/qt5ct/colors/wallbash.conf',
    '.config/qt6ct/colors/wallbash.conf', '.config/Kvantum/kvantum.kvconfig',
    '.config/Kvantum/wallbash/wallbash.kvconfig', '.config/Kvantum/wallbash/wallbash.svg',
    '.local/share/icons/default/index.theme',
)


def seed(home, dry=False):
    home = Path(home)
    created = []
    pairs = [(ROOT/'Configs'/relative, Path(relative)) for relative in FILES]
    for directory in ('hyprlock', 'shaders'):
        base = ROOT/'Configs/.config/hypr'/directory
        for source in sorted(base.rglob('*')):
            if source.is_file() and not any(part.startswith('.') for part in source.relative_to(base).parts):
                pairs.append((source, Path('.config/hypr')/directory/source.relative_to(base)))
    pairs.append((ROOT/'Configs/.local/share/icons/default/index.theme', Path('.icons/default/index.theme')))
    # An empty user extension file prevents GTK2's include from warning, without
    # inventing a personal configuration or copying live host files.
    pairs.append((None, Path('.gtkrc-2.0.mine')))
    for source, relative in pairs:
        target = home/relative
        if os.path.lexists(target):
            continue
        # A parent symlink may redirect into an installed theme or outside HOME.
        # Skip that target rather than writing through someone else's directory.
        if any(parent.is_symlink() for parent in target.parents if parent != home and home in parent.parents):
            continue
        content = source.read_bytes() if source else b'# Personal GTK2 overrides\n'
        print(('would seed ' if dry else 'seed ')+str(relative))
        if not dry:
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            except FileExistsError:
                continue
            try:
                with os.fdopen(descriptor, 'wb') as stream:
                    stream.write(content)
            except Exception:
                target.unlink(missing_ok=True)
                raise
        created.append(str(relative))
    return created


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=Path.home())
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    seed(args.home, args.dry_run)
