"""What the SAPI tests share: where the development stage is, a request written as a job line for
sapi_harness.exe, and one harness process run on a list of them.

The stage is build.ps1 -Dev's (build\\sapi-dev, with sapi_harness.exe in build\\sapi-tools\\<arch>); nothing is
registered, and the tests touch nothing outside a temporary folder -- but for the settings, which the engine reads
from the registry: every harness run is given a key of its own under HKEY_CURRENT_USER (TEST_KEYS; the development
engine reads the one BRAILAB_SAPI_SETTINGS_KEY names), which is taken away when the run is over.  So no test reads
or writes anybody's settings, and a test that says nothing about them speaks with none.  MIT.
"""
import array
import contextlib
import itertools
import os
import subprocess

import pytest

try:
    import winreg
except ImportError:                            # not Windows: there is no stage either, and every test skips
    winreg = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
STAGE = os.path.join(REPO, "build", "sapi-dev")
TOOLS = os.path.join(REPO, "build", "sapi-tools")
ARCHES = ("x64", "x86")
PAD_MS = 50               # the silence the engine ends a request with (brailab_sapi.cpp)
SLICE_MS = 40             # what it writes between two looks at SAPI's requests
PC, FURCSA, BRIGHT, TTS = "brailab:pc", "brailab:pc-furcsa", "brailab:pc-bright", "brailab:tts"
BRIGHT_FURCSA = "brailab:pc-bright-furcsa"
TEST_KEYS = "Software\\BraiLab SAPI tests"      # under HKEY_CURRENT_USER: a key a run, none left behind
NO_WINDOW = 0x08000000                         # CREATE_NO_WINDOW: a child with a console of its own shows nothing
_serial = itertools.count()


def _delete_tree(root, key):
    try:
        with winreg.OpenKey(root, key, 0, winreg.KEY_READ | winreg.KEY_WRITE) as h:
            while True:
                try:
                    _delete_tree(h, winreg.EnumKey(h, 0))
                except OSError:
                    break
        winreg.DeleteKey(root, key)
    except FileNotFoundError:
        pass


@contextlib.contextmanager
def settings_key():
    """A settings key of this test's own (its path under HKEY_CURRENT_USER), not yet made; taken away after, and
    TEST_KEYS with it once it holds no other run's."""
    key = "%s\\%d-%d" % (TEST_KEYS, os.getpid(), next(_serial))
    try:
        yield key
    finally:
        _delete_tree(winreg.HKEY_CURRENT_USER, key)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_KEYS)      # only when it is empty
        except OSError:
            pass


def keys_left():
    """The test keys still there (none, after a run)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEST_KEYS) as h:
            return [winreg.EnumKey(h, i) for i in range(winreg.QueryInfoKey(h)[0])]
    except FileNotFoundError:
        return []


def need_stage():
    """Skips the test when the development stage is not built."""
    for arch in ARCHES:
        for path in (os.path.join(STAGE, arch, "brailab_sapi.dll"), os.path.join(STAGE, arch, "talkhun.dll"),
                     os.path.join(TOOLS, arch, "sapi_harness.exe")):
            if not os.path.isfile(path):
                pytest.skip("build it first: powershell -File src\\platforms\\sapi\\build.ps1 -Dev (%s)" % path)


def voices():
    """{voice id: sample rate} of the stage's voices.txt, in its order."""
    out = {}
    with open(os.path.join(STAGE, "voices.txt"), encoding="utf-8") as f:
        for line in f.read().splitlines():
            if "\t" in line:
                out[line.split("\t")[0]] = int(line.split("\t")[4])
    return out


