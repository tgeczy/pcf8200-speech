"""The voice table (src/voices/csrc/brailab_voices.c) held to the voice it wraps: what it says with a row is,
sample for sample, what brailab_voice says with the same settings mapped as the NVDA driver maps them.

The table is in talkhun.dll / libtalkhun.so (src/talkhun_emu/csrc/build_native.py builds it)."""
import ctypes
import os
import platform
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(SRC)
BIN = os.path.join(SRC, "talkhun_emu", "_bin")
TALKHUN = os.path.join(ROOT, "third_party", "brailab", "TALKHUN0.COM")
TEXT = "Jó napot kívánok! Ez a BraiLab PC hangja, ősz, tűz, friss szél."


def library():
    if os.name == "nt":
        path = os.path.join(BIN, "x64" if sys.maxsize > 2 ** 32 else "x86", "talkhun.dll")
    else:
        path = os.path.join(BIN, "linux-" + platform.machine(), "libtalkhun.so")
    if not os.path.exists(path):
        pytest.skip("build it first: python src/talkhun_emu/csrc/build_native.py")
    return ctypes.CDLL(path)


class Info(ctypes.Structure):
    _fields_ = [("id", ctypes.c_char_p), ("name", ctypes.c_char_p), ("name_hu", ctypes.c_char_p),
                ("lang", ctypes.c_char_p), ("engine", ctypes.c_int), ("furcsa", ctypes.c_int),
                ("bright", ctypes.c_int)]


class Settings(ctypes.Structure):
    _fields_ = [("rate", ctypes.c_int), ("pitch", ctypes.c_int), ("volume", ctypes.c_int),
                ("intonation", ctypes.c_int), ("furcsa", ctypes.c_int), ("bright", ctypes.c_int)]


class Source(ctypes.Structure):
    _fields_ = [("talkhun", ctypes.c_char_p), ("talkhun_len", ctypes.c_int), ("plugin", ctypes.c_char_p),
                ("plugin_dir", ctypes.c_char_p), ("data_dir", ctypes.c_char_p)]


SINK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int16), ctypes.c_int)
REACHED = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int)


@pytest.fixture(scope="module")
def lib():
    lib = library()
    lib.blv_voice_info.restype = ctypes.POINTER(Info)
    lib.blv_open.restype = ctypes.c_void_p
    lib.blv_open.argtypes = [ctypes.POINTER(Source)]
    lib.blv_close.argtypes = [ctypes.c_void_p]
    lib.blv_available.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.blv_why.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.blv_why.restype = ctypes.c_char_p
    lib.blv_sample_rate.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Settings)]
    lib.blv_say.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Settings), ctypes.c_char_p, SINK,
                            ctypes.c_void_p]
    lib.blv_find.argtypes = [ctypes.c_char_p]
    lib.blv_say_marked.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Settings), ctypes.c_char_p,
                                   ctypes.POINTER(ctypes.c_int), ctypes.c_int, SINK, REACHED, ctypes.c_void_p]
    for name in ("blv_time_scale", "blv_pitch_factor", "blv_gain"):
        getattr(lib, name).restype = ctypes.c_double
        getattr(lib, name).argtypes = [ctypes.c_int]
    lib.brailab_voice_create.restype = ctypes.c_void_p
    lib.brailab_voice_create.argtypes = [ctypes.c_char_p, ctypes.c_int]
    lib.brailab_voice_destroy.argtypes = [ctypes.c_void_p]
    lib.brailab_voice_begin.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_double,
                                        ctypes.c_double, ctypes.c_int, ctypes.c_int, ctypes.c_double]
    lib.brailab_voice_bright.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.brailab_voice_read.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int16), ctypes.c_int]
    lib.brailab_to_cwi2.argtypes = [ctypes.c_char_p]
    return lib


@pytest.fixture(scope="module")
def image():
    if not os.path.exists(TALKHUN):
        pytest.skip("no TALKHUN0.COM")
    return open(TALKHUN, "rb").read()


@pytest.fixture(scope="module")
def bank(lib, image):
    src = Source(image, len(image), None, None, None)
    k = lib.blv_open(ctypes.byref(src))
    assert k
    yield k
    lib.blv_close(k)


