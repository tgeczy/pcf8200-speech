# -*- coding: utf-8 -*-
"""The bright stage: what it may and may not do to the voice, and the C held to the reference.

The voice below the crossover was matched to the real box by ear, in a blind test.  So the first
thing held here is that the stage adds nothing down there, whatever goes in.

The C makes the reference's sums in the reference's order, a block at a time.  With no hiss the
two are equal to the last bit; with hiss the lean goes through log10, which comes from a different
library on each side, so there the audio is held within float noise and the 16-bit PCM to equal.
The C tests are skipped if the library hasn't been built (python csrc/build_native.py).
"""
import importlib.util
import os
import random
import subprocess
import sys

import numpy as np
import pytest

from pcf8200 import bright
from pcf8200 import bright_tables as T
from pcf8200 import pcf8200_core as core
from pcf8200 import pcf8200_native as native

needs_c = pytest.mark.skipif(native.load() is None, reason="native library not built")
CSRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "csrc")
AUDIO_TOL = 1e-9


def _utterance(seed, hiss=True, seconds=0.5):
    """Speech-like material from the core itself: vowels, hiss, both at once, and gaps, as the
    voice, its voiced part alone, its hiss alone, and the pitch."""
    r = random.Random(seed)
    n = int(seconds * core.RATE)
    amp, noise, pitch = np.zeros(n), np.zeros(n), np.zeros(n)
    fc, bw = np.zeros((5, n)), np.zeros((5, n))
    at = 0
    while at < n:
        m = min(n - at, r.randrange(150, 1500))
        x = np.arange(m) / m
        kind = r.choice(["vowel", "vowel", "hiss", "both", "gap"] if hiss else ["vowel", "vowel", "gap"])
        level = np.sin(np.pi * x) ** 0.5 * r.uniform(0.1, 0.5)
        if kind in ("vowel", "both"):
            amp[at:at + m] = level
        if kind in ("hiss", "both"):
            noise[at:at + m] = level * r.uniform(0.3, 1.0)
        a, b = r.uniform(60, 160), r.uniform(60, 160)
        pitch[at:at + m] = a + (b - a) * x
        for i, (lo, hi) in enumerate([(200, 900), (800, 2400), (1900, 3200), (3200, 3600), (3900, 4600)]):
            a, b = r.uniform(lo, hi), r.uniform(lo, hi)
            fc[i, at:at + m] = a + (b - a) * x
            bw[i, at:at + m] = r.uniform(60, 300)
        at += m
    kw = dict(gain=core.HIGHPASS_MAKEUP, knee=core.SOFTKNEE)
    off, voiced = np.zeros(n), np.ones(n, bool)
    y = core.Core(5, **kw).run(amp, pitch, voiced, fc, bw, noise_amp=noise)
    yv = core.Core(5, **kw).run(amp, pitch, voiced, fc, bw, noise_amp=off)
    yn = core.Core(5, **kw).run(off, pitch, voiced, fc, bw, noise_amp=noise)
    return y, yv, yn, pitch


def _db(x):
    return 10 * np.log10(np.mean(np.square(x)) + 1e-300)


def _below(x, hz):
    """x with everything from `hz` up removed."""
    spectrum = np.fft.rfft(x)
    spectrum[np.fft.rfftfreq(len(x), 1.0 / T.RATE_OUT) >= hz] = 0.0
    return np.fft.irfft(spectrum, len(x))


# ---- what the stage may do to the voice ------------------------------------

@pytest.mark.parametrize("seed", range(6))
def test_nothing_is_added_below_the_crossover(seed):
    y, yv, yn, pitch = _utterance(seed)
    low, harm, breath, band = bright.render(y, yv, yn, pitch, parts=True)
    added = T.HARM * harm + T.BREATH * breath + T.HISS * band
    # This material drives the new band 15 to 30 dB harder than speech does, and starts and stops it
    # far more abruptly, so the bound is against the new band itself.  With real speech the new band
    # is 28 to 36 dB under the voice, and talkhun_emu's tests hold the sum below 4 kHz to 70 dB under it.
    assert _db(added) > _db(low) - 40, "the material must drive the new band, or this proves nothing"
    assert _db(_below(added, 4000.0)) < _db(added) - 40
    assert _db(_below(added, 4000.0)) < _db(_below(low, 4000.0)) - 50


def test_the_low_band_is_the_voice_and_only_the_voice():
    """The low band is y between its samples: with no parts to follow, nothing else comes out, and a
    tone anywhere under the crossover keeps its level."""
    n = 4000
    t = np.arange(n) / T.RATE_IN
    zero = np.zeros(n)
    for hz in (100.0, 1000.0, 3000.0, 4500.0):
        y = 0.5 * np.sin(2 * np.pi * hz * t)
        out = bright.render(y, zero, zero, zero)
        t48 = np.arange(len(out)) / T.RATE_OUT
        want = 0.5 * np.sin(2 * np.pi * hz * t48)
        middle = slice(2000, len(out) - 2000)
        assert np.max(np.abs(out[middle] - want[middle])) < 0.5 * 2e-3, hz


