"""The settings dialog (settings.ps1) without its window: what it shows, what it saves and where, and that the engine
speaks what it saved.

The dialog is run from the development stage with -Check, which builds every control, fills it, prints what it
shows and exits before anything is shown; -Do sets controls first, as a person would, so each control's own handler
does the saving.  The script takes the two settings files of the test (BRAILAB_SAPI_SETTINGS_USER and _MACHINE,
honoured in a development stage only), so nobody's settings are read or written; the tokens it looks for are only
read.  No window, no message box and no elevation prompt can come of either switch, and each run says how many of
its controls were made windows: none.

The checks:
  - with no settings the dialog shows the defaults, under the name the voice table gives the voice that takes them,
    in English and in Hungarian, says where the two files are, and makes neither;
  - every stop of the Tab key has a name for a screen reader, in the order of the window, in both languages;
  - what the dialog saves, the engine speaks, on both widths: Furcsa, then the sound, then the mirror images, then
    intonation off, each the voice table's own samples for that setting -- and (the control) an engine that reads
    other files speaks none of it; each save is in both files, and the two end up alike;
  - a save changes its own line and no other: comments, a value under an unknown name, a line that is nonsense, a
    line without a line end and mixed line ends stay byte for byte; a value named twice becomes one line, in the
    first one's place; a value this person only inherits from the machine's file is shown and is not written into
    theirs;
  - what the dialog shows is what the engine speaks, for the same two files: the user's value before the machine's,
    the machine's alone, a bad value in the user's file falling through to the machine's, damaged values, the
    format a hand may leave, a file that is no text;
  - a machine file that cannot be written: the user's file is written, the engine speaks it, and the status line
    says so; the other way round too;
  - a file in another encoding is no settings to either reader, and a change adds a line both can read;
  - in an installation with no voice that takes them the three settings are shown unchecked and switched off, and
    what was set is kept; a voice that takes none is named in the notes;
  - the default places: %APPDATA% and %ProgramData%, the folder "BraiLab SAPI" (a development stage's has its own
    name), the same from the dialog and from the engine's own code, and nothing is read to say so;
  - -Do is refused where it could write somebody's settings: without both test files, or in a stage that is not a
    development one.

    python -m pytest src/platforms/sapi/test/test_settings_app.py
"""
import os
import shutil
import subprocess

import pytest

from harness import (ARCHES, BRIGHT_FURCSA, FURCSA, NO_WINDOW, PC, STAGE, TOOLS, S, need_stage, pad, req, say,
                     settings_env, settings_files, speak)

TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."
STOPS = ["voiceList", "register", "unregister", "close", "furcsa", "sound", "intonation", "notes", "diagnostics"]
TTS_LINE = "brailab:tts\tBraiLab (software reconstruction)\thu\tBraiLab (szoftveres rekonstrukció)\t10000\t0\t0\t0"
HEAD = (b"# BraiLab SAPI settings.  Written by the settings program; safe to edit by hand.\r\n"
        b"# A line is: Name = number.  A line that cannot be read is passed over.\r\n")
DEV_FOLDER = "BraiLab SAPI (development)"


def run(files, args, stage=STAGE):
    """settings.ps1 with these arguments and those two settings files (None: none named): (exit code, its lines)."""
    env = dict(os.environ)
    for name in ("BRAILAB_SAPI_SETTINGS_USER", "BRAILAB_SAPI_SETTINGS_MACHINE"):
        env.pop(name, None)
    if files:
        env = settings_env(files, env)
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(stage, "settings.ps1")] + list(args),
                       capture_output=True, timeout=120, creationflags=NO_WINDOW, env=env)
    return r.returncode, r.stdout.decode("utf-8").splitlines()


def app(files, *args, stage=STAGE, language="en"):
    """settings.ps1 -Check with these arguments: (exit code, {label: [each line's text]})."""
    code, out = run(files, ["-Check", "-Language", language] + list(args), stage)
    shown = {}
    for line in out:
        label, _, text = line.partition(": ")
        shown.setdefault(label, []).append(text)
    # nothing was shown: not one of the dialog's controls was made a window (Windows Forms makes none before Show)
    assert shown.get("windows", ["0; visible: False"]) == ["0; visible: False"], shown["windows"]
    return code, shown


