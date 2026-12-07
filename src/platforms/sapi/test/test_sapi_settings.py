"""The settings the settings program keeps -- furcsa, the sound, intonation -- as the engine reads and applies them,
on the development DLL through sapi_harness.exe, 64- and 32-bit, with nothing registered.  The harness writes each
request's settings to a registry key of the run's own (harness.py), where the development engine reads; the
reference is the voice table asked directly (blv_say), on the row or with the settings the engine should have used.

The checks (each name is a key of checks() below):
  none, empty               no settings key at all, and a key with nothing in it, speak as the table's own defaults
                            do: 10 kHz, blv_say with no settings, byte for byte;
  damaged:<what>            a value that is not a setting -- a string where a number belongs, a QWORD, a number
                            outside the list -- is its default, each alone and all together;
  furcsa                    Furcsa=1 is the "brailab:pc-furcsa" row's samples;
  bright                    Sound=1 declares 48 kHz and is the "brailab:pc-bright" row's samples;
  both                      the two together are the "brailab:pc-bright-furcsa" row's;
  images, images-furcsa     Sound=2 is the table's own output for bright=2 (the mirror images), alone and with furcsa;
  flat                      Intonation=0 is the table's output with its intonation off;
  scales                    the settings and SAPI's own rate, pitch and volume go together: the furcsa row at the
                            table's sliders, at that share of its loudness;
  jaws                      JAWS's request (a word a fragment, a bookmark between every pair) with furcsa and bright
                            is the bright furcsa row's one utterance, every bookmark there;
  silence                   a <silence> of a second in a bright request is a second at 48 kHz;
  live                      furcsa and intonation are read when a request begins: changed between GetOutputFormat
                            and Speak, and between two requests of ONE engine object, each request has what the
                            registry said when it began;
  latch-up, -down, -images, the sound is the engine object's for as long as it lives: changed between
  -from-nothing             GetOutputFormat and Speak (10 kHz to bright, bright to 10 kHz, the mirror images to
                            bright, nothing to bright) the request succeeds, at the declared rate, with the samples
                            of the sound the object began with; the same object asked its format again declares the
                            same and speaks the same; a new object has the new sound.

The controls: each BRAILAB_SAPI_TEST_BREAK puts one fault back, and the checks named for it in CONTROLS must fail --
settings-off (no setting is read: the engine before it had any), settings-on (a value that is not there read as 1),
settings-any (no look at a value's type or range), sound-live (the sound read when a request begins, as furcsa is:
the engine without its latch).

    python -m pytest src/platforms/sapi/test/test_sapi_settings.py
"""
import concurrent.futures
import os

import pytest

from harness import (ARCHES, BRIGHT, BRIGHT_FURCSA, FURCSA, PC, B, P, S, body, keys_left, need_stage, pad, req, rms,
                     say, scaled, speak)

TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."
JAWS = ["Jó", "napot", "kívánok,", "hogy", "vagy", "ma?"]
HALVES = ["Jó napot,", "hogy vagy"]
DAMAGED = {
    "furcsa-text": "Furcsa=s:1",             # a string where a number belongs
    "furcsa-range": "Furcsa=2",              # a number that is not on the list
    "sound-text": "Sound=s:1",
    "sound-range": "Sound=7",
    "intonation-qword": "Intonation=q:0",    # another type of number
    "all": "Furcsa=s:yes,Sound=7,Intonation=q:0",
}
CONTROLS = {
    "settings-off": ["furcsa", "bright", "both", "images", "images-furcsa", "flat", "scales", "jaws", "silence",
                     "live", "latch-down", "latch-images"],
    "settings-on": ["none", "empty"],
    "settings-any": ["damaged:" + k for k in DAMAGED],
    "sound-live": ["latch-up", "latch-down", "latch-images", "latch-from-nothing"],
}


def jaws(words):
    out = []
    for k, w in enumerate(words):
        out += [S(w), B(k + 1)]
    return out