def test_silence_stays_silent():
    zero = np.zeros(3000)
    assert not bright.render(zero, zero, zero, zero).any()
    assert not bright.render(zero, zero, zero, np.full(3000, 110.0)).any()


def test_nothing_new_speaks_on_its_own():
    """After the voice stops the new band stops with it: 150 ms into a silence it is gone."""
    y, yv, yn, pitch = _utterance(3)
    pad = np.zeros(4000)
    parts = bright.render(*(np.concatenate([a, pad]) for a in (y, yv, yn, pitch)), parts=True)
    quiet = slice(bright.length(len(y) + 1500), None)
    for part in parts[1:]:
        assert np.max(np.abs(part[quiet])) < 1e-6


def test_the_new_band_follows_the_voice_up_and_down():
    """Twice the voice is twice the new band: every part is scaled from the voice, none has a level of
    its own.  (Not to the last bit: the gate that shuts the new band in near-silence is a fixed level.)"""
    y, yv, yn, pitch = _utterance(4)
    one = bright.render(y, yv, yn, pitch)
    half = bright.render(0.5 * y, 0.5 * yv, 0.5 * yn, pitch)
    assert np.max(np.abs(one - 2.0 * half)) < 1e-4 * np.max(np.abs(one))


@pytest.mark.parametrize("n", list(range(0, 12)) + [49, 50, 51, 99, 100, 101, 599, 600, 601, 649, 650, 1234])
def test_length(n):
    y = np.linspace(-0.1, 0.1, n)
    assert len(bright.render(y, y, 0 * y, np.full(n, 100.0))) == bright.length(n) == (24 * n + 4) // 5


def test_a_wild_pitch_is_survived():
    y, yv, yn, _ = _utterance(5, seconds=0.2)
    n = len(y)
    for pitch in (np.full(n, np.nan), np.full(n, np.inf), np.full(n, -110.0), np.full(n, 1e9), np.zeros(n),
                  np.full(n, 3.0)):
        assert np.all(np.isfinite(bright.render(y, yv, yn, pitch)))


def test_the_noise_does_not_depend_on_where_a_block_starts():
    whole = bright.white(-200, 1000, T.SEED_HISS)
    assert np.array_equal(whole[150:400], bright.white(-50, 250, T.SEED_HISS))
    assert abs(whole.mean()) < 0.1 and 0.25 < whole.var() < 0.42      # uniform: variance 1/3
    assert not np.array_equal(whole, bright.white(-200, 1000, T.SEED_BREATH))


def _cycle(pitch, restart=None):
    """The voice's cycle as a core counts it, 0 up to 1; from `restart` on, as a fresh core would."""
    step = np.abs(pitch) / T.RATE_IN
    count = np.cumsum(step)
    if restart is not None:
        count[restart:] = np.cumsum(step[restart:])
    return count - np.floor(count)


def test_the_new_band_pulses_where_the_voice_does():
    """Given the voice's cycle, the harmonics peak at one place in it, and stay there when the cycle starts
    afresh mid-utterance (a new clause from a fresh core).  Counting the cycle from the pitch can not know of
    the fresh start: there the peak lands somewhere else, which is what was once heard as a buzz over the voice."""
    n, restart = 8000, 4321
    t = np.arange(n) / T.RATE_IN
    voiced = 0.05 * np.sin(2 * np.pi * 4650.0 * t)
    pitch = np.full(n, 97.0)
    cycle = _cycle(pitch, restart)
    zero = np.zeros(n)

    def peaks(harm, lo, hi):
        """where in the voice's cycle the harmonics are loudest, for each 20 ms from lo to hi (10 kHz samples)"""
        out = []
        for a in range(lo, hi - 200, 200):
            seg = np.abs(harm[bright.length(a):bright.length(a + 200)])
            at = (bright.length(a) + int(np.argmax(seg))) * 5 // 24        # the 10 kHz sample it falls in
            out.append(cycle[at])
        return np.array(out)

    def spread(values, around):
        return np.max(np.abs((values - around + 0.5) % 1.0 - 0.5))

    harm = bright.render(voiced, voiced, zero, pitch, phase=cycle, parts=True)[1]
    before, after = peaks(harm, 1500, restart - 500), peaks(harm, restart + 1000, n - 500)
    home = before[0]
    assert spread(before, home) < 0.03 and spread(after, home) < 0.03
    counted = bright.render(voiced, voiced, zero, pitch, parts=True)[1]
    assert spread(peaks(counted, 1500, restart - 500), home) < 0.03          # one unbroken source: the same
    assert spread(peaks(counted, restart + 1000, n - 500), home) > 0.1       # after the fresh start: not


# ---- the C, held to the reference -------------------------------------------