def state(shown):
    """(furcsa, sound, intonation, diagnostics) as the dialog shows them."""
    return (shown["furcsa"][0].split(";")[0] == "True", int(shown["sound"][0].split(";")[0]),
            shown["intonation"][0].split(";")[0] == "True", shown["diagnostics"][0] == "True")


def put(path, data):
    """A settings file with these bytes (text: as UTF-8, its line ends as written)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def got(path):
    """A settings file's bytes; None when it is not there."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def left_behind(files):
    """What a save may leave beside a settings file and must not: its temporary file, the backup of the swap."""
    return [p + ext for p in files for ext in (".tmp", ".old") if os.path.exists(p + ext)]


def listed():
    """The stage's voices.txt, a list of fields per voice."""
    with open(os.path.join(STAGE, "voices.txt"), encoding="utf-8") as f:
        return [line.split("\t") for line in f.read().splitlines() if "\t" in line]


@pytest.fixture(autouse=True)
def _stage():
    need_stage()
    if not os.path.isfile(os.path.join(STAGE, "settings.ps1")):
        pytest.skip("the stage has no settings.ps1: build it again")


@pytest.mark.parametrize("language, name, title", [("en", 1, "BraiLab SAPI settings"),
                                                   ("hu", 3, "BraiLab SAPI beállítások")])
def test_no_settings_shows_the_defaults_under_the_voices_name(language, name, title, tmp_path):
    own = [v for v in listed() if "1" in v[5:8]]
    assert len(own) == 1 and own[0][0] == PC
    files = settings_files(tmp_path)
    code, shown = app(files, language=language)
    assert code == 0 and shown["language"] == [language] and shown["title"] == [title]
    assert shown["windows"] == ["0; visible: False"]
    assert state(shown) == (False, 0, True, False)
    assert shown["group"] == [own[0][name]]                 # the table's name, in that language
    assert len(shown["voice"]) == len(listed()) and shown["voice"][0].startswith(own[0][name] + " - ")
    assert all(shown[c][0].endswith("enabled: True") for c in ("furcsa", "sound", "intonation"))
    # where the two files are: said in the notes, and neither made by looking
    assert shown["files"] == ["%s | %s" % files]
    assert files[0] in shown["note"][-1] and files[1] in shown["note"][-1]
    assert not os.path.exists(os.path.dirname(os.path.dirname(os.path.dirname(files[0])))), "looking made a folder"


@pytest.mark.parametrize("language", ["en", "hu"])
def test_every_tab_stop_has_a_name_in_the_windows_order(language, tmp_path):
    code, shown = app(settings_files(tmp_path), language=language)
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
    files, other = settings_files(tmp_path), settings_files(tmp_path)
    for k, (do, _) in enumerate(steps):
        code, shown = app(files, "-Do", do)
        assert code == 0 and len(shown["status"][0].split(" / ")) == 1, shown["status"]
        assert got(files[0]) == got(files[1]) and got(files[0]).startswith(HEAD), "the save is not in both files"
        spoken = speak(arch, [req([S(TEXT)])], tmp_path, "step%d" % k, files=files)[0]
        assert spoken["hr"] == 0 and spoken["rate"] == ref[k]["rate"], (do, spoken["rate"], ref[k]["rate"])
        assert spoken["pcm"] == ref[k]["pcm"] + pad(ref[k]["rate"]), do
        if k < 4:
            # the control: an engine that reads other files than the dialog wrote speaks the plain voice
            away = speak(arch, [req([S(TEXT)])], tmp_path, "away%d" % k, files=other)[0]
            assert away["pcm"] == ref[4]["pcm"] + pad(10000) != spoken["pcm"], do
    # each value once, on the line it was first given, in the order they were first changed
    assert got(files[0]) == HEAD + b"Furcsa = 0\r\nSound = 0\r\nIntonation = 1\r\n"
    assert got(other[0]) is None and not left_behind(files)


