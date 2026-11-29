# -*- coding: utf-8 -*-
"""The bright stage: what it may and may not do to the voice, and the C held to the reference.

The voice below the crossover was matched to the real box by ear, in a blind test.  So the first
thing held here is that the stage adds nothing down there, whatever goes in.  The second is what
the listening rounds settled: the vowels get nothing at all.  Where the hiss source is silent,
what comes out is the voice between its samples and not one thing more.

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
    voice and its hiss alone, and how loud each source was asked to be."""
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
    yn = core.Core(5, **kw).run(off, pitch, voiced, fc, bw, noise_amp=noise)
    return y, yn, amp, noise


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
    y, yn, _, _ = _utterance(seed)
    low, band = bright.render(y, yn, parts=True)
    added = T.HISS * band
    # This material drives the hiss band far harder than speech does, and starts and stops it far
    # more abruptly, so the bound is against the band itself.  With real speech talkhun_emu's
    # tests hold the sum below 4 kHz to 70 dB under the voice.
    assert _db(added) > _db(low) - 55, "the material must drive the new band, or this proves nothing"
    assert _db(_below(added, 4000.0)) < _db(added) - 45
    assert _db(_below(added, 4000.0)) < _db(_below(low, 4000.0)) - 75


def test_the_low_band_is_the_voice_and_only_the_voice():
    """The low band is y between its samples: with no hiss to follow, nothing else comes out, and a
    tone anywhere under the crossover keeps its level."""
    n = 4000
    t = np.arange(n) / T.RATE_IN
    for hz in (100.0, 1000.0, 3000.0, 4500.0):
        y = 0.5 * np.sin(2 * np.pi * hz * t)
        out = bright.render(y, np.zeros(n))
        t48 = np.arange(len(out)) / T.RATE_OUT
        want = 0.5 * np.sin(2 * np.pi * hz * t48)
        middle = slice(2000, len(out) - 2000)
        assert np.max(np.abs(out[middle] - want[middle])) < 0.5 * 2e-3, hz


@pytest.mark.parametrize("seed", range(4))
def test_the_vowels_get_nothing(seed):
    """What three listening rounds settled.  Anything added on the vowels (harmonics, breath, the
    voice's own band moved up) sat over the voice as a buzz or a rattle; with nothing added it was
    clean.  So with the hiss source silent the stage is an upsampler and nothing else: the band it
    would add is nothing at all, and the output is the low band to the last bit, however loud and
    bright the voice.  (That the low band is the voice is the test before this one.)"""
    y, yn, _, _ = _utterance(300 + seed, hiss=False)
    assert not yn.any()
    out = bright.render(y, yn)
    low, band = bright.render(y, yn, parts=True)
    assert not band.any() and np.array_equal(out, low)


