# -*- coding: utf-8 -*-
"""The voice in C gives the PCM of the pipeline it replaces.

`reference` is what the NVDA add-on did up to 3.2.2, in Python on Unicorn: clause by
clause, capture, transpose, render, then fades and scaling.  Sessions stay alive
across texts and settings, so any state the engine keeps has to agree too.

Needs what is not in the repository, so it skips without it: the program itself
(BRAILAB_ARCHIVE, else the repository's third_party/brailab), Unicorn, and the built library.
"""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import brailab_voice                                     # noqa: E402

ARCHIVE = os.environ.get('BRAILAB_ARCHIVE', os.path.join(os.path.dirname(os.path.dirname(HERE)), 'third_party', 'brailab'))
COM = os.path.join(ARCHIVE, 'TALKHUN0.COM')

pytestmark = pytest.mark.skipif(brailab_voice.load_library() is None or not os.path.exists(COM),
                                reason="needs talkhun.dll and TALKHUN0.COM")

ESC = "\x1b"
DELIMS = ".,;:?!"
TEXTS = ["Jó napot kívánok.", "BraiLab PC", "Mennyi az idő? Fél öt.", "szász, cica, fecske, és",
         "1234, 56.", "A", "I", "kérem", "Ez egy mondat; és ez egy másik: vége!", "...", " , ",
         "a,b,c", "Ez – mondta – „idézet”… tovább.", "Egy hosszabb mondat, amely több tagmondatból áll, és elég hosszú ahhoz, hogy "
         "egy blokknál is tovább tartson, mert sok szót kell kimondani benne egymás után.",
         "segítőszoftverek, élő, ÁRVÍZTŰRŐ TÜKÖRFÚRÓGÉP.",
         # everyday numbers stay under the clause budget of #19 and go to TALKHUN0 whole, as the reference does
         "A 2024-es bevétel 1500000 forint volt.", "Telefonszám 06 1 234 5678 vagy 06 30 123 4567.",
         # 181 characters and a year: split with a comma by the first budget (7 a digit, 200)
         "Az iskola igazgatója bejelentette hogy a tanév végén minden diák aki legalább négy "
         "tantárgyból jeles eredményt ér el különleges oklevelet kap a ballagási ünnepségen 2024 júniusában."]
HUNGARIAN = "áéíóöőúüűÁÉÍÓÖŐÚÜŰ"
SETTINGS = [dict(),
            dict(pitch=2.0 ** 0.25, time_scale=0.625, gain=0.7),
            dict(pitch=2.0 ** -0.5, time_scale=0.35, gain=1.25),
            dict(furcsa=True),
            dict(furcsa=True, pitch=1.3, time_scale=0.9),
            dict(intonation=False),
            dict(intonation=False, pitch=0.8, furcsa=True, time_scale=0.5)]


def clauses(text):
    out, start = [], 0
    for i, ch in enumerate(text):
        if ch in DELIMS:
            out.append(text[start:i + 1])
            start = i + 1
    if start < len(text):
        out.append(text[start:])
    return [c for c in out if c.strip()]


