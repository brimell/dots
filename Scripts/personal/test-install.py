#!/usr/bin/env python3
"""Installer argument and failure propagation regressions; no host changes."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    scripts = tmp / 'Scripts'
    personal = scripts / 'personal'
    personal.mkdir(parents=True)
    shutil.copy2(ROOT / 'Scripts/install.sh', scripts / 'install.sh')
    (scripts / 'global_fn.sh').write_text('print_log() { :; }\n')
    (scripts / 'hypr_autogen.sh').write_text('# no side effects\n')
    env = dict(os.environ, HOME=str(tmp / 'home'))
    # This is the exact typo that previously caused a successful no-op.
    result = subprocess.run(['bash', str(scripts / 'install.sh'), '-irsn'],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 2, result.stdout + result.stderr
    result = subprocess.run(['bash', str(scripts / 'install.sh'), '--help'],
                            env=env, capture_output=True)
    assert result.returncode == 0
    # Wrapper must supply separate supported options and preserve failed upstream status.
    shutil.copy2(ROOT / 'Scripts/personal/install.sh', personal / 'install.sh')
    (scripts / 'install.sh').write_text('''#!/usr/bin/env bash
printf '%s\\n' "$@" > "$TEST_ARGS"
exit 47
''')
    commands = tmp / 'bin'
    commands.mkdir()
    for name, body in {
        'uname': 'echo Linux',
        'python3': 'printf "%s\\n" "$*" >> "$TEST_PYTHON"',
    }.items():
        command = commands / name
        command.write_text('#!/usr/bin/env bash\n' + body + '\n')
        command.chmod(0o755)
    args = tmp / 'args'
    calls = tmp / 'calls'
    env.update(PATH=str(commands) + os.pathsep + env['PATH'],
               TEST_ARGS=str(args), TEST_PYTHON=str(calls))
    result = subprocess.run(['bash', str(personal / 'install.sh'), '--full'], env=env,
                            capture_output=True, text=True)
    assert result.returncode == 47, result.stdout + result.stderr
    assert args.read_text().splitlines() == ['--install', '--restore', '--services', '--no-nvidia']
    assert 'deploy.py' not in calls.read_text(), calls.read_text()
    assert 'packages.py' in calls.read_text()
print('PASS: unknown options fail, help succeeds, supported arguments, upstream failures stop before personal deployment')
