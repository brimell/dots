#!/usr/bin/env python3
"""Exercise deployment recovery using a temporary home, including symlinks."""
import importlib.util, pathlib, tempfile
spec = importlib.util.spec_from_file_location('deploy', pathlib.Path(__file__).with_name('deploy.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.runtime.verify_candidate = lambda home: None  # compositor integration is tested on Linux
with tempfile.TemporaryDirectory() as temp:
    home = pathlib.Path(temp)
    source, relative = next(module.files())
    target = home/relative
    target.parent.mkdir(parents=True)
    original = home/'original'
    original.write_bytes(source.read_bytes())
    target.symlink_to(original)
    assert module.deploy(home, home/'backup', True) is None
    assert target.is_symlink()
    # The original regression: a loader alone must NEVER permit personal replacement.
    personal = home/'.config/hypr/hyprland.lua'
    personal.parent.mkdir(parents=True)
    personal.write_text('existing personal desktop')
    try:
        module.deploy(home, home/'backup', False)
        raise AssertionError('Incomplete runtime was accepted')
    except RuntimeError as error:
        assert 'Incomplete HyDE runtime' in str(error)
    assert personal.read_text() == 'existing personal desktop'
    runtime_backup = module.deploy(home, home/'backup', False, runtime_only=True)
    python = home/'.local/state/hyde/python_env/bin/python'
    python.parent.mkdir(parents=True); python.touch(); python.chmod(0o755)
    rock = home/'.local/state/hyde/lua_env/share/lua/5.5/dkjson.lua'
    rock.parent.mkdir(parents=True); rock.touch()
    missing = home/'.local/share/hypr/lua/hyde/path.lua'
    saved = missing.read_bytes(); missing.unlink()
    try:
        module.deploy(home, home/'backup', False)
        raise AssertionError('Missing transitive import accepted')
    except RuntimeError: pass
    assert personal.read_text() == 'existing personal desktop'
    missing.write_bytes(saved)
    # Preserve the original loader symlink for the overlay rollback test.
    target.unlink(); target.symlink_to(original)
    backup = module.deploy(home, home/'backup', False)
    assert not target.is_symlink()
    assert target.read_bytes() == source.read_bytes()
    assert module.deploy(home, home/'backup', False) is None
    module.rollback(home, backup)
    assert target.is_symlink()
    assert target.read_bytes() == source.read_bytes()
    assert not (home/'.local/bin/dots-parallels-session').exists()
print('PASS: dry-run, deployment, repeat idempotency, symlink and absent-file rollback')
