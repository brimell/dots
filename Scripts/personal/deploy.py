#!/usr/bin/env python3
"""Deploy reviewed personal files with an exact per-file rollback manifest."""
import argparse, datetime, json, os, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[2]

def files():
    yield ROOT/'Configs/.local/share/hypr/hyde.lua', pathlib.Path('.local/share/hypr/hyde.lua')
    yield ROOT/'Wallpapers/macos-mojave-night.jpg', pathlib.Path('.local/share/wallpapers/macos-mojave-night.jpg')
    config = ROOT / 'Configs/.config'
    selections = ['hypr/hyprland.lua', 'hypr/personal.lua', 'hypr/personal-animations.lua', 'hypr/personal-final.lua',
                  'hyde/config.toml', 'mimeapps.list', 'waybar/config.jsonc',
                  'waybar/style.css', 'waybar/theme.css', 'kitty/kitty.conf', 'kitty/theme.conf']
    selections += [str(p.relative_to(config)) for directory in ('waybar/layouts', 'waybar/styles')
                   for p in sorted((config/directory).glob('personal*')) if p.is_file()]
    for rel in selections:
        source = config / rel
        if source.is_file(): yield source, pathlib.Path('.config') / rel
    for source in sorted((ROOT / 'Configs/.local/bin').glob('dots-*')):
        if source.is_file(): yield source, pathlib.Path('.local/bin') / source.name
    for source in sorted((ROOT / 'personal/bin').glob('*')):
        if source.is_file(): yield source, pathlib.Path('.local/bin') / source.name
    yield ROOT/'personal/autostart/override.conf', pathlib.Path('.config/systemd/user/app-prlcc@autostart.service.d/override.conf')
    for source in sorted((ROOT / 'personal/systemd').glob('*')):
        if source.is_file(): yield source, pathlib.Path('.config/systemd/user') / source.name

def deploy(home, state, dry):
    plan = [(s, r) for s, r in files() if not (home/r).is_file() or s.read_bytes() != (home/r).read_bytes()]
    for _, rel in plan: print('deploy', rel)
    if dry or not plan: return None
    backup = state / datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True, mode=0o700)
    entries = []
    # Record every original before writing any destination.
    for source, rel in plan:
        target = home / rel
        entry = {'path': str(rel), 'existed': target.exists() or target.is_symlink()}
        if target.is_symlink(): entry['symlink'] = os.readlink(target)
        elif target.exists():
            (backup/rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup/rel)
        entries.append(entry)
    (backup/'manifest.json').write_text(json.dumps(entries, indent=2))
    for source, rel in plan:
        target = home / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink(): target.unlink()
        temporary = target.with_name(target.name + '.dots-new')
        shutil.copy2(source, temporary)
        temporary.replace(target)
    print('ROLLBACK:', backup)
    return backup

def rollback(home, backup):
    for item in json.loads((backup/'manifest.json').read_text()):
        rel = pathlib.Path(item['path'])
        if rel.is_absolute() or '..' in rel.parts: raise ValueError('Unsafe manifest path')
        target = home/rel
        if target.is_symlink() or target.is_file(): target.unlink()
        if 'symlink' in item: target.symlink_to(item['symlink'])
        elif item['existed']:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(backup/rel, target)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=pathlib.Path, default=pathlib.Path.home())
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--rollback', type=pathlib.Path)
    args = parser.parse_args()
    if args.rollback: rollback(args.home, args.rollback)
    else: deploy(args.home, args.home/'.local/state/dots/backups', args.dry_run)