def say(lib, bank, i, settings=None, text=TEXT, stop_after=None):
    got = []

    def sink(user, pcm, n):
        got.append(bytes(ctypes.cast(pcm, ctypes.POINTER(ctypes.c_int16 * n)).contents))
        return 1 if stop_after is not None and len(got) >= stop_after else 0
    ret = lib.blv_say(bank, i, ctypes.byref(settings) if settings else None, text.encode("utf-8"), SINK(sink), None)
    return ret, b"".join(got)


def direct(lib, image, rate=50, pitch=50, volume=90, intonation=1, furcsa=0, bright=0, text=TEXT):
    """brailab_voice itself, with the sliders mapped as the table says they are."""
    v = lib.brailab_voice_create(image, len(image))
    buf = ctypes.create_string_buffer(text.encode("utf-8"))
    n = lib.brailab_to_cwi2(buf)
    assert lib.brailab_voice_bright(v, bright) == 0
    assert lib.brailab_voice_begin(v, buf.raw[:n], n, lib.blv_pitch_factor(pitch), lib.blv_time_scale(rate), furcsa,
                                   intonation, lib.blv_gain(volume)) == 0
    pcm = (ctypes.c_int16 * 22320)()
    out = []
    while True:
        k = lib.brailab_voice_read(v, pcm, 22320 if bright else 4000)
        if k <= 0:
            break
        out.append(bytes(pcm)[:2 * k])
    lib.brailab_voice_destroy(v)
    return b"".join(out)


def test_the_rows(lib):
    ids = [lib.blv_voice_info(i).contents.id.decode() for i in range(lib.blv_count())]
    assert ids == ["brailab:pc", "brailab:pc-furcsa", "brailab:pc-bright", "brailab:pc-bright-furcsa", "brailab:tts"]
    assert not lib.blv_voice_info(len(ids)) and not lib.blv_voice_info(-1)
    assert lib.blv_find(b"brailab:tts") == 4 and lib.blv_find(b"brailab:nothing") == -1
    tts = lib.blv_voice_info(4).contents
    assert tts.name == b"BraiLab (software reconstruction)"
    assert tts.name_hu.decode("utf-8") == "BraiLab (szoftveres rekonstrukció)"
    assert (tts.furcsa, tts.bright, tts.engine) == (0, 0, 1)
    assert lib.blv_voice_info(0).contents.name_hu.decode("utf-8") == "BraiLab PC (PCF8200 emuláció)"
    assert all(lib.blv_voice_info(i).contents.lang == b"hu" for i in range(5))


def test_plain_voices_and_their_forms(lib):
    """What a front end that lists only the plain voices goes by, instead of reading it out of an id."""
    n = lib.blv_count()
    assert [lib.blv_plain(i) for i in range(n)] == [0, 0, 0, 0, 4]
    assert lib.blv_plain(-1) == -1 and lib.blv_plain(n) == -1
    for i in range(n):
        p = lib.blv_plain(i)
        plain, row = lib.blv_voice_info(p).contents, lib.blv_voice_info(i).contents
        # a form's plain voice is a plain voice, of the same engine, and carries neither furcsa nor bright
        assert lib.blv_plain(p) == p and plain.engine == row.engine and (plain.furcsa, plain.bright) == (0, 0)
    takes = [(lib.blv_takes_furcsa(i), lib.blv_takes_bright(i), lib.blv_takes_intonation(i)) for i in range(n)]
    assert takes == [(1, 1, 1), (0, 1, 1), (1, 1, 1), (0, 1, 1), (0, 0, 0)]
    for outside in (-1, n, 99):
        assert (lib.blv_takes_furcsa(outside), lib.blv_takes_bright(outside), lib.blv_takes_intonation(outside)) \
            == (0, 0, 0)


def test_what_a_row_takes_is_what_changes_its_samples(lib, bank):
    """The answers held to the voice: a row takes a setting exactly when some value of it changes what it says."""
    for i in range(4):
        own = say(lib, bank, i)[1]
        furcsa = say(lib, bank, i, Settings(50, 50, 90, 1, 1, 0))[1] != own
        bright = any(say(lib, bank, i, Settings(50, 50, 90, 1, 0, b))[1] != own for b in (1, 2))
        intonation = say(lib, bank, i, Settings(50, 50, 90, 0, 0, 0))[1] != own
        assert (int(furcsa), int(bright), int(intonation)) == \
            (lib.blv_takes_furcsa(i), lib.blv_takes_bright(i), lib.blv_takes_intonation(i)), "row %d" % i