def procs(brk):
    """{name: the requests one harness process speaks, in order}: every process a fresh engine and a settings key
    that nothing has written to."""
    def r(frags=None, **kw):
        return req([S(TEXT)] if frags is None else frags, brk=brk, **kw)
    out = {
        "none": [r()],
        "empty": [r(settings="empty")],
        "furcsa": [r(settings="Furcsa=1")],
        "bright": [r(settings="Sound=1")],
        "both": [r(settings="Furcsa=1,Sound=1")],
        "images": [r(settings="Sound=2")],
        "images-furcsa": [r(settings="Furcsa=1,Sound=2")],
        "flat": [r(settings="Intonation=0")],
        "scales": [r([S(TEXT, rate=1, middle=3)], rate=3, volume=50, settings="Furcsa=1")],
        "jaws": [r(jaws(JAWS), settings="Furcsa=1,Sound=1")],
        "silence": [r([S(HALVES[0]), P(1000), S(HALVES[1])], settings="Sound=1")],
        # one engine object, three requests: furcsa set after its format was asked; then intonation off and furcsa
        # off again; then both as they are by default
        "live": [r(settings="Furcsa=0,Intonation=1", then="Furcsa=1"),
                 r(settings="Furcsa=0,Intonation=0", keep=True),
                 r(settings="Intonation=1", keep=True)],
        # the sound changed between GetOutputFormat and Speak; the same object again; a new object
        "latch-up": [r(settings="Sound=0", then="Sound=1"), r(keep=True), r()],
        "latch-down": [r(settings="Sound=1", then="Sound=0"), r(keep=True), r()],
        "latch-images": [r(settings="Sound=2", then="Sound=1"), r(keep=True), r()],
        "latch-from-nothing": [r(then="Sound=1"), r(keep=True), r()],
    }
    for name, values in DAMAGED.items():
        out["damaged:" + name] = [r(settings=values)]
    return out


# what the table itself says, asked directly: (voice, the table's settings or None for none at all, text)
REFS = {
    "plain": (PC, None, TEXT),
    "furcsa": (FURCSA, None, TEXT),
    "bright": (BRIGHT, None, TEXT),
    "both": (BRIGHT_FURCSA, None, TEXT),
    "images": (PC, (50, 50, 90, 1, 0, 2), TEXT),
    "images-furcsa": (PC, (50, 50, 90, 1, 1, 2), TEXT),
    "flat": (PC, (50, 50, 90, 0, 0, 0), TEXT),
    # SAPI's rate 3 + 1 and middle 3 on the table's sliders (bls_native.c: (r + 10) * 5, 50 + 5 * p); 90 its own volume
    "scales": (FURCSA, (70, 65, 90), TEXT),
    "jaws": (BRIGHT_FURCSA, None, " ".join(JAWS)),
    "half-0": (BRIGHT, None, HALVES[0]),
    "half-1": (BRIGHT, None, HALVES[1]),
}


def run(arch, brk, tmp):
    """Every process of procs(brk) on one width, and the references: ({name: [result, ...]}, {name: reference})."""
    todo = procs(brk)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        fut = {n: pool.submit(speak, arch, lines, tmp, "%s_%s" % (brk, n.replace(":", "_")))
               for n, lines in todo.items()}
        g = {n: f.result() for n, f in fut.items()}
    names = sorted(REFS)
    ref = dict(zip(names, say(arch, [REFS[n] for n in names], tmp, "refs_" + brk)))
    return g, ref


