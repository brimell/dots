#!/usr/bin/env python3
"""Exercise deployment recovery using a temporary home, including symlinks."""
import importlib.util, pathlib, tempfile
spec = importlib.util.spec_from_file_location('deploy', pathlib.Path(__file__).with_name('deploy.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as temp:
    home = pathlib.Path(temp)
    source, relative = next(module.files())
    target = home/relative
    target.parent.mkdir(parents=True)
    original = home/'original'
    original.write_text('preserved user settings\n')
    target.symlink_to(original)
    assert module.deploy(home, home/'backup', True) is None
    assert target.is_symlink()
    backup = module.deploy(home, home/'backup', False)
    assert not target.is_symlink()
    assert target.read_bytes() == source.read_bytes()
    assert module.deploy(home, home/'backup', False) is None
    module.rollback(home, backup)
    assert target.is_symlink()
    assert target.read_text() == 'preserved user settings\n'
    assert not (home/'.local/bin/dots-parallels-session').exists()
print('PASS: dry-run, deployment, repeat idempotency, symlink and absent-file rollback')