def test_a_plain_voice_with_the_settings_is_its_form(lib, bank):
    """Every form is its plain voice with the row's furcsa and bright as settings: the rate and every sample."""
    for i in range(4):
        row = lib.blv_voice_info(i).contents
        s = Settings(50, 50, 90, 1, row.furcsa, row.bright)
        p = lib.blv_plain(i)
        assert lib.blv_sample_rate(bank, p, ctypes.byref(s)) == lib.blv_sample_rate(bank, i, None)
        assert say(lib, bank, p, s)[1] == say(lib, bank, i)[1], "row %d" % i


def test_what_the_sliders_mean(lib):
    """The NVDA driver's _timeScale, _pitchFactor and gain, and the Linux module's tempo and pitch for the plug-in."""
    assert lib.blv_time_scale(0) == pytest.approx(0.9) and lib.blv_time_scale(100) == pytest.approx(0.35)
    assert lib.blv_time_scale(50) == pytest.approx(0.9 - 0.55 * 0.5) and lib.blv_time_scale(400) == lib.blv_time_scale(100)
    assert lib.blv_pitch_factor(50) == 1.0 and lib.blv_pitch_factor(100) == pytest.approx(2 ** 0.5)
    assert lib.blv_gain(75) == 1.0 and lib.blv_gain(0) == 0.25
    assert [lib.blv_plugin_tempo(r) for r in (0, 44, 50, 100)] == [0, 4, 4, 9]
    assert [lib.blv_plugin_pitch(p) for p in (0, 25, 26, 50, 74, 75, 100)] == [-1, -1, 0, 0, 0, 1, 1]


def test_defaults_are_the_nvda_drivers(lib):
    s = Settings()
    lib.blv_defaults(ctypes.byref(s))
    assert (s.rate, s.pitch, s.volume, s.intonation, s.furcsa, s.bright) == (50, 50, 90, 1, 0, 0)


def test_the_emulated_rows_are_the_voice_itself(lib, bank, image):
    for i, (furcsa, bright) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        assert lib.blv_available(bank, i) and lib.blv_why(bank, i) == b""
        assert lib.blv_sample_rate(bank, i, None) == (48000 if bright else 10000)
        ret, pcm = say(lib, bank, i)
        assert ret == 0 and len(pcm) > 20000
        assert pcm == direct(lib, image, furcsa=furcsa, bright=bright), "row %d" % i


def test_settings_reach_the_voice(lib, bank, image):
    s = Settings(80, 30, 60, 0, 0, 0)
    ret, pcm = say(lib, bank, 0, s)
    assert ret == 0 and pcm == direct(lib, image, rate=80, pitch=30, volume=60, intonation=0)
    # furcsa and bright as settings on the plain row are the rows that carry them
    assert say(lib, bank, 0, Settings(50, 50, 90, 1, 1, 0))[1] == say(lib, bank, 1)[1]
    assert say(lib, bank, 0, Settings(50, 50, 90, 1, 0, 1))[1] == say(lib, bank, 2)[1]
    # the experimental mirror images: a setting only
    images = Settings(50, 50, 90, 1, 0, 2)
    assert lib.blv_sample_rate(bank, 0, ctypes.byref(images)) == 48000
    assert say(lib, bank, 0, images)[1] == direct(lib, image, bright=2)
    assert say(lib, bank, 2, images)[1] != say(lib, bank, 2)[1]


def test_a_stop_and_then_a_clean_start(lib, bank, image):
    ret, part = say(lib, bank, 0, stop_after=1)
    assert ret == 1 and 0 < len(part) < len(direct(lib, image))
    ret, pcm = say(lib, bank, 0)
    assert ret == 0 and pcm == direct(lib, image)


def test_nothing_to_say(lib, bank):
    assert say(lib, bank, 0, text="") == (0, b"")