def test_the_hiss_band_is_only_where_the_hiss_is():
    """In an utterance with both, the band above the crossover sounds where the hiss source sounds
    and is gone 30 ms into a stretch where only the voice does."""
    y, yn, amp, noise = _utterance(7, seconds=1.0)
    out = bright.render(y, yn)
    above = out - _below(out, 5250.0)
    quiet = np.zeros(len(noise), bool)
    run = 0
    for i, v in enumerate(noise):
        run = run + 1 if v == 0.0 else 0
        quiet[i] = run > 300                                    # 30 ms since the hiss stopped ...
    quiet[:-300] &= (noise[300:] == 0.0)                        # ... and 30 ms before it starts again
    quiet[-300:] = False
    q48 = np.repeat(quiet, 5)[:len(above) * 5 // 24 * 5]
    q48 = np.interp(np.arange(len(above)) * 5.0 / 24.0, np.arange(len(quiet)), quiet.astype(float)) > 0.99
    hissing = np.interp(np.arange(len(above)) * 5.0 / 24.0, np.arange(len(noise)), (noise > 0.05).astype(float)) > 0.99
    assert q48.sum() > 2000 and hissing.sum() > 2000, "the material must have both"
    assert _db(above[q48]) < _db(above[hissing]) - 40


def test_silence_stays_silent():
    zero = np.zeros(3000)
    assert not bright.render(zero, zero).any()


def test_nothing_new_speaks_on_its_own():
    """After the hiss stops the new band stops with it: 50 ms into a silence it is gone."""
    y, yn, _, _ = _utterance(3)
    pad = np.zeros(4000)
    band = bright.render(np.concatenate([y, pad]), np.concatenate([yn, pad]), parts=True)[1]
    assert np.max(np.abs(band[bright.length(len(y) + 500):])) < 1e-6


def test_the_new_band_follows_the_hiss_up_and_down():
    """Twice the voice is twice the new band: it is scaled from the hiss and has no level of its own.
    (Not to the last bit: the gate that shuts the band in near-silence is a fixed level.)"""
    y, yn, _, _ = _utterance(4)
    one = bright.render(y, yn)
    half = bright.render(0.5 * y, 0.5 * yn)
    assert np.max(np.abs(one - 2.0 * half)) < 1e-4 * np.max(np.abs(one))


@pytest.mark.parametrize("n", list(range(0, 12)) + [49, 50, 51, 99, 100, 101, 599, 600, 601, 649, 650, 1234])
def test_length(n):
    y = np.linspace(-0.1, 0.1, n)
    assert len(bright.render(y, 0 * y)) == bright.length(n) == (24 * n + 4) // 5


def test_the_noise_does_not_depend_on_where_a_block_starts():
    whole = bright.white(-200, 1000, T.SEED_HISS)
    assert np.array_equal(whole[150:400], bright.white(-50, 250, T.SEED_HISS))
    assert abs(whole.mean()) < 0.1 and 0.25 < whole.var() < 0.42      # uniform: variance 1/3
    assert not np.array_equal(whole, bright.white(-200, 1000, T.SEED_HISS + 1))


# ---- the second mode: the voiced part's mirror images -------------------------

def _voiced_part(seed, seconds=0.4):
    """An utterance with hiss in it, and its voiced part alone beside the two render() takes."""
    r = random.Random(seed)
    n = int(seconds * core.RATE)
    x = np.arange(n) / n
    amp = np.sin(np.pi * x) * 0.4
    noise = np.where((x > 0.4) & (x < 0.7), 0.3, 0.0) * np.sin(np.pi * x)
    pitch = r.uniform(70, 110) + 30 * x
    fc = np.array([np.full(n, v) for v in (r.uniform(300, 800), r.uniform(1000, 2200), 2700.0, 3400.0, 4300.0)])
    bw = np.full((5, n), 120.0)
    kw = dict(gain=core.HIGHPASS_MAKEUP, knee=core.SOFTKNEE)
    off, voiced = np.zeros(n), np.ones(n, bool)
    return (core.Core(5, **kw).run(amp, pitch, voiced, fc, bw, noise_amp=noise),
            core.Core(5, **kw).run(off, pitch, voiced, fc, bw, noise_amp=noise),
            core.Core(5, **kw).run(amp, pitch, voiced, fc, bw, noise_amp=off))


@pytest.mark.parametrize("hz, down", [(3750.0, 24.0), (2750.0, 32.5), (1750.0, 41.0)])
def test_an_image_is_the_mirror_at_the_boxs_slope(hz, down):
    """A tone at f in the voiced part comes out again at 10 kHz - f, as a D/A converter would put it,
    `down` dB under itself by the slope measured on the real box and IMAGES times that."""
    n = 6000
    tone = 0.1 * np.sin(2 * np.pi * hz * np.arange(n) / T.RATE_IN)
    zero = np.zeros(n)
    images = T.IMAGES * bright.render(zero, zero, voiced=tone, parts=True)[2]
    spectrum = np.abs(np.fft.rfft(images[4800:-4800] * np.hanning(len(images) - 9600)))
    f = np.fft.rfftfreq(len(images) - 9600, 1.0 / T.RATE_OUT)
    assert abs(f[np.argmax(spectrum)] - (10000.0 - hz)) < 5.0
    middle = images[4800:-4800]
    level = 20 * np.log10(np.sqrt(2.0 * np.mean(middle ** 2)) / 0.1)
    assert abs(level - (20 * np.log10(T.IMAGES) - down)) < 0.3


@pytest.mark.parametrize("seed", range(3))
def test_the_images_add_nothing_below_the_crossover(seed):
    y, yn, yv = _voiced_part(seed)
    low, band, images = bright.render(y, yn, voiced=yv, parts=True)
    added = T.IMAGES * images
    assert _db(added) > _db(low) - 50, "the material must drive the images, or this proves nothing"
    assert _db(_below(added, 4000.0)) < _db(_below(low, 4000.0)) - 80


def test_the_images_are_a_choice():
    """Without the voiced part the stage is the bright voice, to the last bit: the second mode changes
    nothing unless it is asked for, and then only by what the images are."""
    y, yn, yv = _voiced_part(5)
    plain = bright.render(y, yn)
    low, band, images = bright.render(y, yn, voiced=yv, parts=True)
    assert np.array_equal(plain, low + T.HISS * band)
    assert np.array_equal(bright.render(y, yn, voiced=yv), plain + T.IMAGES * images)
    assert images.any()


# ---- the C, held to the reference -------------------------------------------

@needs_c
@pytest.mark.parametrize("seed", range(8))
def test_c_matches_the_reference(seed):
    y, yn, _, _ = _utterance(seed, seconds=0.4)
    want = bright.render(y, yn)
    r = random.Random(seed)
    c = native.NativeBright()
    out, at = [], 0
    while at < len(y):
        m = r.choice([1, 7, 49, 50, 51, 128, 640, 4000])
        out.append(c.push(y[at:at + m], yn[at:at + m]))
        at += m
    got = np.concatenate(out + [c.flush()])
    assert len(got) == len(want)
    assert np.max(np.abs(got - want)) <= AUDIO_TOL * max(1.0, np.max(np.abs(want)))
    assert np.array_equal(np.round(got * 32767), np.round(want * 32767))


@needs_c
@pytest.mark.parametrize("seed", range(4))
def test_c_is_the_reference_to_the_last_bit_without_hiss(seed):
    y, yn, _, _ = _utterance(100 + seed, hiss=False, seconds=0.4)
    assert not yn.any()
    assert np.array_equal(native.NativeBright().render(y, yn, block=333), bright.render(y, yn))


@needs_c
@pytest.mark.parametrize("seed", range(4))
def test_c_matches_the_reference_with_the_images(seed):
    y, yn, yv = _voiced_part(seed)
    want = bright.render(y, yn, voiced=yv)
    got = native.NativeBright().render(y, yn, voiced=yv, block=[1, 50, 333, 4000][seed])
    assert len(got) == len(want)
    assert np.max(np.abs(got - want)) <= AUDIO_TOL * max(1.0, np.max(np.abs(want)))
    assert np.array_equal(np.round(got * 32767), np.round(want * 32767))
    zero = np.zeros(len(y))                     # no hiss, so no log10: to the last bit
    assert np.array_equal(native.NativeBright().render(yv, zero, voiced=yv, block=97),
                          bright.render(yv, zero, voiced=yv))


@needs_c
def test_c_the_images_are_one_utterance_at_a_time():
    """An utterance with images, then one without: the second is the bright voice as if the first had
    never been."""
    y, yn, yv = _voiced_part(6)
    c = native.NativeBright()
    plain = c.render(y, yn, block=64)
    c.render(y, yn, voiced=yv, block=64)
    assert np.array_equal(c.render(y, yn, block=64), plain)


@needs_c
def test_c_blocks_do_not_matter():
    y, yn, _, _ = _utterance(9, seconds=0.3)
    c = native.NativeBright()
    whole = c.render(y, yn)
    for block in (1, 13, 50, 777):
        assert np.array_equal(c.render(y, yn, block=block), whole), block


@needs_c
def test_c_starts_each_utterance_afresh():
    """flush leaves nothing behind: the same utterance twice is the same audio twice."""
    y, yn, _, _ = _utterance(10, seconds=0.2)
    c = native.NativeBright()
    first = c.render(y, yn, block=97)
    c.render(*_utterance(11, seconds=0.1)[:2])
    assert np.array_equal(c.render(y, yn, block=97), first)
    c.push(y[:700], yn[:700])
    c.reset()
    assert np.array_equal(c.render(y, yn, block=97), first)


@needs_c
@pytest.mark.parametrize("n", [0, 1, 5, 49, 50, 51, 600, 649, 650, 651, 1234])
def test_c_length(n):
    y = np.linspace(-0.1, 0.1, n)
    assert len(native.NativeBright().render(y, 0 * y, block=17)) == bright.length(n)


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