def test_a_save_changes_its_own_line_in_both_files_and_no_other(tmp_path):
    files = settings_files(tmp_path)
    # as a hand may have left them: a comment, an empty line, a comment after a value, a value this program does
    # not know, nonsense, a line ended by a line feed alone, a value named twice, and no line end after the last
    put(files[0], b"# my own notes\r\n\r\nSound = 2   # the bright one\r\nUnknown = \"word\"\nnonsense\r\n"
                  b"Furcsa = 0\r\nFURCSA = 1")
    put(files[1], b"\xef\xbb\xbf# the machine's\r\nIntonation = 0\r\n")
    code, shown = app(files)
    # the last line that names furcsa counts; intonation is the machine's, inherited
    assert code == 0 and state(shown) == (True, 2, False, False)
    code, shown = app(files, "-Do", "furcsa=0")
    assert code == 0 and state(shown) == (False, 2, False, False)
    # the user's file: furcsa's first line rewritten where it stood, its repeat gone, every other byte as it was --
    # and no line for intonation, which this person never chose
    assert got(files[0]) == (b"# my own notes\r\n\r\nSound = 2   # the bright one\r\nUnknown = \"word\"\nnonsense\r\n"
                             b"Furcsa = 0\r\n")
    # the machine's: the line added at its end, the byte order mark and the rest as they were
    assert got(files[1]) == b"\xef\xbb\xbf# the machine's\r\nIntonation = 0\r\nFurcsa = 0\r\n"
    code, shown = app(files, "-Do", "diagnostics=1;sound=1")
    assert code == 0 and state(shown) == (False, 1, False, True)
    assert got(files[0]) == (b"# my own notes\r\n\r\nSound = 1\r\nUnknown = \"word\"\nnonsense\r\n"
                             b"Furcsa = 0\r\nDiagnostics = 1\r\n")
    assert got(files[1]) == (b"\xef\xbb\xbf# the machine's\r\nIntonation = 0\r\nFurcsa = 0\r\nDiagnostics = 1\r\n"
                             b"Sound = 1\r\n")
    assert not left_behind(files)


# (what the user's file holds, the machine's, what both readers must make of them: furcsa, sound, intonation)
PAIRS = {
    "the user's value before the machine's, each value on its own":
        ("Furcsa = 0\r\n", "Furcsa = 1\r\nSound = 1\r\n", (False, 1, True)),
    "the machine's file alone":
        (None, "Furcsa = 1\r\nSound = 1\r\nIntonation = 0\r\n", (True, 1, False)),
    "a bad value in the user's file falls through to the machine's":
        ('Sound = "bright"\r\nFurcsa = 7\r\nIntonation = maybe\r\n', "Sound = 2\r\nFurcsa = 1\r\nIntonation = 0\r\n",
         (True, 2, False)),
    "damaged values in both":
        ('Furcsa = "1"\r\nSound = 7\r\nIntonation = -1\r\n', "Furcsa = 1 or so\r\nSound = 1.5\r\n", (False, 0, True)),
    "as a hand may write it":
        (b"\xef\xbb\xbf# mine\r\n\tfurcsa=0\r\n  Sound   =   1   # bright\r\nFurcsa = true\r\nIntonation = +1\r\n"
         b"[table]\r\nIntonation = \"off\\\"\r\n", None, (True, 1, True)),
    "a file that is no text, and one in another encoding":
        (b"\x00\x01\xfe\xff\x80\n\x00Furcsa = 1", "Furcsa = 1\r\nSound = 1\r\n".encode("utf-16"), (False, 0, True)),
    "an empty file and none":
        (b"", None, (False, 0, True)),
}


@pytest.mark.parametrize("case", sorted(PAIRS))
def test_the_dialog_shows_what_the_engine_speaks(case, tmp_path):
    user, machine, (furcsa, sound, intonation) = PAIRS[case]
    files = settings_files(tmp_path)
    for path, data in zip(files, (user, machine)):
        if data is not None:
            put(path, data)
    before = [got(p) for p in files]
    code, shown = app(files)
    assert code == 0 and state(shown)[:3] == (furcsa, sound, intonation), case
    spoken = speak("x64", [req([S(TEXT)])], tmp_path, files=files)[0]
    ref = say("x64", [(PC, (50, 50, 90, int(intonation), int(furcsa), sound), TEXT), (PC, None, TEXT)], tmp_path)
    assert spoken["hr"] == 0 and spoken["rate"] == ref[0]["rate"] and spoken["pcm"] == ref[0]["pcm"] + pad(ref[0]["rate"])
    if (furcsa, sound, intonation) != (False, 0, True):
        assert ref[0]["pcm"] != ref[1]["pcm"]
    assert [got(p) for p in files] == before, "looking or speaking changed a settings file"


