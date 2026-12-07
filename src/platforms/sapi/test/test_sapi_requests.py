"""What SAPI can ask of the engine beyond plain text, on the development DLL through sapi_harness.exe: how the site
takes writes, the program's volume, a fragment's rate, volume and pitch, a <spell>, a <silence>, a skip request, and
when each bookmark's event arrives.  test_sapi_engine.py holds plain requests to the voice table byte for byte; here
the engine is held to itself -- a request spoken one way must come out as the same request spoken the other way.
A fork of ssi263-speech's sapi/test_sapi_requests.py.

The checks (each name is a key of checks() below):
  writes-max, writes-zero   a site that takes at most 400 bytes of a Write, and one that refuses each block twice
                            (a Write that takes nothing: Windows 7's full buffer), get the same audio as a site that
                            takes everything;
  writes-unsaid             a site that takes every block and never says how much (System.Speech's engine site
                            leaves the count untouched) gets the same audio too, each block once;
  rate-*                    a fragment's RateAdj (+4), the program's rate (+4), and +2 with +2, are the same audio,
                            and not rate 0's;
  volume-*                  the program's volume 50 is half as loud, a plain share of the voice's own loudness; a
                            fragment's Volume 50 is the same audio; 50 of 50 is 25; 0 is silence, as long as the text;
  pitch-seam                a pitch change inside a request is three utterances -- the same audio as three requests;
  jaws-one:<voice>          JAWS's request (a word a fragment, a bookmark between every pair) is the joined text's
                            audio byte for byte, on every voice: ONE utterance, however many bookmarks;
  jaws-order, jaws-place    its bookmarks all arrive, in order, each at its place: the bytes written when its event
                            comes are its offset, and the places differ;
  nvda-end, nvda-streamed   a request that ends in a bookmark (NVDA's) is the plain request's audio, the event after
                            the audio and before the closing silence -- and its first audio is not kept waiting for
                            the whole utterance to be made, with white space around its bookmarks or without;
  spell-each, spell-word    a <spell> fragment is each character as a text of its own (the same audio as one request
                            a character), and not the word's audio;
  skip-*                    +1, 0, +2 and -1 are answered with that count and speech goes on from that sentence; more
                            sentences than there are, a move back from the first, and a kind that is not sentences
                            are answered with what could be done and the request ends; a stop with a skip is a stop;
  silence-*                 a <silence msec=1000/> between two texts is exactly a second of zeros between their audio;
                            one before the text, a second of zeros before the plain request's audio; a stop in a 3 s
                            silence ends the request there;
  mark-start, -seam, -end   a bookmark before any text arrives before any audio; one between two utterances arrives
                            between them with the bytes written as its offset; one at the end arrives after the audio
                            and before the closing silence;
  mark-silent               bookmarks around a text that makes no sound all arrive;
  mark-order                bookmarks across a pitch change, a <spell> and a <silence> arrive in SAPI's order;
  mark-stop                 after a stop, no bookmark of what was never said.

The controls: each BRAILAB_SAPI_TEST_BREAK puts one fault back in every request, and the checks named for it in
CONTROLS must then fail.

    python -m pytest src/platforms/sapi/test/test_sapi_requests.py
"""
import concurrent.futures

import pytest

from harness import ARCHES, PC, SLICE_MS, B, L, P, S, body, need_stage, pad, req, rms, scaled, speak, voices

RATE = 10000                               # the plain row's
PAD = pad(RATE)
SLICE = RATE * SLICE_MS // 1000 * 2        # bytes
TEXT = "Jó napot kívánok, hogy vagy ma? Köszönöm, jól vagyok."
THREE = ["Az első mondat.", "A második mondat.", "A harmadik mondat."]
JAWS = ["Jó", "napot", "kívánok,", "hogy", "vagy", "ma?"]
MANY = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél. " * 4

CONTROLS = {
    "partial-write": ["writes-max", "writes-zero"],
    "write-count": ["writes-unsaid"],
    "markup": ["rate-fragment", "rate-both", "volume-program", "volume-fragment", "volume-zero", "pitch-seam"],
    "spell": ["spell-each", "spell-word"],
    "skip": ["skip+1", "skip0", "skip+2", "skip-1", "skip-too-far", "skip-back-from-first", "skip-kind"],
    "silence": ["silence-between", "silence-first"],
    "silence-noabort": ["silence-stop"],
    "marks-end": ["mark-start", "mark-seam", "jaws-place"],
    "marks-late": ["jaws-place"],
    "marks-split": ["jaws-one:" + PC],
    "marks-all": ["nvda-streamed"],
    "marks-abort": ["mark-stop"],
}


