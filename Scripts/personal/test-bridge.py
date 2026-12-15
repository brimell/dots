#!/usr/bin/env python3
"""Run bridge policy methods without DBus, GLib, a compositor or system changes."""
import ast, glob, json, os, pathlib, re, types
from unittest.mock import patch
source = pathlib.Path(__file__).resolve().parents[2]/'personal/bin/parallels-display-bridge.py'
tree = ast.parse(source.read_text())
nodes = []
for node in tree.body:
    if isinstance(node, ast.FunctionDef): nodes.append(node)
    elif isinstance(node, ast.ClassDef):
        node.bases = []
        for method in node.body:
            if isinstance(method, ast.FunctionDef): method.decorator_list = []
        nodes.append(node)
class PolicyError(Exception):
    def __init__(self, message, **kwargs): super().__init__(message)
namespace = dict(re=re, glob=glob, os=os, json=json,
                 dbus=types.SimpleNamespace(exceptions=types.SimpleNamespace(DBusException=PolicyError)))
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), str(source), 'exec'), namespace)
bridge = object.__new__(namespace['DisplayBridge'])
bridge.serial = 1
monitor = dict(name='Virtual-1', width=1920, height=1080, scale=2, availableModes=['2560x1440@60.00'])
namespace['monitors'] = lambda: [monitor]
namespace['hyprctl'] = lambda *args: (_ for _ in ()).throw(AssertionError('Unexpected compositor mutation'))
valid = [(0, 0, 2.0, 0, True, [('Virtual-1', '2560x1440', {})])]
with patch('glob.glob', return_value=[]), patch('os.path.exists', return_value=False):
    bridge.ApplyMonitorsConfig(1, 0, valid, {})
    for serial, method, request in [(2, 0, valid), (1, 3, valid),
                                   (1, 0, [(0,0,2,0,True,[('DP-1','2560x1440',{})])]),
                                   (1, 0, [(0,0,2,0,True,[('Virtual-1','9999x9999',{})])])]:
        try: bridge.ApplyMonitorsConfig(serial, method, request, {})
        except PolicyError: pass
        else: raise AssertionError('Unsafe request accepted')
with patch('glob.glob', return_value=[]), patch('os.path.exists', return_value=False):
    namespace['monitors'] = lambda: [monitor, {**monitor, 'name': 'Virtual-2'}]
    try: bridge.ApplyMonitorsConfig(1, 1, valid, {})
    except PolicyError: pass
    else: raise AssertionError('Multimonitor layout changed')
with patch('os.path.exists', return_value=True):
    try: bridge.ApplyMonitorsConfig(1, 1, valid, {})
    except PolicyError: pass
    else: raise AssertionError('Fixed monitor sentinel ignored')
print('PASS: dry validation, stale serial, invalid method/output/mode, fixed and multimonitor refusal; no compositor mutations')
