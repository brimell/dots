#!/usr/bin/env python3
"""Validate personal Waybar references and portable appearance assets."""
import json, pathlib, re, tomllib
root=pathlib.Path(__file__).resolve().parents[2]
w=root/'Configs/.config/waybar'
# Module names are the top-level object keys, independent of JSONC comments.
modules=set()
for path in (root/'Configs/.local/share/waybar/modules').glob('*.json*'):
    modules.update(re.findall(r'^\s*"([^"\n]+)"\s*:\s*\{',path.read_text(),re.M))
for path in (w/'layouts').glob('personal*.jsonc'):
    data=json.loads(path.read_text()); available=modules|data.keys()
    for side in ('left','center','right'):
        assert all(m in available for m in data['modules-'+side]),path
    assert (w/'styles'/f'{path.stem}.css').is_file(),path
    for pattern in data['include']:
        assert not pattern.startswith('/home/'),pattern
personal=json.loads((w/'layouts/personal.jsonc').read_text())
assert personal['modules-right'][0]=='tray'
assert personal['modules-right'][1]!='custom/r_end'
assert 'dots-theme' not in json.dumps(personal) and 'dots-wallpaper' not in json.dumps(personal)
for path in (w/'styles').glob('personal*.css'):
    for imp in re.findall(r'@import\s+"([^"]+)"',path.read_text()):assert (path.parent/imp).is_file()
config=tomllib.loads((root/'Configs/.config/hyde/config.toml').read_text())
assert config['desktop']['app']['browser']=='flatpak run com.vivaldi.Vivaldi'
assert (root/'Configs/Vivaldi/forest.jpg').is_file()
assert 'thorium' not in (root/'Configs/.config/mimeapps.list').read_text().lower()
print('Desktop references: PASS (personal layouts, modules, styles, TOML, browser)')