def test_a_machine_file_that_cannot_be_written_is_said_and_the_users_is_still_written(tmp_path):
    ok = settings_files(tmp_path)
    blocker = str(tmp_path / "a file where a folder should be")
    put(blocker, b"x")
    files = (ok[0], os.path.join(blocker, "BraiLab SAPI", "settings.toml"))
    code, shown = app(files, "-Do", "furcsa=1")
    status = shown["status"][0].split(" / ")
    assert code == 0 and state(shown)[0] is True
    assert got(files[0]) == HEAD + b"Furcsa = 1\r\n" and got(blocker) == b"x"
    assert len(status) == 2 and files[1] in status[1] and "sign-in screen" in status[1], status
    # and it is said, in what would be a message box: a screen reader is not told of a status line that changes
    assert shown.get("said") == [status[1]], shown.get("said")
    # the engine, given the same two files, speaks what the user's holds
    ref = say("x64", [(FURCSA, None, TEXT)], tmp_path)
    spoken = speak("x64", [req([S(TEXT)])], tmp_path, files=files)[0]
    assert spoken["hr"] == 0 and spoken["pcm"] == ref[0]["pcm"] + pad(10000)
    # in Hungarian the same is said in Hungarian; and looking again says nothing of it: nothing was to be saved
    # (two changes, both unwritten there: said once while the dialog is open)
    code, shown = app(files, "-Do", "sound=1;diagnostics=1", language="hu")
    status = shown["status"][0].split(" / ")
    assert code == 0 and len(status) == 2 and files[1] in status[1] and "bejelentkezési" in status[1], status
    assert shown.get("said") == [status[1]], shown.get("said")
    code, shown = app(files)
    assert code == 0 and len(shown["status"][0].split(" / ")) == 1 and "said" not in shown
    # the other way round: the user's file cannot be written, the machine's is, and that is said
    files = (os.path.join(blocker, "user", "settings.toml"), ok[1])
    code, shown = app(files, "-Do", "intonation=0")
    status = shown["status"][0].split(" / ")
    assert code == 0 and got(files[1]) == HEAD + b"Intonation = 0\r\n"
    assert len(status) == 2 and files[0] in status[1] and "could not be saved" in status[1], status
    assert shown.get("said") == [status[1]], shown.get("said")


def test_a_file_in_another_encoding_is_no_settings_and_a_change_adds_a_line_that_is(tmp_path):
    files = settings_files(tmp_path)
    old = "# saved by an editor as UTF-16\r\nFurcsa = 1\r\nSound = 1\r\n".encode("utf-16")
    put(files[0], old)
    code, shown = app(files)
    assert code == 0 and state(shown)[:3] == (False, 0, True)
    code, shown = app(files, "-Do", "furcsa=1")
    assert code == 0 and state(shown)[:3] == (True, 0, True)
    # every byte that was there is still there, and after it a line of its own
    assert got(files[0]) == old + b"\r\nFurcsa = 1\r\n"
    ref = say("x64", [(FURCSA, None, TEXT)], tmp_path)
    spoken = speak("x64", [req([S(TEXT)])], tmp_path, files=files)[0]
    assert spoken["hr"] == 0 and spoken["rate"] == 10000 and spoken["pcm"] == ref[0]["pcm"] + pad(10000)


