#!/usr/bin/env python3
"""Different launch environments must share one bar and detect legacy processes."""
import ast
from pathlib import Path
from types import SimpleNamespace
source=Path(__file__).resolve().parents[2]/'Configs/.local/lib/hyde/waybar.py'
tree=ast.parse(source.read_text())
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'bar_unit_name','is_waybar_running_for_current_user','run_waybar','watch_waybar'}]
calls=[]
active=False
process=False
def run(args,**kwargs):
    calls.append(args)
    if args[0]=='pgrep': return SimpleNamespace(returncode=0 if process else 1,stdout='123' if process else '')
    return SimpleNamespace(returncode=0 if active else 3,stdout='active' if active else 'inactive')
ns={'os':SimpleNamespace(getuid=lambda:1000),'subprocess':SimpleNamespace(run=run),
    'logger':SimpleNamespace(debug=lambda *a:None,error=lambda *a:None),'HAS_SYSTEMD':True}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),ns)
name=ns['bar_unit_name']
for env in ({},{'XDG_SESSION_DESKTOP':''},{'XDG_SESSION_DESKTOP':'hyprland.desktop'},
            {'XDG_CURRENT_DESKTOP':'Hyprland'},{'XDG_SESSION_DESKTOP':'uwsm','XDG_CURRENT_DESKTOP':'Hyprland'},{'XDG_SESSION_DESKTOP':'other','HYPRLAND_INSTANCE_SIGNATURE':'session'}):
    assert name(env)=='hyde-Hyprland-bar.service',env
assert name({'XDG_SESSION_DESKTOP':'sway'})=='hyde-sway-bar.service'
ns['UNIT_NAME']=name({})
assert not ns['is_waybar_running_for_current_user']()
process=True  # Simulate a bar owned by the old unknown unit or a direct launch.
for entry in ('run_waybar','watch_waybar'):
    calls.clear(); ns[entry]()
    assert any(c[0]=='pgrep' for c in calls)
    assert not any(c[:2]==['systemctl','--user'] and 'start' in c or c[0]=='systemd-run' for c in calls),calls
active=True;process=False
assert ns['is_waybar_running_for_current_user']()
print('PASS: stable bar identity, legacy/direct instance detection, duplicate launch refusal')
