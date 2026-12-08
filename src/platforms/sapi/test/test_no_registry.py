"""The settings are nowhere in the registry: the engine and the settings dialog keep them in two files and neither
reads nor writes the registry for them.  (What SAPI itself needs stays there -- the engine's COM class and the voice
tokens -- and is register.ps1's business, not theirs.)

The checks:
  - after the dialog has saved every setting and the engine has spoken with them, on both widths, nothing under
    "Software" whose name begins with "BraiLab" has appeared, gone or changed, for this user or for the machine, in
    either registry view -- and there is no "Software\\BraiLab SAPI" that was not there before.  The control: the
    same look does see a key that is made (one of the test's own, with another name, taken away at once);
  - settings left in the registry do nothing: a key of the test's own holding Furcsa and Sound as numbers, named
    in the variable through which the build before this one took its settings key, and the engine speaks the plain
    voice and the dialog shows the defaults;
  - neither source can read a setting from the registry: the engine's two files call no function that reads it,
    and the dialog names no registry path but the voice tokens it looks for.

    python -m pytest src/platforms/sapi/test/test_no_registry.py
"""
import os
import re

import pytest

from harness import ARCHES, FURCSA, PC, S, need_stage, pad, req, say, settings_files, speak
from test_settings_app import app, state

winreg = pytest.importorskip("winreg")                      # Windows only, as everything in this folder

TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."
SAPI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOTS = [("HKCU", winreg.HKEY_CURRENT_USER, "Software", 0),
         ("HKLM 64", winreg.HKEY_LOCAL_MACHINE, "SOFTWARE", winreg.KEY_WOW64_64KEY),
         ("HKLM 32", winreg.HKEY_LOCAL_MACHINE, "SOFTWARE", winreg.KEY_WOW64_32KEY)]
OWN = "Software\\BraiLab test settings %d" % os.getpid()    # a key of this test's own; never "BraiLab SAPI"


def tree(root, path, view):
    """A key's values and those of every key below it: {path: {name: (value, kind)}}."""
    out = {}
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as h:
            subkeys, values, _ = winreg.QueryInfoKey(h)
            out[path] = {}
            for i in range(values):
                name, value, kind = winreg.EnumValue(h, i)
                out[path][name] = (value, kind)
            names = [winreg.EnumKey(h, i) for i in range(subkeys)]
        for name in names:
            out.update(tree(root, path + "\\" + name, view))
    except OSError:
        pass
    return out


def brailab_keys():
    """Everything under a "Software" key whose name begins with "BraiLab", for this user and the machine."""
    out = {}
    for label, root, software, view in ROOTS:
        with winreg.OpenKey(root, software, 0, winreg.KEY_READ | view) as h:
            names = [winreg.EnumKey(h, i) for i in range(winreg.QueryInfoKey(h)[0])]
        for name in names:
            if name.lower().startswith("brailab"):
                for path, values in tree(root, software + "\\" + name, view).items():
                    out["%s: %s" % (label, path)] = values
    return out


@pytest.fixture
def own_key():
    """A registry key of this test's own, with Furcsa and Sound in it as the build before this one kept them."""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, OWN) as h:
        winreg.SetValueEx(h, "Furcsa", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(h, "Sound", 0, winreg.REG_DWORD, 1)
    try:
        yield OWN
    finally:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, OWN)


@pytest.fixture(autouse=True)
def _stage():
    need_stage()
    yield
    assert not tree(winreg.HKEY_CURRENT_USER, OWN, 0), "the test's own key was left behind"


def test_saving_and_speaking_leave_the_registry_as_it_was(tmp_path):
    before = brailab_keys()
    files = settings_files(tmp_path)
    assert app(files, "-Do", "furcsa=1;sound=1;intonation=0;diagnostics=1")[0] == 0
    assert app(files, "-Do", "sound=0;intonation=1")[0] == 0
    ref = say("x64", [(FURCSA, None, TEXT)], tmp_path)
    for arch in ARCHES:
        got = speak(arch, [req([S(TEXT)]), req([S(TEXT)], keep=True)], tmp_path, files=files)
        assert all(g["hr"] == 0 and g["pcm"] == ref[0]["pcm"] + pad(10000) for g in got), arch   # the dialog's, spoken
    after = brailab_keys()
    assert after == before, "the registry changed: %s" % sorted(set(after) ^ set(before))
    made = [k for k in after if re.search(r"\\BraiLab SAPI", k, re.I) and k not in before]
    assert not made, made


def test_the_look_sees_a_key_that_is_made(own_key):
    """The control: what the check above looks with does see a key under Software."""
    seen = brailab_keys()
    assert seen.get("HKCU: " + own_key) == {"Furcsa": (1, winreg.REG_DWORD), "Sound": (1, winreg.REG_DWORD)}


def test_settings_left_in_the_registry_do_nothing(own_key, tmp_path, monkeypatch):
    monkeypatch.setenv("BRAILAB_SAPI_SETTINGS_KEY", own_key)        # where the build before this one was told to look
    ref = say("x64", [(PC, None, TEXT)], tmp_path)
    for arch in ARCHES:
        got = speak(arch, [req([S(TEXT)])], tmp_path)[0]
        assert got["hr"] == 0 and got["rate"] == 10000 and got["pcm"] == ref[0]["pcm"] + pad(10000), arch
    code, shown = app(settings_files(tmp_path))
    assert code == 0 and state(shown) == (False, 0, True, False)


def test_neither_source_reads_a_setting_from_the_registry():
    def source(name):
        with open(os.path.join(SAPI, name), encoding="utf-8") as f:
            return f.read()
    # the engine: the only registry functions in it write and remove the COM class (DllRegisterServer)
    calls = set(re.findall(r"\bReg[A-Z]\w+", source("brailab_sapi.cpp") + source("bls_native.c")))
    assert calls == {"RegDeleteTreeW", "RegCreateKeyExW", "RegSetValueExW", "RegCloseKey"}, sorted(calls)
    assert "Software\\\\BraiLab" not in source("brailab_sapi.cpp") + source("bls_native.c")
    # the dialog: the registry provider only for the voice tokens it looks for
    script = source("settings.ps1")
    paths = set(re.findall(r"HK(?:CU|LM|CR|EY_\w+):?\\[^'\"\s]*", script))
    assert paths == {"HKLM:\\SOFTWARE\\Microsoft\\Speech\\Voices\\Tokens",
                     "HKLM:\\SOFTWARE\\Wow6432Node\\Microsoft\\Speech\\Voices\\Tokens"}, sorted(paths)
    assert not re.search(r"ItemProperty|Registry::|Microsoft\.Win32", script)
