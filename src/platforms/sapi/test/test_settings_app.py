"""The settings dialog (settings.ps1) without its window: what it shows, what it saves, and that the engine speaks
what it saved.

The dialog is run from the development stage with -Check, which builds every control, fills it, prints what it
shows and exits before anything is shown; -Do sets controls first, as a person would, so each control's own handler
does the saving.  The script takes the settings key of the test (BRAILAB_SAPI_SETTINGS_KEY, honoured in a development
stage only), so nobody's settings are read or written; the tokens it looks for are only read.  No window, no message
box and no elevation prompt can come of either switch.

The checks:
  - with no settings the dialog shows the defaults, under the name the voice table gives the voice that takes them,
    in English and in Hungarian;
  - every stop of the Tab key has a name for a screen reader, in the order of the window, in both languages;
  - what the dialog saves, the engine speaks, on both widths: Furcsa, then the sound, then the mirror images, then
    intonation off, each the voice table's own samples for that setting -- and (the control) an engine that reads
    another key speaks none of it;
  - a change keeps every other setting; the values are DWORDs under the names the engine reads;
  - damaged values are shown as the defaults the engine speaks, and a change repairs the one it writes;
  - in an installation with no voice that takes them the three settings are shown unchecked and switched off, and
    what was set is kept; a voice that takes none is named in the notes;
  - -Do is refused where it could write somebody's settings: without a test key.

    python -m pytest src/platforms/sapi/test/test_settings_app.py
"""
import os
import shutil
import subprocess

import pytest

winreg = pytest.importorskip("winreg")                      # Windows only, as everything in this folder

from harness import (ARCHES, BRIGHT_FURCSA, FURCSA, NO_WINDOW, PC, STAGE, S, keys_left, need_stage, pad, req, say,
                     settings_key, speak)

TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."
STOPS = ["voiceList", "register", "unregister", "close", "furcsa", "sound", "intonation", "notes", "diagnostics"]
DEV_KEY = "Software\\BraiLab SAPI (development)"
TTS_LINE = "brailab:tts\tBraiLab (software reconstruction)\thu\tBraiLab (szoftveres rekonstrukció)\t10000\t0\t0\t0"


def app(key, *args, stage=STAGE, language="en"):
    """settings.ps1 -Check with these arguments: (exit code, {label: [each line's text]})."""
    env = dict(os.environ)
    env.pop("BRAILAB_SAPI_SETTINGS_KEY", None)
    if key:
        env["BRAILAB_SAPI_SETTINGS_KEY"] = key
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(stage, "settings.ps1"), "-Check", "-Language", language] + list(args),
                       capture_output=True, timeout=120, creationflags=NO_WINDOW, env=env)
    shown = {}
    for line in r.stdout.decode("utf-8").splitlines():
        label, _, text = line.partition(": ")
        shown.setdefault(label, []).append(text)
    # nothing was shown: not one of the dialog's controls was made a window (Windows Forms makes none before Show)
    assert shown.get("windows", ["0; visible: False"]) == ["0; visible: False"], shown["windows"]
    return r.returncode, shown


def state(shown):
    """(furcsa, sound, intonation, diagnostics) as the dialog shows them."""
    return (shown["furcsa"][0].split(";")[0] == "True", int(shown["sound"][0].split(";")[0]),
            shown["intonation"][0].split(";")[0] == "True", shown["diagnostics"][0] == "True")


def values(key):
    """{name: (value, type)} of a settings key; {} when it is not there."""
    out = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as h:
            for i in range(winreg.QueryInfoKey(h)[1]):
                name, value, kind = winreg.EnumValue(h, i)
                out[name] = (value, kind)
    except FileNotFoundError:
        pass
    return out


def put(key, name, value, kind=winreg.REG_DWORD):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as h:
        winreg.SetValueEx(h, name, 0, kind, value)


def listed():
    """The stage's voices.txt, a list of fields per voice."""
    with open(os.path.join(STAGE, "voices.txt"), encoding="utf-8") as f:
        return [line.split("\t") for line in f.read().splitlines() if "\t" in line]


@pytest.fixture(autouse=True)
def _stage():
    need_stage()
    if not os.path.isfile(os.path.join(STAGE, "settings.ps1")):
        pytest.skip("the stage has no settings.ps1: build it again")
    yield
    mine = [k for k in keys_left() if k.startswith("%d-" % os.getpid())]
    assert not mine, "settings keys left in the registry: %s" % mine


@pytest.mark.parametrize("language, name, title", [("en", 1, "BraiLab SAPI settings"),
                                                   ("hu", 3, "BraiLab SAPI beállítások")])
def test_no_settings_shows_the_defaults_under_the_voices_name(language, name, title):
    own = [v for v in listed() if "1" in v[5:8]]
    assert len(own) == 1 and own[0][0] == PC
    with settings_key() as key:
        code, shown = app(key, language=language)
        assert code == 0 and shown["language"] == [language] and shown["title"] == [title]
        assert shown["windows"] == ["0; visible: False"]
        assert state(shown) == (False, 0, True, False)
        assert shown["group"] == [own[0][name]]                 # the table's name, in that language
        assert len(shown["voice"]) == len(listed()) and shown["voice"][0].startswith(own[0][name] + " - ")
        assert all(shown[c][0].endswith("enabled: True") for c in ("furcsa", "sound", "intonation"))
        assert values(key) == {}, "looking at the settings wrote some"


