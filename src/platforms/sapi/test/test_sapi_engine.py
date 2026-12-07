"""The SAPI engine DLL itself, 64- and 32-bit, held to the voice table it speaks through: every byte SAPI would get.

sapi_harness.exe (build.ps1 -Dev) loads the development brailab_sapi.dll -- its own COM class, nothing registered
anywhere -- and drives ISpTTSEngine as SAPI does: SetObjectToken, GetOutputFormat, Speak with SAPI's fragments and
an engine site that answers GetRate and GetVolume, collects the writes and the events, and can ask for a stop.  The
reference is the same tool's `say`: blv_say called directly, with the table's own numbers.

The checks, on both widths:
  - plain text with every voice the stage can make (the reconstruction too, when the stage has its plug-in): the
    table's samples byte for byte, at the rate the table speaks at, then the engine's 50 ms of silence;
  - SAPI's scales: each rate and pitch asked through SAPI is the table's slider value this file works out for
    itself (bls_native.c's mapping, held from outside), and SAPI's volume is that share of the table's samples,
    each to the nearest, down to silence at 0; SAPI's own defaults are the table's defaults, no settings handed
    over at all;
  - a stop after a few writes: Speak returns S_OK at once, nothing more is written (no silence either), and the next
    text comes out whole;
  - a text with nothing to say is S_OK and no audio; a token whose voice the stage cannot make is refused;
  - the two widths speak the same bytes;
  - the controls (each must make its check fail): BRAILAB_SAPI_TEST_BREAK=voice (the furcsa row under the plain
    row's name) and =map (the rate a step off).

    python -m pytest src/platforms/sapi/test/test_sapi_engine.py
"""
import pytest

from harness import ARCHES, PC, SLICE_MS, S, need_stage, pad, req, rms, say, scaled, speak, voices

TEXTS = ["Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél.",
         "A 12. szoba ára 3,50 euró; 1 234 567 darab.", "a"]
TEXT = TEXTS[0]
LONG = "Ez a mondat elég hosszú ahhoz, hogy valahol a közepén félbe lehessen szakítani. És még néhány szó követi."


@pytest.fixture(autouse=True)
def _stage():
    need_stage()


@pytest.fixture(params=ARCHES)
def arch(request):
    return request.param


def table_rate(sapi):
    return (max(-10, min(10, sapi)) + 10) * 5


def table_pitch(middle):
    return 50 + 5 * max(-10, min(10, middle))


def share(program, fragment):
    """SAPI's volume as a percentage of the voice's own loudness: one rounding of the product."""
    return (program * fragment + 50) // 100


def _voices():
    """The stage's voices when the tests are collected; none when it is not built (the tests then skip)."""
    try:
        return list(voices())
    except OSError:
        return [PC]


@pytest.mark.parametrize("voice", _voices())
def test_plain_text_is_the_tables_own_samples(arch, voice, tmp_path):
    rate = voices()[voice]
    got = speak(arch, [req([S(t)], voice=voice) for t in TEXTS], tmp_path)
    ref = say(arch, [(voice, None, t) for t in TEXTS], tmp_path)
    for text, g, r in zip(TEXTS, got, ref):
        assert g["hr"] == 0 and r["ret"] == 0, (voice, text)
        assert g["rate"] == r["rate"] == rate, (voice, "declared %d, the table speaks %d" % (g["rate"], r["rate"]))
        assert rms(r["pcm"]) > 100, (voice, text, "the reference is silent")
        assert g["pcm"] == r["pcm"] + pad(rate), (voice, text, len(g["pcm"]), len(r["pcm"]))


# what is asked through SAPI: the program's rate, the fragment's RateAdj, its MiddleAdj, the program's volume, the
# fragment's Volume
ASKED = [(0, 0, 0, 100, 100), (-10, 0, 0, 100, 100), (10, 0, 0, 100, 100), (4, 0, 0, 100, 100), (0, 4, 0, 100, 100),
         (2, 2, 0, 100, 100), (10, 5, 0, 100, 100), (-7, -7, 0, 100, 100), (0, 0, -10, 100, 100), (0, 0, 10, 100, 100),
         (0, 0, 3, 100, 100), (0, 0, 0, 50, 100), (0, 0, 0, 100, 50), (0, 0, 0, 50, 50), (0, 0, 0, 25, 100),
         (0, 0, 0, 37, 100), (0, 0, 0, 0, 100), (-3, 0, 6, 80, 60)]