def checks(g, ref):
    """{name: (ok, what was seen)} for one width's results."""
    out = {}

    def add(name, ok, what=""):
        out[name] = (bool(ok), what)

    def is_ref(r, name):
        """The request succeeded, declared the reference's rate, and wrote its samples and the closing silence."""
        want = ref[name]
        return r["hr"] == 0 and r["rate"] == want["rate"] and r["pcm"] == want["pcm"] + pad(want["rate"])

    def seen(r):
        return "hr=%08x, declared %d Hz, %d bytes" % (r["hr"], r["rate"], len(r["pcm"]))

    # the references themselves: every one said, the rates the table's, and no two alike (or the checks hold nothing)
    assert all(v["ret"] == 0 and rms(v["pcm"]) > 100 for v in ref.values())
    assert [ref[n]["rate"] for n in ("plain", "furcsa", "flat", "scales")] == [10000] * 4
    assert [ref[n]["rate"] for n in ("bright", "both", "images", "images-furcsa", "jaws")] == [48000] * 5
    assert len({v["pcm"] for v in ref.values()}) == len(ref)

    for name in ("none", "empty"):
        add(name, is_ref(g[name][0], "plain"), seen(g[name][0]))
    for name in DAMAGED:
        add("damaged:" + name, is_ref(g["damaged:" + name][0], "plain"), seen(g["damaged:" + name][0]))
    for name in ("furcsa", "bright", "both", "images", "images-furcsa", "flat"):
        add(name, is_ref(g[name][0], name), seen(g[name][0]))
    r, want = g["scales"][0], ref["scales"]
    add("scales", r["hr"] == 0 and r["rate"] == 10000 and r["pcm"] == scaled(want["pcm"], 50) + pad(10000), seen(r))
    r = g["jaws"][0]
    add("jaws", is_ref(r, "jaws") and [e[0] for e in r["events"]] == [str(k + 1) for k in range(len(JAWS))],
        seen(r) + ", bookmarks %s" % [e[0] for e in r["events"]])
    r = g["silence"][0]
    second = b"\0" * (48000 * 2)
    add("silence", r["hr"] == 0 and r["rate"] == 48000
        and body(r) == ref["half-0"]["pcm"] + second + ref["half-1"]["pcm"], seen(r))
    a, b, c = g["live"]
    add("live", is_ref(a, "furcsa") and is_ref(b, "flat") and is_ref(c, "plain"), "; ".join(seen(x) for x in g["live"]))
    for name, first, later in (("latch-up", "plain", "bright"), ("latch-down", "bright", "plain"),
                               ("latch-images", "images", "bright"), ("latch-from-nothing", "plain", "bright")):
        a, b, c = g[name]
        add(name, is_ref(a, first) and is_ref(b, first) and is_ref(c, later), "; ".join(seen(x) for x in g[name]))
    return out


@pytest.fixture(autouse=True)
def _stage():
    need_stage()
    yield
    mine = [k for k in keys_left() if k.startswith("%d-" % os.getpid())]
    assert not mine, "settings keys left in the registry: %s" % mine


@pytest.mark.parametrize("arch", ARCHES)
def test_settings(arch, tmp_path):
    res = checks(*run(arch, "-", tmp_path))
    wrong = ["%s: %s" % (n, what) for n, (ok, what) in res.items() if not ok]
    assert not wrong, "\n".join(wrong)
    assert len(res) == 22
    assert set(res) == {n for names in CONTROLS.values() for n in names}, "a check that no control holds"


def test_both_widths_speak_the_same_bytes(tmp_path):
    lines = [req([S(TEXT)], settings=s) for s in ("Furcsa=1", "Sound=1", "Furcsa=1,Sound=2", "Intonation=0")]
    a, b = (speak(arch, lines, tmp_path) for arch in ARCHES)
    assert [g["pcm"] for g in a] == [g["pcm"] for g in b] and len({g["pcm"] for g in a}) == 4


@pytest.mark.parametrize("brk", sorted(CONTROLS))
def test_a_control_fails_its_checks(brk, tmp_path):
    """The engine with one fault put back (BRAILAB_SAPI_TEST_BREAK): the checks that hold that feature must fail."""
    res = checks(*run("x64", brk, tmp_path))
    held = [n for n in CONTROLS[brk] if res[n][0]]
    assert not held, "with %s these still pass: %s" % (brk, ", ".join(held))


def test_without_the_latch_the_request_is_refused(tmp_path):
    """What the latch is for, seen plainly: with the sound read when a request begins (the control), a change
    between GetOutputFormat and Speak makes Speak refuse the format SAPI was told -- E_INVALIDARG, and no audio."""
    got = speak("x64", [req([S(TEXT)], settings="Sound=0", then="Sound=1", brk="sound-live"),
                        req([S(TEXT)], settings="Sound=0", then="Sound=1")], tmp_path)
    assert (got[0]["hr"], got[0]["rate"], got[0]["pcm"]) == (0x80070057, 10000, b"")
    assert got[1]["hr"] == 0 and got[1]["rate"] == 10000 and rms(got[1]["pcm"]) > 100
