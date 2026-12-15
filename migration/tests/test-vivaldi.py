#!/usr/bin/env python3
"""Exercise the real importer with an isolated HOME and mocked Flatpak."""
import json, os, pathlib, subprocess, tempfile, zipfile
repo=pathlib.Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as tmp:
    home=pathlib.Path(tmp); bin=home/'bin'; bin.mkdir()
    fp=bin/'flatpak'; fp.write_text('#!/bin/sh\nexit 0\n'); fp.chmod(0o755)
    profile=home/'.var/app/com.vivaldi.Vivaldi/config/vivaldi/Default';profile.mkdir(parents=True)
    prefs=profile/'Preferences';prefs.write_text(json.dumps({'passwords':'retained','vivaldi':{'sync':{'token':'local-only'}}}))
    archive=home/'source.zip'
    source={'vivaldi':{'themes':{'user':[{'id':'Dark-user-copy','name':'Dark (modified)','colorBg':'#11111b'}]},'actions':[{'COMMAND_TEST':{'shortcuts':['meta+t']}}]},'cookies':'never-import'}
    with zipfile.ZipFile(archive,'w') as z:z.writestr('Default/Preferences',json.dumps(source))
    env=dict(os.environ, HOME=str(home),PATH=str(bin)+':'+os.environ['PATH'])
    for _ in range(2):subprocess.run(['bash',str(repo/'Configs/Vivaldi/import.sh'),str(archive)],env=env,check=True,stdout=subprocess.DEVNULL)
    result=json.loads(prefs.read_text())
    assert result['passwords']=='retained' and 'cookies' not in result
    assert result['vivaldi']['sync']['token']=='local-only'
    assert len(result['vivaldi']['themes']['user'])==1
    assert result['vivaldi']['actions'][0]['COMMAND_TEST']['shortcuts']==['ctrl+t']
    assert prefs.stat().st_mode & 0o777 == 0o600
    backups=list(profile.glob('Preferences.before-*'));assert len(backups)==2
    assert all(p.stat().st_mode & 0o777==0o600 for p in backups)
    with zipfile.ZipFile(home/'Downloads/Dark-modified-vivaldi-theme.zip') as z:assert 'forest.jpg' in z.namelist()
print('Vivaldi importer integration: PASS (isolated HOME, two imports, private backups, preserved local data)')