def jaws(words):
    """A word a fragment, a bookmark after each."""
    out = []
    for k, w in enumerate(words):
        out += [S(w), B(k + 1)]
    return out


def procs(brk):
    """{name: the requests one harness process speaks}.  Every process is a fresh engine, so a request and the
    requests it is compared with each start from the same state."""
    def r(frags, **kw):
        return req(frags, brk=brk, **kw)
    three = " ".join(THREE)
    out = {
        "plain": [r([S(TEXT)])],
        "max": [r([S(TEXT)], writes="max=400")],
        "zero": [r([S(TEXT)], writes="zero=2")],
        "unsaid": [r([S(TEXT)], writes="unsaid")],
        "rate-site": [r([S(TEXT)], rate=4)],
        "rate-frag": [r([S(TEXT, rate=4)])],
        "rate-both": [r([S(TEXT, rate=2)], rate=2)],
        "vol-site": [r([S(TEXT)], volume=50)],
        "vol-frag": [r([S(TEXT, volume=50)])],
        "vol-both": [r([S(TEXT, volume=50)], volume=50)],
        "vol-25": [r([S(TEXT)], volume=25)],
        "vol-0": [r([S(TEXT)], volume=0)],
        "pitch-mid": [r([S("Jó napot,"), S("hogy vagy", middle=8), S("ma?")])],
        "pitch-sep": [r([S("Jó napot,")]), r([S("hogy vagy", middle=8)]), r([S("ma?")])],
        "nvda": [r([S(TEXT), B(7)])],
        "nvda-long": [r([S(MANY), B(7)])],
        "nvda-long-space": [r([S(" "), B(6), S(MANY), B(7), S(" ")])],
        "spell": [r([L("Hé 2")])],
        "spell-sep": [r([S("H")]), r([S("é")]), r([S("2")])],
        "spell-word": [r([S("Hé 2")])],
        "three": [r([S(three)])],
        "from-two": [r([S(" ".join(THREE[1:]))])],
        "from-three": [r([S(THREE[2])])],
        "skip+1": [r([S(three)], actions="skip@3:1")],
        "skip0": [r([S(three)], actions="skip@3:0")],
        "skip+2": [r([S(three)], actions="skip@3:2")],
        "skip+5": [r([S(three)], actions="skip@3:5")],
        "skip-1-first": [r([S(three)], actions="skip@3:-1")],
        "skip-kind": [r([S(three)], actions="skip@3:1:x")],
        "skip-abort": [r([S(three)], actions="abort@3,skip@3:1")],
        "mark-start": [r([B(1), S(TEXT)])],
        "mark-seam": [r([S("Jó napot,"), B(2), S("hogy vagy", middle=8)])],
        "mark-silent": [r([B(1), S("   "), B(2)])],
        "mark-order": [r([B(1), S("Egy,"), B(2), S("kettő", middle=8), B(3), L("ab"), B(4), P(100), B(5),
                          S("három."), B(6)])],
        "mark-stop": [r(jaws((" ".join(THREE)).split()), actions="abort@3")],
        "pause": [r([S("Jó napot,"), P(1000), S("hogy vagy")])],
        "pause-sep": [r([S("Jó napot,")]), r([S("hogy vagy")])],
        "pause-first": [r([P(1000), S(TEXT)])],
        "pause-abort": [r([P(3000), S(TEXT)], actions="abort@5")],
    }
    for v in voices():
        out["jaws:" + v] = [r(jaws(JAWS), voice=v)]
        out["jaws-joined:" + v] = [r([S(" ".join(JAWS))], voice=v)]
    return out


