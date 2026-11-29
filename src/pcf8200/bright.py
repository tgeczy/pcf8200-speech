# -*- coding: utf-8 -*-
"""The bright stage: the chip's 10 kHz voice in, a 48 kHz voice out, with a new band above 5 kHz.

This is the reference; csrc/pcf8200_bright.c is the same arithmetic in C, fed a block at a time, and
tests/test_bright.py holds the two together.  The numbers are bright_tables.py's (csrc/gen_bright_tables.py).

What comes out
    Below about 4.75 kHz: the voice that went in, upsampled by one steep filter and otherwise untouched.  The
    BraiLab PC voice was matched to the real box by ear, in a blind test; nothing here may move it.
    Above, added on top:
      harmonics   of the same pitch, each as loud as the top of the voice's band (4.4 to 4.9 kHz) says a harmonic
                  is, falling 12 dB an octave, gone by 11 kHz;
      breath      noise for the voiced sounds, as dense as that same band, falling 6 dB an octave and pulsing with
                  the pitch as a voice's own breath does;
      hiss        noise for the hiss, as dense as the hiss is in that band.  Where the hiss piles up toward 5 kHz
                  (sz) it stays level to 8 kHz; where it falls (s, cs) it falls from 5 kHz on.
    All three follow the voice in time, so silence stays silent and nothing new speaks on its own.

What goes in: the voice, and the same utterance twice more from the same core with one source at a time (the
voice alone, the hiss alone), the pitch in hertz, and where the voiced source stands in its cycle (0 up to 1).
All at 10 kHz, one value per sample.

Why the cycle is given and not counted here from the pitch.  The harmonics and the breath pulse once a cycle, and
they belong ON the voice's own pulses: then the ear takes them for the top of that voice.  A tenth of a cycle
away they are a second, thinner thing buzzing over it.  A voice that starts a fresh core for each clause starts
its cycle afresh too, and a count kept here would not know; it was a tenth of a cycle out after the first clause,
and that was heard.  Without a cycle (phase=None) the count is made here, which is right only for one unbroken
source.

Where the cycle starts afresh, every harmonic jumps in phase, and at any level that is a click.  The level is not
nothing there, because the slow follower reaches across the join.  So around each fresh start the harmonics and
the breath dip to nothing over 5 ms and come back over 5 ms.  The voice itself is at nothing there.

How it follows the voice.  The hiss part is followed quickly (8 ms): a burst is a burst.  The voiced part is
followed slowly: the level in each 5 ms, averaged over 20 ms, then the median of 55 ms of that, then smoothed
over 25 ms.  That is the level a vowel holds.  A quick follower rode every pulse of a 70 Hz voice and copied the
clicks the formants make when they move fast, and both were heard at once (as clipping, and as a pop at "friss").

Why the harmonics are all in step: spread through the cycle they turned each pulse into a sweep, which rattled.

Everything is a fixed filter with a fixed look-ahead (60 ms), so C can do the same sums a block at a time.  The
sums are written in the order C makes them: nothing here may be handed to a library routine that picks its own.
A filter's sum is made in eight lanes, tap j into lane j mod 8, and the lanes are then added pairwise: one long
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
_BREATH, _FLAT, _FALL = (np.array(a) for a in (T.NOISE_BREATH, T.NOISE_FLAT, T.NOISE_FALL))
_GAIN, _SINE = np.array(T.GAIN), np.array(T.SINE)
_SHIFT = 32 - T.SINE_BITS
_FRAC = np.uint64((1 << _SHIFT) - 1)
_FRAC_SCALE = 1.0 / (1 << _SHIFT)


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


def _table(table, phase):
    """The sine table at a 32-bit phase, between its entries."""
    i = (phase >> np.uint64(_SHIFT)).astype(np.int64)
    frac = (phase & _FRAC).astype(np.float64) * _FRAC_SCALE
    return table[i] + (table[i + 1] - table[i]) * frac


def _lerp(x, q, frac):
    return x[q] + (x[q + 1] - x[q]) * frac


def _restart_kernel():
    """1 on the two samples a fresh start lies between, down to 0 in a straight line RESTART_HALF samples away."""
    half = T.RESTART_HALF
    away = [(-1 - d if d < -1 else d if d > 0 else 0) for d in range(-(half + 1), half + 1)]
    return np.array([(half - m) / float(half) for m in away])


_RESTART = _restart_kernel()


def render(y, voiced, hiss, pitch, phase=None, parts=False):
    """The bright voice for one utterance.  y, voiced, hiss, pitch: arrays of one length, at 10 kHz.
    phase: where the voiced source stands in its cycle at each sample, 0 up to 1; None counts it from the pitch.
    parts=True returns (low band, harmonics, breath, hiss band) before the mix, for looking at."""
    y, voiced, hiss, pitch = (np.asarray(a, dtype=float) for a in (y, voiced, hiss, pitch))
    n_in = len(y)
    n = length(n_in)
    if n == 0:
        return (np.zeros(0),) * 4 if parts else np.zeros(0)
    step, hop = T.STEP_OUT, T.STEP_IN
    steps = -(-n_in // hop)
    m = np.arange(n, dtype=np.int64)
    q, r = (5 * m) // 24, (5 * m) % 24
    frac = r / 24.0

    # ---- the low band: y between its samples, nothing added
    v = 5 * m + T.UP_CENTRE
    j0, rr = v // 24, v % 24
    left = 128
    ypad = _zeros_around(y, -left, n_in + 2 * left + 64)
    low = np.zeros(n)
    for first in range(24):                                  # the filter's 24 interleaved parts
        sel = np.flatnonzero(rr == first)
        if not len(sel):
            continue
        acc, at = _Lanes(len(sel)), j0[sel] + left
        for i in range((T.UP_TAPS - 1 - first) // 24 + 1):
            acc.add(i, _UP[first + 24 * i] * ypad[at - i])
        low[sel] = acc.total()

    # ---- the pitch at 48 kHz, and the phase of the voice as a 32-bit count of the cycle
    p = np.where(np.isfinite(pitch), np.abs(pitch), 0.0)
    span = steps * hop + 4 * hop                              # with the silence that follows the utterance
    p_long = _zeros_around(np.minimum(p, T.MAX_PITCH), 0, span)
    p = p_long[:n_in + 2]
    p48 = _lerp(p, q, frac)
    phase_given = phase is not None
    if phase is None:
        inc = (p48 * (4294967296.0 / T.RATE_OUT)).astype(np.uint64)
        phase = np.cumsum(inc, dtype=np.uint64) & _M32
    else:                                                    # the voice's own cycle, between its samples
        w = np.asarray(phase, dtype=float)
        w = _zeros_around(np.where(np.isfinite(w), w, 0.0), 0, span)
        # a fresh start: the cycle is not where the pitch says the sample before it leads
        off = (w[1:] - w[:-1]) - p_long[1:] / T.RATE_IN
        fresh = np.zeros(span)
        fresh[1:] = np.abs(off - np.floor(off + 0.5)) > T.RESTART_TOL
        dip = _Lanes(steps * hop + hop)
        for j in range(len(_RESTART)):
            dip.add(j, _RESTART[j] * _zeros_around(fresh, T.RESTART_HALF + 1 - j, steps * hop + hop))
        gate = _lerp(np.maximum(1.0 - dip.total(), 0.0), q, frac)
        jump = w[q + 1] - w[q]
        at = w[q] + frac * (jump - np.floor(jump))
        phase = ((at - np.floor(at)) * 4294967296.0).astype(np.uint64) & _M32

    # ---- the voiced part's level: what a vowel holds
    first_hop = -2                                           # the filter rings 64 samples ahead of the voice
    hops = steps + 4
    b = _centred(voiced, _SEAM, first_hop * hop, hops * hop)
    b2 = b * b
    sums = np.zeros(hops)
    for i in range(hop):
        sums += b2[i::hop]
    lead = 16
    S = np.zeros(steps + 2 * lead + 16)                      # S[k + lead] is hop k
    S[lead + first_hop:lead + first_hop + hops] = sums
    k = np.arange(lead - 12, lead + steps + 8)
    A = np.zeros(len(S))
    A[k] = (0.5 * S[k - 2] + S[k - 1] + S[k] + S[k + 1] + 0.5 * S[k + 2]) / 200.0
    k = np.arange(lead - 10, lead + steps + 3)
    M = np.zeros(len(S))
    M[k] = np.sort(np.stack([A[k + d] for d in range(-5, 6)]), axis=0)[5]
    k = np.arange(lead - 2, lead + steps + 1)
    F = np.zeros(len(S))
    F[k] = (0.25 * M[k - 2] + 0.75 * M[k - 1] + M[k] + 0.75 * M[k + 1] + 0.25 * M[k + 2]) / 3.0
    s = m // step
    u = m - s * step
    xr = (5 * u) // 24 + ((5 * u) % 24) / 24.0               # where in the hop, in 10 kHz samples
    early = xr < 24.5                                        # before the hop's middle
    fa = np.where(early, F[s + lead - 1], F[s + lead])
    fb = np.where(early, F[s + lead], F[s + lead + 1])
    ev = fa + (fb - fa) * (np.where(early, xr + 25.5, xr - 24.5) / 50.0)
    live = ev >= T.LIVE

    # ---- harmonics above the crossover, all in step
    amp = np.sqrt(ev * p48 * (2.0 / T.SEAM_WIDTH))
    harm = np.zeros(n)
    sounding = live & (p48 >= T.MIN_PITCH)
    if sounding.any():
        lo, hi = p48[sounding].min(), p48[sounding].max()
        for kk in range(max(1, int(T.CROSS_LO / hi)), int(T.TOP_HI / lo) + 2):
            f = kk * p48
            on = sounding & (f > T.CROSS_LO) & (f < T.TOP_HI)
            if not on.any():
                continue
            x = np.where(on, (f - T.CROSS_LO) * T.GAIN_PER_HZ, 0.0)
            gi = x.astype(np.int64)
            gain = _GAIN[gi] + (_GAIN[gi + 1] - _GAIN[gi]) * (x - gi)
            wave = _table(_SINE, (np.uint64(kk) * phase) & _M32)
            harm += np.where(on, amp * gain * wave, 0.0)
    if phase_given:
        harm = harm * gate

    # ---- breath: noise for the voiced sounds, pulsing with the pitch
    half = (T.NOISE_TAPS - 1) // 2
    wb = white(-half, n + T.NOISE_TAPS - 1, T.SEED_BREATH)
    carrier = _Lanes(n)
    for j in range(T.NOISE_TAPS):
        carrier.add(j, _BREATH[j] * wb[T.NOISE_TAPS - 1 - j:T.NOISE_TAPS - 1 - j + n])
    carrier = carrier.total()
    pulse = (1.0 + T.PULSE_DEPTH * _table(_SINE, (phase + np.uint64(0x40000000)) & _M32)) * T.PULSE_NORM
    breath = np.where(live, np.sqrt(ev / T.SEAM_WIDTH) * carrier * pulse, 0.0)
    if phase_given:
        breath = breath * gate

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
    wh = white(-half, n + T.NOISE_TAPS - 1, T.SEED_HISS)
    flat, fall = _Lanes(n), _Lanes(n)
    for j in range(T.NOISE_TAPS):
        seg = wh[T.NOISE_TAPS - 1 - j:T.NOISE_TAPS - 1 - j + n]
        flat.add(j, _FLAT[j] * seg)
        fall.add(j, _FALL[j] * seg)
    flat, fall = flat.total(), fall.total()
    band = np.where(dn48 * T.SEAM_WIDTH >= T.LIVE, np.sqrt(dn48) * (lean48 * flat + (1.0 - lean48) * fall), 0.0)

    if parts:
        return low, harm, breath, band
    return ((low + T.HARM * harm) + T.BREATH * breath) + T.HISS * band