@pytest.mark.parametrize("language", ["en", "hu"])
def test_every_tab_stop_has_a_name_in_the_windows_order(language):
    with settings_key() as key:
        code, shown = app(key, language=language)
    stops = [t.split(" | ") for t in shown["tab"]]
    assert code == 0 and [s[0] for s in stops] == STOPS
    assert all(len(s) == 3 and s[2].strip() and "&" not in s[2] for s in stops), stops
    assert len({s[2] for s in stops}) == len(stops), "two stops with one name"


@pytest.mark.parametrize("arch", ARCHES)
def test_what_the_dialog_saves_the_engine_speaks(arch, tmp_path):
    steps = [("furcsa=1", (FURCSA, None, TEXT)),
             ("sound=1", (BRIGHT_FURCSA, None, TEXT)),                       # furcsa is still on
             ("sound=2;furcsa=0", (PC, (50, 50, 90, 1, 0, 2), TEXT)),
             ("sound=0;intonation=0", (PC, (50, 50, 90, 0, 0, 0), TEXT)),
             ("intonation=1", (PC, None, TEXT))]
    ref = say(arch, [s[1] for s in steps], tmp_path)
    assert len({r["pcm"] for r in ref}) == len(ref)
    with settings_key() as key, settings_key() as other:
        for k, (do, _) in enumerate(steps):
            code, _shown = app(key, "-Do", do)
            assert code == 0
            got = speak(arch, [req([S(TEXT)])], tmp_path, "step%d" % k, key=key)[0]
            assert got["hr"] == 0 and got["rate"] == ref[k]["rate"], (do, got["rate"], ref[k]["rate"])
            assert got["pcm"] == ref[k]["pcm"] + pad(ref[k]["rate"]), do
            if k < 4:
                # the control: an engine that reads another key than the dialog wrote speaks the plain voice
                away = speak(arch, [req([S(TEXT)])], tmp_path, "away%d" % k, key=other)[0]
                assert away["pcm"] == ref[4]["pcm"] + pad(10000) != got["pcm"], do
        assert values(key) == {"Furcsa": (0, winreg.REG_DWORD), "Sound": (0, winreg.REG_DWORD),
                               "Intonation": (1, winreg.REG_DWORD)}


def test_a_change_keeps_every_other_setting():
    with settings_key() as key:
        for do in ("diagnostics=1", "furcsa=1", "sound=2", "intonation=0"):
            assert app(key, "-Do", do)[0] == 0
        assert {n: v for n, (v, _) in values(key).items()} == {"Diagnostics": 1, "Furcsa": 1, "Sound": 2,
                                                              "Intonation": 0}
        code, shown = app(key, language="hu")
        assert code == 0 and state(shown) == (True, 2, False, True)
        assert shown["sound"][0].split("; ")[1] == "Fényes, tükörképekkel (48 kHz, kísérleti)"


def test_damaged_values_are_shown_as_the_engine_speaks_them():
    with settings_key() as key:
        put(key, "Furcsa", "1", winreg.REG_SZ)
        put(key, "Sound", 7)
        put(key, "Intonation", 0, winreg.REG_QWORD)
        put(key, "Diagnostics", "yes", winreg.REG_SZ)
        code, shown = app(key)
        assert code == 0 and state(shown) == (False, 0, True, False)
        # a change writes a value the engine reads, over the damaged one
        assert app(key, "-Do", "furcsa=1;sound=1")[0] == 0
        got = values(key)
        assert got["Furcsa"] == (1, winreg.REG_DWORD) and got["Sound"] == (1, winreg.REG_DWORD)


def stage_with(tmp_path, lines):
    """A development stage's dialog with a voice list of the test's own."""
    d = str(tmp_path / "stage")
    os.makedirs(d)
    for name in ("settings.ps1", "settings.hu.txt", "DEVELOPMENT.txt"):
        shutil.copy(os.path.join(STAGE, name), d)
    with open(os.path.join(d, "voices.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return d


def test_a_voice_that_takes_none_is_named_and_with_no_other_the_settings_are_off(tmp_path):
    pc = "\t".join(listed()[0])
    with settings_key() as key:
        put(key, "Furcsa", 1)
        put(key, "Sound", 2)
        put(key, "Intonation", 0)
        before = values(key)
        # both voices: the settings are the first one's, and the notes name the other
        code, shown = app(key, stage=stage_with(tmp_path / "two", [pc, TTS_LINE]))
        assert code == 0 and state(shown)[:3] == (True, 2, False) and len(shown["voice"]) == 2
        assert shown["group"] == [listed()[0][1]]
        assert len(shown["note"]) == 2 and shown["note"][1].startswith("BraiLab (software reconstruction): ")
        # only the voice that takes none: unchecked, switched off, and what was set is still there
        code, shown = app(key, stage=stage_with(tmp_path / "one", [TTS_LINE]))
        assert code == 0 and state(shown)[:3] == (False, -1, False)
        assert all(shown[c][0].endswith("enabled: False") for c in ("furcsa", "sound", "intonation"))
        assert shown["group"] == ["Voice options"] and len(shown["note"]) == 2
        assert values(key) == before


def test_do_is_refused_without_a_test_key(tmp_path):
    before = values(DEV_KEY)
    code, shown = app(None, "-Do", "furcsa=1")
    assert code == 2 and "refused" in shown and "furcsa" not in shown
    assert values(DEV_KEY) == before
    # and in a stage that is not a development one, whatever the environment says
    d = stage_with(tmp_path, ["\t".join(listed()[0])])
    os.remove(os.path.join(d, "DEVELOPMENT.txt"))
    with settings_key() as key:
        code, shown = app(key, "-Do", "furcsa=1", stage=d)
        assert code == 2 and "refused" in shown and values(key) == {}
