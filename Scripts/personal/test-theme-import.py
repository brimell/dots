#!/usr/bin/env python3
"""Theme importer failure propagation and dry-run regression fixtures."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as directory:
    fixture = Path(directory)
    scripts = fixture/'Scripts'
    scripts.mkdir()
    shutil.copy2(ROOT/'Scripts/restore_thm.sh', scripts/'restore_thm.sh')
    (scripts/'global_fn.sh').write_text('set -e\nprint_log() { :; }\n')
    (scripts/'themepatcher.lst').write_text('\n# comment\n"Test Theme" "https://example.invalid/theme"\n')
    importer = fixture/'Configs/.local/lib/hyde/theme.patch.sh'
    importer.parent.mkdir(parents=True)
    importer.write_text('#!/usr/bin/env bash\nprintf "import\\n" >> "$TEST_CALLS"\nexit "${TEST_RESULT:-0}"\n')
    importer.chmod(0o755)
    commands = fixture/'bin'
    commands.mkdir()
    parallel = commands/'parallel'
    parallel.write_text('#!/usr/bin/env bash\nprintf "parallel\\n" >> "$TEST_CALLS"\nexit "${TEST_RESULT:-0}"\n')
    parallel.chmod(0o755)
    home = fixture/'home'
    calls = fixture/'calls'
    env = dict(os.environ, HOME=str(home), confDir=str(home/'.config'), cloneDir=str(fixture),
               PATH=str(commands)+os.pathsep+os.environ['PATH'], TEST_CALLS=str(calls))
    def run(**options):
        return subprocess.run(['bash', str(scripts/'restore_thm.sh')],
                              env=dict(env, **options), capture_output=True, text=True)
    for asynchronous in ('0', '1'):
        result = run(flg_DryRun='1', THEME_IMPORT_ASYNC=asynchronous)
        assert result.returncode == 0, result.stderr
        assert not home.exists(), 'dry run mutated configuration directories'
        assert not calls.exists(), 'dry run ran importer or parallel'
    result = run(TEST_RESULT='19', THEME_IMPORT_ASYNC='0')
    assert result.returncode != 0, result.stdout
    assert calls.read_text() == 'import\n'
    result = run(TEST_RESULT='5', THEME_IMPORT_ASYNC='1')
    assert result.returncode != 0, result.stdout
    assert calls.read_text() == 'import\nparallel\n'
    result = run(TEST_RESULT='0', THEME_IMPORT_ASYNC='0')
    assert result.returncode == 0, result.stderr
    assert (home/'.config/hyde/themes/Test Theme/.sort').read_text() == '1\n'
print('PASS: failed sync/async theme imports fail; dry run creates no directories or jobs; successful import succeeds')