def test_sapis_scales_are_the_tables(arch, tmp_path):
    for voice in voices():
        if voice not in (PC, "brailab:tts"):
            continue
        name = voice.replace(":", "_")
        lines = [req([S(TEXT, rate=fr, volume=fv, middle=mid)], voice=voice, rate=pr, volume=pv)
                 for pr, fr, mid, pv, fv in ASKED]
        want = [(table_rate(pr + fr), table_pitch(mid), 90) for pr, fr, mid, pv, fv in ASKED]     # 90: the table's own
        vol = [share(pv, fv) for pr, fr, mid, pv, fv in ASKED]
        assert want[0] == (50, 50, 90) and vol[0] == 100 and vol[13] == vol[14] == 25 and vol[16] == 0
        got = speak(arch, lines, tmp_path, name)
        ref = say(arch, [(voice, w, TEXT) for w in want] + [(voice, None, TEXT)], tmp_path, name)
        tail = pad(got[0]["rate"])
        for asked, w, v, g, r in zip(ASKED, want, vol, got, ref):
            assert g["hr"] == 0 and g["pcm"] == scaled(r["pcm"], v) + tail, (voice, asked, w, v)
        # volume 0 is silence, as long as the text; half volume is not the text at full
        assert rms(got[16]["pcm"]) == 0 and len(got[16]["pcm"]) == len(got[0]["pcm"])
        assert 0.45 < rms(got[11]["pcm"]) / rms(got[0]["pcm"]) < 0.55
        # SAPI's own defaults are the table's defaults, and the table's sliders do change the voice
        assert got[0]["pcm"] == ref[-1]["pcm"] + tail
        assert len({g["pcm"] for g in got}) >= 9, "the settings change too little for this to hold the mapping"


def test_a_stop_ends_the_request_and_the_next_is_whole(arch, tmp_path):
    got = speak(arch, [req([S(LONG)], actions="abort@4"), req([S(TEXT)])], tmp_path)
    ref = say(arch, [(PC, None, LONG), (PC, None, TEXT)], tmp_path)
    stopped, after = got
    slice_bytes = stopped["rate"] * SLICE_MS // 1000 * 2
    assert stopped["hr"] == 0 and stopped["writes"] == 4 and stopped["events"] == []
    assert stopped["pcm"] == ref[0]["pcm"][:4 * slice_bytes]          # its start, and no silence after it
    assert after["hr"] == 0 and after["pcm"] == ref[1]["pcm"] + pad(after["rate"])


def test_nothing_to_say_and_a_voice_that_is_not_there(arch, tmp_path):
    got = speak(arch, [req([S("   ")]), req([]), req([S(TEXT)], voice="brailab:nothing")], tmp_path)
    assert [(g["hr"], len(g["pcm"])) for g in got[:2]] == [(0, 0), (0, 0)]
    assert got[2]["hr"] == 0x80070002 and got[2]["pcm"] == b""        # ERROR_FILE_NOT_FOUND, at SetObjectToken
    if "brailab:tts" not in voices():                                # no plug-in in this stage: no such voice
        got = speak(arch, [req([S(TEXT)], voice="brailab:tts")], tmp_path, "tts")
        assert got[0]["hr"] == 0x80070002 and got[0]["pcm"] == b""


def test_both_widths_speak_the_same_bytes(tmp_path):
    lines = [req([S(t)], voice=v) for v in voices() for t in TEXTS[:2]]
    a, b = (speak(arch, lines, tmp_path) for arch in ARCHES)
    assert [g["pcm"] for g in a] == [g["pcm"] for g in b]


@pytest.mark.parametrize("brk", ["voice", "map"])
def test_a_control_makes_the_comparison_fail(brk, tmp_path):
    """The engine with one fault put back: the byte comparison above must see it."""
    got = speak("x64", [req([S(TEXT)], brk=brk), req([S(TEXT)])], tmp_path)
    ref = say("x64", [(PC, None, TEXT)], tmp_path)
    whole = ref[0]["pcm"] + pad(got[0]["rate"])
    assert got[0]["hr"] == 0 and rms(got[0]["pcm"]) > 100 and got[0]["pcm"] != whole
    assert got[1]["pcm"] == whole