def run(arch, brk, tmp):
    """Every process of procs(brk) on one width: {name: [result, ...]}."""
    todo = procs(brk)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        fut = {n: pool.submit(speak, arch, lines, tmp, "%s_%s" % (brk, n.replace(":", "_")))
               for n, lines in todo.items()}
        g = {n: f.result() for n, f in fut.items()}
        # the move back: asked for in the middle of the second sentence, which is known only once the three have
        # been spoken (the first sentence is the whole less the last two; the second ends where the third begins)
        whole, two, three = (len(body(g[n][0])) for n in ("three", "from-two", "from-three"))
        middle = ((whole - two) + (whole - three)) // 2
        g["skip-1"] = speak(arch, [req([S(" ".join(THREE))], actions="skip@%d:-1" % max(1, middle // SLICE), brk=brk)],
                            tmp, "%s_skip-1" % brk)
    return g


def _taken(r, whole):
    """The bytes of r that are the request's own start (what SAPI took before the skip): r's common head with the
    request spoken through."""
    n = 0
    m = min(len(r["pcm"]), len(whole))
    while n < m and r["pcm"][n] == whole[n]:
        n += 1
    return n - n % 2


def secs(n, rate=RATE):
    return "%.2f s" % (n / 2 / rate)


def checks(g):
    """{name: (ok, what was seen)} for one width's results."""
    out = {}

    def add(name, ok, what=""):
        out[name] = (bool(ok), what)

    whole = lambda name: g[name][0]["pcm"]                  # noqa: E731
    a = whole("plain")
    add("plain", g["plain"][0]["hr"] == 0 and rms(a) > 300 and a.endswith(PAD), secs(len(a)))
    # the writes
    for name, key in (("max", "writes-max"), ("zero", "writes-zero"), ("unsaid", "writes-unsaid")):
        r = g[name][0]
        add(key, r["hr"] == 0 and r["pcm"] == a, "the same audio, %d Write calls" % r["calls"] if r["pcm"] == a else
            "%s of %s arrived" % (secs(len(r["pcm"])), secs(len(a))))
    # rate, volume, pitch
    fast = whole("rate-site")
    add("rate-program", len(fast) < 0.9 * len(a), "%s against %s" % (secs(len(fast)), secs(len(a))))
    add("rate-fragment", whole("rate-frag") == fast, secs(len(whole("rate-frag"))))
    add("rate-both", whole("rate-both") == fast, secs(len(whole("rate-both"))))
    # SAPI's volume is a plain share of the voice's own loudness: 50 is half of every sample
    half, ratio = whole("vol-site"), rms(whole("vol-site")) / max(1.0, rms(a))
    add("volume-program", half == scaled(a, 50) and abs(ratio - 0.5) < 0.01, "%.3f of full" % ratio)
    add("volume-zero", whole("vol-0") == b"\0" * len(a), "%s, rms %.1f" % (secs(len(whole("vol-0"))), rms(whole("vol-0"))))
    add("volume-fragment", whole("vol-frag") == half and half != a)
    add("volume-both", whole("vol-both") == whole("vol-25") and whole("vol-25") != half,
        "%.3f of full" % (rms(whole("vol-both")) / max(1.0, rms(a))))
    sep = b"".join(body(x) for x in g["pitch-sep"]) + PAD
    add("pitch-seam", whole("pitch-mid") == sep, "%s against %s as three requests" % (secs(len(whole("pitch-mid"))), secs(len(sep))))
    # silence
    second = b"\0" * (RATE * 2)
    sep = body(g["pause-sep"][0]) + second + body(g["pause-sep"][1]) + PAD
    add("silence-between", whole("pause") == sep, "%s against %s (the two alone, a second between)" % (secs(len(whole("pause"))), secs(len(sep))))
    add("silence-first", whole("pause-first") == second + a, "%s against %s" % (secs(len(whole("pause-first"))), secs(len(second + a))))
    r = g["pause-abort"][0]
    add("silence-stop", r["hr"] == 0 and len(r["pcm"]) < RATE * 2 // 2, "%s written, stop at the fifth Write" % secs(len(r["pcm"])))
    # JAWS: one utterance on every voice
    for v, rate in voices().items():
        r, joined = g["jaws:" + v][0], g["jaws-joined:" + v][0]
        add("jaws-one:" + v, r["hr"] == 0 and rms(joined["pcm"]) > 100 and r["pcm"] == joined["pcm"],
            "%s against %s joined" % (secs(len(r["pcm"]), rate), secs(len(joined["pcm"]), rate)))
    r = g["jaws:" + PC][0]
    ev = r["events"]
    names = [str(k + 1) for k in range(len(JAWS))]
    add("jaws-order", [e[0] for e in ev] == names and all(x[2] <= y[2] for x, y in zip(ev, ev[1:]))
        and all(o <= len(body(r)) for _n, _w, o in ev), ", ".join("%s at %s" % (n, secs(o)) for n, _w, o in ev) or "none")
    # ... and each arrives AT its place: a program that takes a bookmark when its event comes (NVDA from 2025.1) is
    # told of a word when the audio before it has been written, not when the whole utterance has been
    late = [w - o for _n, w, o in ev]
    add("jaws-place", len(ev) == len(JAWS) and all(x == 0 for x in late) and len(set(o for _n, _w, o in ev)) == len(JAWS)
        and 0 < ev[0][2] and ev[-1][2] == len(body(r)),
        "late by %s; at %s" % (", ".join(secs(x) for x in late), ", ".join(secs(o) for _n, _w, o in ev)))
    # NVDA: text, then a bookmark
    r = g["nvda"][0]
    add("nvda-end", r["pcm"] == a and r["events"] == [("7", len(a) - len(PAD), len(a) - len(PAD))], str(r["events"]))
    # ... and white space around the bookmarks changes none of that: they are still the one before the audio and
    # the one at its end
    r, w = g["nvda-long"][0], g["nvda-long-space"][0]
    end = len(body(w))
    add("nvda-streamed", r["hr"] == 0 and len(r["events"]) == 1 and 0 <= r["first"] < 0.5 * max(1, r["ms"]) * 1000
        and w["hr"] == 0 and w["events"] == [("6", 0, 0), ("7", end, end)] and 0 <= w["first"] < 0.5 * max(1, w["ms"]) * 1000,
        "first audio after %.1f ms of %d ms for %s; with white space around the bookmarks after %.1f ms of %d ms, %s" % (
            r["first"] / 1000.0, r["ms"], secs(len(r["pcm"])), w["first"] / 1000.0, w["ms"], w["events"]))
    # spell
    sep = b"".join(body(x) for x in g["spell-sep"]) + PAD
    add("spell-each", whole("spell") == sep, "%s against %s character by character" % (secs(len(whole("spell"))), secs(len(sep))))
    add("spell-word", whole("spell") != whole("spell-word"),
        "%s spelled, %s as a word" % (secs(len(whole("spell"))), secs(len(whole("spell-word")))))
    # skip
    three = whole("three")
    for name, count, rest in (("skip+1", 1, "from-two"), ("skip0", 0, "three"), ("skip+2", 2, "from-three"),
                              ("skip-1", -1, "three")):
        r = g[name][0]
        taken = _taken(r, three)
        after = len(body(r)) - taken
        want = len(body(g[rest][0]))
        add(name, r["hr"] == 0 and r["skips"] == [count] and r["pcm"].endswith(PAD) and abs(after - want) <= 0.15 * want
            and rms(r["pcm"][taken:]) > 300,
            "answered %s; %s after the skip, %s alone" % (r["skips"], secs(after), secs(want)))
    for name, key, answer in (("skip+5", "skip-too-far", 2), ("skip-1-first", "skip-back-from-first", 0),
                              ("skip-kind", "skip-kind", 0)):
        r = g[name][0]
        add(key, r["hr"] == 0 and r["skips"] == [answer] and r["writes"] == 3 and not r["pcm"].endswith(PAD),
            "answered %s, %d writes" % (r["skips"], r["writes"]))
    r = g["skip-abort"][0]
    add("skip-stop", r["hr"] == 0 and r["skips"] == [] and r["writes"] == 3, "answered %s, %d writes" % (r["skips"], r["writes"]))
    # bookmarks
    r = g["mark-start"][0]
    add("mark-start", r["events"] == [("1", 0, 0)] and r["pcm"] == a, str(r["events"]))
    r = g["mark-seam"][0]
    ev = r["events"]
    add("mark-seam", len(ev) == 1 and ev[0][0] == "2" and 0 < ev[0][1] == ev[0][2] < len(body(r)), str(ev))
    r = g["mark-silent"][0]
    add("mark-silent", r["hr"] == 0 and r["pcm"] == b"" and r["events"] == [("1", 0, 0), ("2", 0, 0)], str(r["events"]))
    r = g["mark-order"][0]
    ev = r["events"]
    add("mark-order", [e[0] for e in ev] == ["1", "2", "3", "4", "5", "6"] and all(w == o for _n, w, o in ev)
        and all(x[2] <= y[2] for x, y in zip(ev, ev[1:])) and len(set(e[2] for e in ev)) == 6,
        ", ".join("%s at %s" % (n, secs(o)) for n, _w, o in ev) or "none")
    r = g["mark-stop"][0]
    ev = r["events"]
    add("mark-stop", r["hr"] == 0 and r["writes"] == 3 and len(ev) < 8 and all(o <= len(r["pcm"]) for _n, _w, o in ev),
        "%d of 8 bookmarks, %s written" % (len(ev), secs(len(r["pcm"]))))
    return out


@pytest.fixture(autouse=True)
def _stage():
    need_stage()


@pytest.mark.parametrize("arch", ARCHES)
def test_requests(arch, tmp_path):
    res = checks(run(arch, "-", tmp_path))
    wrong = ["%s: %s" % (n, what) for n, (ok, what) in res.items() if not ok]
    assert not wrong, "\n".join(wrong)
    assert len(res) >= 35


@pytest.mark.parametrize("brk", sorted(CONTROLS))
def test_a_control_fails_its_checks(brk, tmp_path):
    """The engine with one fault put back (BRAILAB_SAPI_TEST_BREAK): the checks that hold that feature must fail."""
    res = checks(run("x64", brk, tmp_path))
    held = [n for n in CONTROLS[brk] if res[n][0]]
    assert not held, "with %s these still pass: %s" % (brk, ", ".join(held))
