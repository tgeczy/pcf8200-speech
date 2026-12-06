# -*- coding: utf-8 -*-
"""The bright stage: the chip's 10 kHz voice in, a 48 kHz voice out, with the hiss carried on above 5 kHz.

This is the reference; csrc/pcf8200_bright.c is the same arithmetic in C, fed a block at a time, and
tests/test_bright.py holds the two together.  The numbers are bright_tables.py's (csrc/gen_bright_tables.py).

What comes out
    Below about 4.75 kHz: the voice that went in, upsampled by one steep filter and otherwise untouched.  The
    BraiLab PC voice was matched to the real box by ear, in a blind test; nothing here may move it.
    Above, added on top: noise for the hiss, as dense as the hiss is at the top of the voice's band (4.4 to
    4.9 kHz), times HISS.  Where the hiss piles up toward 5 kHz (sz) it stays level to 8 kHz; where it falls
    (s, cs) it falls from 5 kHz on.  It follows the hiss in time (8 ms), so silence stays silent, a burst is a
    burst, and nothing new speaks on its own.
    The vowels get nothing: where the hiss source is silent, what comes out is the voice and only the voice.

    That is the bright voice.  A second mode, experimental, adds one thing for the vowels: the voiced part's own
    mirror images above 5 kHz.  A D/A converter makes them (at f, what the voice has at 10 kHz - f) and the
    real box lets a little of them out; here they have the slope measured on the box, turned up by IMAGES.
    They are made of the voice's own samples, so they ring as it rings and need no following.  They brighten
    the vowels and they alias: the images are not harmonics of the voice.  Not for every ear.

What goes in: the voice, and the same utterance from the same core with the hiss source alone; for the second
mode, with the voiced source alone as well.  All at 10 kHz.

What was tried on the vowels, and why none of it is here.  The first versions also gave the voiced sounds a band
above 5 kHz: harmonics of the pitch, and breath (noise pulsing with the pitch), both scaled from the top of the
voice's band.  Listened to closely, every mix of the two sat OVER the voice as a second thing: harmonics alone a
coarse, sawtooth buzz; noise alone, however gently it pulsed, "the plastic sides of a speaker box vibrating".
The measurements agree with the ear.  In a vowel the voice's own top is 46 to 60 dB down by 4.5 kHz, so any band
loud enough to hear stands 10 to 20 dB above it across a gap, and it was made of bare clicks or of noise, with
none of the ringing the voice's resonators give.  Copying the voice's own 2.5 to 5 kHz band upward was worse
(plain aliasing).  With nothing added on the vowels the rattle was gone, and the brighter s and sz stayed.
The mirror images were the one addition that could be lived with, so they are kept as a choice.

Everything is a fixed filter with a fixed look-ahead, so C can do the same sums a block at a time.  The sums are
written in the order C makes them: nothing here may be handed to a library routine that picks its own.  A
filter's sum is made in eight lanes, tap j into lane j mod 8, and the lanes are then added pairwise: one long
chain of additions is several times slower in C, each one waiting for the one before.
"""
import numpy as np

try:
    from . import bright_tables as T
except ImportError:
    import bright_tables as T

RATE_IN, RATE_OUT = T.RATE_IN, T.RATE_OUT
_M32 = np.uint64(0xFFFFFFFF)
_UP, _SEAM, _HIGH, _LOW, _FAST = (np.array(a) for a in (T.UP, T.BAND_SEAM, T.BAND_HIGH, T.BAND_LOW, T.FAST))
_FLAT, _FALL, _IMAGE = np.array(T.NOISE_FLAT), np.array(T.NOISE_FALL), np.array(T.IMAGE)


