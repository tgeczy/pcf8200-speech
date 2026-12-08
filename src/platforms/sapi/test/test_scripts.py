"""The two PowerShell tests of this folder, run from pytest as well, each with its controls: test_unregister.ps1
(what -Unregister takes off) and test_settings_save.ps1 (the dialog's reading and writing of the two settings
files).  Each says in its own head what it holds; here only that it passes as it is, and fails -- on the checks
named, at the least -- with each fault put back.

    python -m pytest src/platforms/sapi/test/test_scripts.py
"""
import os
import subprocess

import pytest

from harness import NO_WINDOW

HERE = os.path.dirname(os.path.abspath(__file__))
# (the script, how wide it prints a check's name, the variable that names a fault, the fault, the checks it must fail)
CASES = [("test_unregister.ps1", 7, "BRAILAB_UNREG_BREAK", None, []),
         ("test_unregister.ps1", 7, "BRAILAB_UNREG_BREAK", "1", ["32-bit"]),
         ("test_unregister.ps1", 7, "BRAILAB_UNREG_BREAK", "tokens", ["tokens"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", None, []),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "dump", ["others"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "user", ["both"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "effective", ["inherited"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "machine", ["user wins"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "stop", ["falls"]),
         ("test_settings_save.ps1", 10, "BRAILAB_SAVE_BREAK", "loose", ["damaged"])]


@pytest.mark.parametrize("script, width, variable, fault, failing", CASES,
                         ids=["%s%s" % (c[0][5:-4], "-" + c[3] if c[3] else "") for c in CASES])
def test_a_script_and_its_controls(script, width, variable, fault, failing):
    if os.name != "nt":
        pytest.skip("Windows PowerShell: Windows only")
    env = dict(os.environ)
    env.pop(variable, None)
    if fault:
        env[variable] = fault
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(HERE, script)], capture_output=True, text=True, timeout=120,
                       creationflags=NO_WINDOW, env=env)
    failed = sorted(line[6:6 + width].strip() for line in r.stdout.splitlines() if line.startswith("FAIL"))
    if failing:
        assert set(failing) <= set(failed), r.stdout + r.stderr
    else:
        assert not failed and "ok" in r.stdout, r.stdout + r.stderr
    assert r.returncode == (1 if failing else 0)