def test_the_reconstruction_without_its_plug_in(lib, bank):
    assert not lib.blv_available(bank, 4)
    assert lib.blv_why(bank, 4) == b"this build has no plug-in for it"
    assert lib.blv_sample_rate(bank, 4, None) == 0
    assert say(lib, bank, 4) == (-1, b"")
    assert say(lib, bank, 99) == (-1, b"")


def test_no_program_no_emulated_voice(lib):
    src = Source(None, 0, None, None, None)
    k = lib.blv_open(ctypes.byref(src))
    assert k and not lib.blv_available(k, 0) and lib.blv_why(k, 0) == b"TALKHUN0.COM is not here"
    lib.blv_close(k)
    junk = b"\x00" * 100
    src = Source(junk, len(junk), None, None, None)
    k = lib.blv_open(ctypes.byref(src))
    assert k and not lib.blv_available(k, 0) and lib.blv_why(k, 0) == b"TALKHUN0.COM did not install"
    lib.blv_close(k)


def test_a_plug_in_that_is_not_there(lib, image, tmp_path):
    src = Source(image, len(image), os.path.join(str(tmp_path), "nothing.dll").encode(), None, str(tmp_path).encode())
    k = lib.blv_open(ctypes.byref(src))
    assert k and lib.blv_available(k, 0) and not lib.blv_available(k, 4)
    assert lib.blv_why(k, 4) not in (b"", b"this build has no plug-in for it")
    lib.blv_close(k)


def say_marked(lib, bank, i, text, marks, stop_at_samples=None):
    """(the say's answer, the PCM, [(mark, samples heard before it)], the polls with no samples)"""
    got, events, polls = [], [], [0]

    def sink(user, pcm, n):
        if n == 0:
            polls[0] += 1
            return 0
        got.append(bytes(ctypes.cast(pcm, ctypes.POINTER(ctypes.c_int16 * n)).contents))
        return 1 if stop_at_samples is not None and sum(map(len, got)) // 2 >= stop_at_samples else 0

    def reached(user, mark):
        events.append((mark, sum(map(len, got)) // 2))
    arr = (ctypes.c_int * len(marks))(*marks)
    ret = lib.blv_say_marked(bank, i, None, text.encode("utf-8"), arr, len(marks), SINK(sink), REACHED(reached), None)
    return ret, b"".join(got), events, polls[0]


def test_marks_leave_the_utterance_whole(lib, bank, image):
    """One utterance, so the intonation is the text's own: the audio with marks is the audio without."""
    raw = TEXT.encode("utf-8")
    marks = [0, raw.index(b"Ez"), raw.index(b"friss"), len(raw), len(raw) + 50]
    ret, pcm, events, polls = say_marked(lib, bank, 0, TEXT, marks)
    whole = direct(lib, image)
    assert ret == 0 and pcm == whole and polls > 0
    total = len(whole) // 2
    assert [m for m, _ in events] == [0, 1, 2, 3, 4]
    # at the start before any audio, at the end after all of it, between: the text's share of the samples
    assert events[0][1] == 0 and events[3][1] == total and events[4][1] == total
    for mark in (1, 2):
        assert events[mark][1] == int(total * marks[mark] / len(raw))
    assert events[1][1] < events[2][1]


def test_no_marks_is_the_plain_say(lib, bank, image):
    ret, pcm, events, polls = say_marked(lib, bank, 0, TEXT, [])
    assert (ret, events, polls) == (0, [], 0) and pcm == direct(lib, image)


def test_a_stop_reports_no_mark_beyond_it(lib, bank):
    raw = TEXT.encode("utf-8")
    ret, pcm, events, _ = say_marked(lib, bank, 0, TEXT, [0, raw.index(b"Ez"), len(raw)], stop_at_samples=3000)
    assert ret == 1 and [m for m, _ in events] == [0]
    # and the next one starts clean
    ret, pcm, events, _ = say_marked(lib, bank, 0, TEXT, [len(raw)])
    assert ret == 0 and [m for m, _ in events] == [0]


def test_a_text_with_no_sound_gives_its_marks(lib, bank):
    ret, pcm, events, _ = say_marked(lib, bank, 0, " ", [0, 1])
    assert ret == 0 and pcm == b"" and events == [(0, 0), (1, 0)]