def length(n):
    """How many samples come out for n in."""
    return -(-n * T.UP_FACTOR // T.DOWN_FACTOR)


def white(first, count, seed):
    """`count` values in [-1, 1) for the indices from `first` on: the same value for the same index, always,
    so the noise does not depend on how the audio was cut into blocks."""
    x = (np.arange(first, first + count, dtype=np.int64).astype(np.uint64) & _M32) * np.uint64(0x9E3779B9)
    x = (x + np.uint64(seed)) & _M32
    x ^= x >> np.uint64(16)
    x = (x * np.uint64(0x85EBCA6B)) & _M32
    x ^= x >> np.uint64(13)
    x = (x * np.uint64(0xC2B2AE35)) & _M32
    x ^= x >> np.uint64(16)
    return x.astype(np.uint32).astype(np.int32) * (1.0 / 2147483648.0)


class _Lanes:
    """A filter's sum, in the order C makes it."""

    def __init__(self, count):
        self.lane = [np.zeros(count) for _ in range(8)]

    def add(self, j, term):
        self.lane[j & 7] += term

    def total(self):
        a = self.lane
        return ((a[0] + a[1]) + (a[2] + a[3])) + ((a[4] + a[5]) + (a[6] + a[7]))


def _zeros_around(x, first, count):
    """x at the indices first .. first + count - 1, zero where it has no sample."""
    out = np.zeros(count)
    a, b = max(first, 0), min(first + count, len(x))
    if b > a:
        out[a - first:b - first] = x[a:b]
    return out


def _centred(x, h, first, count):
    """The filter h, centred, at the indices first .. first + count - 1."""
    half = (len(h) - 1) // 2
    pad = _zeros_around(x, first - half, count + len(h) - 1)
    acc = _Lanes(count)
    for j in range(len(h)):
        acc.add(j, h[j] * pad[len(h) - 1 - j:len(h) - 1 - j + count])
    return acc.total()


def _lerp(x, q, frac):
    return x[q] + (x[q + 1] - x[q]) * frac


def _between(x, taps, n):
    """x (10 kHz) between its samples at 48 kHz, through the filter `taps` (designed at 240 kHz, 24 times the
    10 kHz rate and 5 times the 48 kHz one): output m takes every 24th tap from where 5 m falls."""
    m = np.arange(n, dtype=np.int64)
    v = 5 * m + (len(taps) - 1) // 2
    j0, rr = v // 24, v % 24
    left = 128
    pad = _zeros_around(x, -left, len(x) + 2 * left + 64)
    out = np.zeros(n)
    for first in range(24):                                  # the filter's 24 interleaved parts
        sel = np.flatnonzero(rr == first)
        if not len(sel):
            continue
        acc, at = _Lanes(len(sel)), j0[sel] + left
        for i in range((len(taps) - 1 - first) // 24 + 1):
            acc.add(i, taps[first + 24 * i] * pad[at - i])
        out[sel] = acc.total()
    return out


def render(y, hiss, voiced=None, parts=False):
    """The bright voice for one utterance.  y, hiss: arrays of one length, at 10 kHz.
    voiced: the voiced part, for the second mode (its mirror images are added); None for the bright voice.
    parts=True returns (low band, hiss band) before the mix, and the images after them when voiced is given."""
    y, hiss = np.asarray(y, dtype=float), np.asarray(hiss, dtype=float)
    n_in = len(y)
    n = length(n_in)
    if n == 0:
        return (np.zeros(0),) * (2 if voiced is None else 3) if parts else np.zeros(0)
    hop = T.STEP_IN
    steps = -(-n_in // hop)
    m = np.arange(n, dtype=np.int64)
    q, frac = (5 * m) // 24, ((5 * m) % 24) / 24.0

    # ---- the low band: y between its samples, nothing added
    low = _between(y, _UP, n)

    # ---- the hiss: how dense it is at the top of the band, and which way it leans there
    count = steps * hop + hop
    e = {}
    for name, h in (("seam", _SEAM), ("high", _HIGH), ("low", _LOW)):
        bb = _centred(hiss, h, -100, count + 200)
        e[name] = _centred(bb * bb, _FAST, 100, count)       # bb's index 100 is sample 0
    dn = e["seam"] / T.SEAM_WIDTH
    tilt = 10.0 * np.log10((e["high"] + 1e-20) / (e["low"] + 1e-20))
    lean = np.minimum(np.maximum((tilt + T.TILT_OFFSET) / T.TILT_SPAN, 0.0), 1.0)
    dn48, lean48 = _lerp(dn, q, frac), _lerp(lean, q, frac)
    half = (T.NOISE_TAPS - 1) // 2
    wh = white(-half, n + T.NOISE_TAPS - 1, T.SEED_HISS)
    flat, fall = _Lanes(n), _Lanes(n)
    for j in range(T.NOISE_TAPS):
        seg = wh[T.NOISE_TAPS - 1 - j:T.NOISE_TAPS - 1 - j + n]
        flat.add(j, _FLAT[j] * seg)
        fall.add(j, _FALL[j] * seg)
    flat, fall = flat.total(), fall.total()
    band = np.where(dn48 * T.SEAM_WIDTH >= T.LIVE,
                    np.sqrt(dn48) * (lean48 * (T.HISS_FLAT * flat) + (1.0 - lean48) * fall), 0.0)

    if voiced is None:
        return (low, band) if parts else low + T.HISS * band
    # ---- the second mode: the voiced part's mirror images, through UP's twin
    images = _between(np.asarray(voiced, dtype=float), _IMAGE, n)
    if parts:
        return low, band, images
    return (low + T.HISS * band) + T.IMAGES * images
