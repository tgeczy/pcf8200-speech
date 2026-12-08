# -*- coding: utf-8 -*-
"""The voice does not crack at fast rates.

The fault (heard on a Braille Sense at 150 %, then in NVDA; core.Hold in pcf8200_core.py has the mechanism):
squeezed below the chip's shortest frame, a formant thrown across the band inside one frame made the filters
ring -- about fifteen samples of harsh ringing in the "ti" of "optional" at the add-on's rate 75 and 100 and not
at 74 or 76, in "intonation" at 74 to 76, and so on: at some rates and not at their neighbours, because it
depends on what the filters' memory holds at that instant.  With it went a cassette-like waver under fast
speech.  The voice now holds its formants (brailab_voice.c, HOLD_SAMPLES; chip_synth.py, VOICE_HOLD): none moves
faster than at the default rate.

What is measured: in the voiced stretches of a word (no hiss in or beside the frame), the roughness -- the rms
of the second difference over 3 ms -- against the level around it (rms over 20 ms), and of that the worst place
in the WHOLE word.  Not a window around one known spot: the first hold tried had a fault that made cracks
elsewhere, and only the whole word showed it.  A vowel with nothing wrong scores about 0.5 to 0.65.

  - the word and rate pairs that cracked, with the hold: the worst place is an ordinary vowel's;
  - the control: the same frames with no hold crack, by the same measure;
  - at the default rate and slower the hold is no hold: the voice's samples are those of the pipeline without
    it, to the last bit.

Needs what is not in the repository, so it skips without it: TALKHUN0.COM and the two built libraries.

    python -m pytest src/talkhun_emu/tests/test_hold_cracks.py
"""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import brailab_voice                                          # noqa: E402
import chip_synth                                             # noqa: E402,F401  (puts ../pcf8200 on the path)
import talkhun_native                                         # noqa: E402
import pcf8200_native as native                               # noqa: E402

ARCHIVE = os.environ.get('BRAILAB_ARCHIVE', os.path.join(os.path.dirname(os.path.dirname(HERE)), 'third_party', 'brailab'))
COM = os.path.join(ARCHIVE, 'TALKHUN0.COM')
pytestmark = pytest.mark.skipif(brailab_voice.load_library() is None or native.load() is None
                                or not os.path.exists(COM), reason="needs talkhun.dll, pcf8200.dll and TALKHUN0.COM")

HOLD = 80                       # brailab_voice.c: HOLD_SAMPLES
# (word, the add-on's rate): where the voice cracked, measured 2026-12-07.  ("optional" at 100 was heard to
# crack too; this measure does not single that one out -- 0.57 with no hold -- so it is not in the list.)
CRACKED = [("optional.", 75), ("optional.", 98), ("intonation.", 76), ("tintatartó.", 95)]
ORDINARY = 0.75                 # no worst place of a clean word is above this
CRACK = 0.9                     # ... and every one of the cracks is


def time_scale(rate):
    """The voice table's (blv_time_scale): 0.9 at rate 0 to 0.35 at 100."""
    return 0.9 - 0.55 * rate / 100.0


@pytest.fixture(scope="module")
def frames():
    with open(COM, "rb") as f:
        engine = talkhun_native.Talkhun(f.read())
    cache = {}

    def of(text):
        if text not in cache:
            cache[text] = engine.capture(text)
        return cache[text]
    yield of
    engine.close()


def render(items, rate, hold):
    """The frames through the library's tracker and core, as the voice runs them: (samples, a mask of the
    samples whose frame is voiced with no hiss in it or in a frame beside it)."""
    t = native.NativeTracker(female=False, honour_fs=False, time_scale=time_scale(rate), pitch_byte=46)
    t.hold(hold)
    c = native.NativeCore(5)
    out, hiss = [], []
    for kind, body in items:
        if kind == "pitch":
            t.pitch(body)
        elif kind == "frame":
            voice_amp, pitch, noise_amp, fc, bw = t.frame(body)
            out.append(c.run(voice_amp, pitch, None, fc, bw, noise_amp=noise_amp))
            hiss.append(bool(noise_amp.max() > 0.0) or bool(voice_amp.max() <= 0.0))
    mask = [np.full(len(y), not (hiss[k] or (k > 0 and hiss[k - 1]) or (k + 1 < len(hiss) and hiss[k + 1])))
            for k, y in enumerate(out)]
    return np.concatenate(out), np.concatenate(mask)


def worst(y, mask):
    rough = np.sqrt(np.convolve(np.r_[0.0, np.diff(y, 2), 0.0] ** 2, np.ones(30) / 30, "same"))
    level = np.sqrt(np.convolve(y * y, np.ones(200) / 200, "same"))
    ok = mask & (level > 0.02)
    return float((rough[ok] / level[ok]).max())


@pytest.mark.parametrize("word,rate", CRACKED)
def test_a_word_that_cracked_no_longer_does(frames, word, rate):
    held = worst(*render(frames(word), rate, HOLD))
    bare = worst(*render(frames(word), rate, 0))
    assert held < ORDINARY, "%s at rate %d: %.2f" % (word, rate, held)
    # the control: with no hold these frames crack, by this same measure
    assert bare > CRACK, "%s at rate %d with no hold: %.2f" % (word, rate, bare)


def test_no_rate_above_the_default_is_worse_than_the_voice_below_it(frames):
    """Every rate from 51 to 100, three words: with the hold the worst place anywhere is no rougher than the
    worst the voice has at the default rate and slower, where it is what it always was."""
    for word in ("optional.", "intonation.", "tintatartó."):
        slow = max(worst(*render(frames(word), rate, HOLD)) for rate in range(30, 51))
        fast = [worst(*render(frames(word), rate, HOLD)) for rate in range(51, 101)]
        assert max(fast) <= slow + 0.02, (word, 51 + int(np.argmax(fast)), max(fast), slow)


@pytest.mark.parametrize("rate", [0, 20, 35, 50])
def test_at_the_default_rate_and_slower_the_hold_is_no_hold(frames, rate):
    for word in ("optional.", "Jó napot kívánok!"):
        held, _ = render(frames(word), rate, HOLD)
        bare, _ = render(frames(word), rate, 0)
        assert np.array_equal(held, bare)
    # the control: one step faster than the default and it is a hold
    held, _ = render(frames("optional."), 51, HOLD)
    bare, _ = render(frames("optional."), 51, 0)
    assert not np.array_equal(held, bare)


def test_the_voice_itself_holds(frames):
    """The measure on the voice's own PCM (brailab_voice.c turns the hold on): the cracked pairs are clean."""
    with open(COM, "rb") as f:
        voice = brailab_voice.Voice(f.read())
    try:
        for word, rate in CRACKED:
            pcm = b"".join(voice.stream(word, time_scale=time_scale(rate)))
            y = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 20000.0     # brailab_voice.c: OUT_SCALE
            _, mask = render(frames(word), rate, HOLD)
            assert len(y) == len(mask), (word, rate, len(y), len(mask))
            assert worst(y, mask) < ORDINARY, (word, rate)
    finally:
        voice.close()
