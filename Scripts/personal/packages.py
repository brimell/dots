#!/usr/bin/env python3
"""Check resolved repository dependencies before upstream makes system changes.
AUR source packages remain AUR's responsibility: no x86 binaries are substituted.
"""
import pathlib, platform, re, subprocess, sys, tomllib
ROOT = pathlib.Path(__file__).resolve().parents[2]

def collect(path, seen=None):
    seen = seen if seen is not None else set()
    path = path.resolve()
    if path in seen: return set()
    seen.add(path)
    data = tomllib.loads(path.read_text())
    result = set()
    for section in data.values():
        if not isinstance(section, dict): continue
        for dep in section.get('dependency', []): result.update(dep.get('pacman', []))
        for include in section.get('include', []): result.update(collect(path.parent/include, seen))
    return result

if __name__ == '__main__':
    arch = platform.machine()
    if arch not in ('aarch64', 'x86_64'): sys.exit(f'Unsupported tested architecture: {arch}')
    packages = collect(ROOT/'Scripts/dots-groups/core.toml') | collect(ROOT/'Scripts/dots-groups/extra.toml') | {'flatpak', 'python', 'python-dbus', 'python-gobject'}
    missing = []
    for dependency in sorted(packages):
        package = re.split(r"[<>=]", dependency.replace(chr(92), ""))[0]
        installed = subprocess.run(['pacman', '-Q', package], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if not installed and subprocess.run(['pacman', '-Si', package], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            missing.append(package)
    if missing:
        sys.exit(f'Unavailable on {arch}: ' + ', '.join(missing) + '\nResolve these exact dependencies in configured repositories before installation. No substitute was selected.')
    print(f'{len(packages)} repository dependencies available on {arch}. AUR PKGBUILD architecture and builds must still succeed.')
