#!/usr/bin/env python3
import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
spec=importlib.util.spec_from_file_location('seed',Path(__file__).with_name('seed-config.py'))
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
    home=Path(tmp)/'home';home.mkdir()
    existing=home/'.config/kdeglobals';existing.parent.mkdir();existing.write_bytes(b'personal settings')
    dangling=home/'.gtkrc-2.0';dangling.symlink_to(home/'missing')
    outside=Path(tmp)/'outside';outside.mkdir()
    redirected=home/'.config/qt5ct';redirected.symlink_to(outside)
    assert s.seed(home,True)
    assert not (home/'.icons').exists()
    created=s.seed(home)
    assert existing.read_bytes()==b'personal settings'
    assert dangling.is_symlink() and not dangling.exists()
    assert not list(outside.iterdir())
    assert (home/'.icons/default/index.theme').is_file()
    assert (home/'.config/xsettingsd/xsettingsd.conf').is_file()
    assert not s.seed(home)
print('Theme seed configuration: PASS (missing files, existing data, dangling/parent symlinks, dry run, idempotence)')