def to_pcm(x, gain, fade_in, fade_out):
    if fade_in or fade_out:
        x = x.copy()
        nf = min(40, len(x) // 2)
        if nf > 1:
            w = np.sin(np.linspace(0.0, np.pi / 2.0, nf)) ** 2
            if fade_in:
                x[:nf] *= w
            if fade_out:
                x[-nf:] *= w[::-1]
    return np.clip(x * (20000.0 * gain), -32767, 32767).astype("<i2").tobytes()


def reference(engine, chip_synth, text, pitch=1.0, time_scale=1.0, furcsa=False, intonation=True,
              gain=1.0):
    blocks = []
    for clause in clauses(text):
        c = clause + " " if len(clause) == 1 else clause
        engine.feed(ESC + ("F1" if furcsa else "F0"))
        seq = chip_synth.transpose_seq(engine.capture(c), pitch)
        blocks += list(chip_synth.render_chip_stream(seq, time_scale=time_scale,
                                                     flat_pitch=not intonation))
    return [to_pcm(b, gain, i == 0, i == len(blocks) - 1) for i, b in enumerate(blocks)]


@pytest.fixture(scope="module")
def old():
    """The Python pipeline, forced onto the reference core."""
    talkhun = pytest.importorskip("talkhun")
    saved = os.environ.get("PCF8200_BACKEND")
    os.environ["PCF8200_BACKEND"] = "python"
    import chip_synth
    yield talkhun.load(COM), chip_synth
    if saved is None:
        del os.environ["PCF8200_BACKEND"]
    else:
        os.environ["PCF8200_BACKEND"] = saved


@pytest.fixture(scope="module")
def voice():
    with open(COM, 'rb') as f:
        v = brailab_voice.Voice(f.read())
    yield v
    v.close()


@pytest.mark.parametrize("settings", SETTINGS, ids=str)
def test_the_same_pcm_as_the_python_pipeline(old, voice, settings):
    engine, chip_synth = old
    for text in TEXTS:
        want = reference(engine, chip_synth, text, **settings)
        got = list(voice.stream(text, **settings))
        assert [len(b) for b in got] == [len(b) for b in want], text
        assert got == want, text


def test_the_engine_reads_cwi2():
    """TALKHUN0 is from 1991: o and u double acute sit where CP437 has o and u circumflex."""
    assert brailab_voice.encode("őűŐŰ") == b"\x93\x96\x93\x96"
    assert brailab_voice.encode("áíóúÁÍÓÚ") == b"\xa0\xa1\xa2\xa3" * 2
    assert brailab_voice.encode("éöüÉÖÜ") == b"\x82\x94\x81\x90\x99\x9a"
    assert brailab_voice.encode("–") == b"\x1a"


@pytest.mark.parametrize("letter", HUNGARIAN)
def test_every_hungarian_letter_is_spoken_not_spelled(voice, letter):
    """A byte the engine doesn't know, it spells out as a code ("kód 8b"): four times as long as a vowel.

    Fed CP852, that is what o and u double acute and five capitals did, from 3.0 to 4.0.0."""
    plain = len(b"".join(voice.stream("aa.")))
    got = len(b"".join(voice.stream("a" + letter + "a.")))
    assert got < 2.5 * plain, (letter, got, plain)


def test_an_utterance_can_be_dropped_halfway(voice):
    first = list(voice.stream("Jó napot kívánok."))
    voice.begin("Egy hosszabb mondat, amely több tagmondatból áll, és elég hosszú.")
    assert voice.read()
    assert list(voice.stream("Jó napot kívánok.")) == first


def test_nothing_to_say(voice):
    assert list(voice.stream("")) == []
    assert list(voice.stream("  \n ")) == []


def test_a_setting_out_of_range_is_refused(voice):
    with pytest.raises(ValueError):
        voice.begin("a", time_scale=3.0)
    with pytest.raises(ValueError):
        voice.begin("a", pitch=0.0)


def test_a_wrong_program_is_refused():
    with pytest.raises(RuntimeError):
        brailab_voice.Voice(b"\xc3")


# ---- the 2026-11-21 audit (#19, #20, #21) ----

def pcm_len(voice, text, **settings):
    return sum(len(b) for b in voice.stream(text, **settings))


def test_a_clause_with_many_numbers_keeps_its_end(voice):
    """#19: TALKHUN0 spells a clause with numbers into about 255 bytes and drops the rest: "alma 1990" nine times
    and "vege" lost the "vege"."""
    for k in (9, 12, 20):
        body = " ".join(["alma 1990"] * k)
        assert pcm_len(voice, body + " vége.") > pcm_len(voice, body + "."), k
    rows = " ".join(["1234567890"] * 8)
    assert pcm_len(voice, rows + " alma.") > pcm_len(voice, rows + ".")
    # nines spell out longest, almost 10 bytes a digit; a cost of 8 lost these ends
    for num, k in (("999999999", 3), ("9999999", 4), ("99999999", 4)):
        body = " ".join([num] * k)
        assert pcm_len(voice, body + " vége.") > pcm_len(voice, body + "."), (num, k)


def test_a_long_clause_starts_quickly(voice):
    """#20: a clause was captured whole before its first sample: 4 s for 16 KB with no punctuation."""
    import time
    text = " ".join(["szó"] * 4000)
    t0 = time.perf_counter()
    voice.begin(text)
    first = voice.read()
    took = time.perf_counter() - t0
    assert first and took < 0.5, took


def test_an_escape_in_the_text_does_not_change_later_speech(voice):
    """#21: ESC P in the text reached TALKHUN0's own parser and changed every later utterance's pitch."""
    before = b"".join(voice.stream("Jó napot kívánok."))
    for text in ("\x1bP1 alma.", "alma\x1bP.", "\x1bR1 körte.", "\x1b[31mHiba\x1b[0m."):
        b"".join(voice.stream(text))
        assert b"".join(voice.stream("Jó napot kívánok.")) == before, repr(text)
    assert pcm_len(voice, "alma\x1bP.") > 0, "the text around an escape is spoken"


# ---- the regression review of the same day ----

def test_a_lone_closing_mark_is_not_spoken(voice):
    """A clause cut just before its mark left "." (or "?") as a piece of its own, which TALKHUN0 said: 0.9 s."""
    rate = brailab_voice.RATE
    for mark in ".?":
        long = "alma " * 80 + mark
        trimmed = "alma " * 79 + "alma" + mark
        assert abs(pcm_len(voice, long) - pcm_len(voice, trimmed)) < 0.15 * rate * 2, mark


def test_a_long_run_of_blanks_is_not_a_spoken_comma(voice):
    """More than 400 blanks (200 with digits) became a piece of its own, trimmed to " " and given a comma."""
    rate = brailab_voice.RATE
    assert abs(pcm_len(voice, " " * 450 + "alma.") - pcm_len(voice, "alma.")) < 0.15 * rate * 2
    assert abs(pcm_len(voice, "1 " + " " * 250 + "alma.") - pcm_len(voice, "1 alma.")) < 0.15 * rate * 2


# ---- the bright voice ---------------------------------------------------------
#
# The BraiLab PC voice was matched to the real box by ear, in a blind test, and stays as it is: the
# tests above hold it to the older pipeline, byte for byte.  The bright voice is that voice at 48 kHz
# with a new band above 5 kHz (pcf8200/bright.py), and below the crossover it has to BE that voice.

BRIGHT_TEXTS = ["Szép csendes szombat este volt.",
                "A sás között friss szél susogott, és hat kacsa úszott a vízen.",
                "Ez egy mondat; és ez egy másik: vége!",
                "Zsuzsa csütörtökön friss zsemlét és sajtot vásárolt a piacon."]
BRIGHT_SETTINGS = [dict(time_scale=0.625), dict(time_scale=0.35, pitch=2.0 ** 0.5, gain=1.25),
                   dict(time_scale=0.9, pitch=2.0 ** -0.5), dict(time_scale=0.625, furcsa=True),
                   dict(time_scale=0.5, intonation=False)]


def _samples(voice, text, **settings):
    reads = [np.frombuffer(b, '<i2') for b in voice.stream(text, **settings)]
    return (np.concatenate(reads) if reads else np.zeros(0, '<i2')).astype(float), [len(r) for r in reads]


def _upsampled(pcm):
    """The 10 kHz voice between its samples at 48 kHz, with nothing added, and not by the stage's own
    filter: the spectrum with zeros put above it."""
    n = -(-len(pcm) // 5) * 5
    spectrum = np.fft.rfft(pcm, n)
    wide = np.zeros(n * 24 // 5 // 2 + 1, complex)
    wide[:len(spectrum)] = spectrum
    return np.fft.irfft(wide, n * 24 // 5)[:(24 * len(pcm) + 4) // 5] * 4.8


def _below(x, hz, rate=48000):
    spectrum = np.fft.rfft(x)
    spectrum[np.fft.rfftfreq(len(x), 1.0 / rate) >= hz] = 0.0
    return np.fft.irfft(spectrum, len(x))


def _db(x):
    return 10 * np.log10(np.mean(np.square(x)) + 1e-300)


@pytest.fixture(scope="module")
def voice():
    with open(COM, 'rb') as f:
        v = brailab_voice.Voice(f.read())
    yield v
    v.close()


@pytest.mark.parametrize("settings", BRIGHT_SETTINGS, ids=str)
def test_the_bright_voice_is_the_voice_below_the_crossover(voice, settings):
    """Below 4 kHz the bright voice differs from the BraiLab PC voice by 70 dB less than the voice
    itself (two roundings to 16 bits are part of that), and it does have a band above."""
    for text in BRIGHT_TEXTS:
        classic, _ = _samples(voice, text, **settings)
        assert voice.rate == 10000
        bright_pcm, _ = _samples(voice, text, bright=True, **settings)
        assert voice.rate == 48000
        same = _upsampled(classic)
        assert len(bright_pcm) == len(same) == (24 * len(classic) + 4) // 5
        assert _db(_below(bright_pcm - same, 4000.0)) < _db(_below(same, 4000.0)) - 70, text
        above = bright_pcm - _below(bright_pcm, 5250.0)
        assert _db(bright_pcm) - 45 < _db(above) < _db(bright_pcm) - 20, text


def test_the_bright_voice_leaves_the_voice_alone(voice):
    """An engine that has spoken brightly gives the BraiLab PC voice as one that never has."""
    with open(COM, 'rb') as f:
        fresh = brailab_voice.Voice(f.read())
    try:
        for text in TEXTS[:8]:
            list(voice.stream(text, bright=True, time_scale=0.625))
            assert b"".join(voice.stream(text, time_scale=0.625)) == b"".join(fresh.stream(text, time_scale=0.625))
            assert voice.rate == fresh.rate == 10000
    finally:
        fresh.close()


@pytest.mark.parametrize("text", ["a", "A", "sz", "5", "igen", "...", " , ", "", "a,b,c"])
def test_a_short_bright_utterance_is_whole(voice, text):
    """The stage looks 60 ms ahead: a letter, shorter than that, still comes out at its full length."""
    for time_scale in (0.35, 0.625, 1.0):
        classic, _ = _samples(voice, text, time_scale=time_scale)
        bright_pcm, reads = _samples(voice, text, bright=True, time_scale=time_scale)
        assert len(bright_pcm) == (24 * len(classic) + 4) // 5
        assert all(0 < r <= brailab_voice.BRIGHT_BLOCK for r in reads)
        if len(classic):
            assert np.abs(bright_pcm).max() > 0.5 * np.abs(classic).max()


def test_an_abandoned_bright_utterance_leaves_nothing_behind(voice):
    """begin drops an unfinished utterance, and what the stage held of it."""
    text = BRIGHT_TEXTS[1]
    whole = b"".join(voice.stream(text, bright=True, time_scale=0.625))
    voice.begin(BRIGHT_TEXTS[3], bright=True, time_scale=0.625)
    voice.read()
    assert b"".join(voice.stream(text, bright=True, time_scale=0.625)) == whole


def test_the_bright_voice_is_silent_where_the_voice_is(voice):
    """Each clause is rendered from a fresh core and the stage runs on through them.  Wherever the
    BraiLab PC voice is digital silence for 5 ms, between clauses and between sentences, the bright
    voice is 54 dB or more under the voice's peak (in a gap of 10 ms the new band is still dying
    away), and 30 ms into a silence it is gone, to two steps of the 16 bits: no click at a join,
    nothing left ringing."""
    deep = 0
    for text in ("Egy. Kettő. Három, négy, öt; hat!", "Jó napot! Mennyi az idő? Fél öt.", BRIGHT_TEXTS[1]):
        classic, _ = _samples(voice, text, time_scale=0.625)
        bright_pcm, _ = _samples(voice, text, bright=True, time_scale=0.625)
        steps = len(classic) // 50
        silent = np.abs(classic[:steps * 50]).reshape(-1, 50).max(axis=1) == 0
        loudest = np.abs(bright_pcm[:steps * 240]).reshape(-1, 240).max(axis=1)
        assert silent.sum() >= 4, "the text must have gaps"
        assert loudest[silent].max() <= np.abs(classic).max() / 500.0, text
        run = np.zeros(steps, int)                      # how long the silence has lasted at each step
        for i in range(steps):
            run[i] = (run[i - 1] + 1 if i else 1) if silent[i] else 0
        if (run > 6).any():
            deep += int((run > 6).sum())
            assert loudest[run > 6].max() <= 2, text
    assert deep >= 10, "one of the texts must have a silence longer than 30 ms"


def _envelope(x, lo, hi, rate=48000):
    """The power envelope of x between lo and hi hertz (the analytic signal, by its spectrum)."""
    spectrum = np.fft.fft(x)
    f = np.abs(np.fft.fftfreq(len(x), 1.0 / rate))
    spectrum[(f < lo) | (f >= hi)] = 0.0
    spectrum[len(x) // 2 + 1:] = 0.0
    return np.abs(np.fft.ifft(2.0 * spectrum)) ** 2


def test_the_new_band_pulses_on_the_voice_in_every_clause(voice):
    """The harmonics and the breath pulse once a cycle of the voice, and belong on its own pulses.  Each
    clause comes from a fresh core, which starts its cycle afresh: the stage is told where the voice stands
    (it once counted for itself, and after the first clause was a tenth of a cycle out, which was heard as a
    buzz over the vowels).  For every 30 ms of clean vowel: the lag of the new band's envelope behind the
    voice's own in 3 to 4.7 kHz, as a part of the cycle.  In each clause it has to be near nothing."""
    for text in ("Jó reggelt kívánok! A fényes hang most már a motorból szól.",
                 "Zsuzsa hat friss zsemlét és egy csésze teát kért, aztán sietve hazament."):
        classic, _ = _samples(voice, text, time_scale=0.625)
        bright_pcm, _ = _samples(voice, text, bright=True, time_scale=0.625)
        same = _upsampled(classic)
        ev, ea = _envelope(same, 3000.0, 4700.0), _envelope(bright_pcm - same, 5250.0, 24000.0)
        win = 1440
        loud = np.sqrt(np.convolve(same ** 2, np.ones(win) / win, 'same'))
        silent = np.abs(classic[:len(classic) // 50 * 50]).reshape(-1, 50).max(axis=1) == 0
        gap = int(np.flatnonzero(silent)[len(np.flatnonzero(silent)) // 2]) * 240       # between the clauses
        halves = ([], [])
        for a in range(0, len(ev) - win, win):
            x, y = ev[a:a + win] - ev[a:a + win].mean(), ea[a:a + win] - ea[a:a + win].mean()
            if loud[a + win // 2] < 0.15 * loud.max() or ea[a:a + win].mean() < 0.05 * ea.mean():
                continue
            ac = np.correlate(x, x, 'full')[win - 1:]
            period = 300 + int(np.argmax(ac[300:872]))          # 160 down to 55 Hz
            if ac[period] < 0.4 * ac[0]:
                continue                                        # not a clean vowel
            lags = np.arange(-win + 1, win)
            sel = (lags >= -(period // 2)) & (lags < period - period // 2)
            lag = lags[sel][np.argmax(np.correlate(y, x, 'full')[sel])]
            halves[a > gap].append(lag / period)
        for part in halves:
            assert len(part) >= 5, "each clause must have vowels to measure"
            assert abs(float(np.median(part))) < 0.05, (text, np.round(part, 2))