def pad(rate):
    return b"\0" * (rate * PAD_MS // 1000 * 2)


def S(text, rate=0, volume=100, middle=0):
    """A spoken fragment: its RateAdj, its Volume, its PitchAdj.MiddleAdj."""
    return "S:%d:%d:%d:%s" % (rate, volume, middle, text)


def L(text):
    """A <spell> fragment."""
    return "L:0:100:0:" + text


def B(name):
    """A bookmark."""
    return "B:%s" % name


def P(ms):
    """A <silence msec=ms/>."""
    return "P:%d" % ms


def req(frags, voice=PC, rate=0, volume=100, writes="all", actions="-", brk="-", settings="-", then="",
        keep=False):
    """One request: the program's rate and volume, how the site takes writes, what it asks for, the fragments.
    settings: what the settings key is given before the engine object is made, a comma list (sapi_harness.cpp:
    "Furcsa=1,Sound=2", "Sound=s:1", "Furcsa=x", "clear", "empty"); then: what it is given between GetOutputFormat
    and Speak; keep: the engine object of the request before is kept, and asked its format again."""
    before = ",".join(x for x in (settings if settings != "-" else "", "keep" if keep else "") if x)
    field = before + (";" + then if then else "")
    return "\t".join([voice, str(rate), str(volume), brk or "-", writes, actions, field or "-"] + list(frags))


def _run(arch, args, lines, tmp, name, prefix, key=None):
    job = os.path.join(tmp, "job_%s_%s.txt" % (arch, name))
    out = os.path.join(tmp, "%s_%s" % (arch, name))
    os.makedirs(out, exist_ok=True)
    with open(job, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    with contextlib.ExitStack() as stack:
        # the settings: the caller's key, or one of this run's own that nothing has written to
        key = key or stack.enter_context(settings_key())
        # a site that takes nothing, ever, fails a request after two minutes; a control that makes one gets half a
        # second
        r = subprocess.run([os.path.join(TOOLS, arch, "sapi_harness.exe")] + args + [job, out],
                           capture_output=True, text=True, timeout=300, creationflags=NO_WINDOW,
                           env=dict(os.environ, BRAILAB_SAPI_TEST_DEADLINE_MS="500", BRAILAB_SAPI_SETTINGS_KEY=key))
    got = []
    for ln in r.stdout.splitlines():
        if not ln.startswith(prefix + " "):
            continue
        f = dict(x.split("=", 1) for x in ln.split()[2:] if "=" in x)
        k = int(ln.split()[1])
        with open(os.path.join(out, "%s_%d.pcm" % (prefix, k)), "rb") as pcm:
            f["pcm"] = pcm.read()
        got.append(f)
    assert len(got) == len(lines), "the %s harness ran %d of %d lines of %s: %s" % (
        arch, len(got), len(lines), name, (r.stdout + r.stderr)[-800:])
    return got


def speak(arch, lines, tmp, name="speak", key=None, stage=STAGE):
    """One harness process speaking `lines` (req(...)) through the engine DLL, in order: a dict per request --
    hr, rate (the declared one), pcm, writes, calls, first (microseconds to the first Write), ms, events
    [(name, bytes written when it came, its offset)], skips [each CompleteSkip's count].
    key: the settings key the engine reads (settings_key()); without one, a key of this run's own."""
    got = _run(arch, ["speak", os.path.join(stage, arch, "brailab_sapi.dll")], lines, str(tmp), name, "case", key)
    out = []
    for f in got:
        events = [] if f["events"] == "-" else [
            (e.split("@")[0], int(e.split("@")[1].split("/")[0]), int(e.split("/")[1])) for e in f["events"].split(",")]
        out.append(dict(hr=int(f["hr"], 16), rate=int(f["rate"]), pcm=f["pcm"], writes=int(f["writes"]),
                        calls=int(f["calls"]), first=int(f["first"]), ms=int(f["ms"]), events=events,
                        skips=[] if f["skips"] == "-" else [int(x) for x in f["skips"].split(",")]))
    return out


def say(arch, texts, tmp, name="say", stage=STAGE):
    """The reference: blv_say itself, one process, in order, on any row of the table.  texts: (voice, settings,
    text) with settings None (the table's defaults: no settings handed over at all), (rate, pitch, volume) on the
    table's 0-100 scales, or those and (intonation, furcsa, bright) as blv_settings has them.
    A dict per text: ret, rate, pcm."""
    lines = []
    for voice, settings, text in texts:
        six = ("-", 0, 0, 1, 0, 0) if settings is None else tuple(settings) + (1, 0, 0)[len(settings) - 3:]
        lines.append("\t".join([voice] + [str(x) for x in six] + [text]))
    got = _run(arch, ["say", os.path.join(stage, arch), os.path.join(stage, "data")], lines, str(tmp), name, "ref")
    return [dict(ret=int(f["ret"]), rate=int(f["rate"]), pcm=f["pcm"]) for f in got]


def scaled(pcm, percent):
    """Samples at a percentage of themselves, each to the nearest, a half away from zero (bls_native.c's bls_scale,
    worked out here on its own)."""
    if percent >= 100:
        return pcm
    a = array.array("h", pcm)
    return array.array("h", [(abs(x) * percent + 50) // 100 * (1 if x >= 0 else -1) for x in a]).tobytes()


def rms(pcm):
    a = array.array("h", pcm[:len(pcm) - len(pcm) % 2])
    return (sum(x * x for x in a[::3]) / max(1, len(a[::3]))) ** 0.5


def body(r):
    """A request's audio without the engine's silence at its end."""
    tail = pad(r["rate"])
    return r["pcm"][:-len(tail)] if r["pcm"].endswith(tail) else r["pcm"]