@needs_c
@pytest.mark.parametrize("seed", range(8))
def test_c_matches_the_reference(seed):
    y, yv, yn, pitch = _utterance(seed, seconds=0.4)
    want = bright.render(y, yv, yn, pitch)
    r = random.Random(seed)
    c = native.NativeBright()
    out, at = [], 0
    while at < len(y):
        m = r.choice([1, 7, 49, 50, 51, 128, 640, 4000])
        out.append(c.push(y[at:at + m], yv[at:at + m], yn[at:at + m], pitch[at:at + m]))
        at += m
    got = np.concatenate(out + [c.flush()])
    assert len(got) == len(want)
    assert np.max(np.abs(got - want)) <= AUDIO_TOL * max(1.0, np.max(np.abs(want)))
    assert np.array_equal(np.round(got * 32767), np.round(want * 32767))


@needs_c
@pytest.mark.parametrize("seed", range(4))
def test_c_is_the_reference_to_the_last_bit_without_hiss(seed):
    y, yv, yn, pitch = _utterance(100 + seed, hiss=False, seconds=0.4)
    assert not yn.any()
    assert np.array_equal(native.NativeBright().render(y, yv, yn, pitch, block=333),
                          bright.render(y, yv, yn, pitch))


@needs_c
@pytest.mark.parametrize("seed", range(4))
def test_c_matches_the_reference_given_the_cycle(seed):
    """As above with the voice's cycle given, starting afresh partway: to the last bit without hiss,
    and within float noise with it."""
    for hiss in (False, True):
        y, yv, yn, pitch = _utterance(200 + seed, hiss=hiss, seconds=0.4)
        cycle = _cycle(pitch, restart=1700 + 111 * seed)
        want = bright.render(y, yv, yn, pitch, phase=cycle)
        got = native.NativeBright().render(y, yv, yn, pitch, phase=cycle, block=[1, 50, 333, 4000][seed])
        assert len(got) == len(want)
        if hiss:
            assert np.max(np.abs(got - want)) <= AUDIO_TOL * max(1.0, np.max(np.abs(want)))
            assert np.array_equal(np.round(got * 32767), np.round(want * 32767))
        else:
            assert np.array_equal(got, want)
        assert not np.array_equal(want, bright.render(y, yv, yn, pitch)), "the cycle must matter"


@needs_c
def test_c_blocks_do_not_matter():
    y, yv, yn, pitch = _utterance(9, seconds=0.3)
    c = native.NativeBright()
    whole = c.render(y, yv, yn, pitch)
    for block in (1, 13, 50, 777):
        assert np.array_equal(c.render(y, yv, yn, pitch, block=block), whole), block


@needs_c
def test_c_starts_each_utterance_afresh():
    """flush leaves nothing behind: the same utterance twice is the same audio twice."""
    y, yv, yn, pitch = _utterance(10, seconds=0.2)
    c = native.NativeBright()
    first = c.render(y, yv, yn, pitch, block=97)
    c.render(*_utterance(11, seconds=0.1))
    assert np.array_equal(c.render(y, yv, yn, pitch, block=97), first)
    c.push(y[:700], yv[:700], yn[:700], pitch[:700])
    c.reset()
    assert np.array_equal(c.render(y, yv, yn, pitch, block=97), first)


@needs_c
@pytest.mark.parametrize("n", [0, 1, 5, 49, 50, 51, 600, 649, 650, 651, 1234])
def test_c_length(n):
    y = np.linspace(-0.1, 0.1, n)
    c = native.NativeBright()
    assert len(c.render(y, y, 0 * y, np.full(n, 100.0), block=17)) == bright.length(n)


@needs_c
def test_c_survives_a_wild_pitch():
    y, yv, yn, _ = _utterance(5, seconds=0.2)
    n = len(y)
    c = native.NativeBright()
    for pitch in (np.full(n, np.nan), np.full(n, np.inf), np.full(n, -110.0), np.full(n, 1e9), np.zeros(n),
                  np.full(n, 3.0)):
        got = c.render(y, yv, yn, pitch)
        assert np.all(np.isfinite(got))
        assert np.max(np.abs(got - bright.render(y, yv, yn, pitch))) <= AUDIO_TOL


# ---- the numbers --------------------------------------------------------------

def test_tables_header_is_current():
    subprocess.run([sys.executable, os.path.join(CSRC, "gen_bright_tables.py"), "--check"], check=True)


def test_the_stored_tables_are_the_design():
    """bright_tables.py is what gen_bright_tables.py designs (a last digit may differ by machine)."""
    pytest.importorskip("scipy")
    spec = importlib.util.spec_from_file_location("gen_bright_tables", os.path.join(CSRC, "gen_bright_tables.py"))
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    fresh = gen.design()
    for name in gen.ARRAYS:
        stored = np.array(getattr(T, name))
        assert len(stored) == len(fresh[name]), name
        assert np.max(np.abs(stored - np.array(fresh[name]))) <= 1e-9 * max(1.0, np.max(np.abs(stored))), name
    for name, value in gen.constants(fresh):
        assert getattr(T, name) == value, name