def stage_with(tmp_path, lines, development=True):
    """A stage's dialog with a voice list of the test's own."""
    d = str(tmp_path / "stage")
    os.makedirs(d)
    for name in ("settings.ps1", "settings.hu.txt") + (("DEVELOPMENT.txt",) if development else ()):
        shutil.copy(os.path.join(STAGE, name), d)
    with open(os.path.join(d, "voices.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return d


def test_a_voice_that_takes_none_is_named_and_with_no_other_the_settings_are_off(tmp_path):
    pc = "\t".join(listed()[0])
    files = settings_files(tmp_path)
    put(files[0], "Furcsa = 1\r\nSound = 2\r\n")
    put(files[1], "Intonation = 0\r\n")
    before = [got(p) for p in files]
    # both voices: the settings are the first one's, and the notes name the other
    code, shown = app(files, stage=stage_with(tmp_path / "two", [pc, TTS_LINE]))
    assert code == 0 and state(shown)[:3] == (True, 2, False) and len(shown["voice"]) == 2
    assert shown["group"] == [listed()[0][1]]
    assert len(shown["note"]) == 3 and shown["note"][1].startswith("BraiLab (software reconstruction): ")
    # only the voice that takes none: unchecked, switched off, and what was set is still there
    code, shown = app(files, stage=stage_with(tmp_path / "one", [TTS_LINE]))
    assert code == 0 and state(shown)[:3] == (False, -1, False)
    assert all(shown[c][0].endswith("enabled: False") for c in ("furcsa", "sound", "intonation"))
    assert shown["group"] == ["Voice options"] and len(shown["note"]) == 3
    assert [got(p) for p in files] == before


def test_where_the_two_files_are_by_default(tmp_path):
    """Asked of the dialog and of the engine's own code, with no test file named; neither reads anything to say it."""
    roaming, common = os.environ["APPDATA"], os.environ["ProgramData"]

    def want(folder):
        return [os.path.join(roaming, folder, "settings.toml"), os.path.join(common, folder, "settings.toml")]

    code, out = run(None, ["-ShowPaths"])
    assert code == 0 and [line.partition(": ")[2] for line in out] == want(DEV_FOLDER)
    release = stage_with(tmp_path, ["\t".join(listed()[0])], development=False)
    code, out = run(None, ["-ShowPaths"], release)
    assert code == 0 and [line.partition(": ")[2] for line in out] == want("BraiLab SAPI")
    # a stage that is not a development one takes no test's files
    code, out = run(settings_files(tmp_path), ["-ShowPaths"], release)
    assert code == 0 and [line.partition(": ")[2] for line in out] == want("BraiLab SAPI")
    for arch in ARCHES:
        for folder in ("BraiLab SAPI", DEV_FOLDER):
            r = subprocess.run([os.path.join(TOOLS, arch, "sapi_harness.exe"), "where", folder],
                               capture_output=True, timeout=60, creationflags=NO_WINDOW)
            assert [line.split("\t")[1] for line in r.stdout.decode("utf-8").splitlines()] == want(folder), arch
    # the engine's two folder names, as its source has them
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brailab_sapi.cpp"),
              encoding="utf-8") as f:
        source = f.read()
    assert '#define SETTINGS_FOLDER L"BraiLab SAPI"\n' in source.replace("\r\n", "\n")
    assert '#define SETTINGS_FOLDER L"%s"\n' % DEV_FOLDER in source.replace("\r\n", "\n")


def test_the_dialog_swaps_a_file_in_the_way_the_engine_waits_for():
    """The engine takes a missing settings.toml beside a fresh settings.toml.tmp for a swap under way, and waits
    (test_sapi_settings.py: swap, swap-latch).  That is the dialog's way of writing; held here from the sources."""
    sapi = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(sapi, "settings.ps1"), encoding="utf-8") as f:
        script = f.read()
    with open(os.path.join(sapi, "bls_native.c"), encoding="utf-8") as f:
        engine = f.read()
    assert "$tmp = $path + '.tmp'" in script and "[IO.File]::Replace($tmp, $path, $old)" in script
    assert "[IO.File]::WriteAllBytes($tmp," in script and 'L"%ls.tmp", s->path' in engine


def test_do_is_refused_without_both_test_files(tmp_path):
    for files in (None, (settings_files(tmp_path)[0], ""), ("", settings_files(tmp_path)[1])):
        code, shown = app(files, "-Do", "furcsa=1")
        assert code == 2 and "refused" in shown and "furcsa" not in shown, files
    # and in a stage that is not a development one, whatever the environment says
    release = stage_with(tmp_path, ["\t".join(listed()[0])], development=False)
    files = settings_files(tmp_path)
    code, shown = app(files, "-Do", "furcsa=1", stage=release)
    assert code == 2 and "refused" in shown and got(files[0]) is None and got(files[1]) is None
