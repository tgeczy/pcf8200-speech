"""A voice that takes none of the settings, through the engine: the settings must not reach it, and above all must
not change the rate SAPI is told.

The voice that takes none is the software reconstruction, which comes from an optional plug-in that is not built
from this repository.  Where the development stage was built with the plug-in (build.ps1 -Dev -Plugin <folder>),
these tests speak with it.  Where it was not, they use a STAND-IN for it (tts_stand_in.c, built by build.ps1 -Dev
beside the test tool: the plug-in's six functions, tones at 8,000 Hz), put beside a copy of the development engine
in a temporary folder.  That holds the engine and the voice table to what they do with the plug-in's voice; it says
nothing of the real plug-in, whose voice was then not spoken with the settings set.

The checks, on both widths:
  - the stage offers two voices, and the table says of each what it takes: the BraiLab PC voice all three settings,
    the plug-in's none;
  - the plug-in's voice with furcsa, the mirror images and intonation off all set is what it is with no settings:
    the plug-in's own rate declared, the same bytes -- through the engine, and asked of the table directly;
  - the same settings, in the same stage, do change the BraiLab PC voice (so they were in force);
  - a change of sound between GetOutputFormat and Speak changes nothing of it either;
  - the control (BRAILAB_SAPI_TEST_BREAK=settings-all: the settings given to every voice as though each were the
    BraiLab PC's, without asking the table) must fail: 48,000 Hz declared for a voice that does not speak at it.

    python -m pytest src/platforms/sapi/test/test_sapi_plugin.py
"""
import os
import shutil
import subprocess

import pytest

from harness import ARCHES, NO_WINDOW, PC, STAGE, TOOLS, TTS, S, need_stage, pad, req, rms, say, speak

TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."
SET = "Furcsa=1,Sound=2,Intonation=0"


def offered(stage, arch):
    """What sapi_harness.exe list says of a stage: a list of fields per voice."""
    r = subprocess.run([os.path.join(TOOLS, arch, "sapi_harness.exe"), "list", os.path.join(stage, arch),
                        os.path.join(stage, "data")], capture_output=True, timeout=60, creationflags=NO_WINDOW)
    assert r.returncode == 0, r.stderr
    return [line.split("\t") for line in r.stdout.decode("utf-8").splitlines() if "\t" in line]


@pytest.fixture(scope="module")
def stage(tmp_path_factory):
    """The development stage when it has the plug-in; else a copy of it with the stand-in beside each engine DLL."""
    need_stage()
    if all(os.path.isfile(os.path.join(STAGE, arch, "brailab_tts.dll")) for arch in ARCHES):
        return STAGE
    root = str(tmp_path_factory.mktemp("with_stand_in"))
    for arch in ARCHES:
        stand_in = os.path.join(TOOLS, arch, "stand-in", "brailab_tts.dll")
        if not os.path.isfile(stand_in):
            pytest.skip("no stand-in plug-in: powershell -File src\\platforms\\sapi\\build.ps1 -Dev builds it")
        os.makedirs(os.path.join(root, arch))
        for name in ("brailab_sapi.dll", "talkhun.dll"):
            shutil.copy(os.path.join(STAGE, arch, name), os.path.join(root, arch))
        shutil.copy(stand_in, os.path.join(root, arch))
    shutil.copytree(os.path.join(STAGE, "data"), os.path.join(root, "data"))
    return root


@pytest.fixture(scope="module")
def rate(stage):
    """The rate the plug-in's voice speaks at (the stand-in's 8,000 Hz, the plug-in's own)."""
    rows = {v[0]: v for v in offered(stage, "x64")}
    assert TTS in rows, "the plug-in's voice is not offered: %s" % sorted(rows)
    return int(rows[TTS][4])


@pytest.fixture(params=ARCHES)
def arch(request):
    return request.param


def test_the_stage_offers_two_voices_and_what_each_takes(stage, rate, arch):
    assert [(v[0], v[4], v[5:8]) for v in offered(stage, arch)] == [
        (PC, "10000", ["1", "1", "1"]), (TTS, str(rate), ["0", "0", "0"])]
    assert rate != 48000


def spoken(stage, arch, tmp_path, brk="-"):
    lines = [req([S(TEXT)], voice=TTS, brk=brk),
             req([S(TEXT)], voice=TTS, settings=SET, brk=brk),
             req([S(TEXT)], voice=PC, brk=brk),                              # the settings are still there
             req([S(TEXT)], voice=TTS, settings="Sound=0", then="Sound=1", brk=brk),
             req([S(TEXT)], voice=TTS, keep=True, brk=brk),
             req([S(TEXT)], voice=TTS, settings="clear", brk=brk)]
    return speak(arch, lines, tmp_path, "tts_" + brk, stage=stage)


def held(got, ref):
    """Every request with the plug-in's voice declared its rate and wrote its samples, whatever the settings."""
    whole = ref["pcm"] + pad(ref["rate"])
    return all(g["hr"] == 0 and g["rate"] == ref["rate"] and g["pcm"] == whole
               for k, g in enumerate(got) if k != 2)


def test_the_settings_do_not_reach_a_voice_that_takes_none(stage, rate, arch, tmp_path):
    ref = say(arch, [(TTS, None, TEXT), (TTS, (50, 50, 90, 0, 1, 2), TEXT), (PC, None, TEXT),
                     (PC, (50, 50, 90, 0, 1, 2), TEXT)], tmp_path, stage=stage)
    assert all(r["ret"] == 0 and rms(r["pcm"]) > 100 for r in ref)
    # the table itself: the same samples at the same rate with the three set, where the emulated voice's are others
    assert ref[0]["rate"] == ref[1]["rate"] == rate and ref[0]["pcm"] == ref[1]["pcm"]
    assert ref[2]["rate"] == 10000 and ref[3]["rate"] == 48000 and ref[2]["pcm"] != ref[3]["pcm"]
    got = spoken(stage, arch, tmp_path)
    assert held(got, ref[0]), [(hex(g["hr"]), g["rate"], len(g["pcm"])) for g in got]
    # ... and they were in force: the BraiLab PC voice, asked next, speaks with all three
    assert got[2]["hr"] == 0 and got[2]["rate"] == 48000 and got[2]["pcm"] == ref[3]["pcm"] + pad(48000)


def test_the_control_declares_the_wrong_rate(stage, rate, tmp_path):
    ref = say("x64", [(TTS, None, TEXT)], tmp_path, stage=stage)
    got = spoken(stage, "x64", tmp_path, brk="settings-all")
    assert not held(got, ref[0])
    # the BraiLab PC voice's rate for the mirror images, declared for a voice that does not speak at it
    assert got[1]["rate"] == 48000 != rate
