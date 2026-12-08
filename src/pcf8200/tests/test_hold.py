# -*- coding: utf-8 -*-
"""The hold: no formant's frequency or bandwidth moves faster than it would across a standard frame
of a stated length (csrc/pcf8200.h, pcf8200_tracker_hold; pcf8200_core.py, Hold).

It exists for callers that squeeze frames with a time scale below anything the chip can do: there a
formant thrown across the band inside 5 or 6 ms makes the filters ring.  What these tests hold:

  - a held track is the mean of the window's values, summed oldest first, whatever the split;
  - the C tracker and the library's own decoder give the same tracks to the last bit, with the hold
    on, at several time scales and through speed changes;
  - a window of one is no hold: nothing at all is done, the tracks are the chip's own;
  - the window is one for the whole stream: where a short frame meets a long one the tracks do not
    step (a window taken from each frame's own length did exactly that, and made cracks of its own);
  - only the formants are held: the amplitudes and the pitch are as the frames state them.

    python -m pytest src/pcf8200/tests/test_hold.py
"""
import os
import random
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pcf8200 import PCF8200                                  # noqa: E402
from pcf8200 import pcf8200_core as core                      # noqa: E402
from pcf8200 import pcf8200_native as native                  # noqa: E402
from pcf8200 import protocol as P                             # noqa: E402

needs_c = pytest.mark.skipif(native.load() is None, reason="needs the built library")


def _plain_mean(x, window):
    """The definition, written out: each value with the window - 1 before it, the first value standing
    in for what was before the track."""
    x = list(x)
    before = [x[0]] * (window - 1)
    out = []
    for s in range(len(x)):
        seen = (before + x)[s:s + window]
        total = seen[0]
        for v in seen[1:]:
            total += v
        out.append(total / window)
    return np.array(out)


@pytest.mark.parametrize("window", [2, 3, 19, 36, 65, 256])
def test_a_held_track_is_the_mean_of_its_window(window):
    r = random.Random(window)
    x = np.array([r.uniform(100.0, 4800.0) for _ in range(700)])
    held = core.Hold(window).run(x)
    assert np.array_equal(held, _plain_mean(x, window))
    # a mean: it stays inside the values it is the mean of
    assert held.min() >= x.min() and held.max() <= x.max()
    # the control: this is not the track itself
    assert not np.array_equal(held, x)


@pytest.mark.parametrize("window", [2, 19, 65])
def test_any_split_of_a_track_gives_the_same_values(window):
    r = random.Random(7 * window)
    x = np.array([r.uniform(100.0, 4800.0) for _ in range(900)])
    whole = core.Hold(window).run(x)
    h = core.Hold(window)
    cuts = sorted(r.sample(range(1, 899), 12))
    parts = [h.run(x[a:b]) for a, b in zip([0] + cuts, cuts + [900])]
    assert np.array_equal(np.concatenate(parts), whole)
    # one sample at a time, too
    h = core.Hold(window)
    assert np.array_equal(np.concatenate([h.run(x[i:i + 1]) for i in range(900)]), whole)


def test_a_window_of_one_is_the_track_itself():
    x = np.array([1.0, 5.0, 2.0, 9.0])
    assert core.Hold(1).run(x) is not None and np.array_equal(core.Hold(1).run(x), x)
    assert core.hold_window(0, 80) == 1 and core.hold_window(80, 80) == 1 and core.hold_window(60, 80) == 1
    assert core.hold_window(80, 62) == 19 and core.hold_window(80, 45) == 36
    assert core.hold_window(10 ** 6, 45) == core.HOLD_MAX


def _commands(r, n):
    """A random command stream that opens with a pitch and a speed, as test_native.py's does."""
    out = [("pitch", r.randint(1, 255)), ("speed", r.randint(0, 3))]
    for _ in range(n):
        x = r.random()
        if x < 0.08:
            out.append(("pitch", r.randint(1, 255)))
        elif x < 0.15:
            out.append(("speed", r.randint(0, 3)))
        else:
            out.append(("frame", bytes(r.randrange(256) for _ in range(5))))
    return out


def _both(female, time_scale, hold, seed):
    """One random stream through the library's decoder and the C tracker, each with this hold:
    (the library's tracks, the C tracker's, the C tracker's with no hold)."""
    r = random.Random(seed)
    chip = PCF8200(voice="female" if female else "male")
    chip.time_scale = time_scale
    chip.hold = hold
    t = native.NativeTracker(female=female, honour_fs=True, time_scale=time_scale)
    bare = native.NativeTracker(female=female, honour_fs=True, time_scale=time_scale)
    got, plain, first = [], [], True
    for kind, val in _commands(r, 60):
        if kind == "pitch":
            chip.pitch(val); t.pitch(val); bare.pitch(val)
        elif kind == "speed":
            chip.control(fs=val); t.speed(val); bare.speed(val)
        else:
            if first:
                t.hold(hold)                # as the library does: by the standard frame at the first frame
                first = False
            chip.frame(val)
            got.append(t.frame(val))
            plain.append(bare.frame(val))
    return chip.source_tracks(), got, plain, t.nf


def _joined(frames, which, i=None):
    return np.concatenate([f[which] if i is None else f[which][i] for f in frames])


@needs_c
@pytest.mark.parametrize("female", [False, True])
@pytest.mark.parametrize("time_scale", [0.35, 0.5, 0.6, 1.0])
@pytest.mark.parametrize("hold", [80, 128, 300, 5000])
def test_c_holds_as_the_library_does(female, time_scale, hold):
    """Sums in one order, no maths library: nothing may differ by even a bit."""
    moved = 0
    for seed in range(12):
        (fc, bw, voice_amp, noise_amp, p), got, plain, nf = _both(female, time_scale, hold, seed)
        if fc is None:
            continue
        assert np.array_equal(_joined(got, 0), voice_amp)
        assert np.array_equal(_joined(got, 1), p)
        assert np.array_equal(_joined(got, 2), noise_amp)
        for i in range(nf):
            assert np.array_equal(_joined(got, 3, i), fc[i])
            assert np.array_equal(_joined(got, 4, i), bw[i])
            moved += not np.array_equal(_joined(got, 3, i), _joined(plain, 3, i))
        # only the formants are held
        assert np.array_equal(_joined(got, 0), _joined(plain, 0))
        assert np.array_equal(_joined(got, 1), _joined(plain, 1))
        assert np.array_equal(_joined(got, 2), _joined(plain, 2))
    # ... and the hold did something in these streams, unless no speed's standard frame is shorter than it:
    # the chip's shortest is 8.8 ms, 88 samples, so at a time scale of one a hold of 80 is no hold at all
    assert bool(moved) == (hold > round(88 * time_scale)), moved


@needs_c
@pytest.mark.parametrize("female", [False, True])
@pytest.mark.parametrize("hold", [0, 1, 40])
def test_a_hold_no_longer_than_the_standard_frame_does_nothing(female, hold):
    """At a time scale of one the shortest standard frame is 88 samples: a hold of 40 has a window of one."""
    for seed in range(8):
        (fc, bw, voice_amp, noise_amp, p), got, plain, nf = _both(female, 1.0, hold, seed)
        if fc is None:
            continue
        for i in range(nf):
            assert np.array_equal(_joined(got, 3, i), _joined(plain, 3, i))
            assert np.array_equal(_joined(got, 4, i), _joined(plain, 4, i))
            assert np.array_equal(fc[i], _joined(plain, 3, i))
            assert np.array_equal(bw[i], _joined(plain, 4, i))


def _frame(f2, b2, fd):
    """A voiced frame with this F2 code, B2 code and length code, the rest steady."""
    return P.encode_frame(F1=10, F2=f2, F3=4, F4=4, F5=0, B1=2, B2=b2, B3=1, B4=1, B5=1, AM=9, PI=0, FD=fd)


@needs_c
def test_the_tracks_do_not_step_where_a_short_frame_meets_a_long_one():
    """The voice's own case: frames squeezed to 45 samples, a hold of 80.  F2 is thrown across the band in one
    short frame, then held through a frame five times as long.  The window is the stream's (36), not the long
    frame's own (which would be one): so after the short frame the track is still arriving, and no step in it
    is larger than the move divided by the window."""
    t = native.NativeTracker(female=False, honour_fs=False, time_scale=0.35)
    bare = native.NativeTracker(female=False, honour_fs=False, time_scale=0.35)
    t.hold(80)
    frames = [_frame(2, 7, 0), _frame(2, 7, 0), _frame(28, 0, 0), _frame(28, 0, 3), _frame(3, 6, 0), _frame(3, 6, 3)]
    got = [t.frame(f) for f in frames]
    raw = [bare.frame(f) for f in frames]
    assert [len(g[0]) for g in got] == [45, 45, 45, 224, 45, 224]
    for which in (3, 4):                                         # fc, bw
        held, stated = _joined(got, which, 1), _joined(raw, which, 1)
        move = np.abs(np.diff([stated[44], stated[134], stated[404]])).max()     # the two throws
        assert move > 500.0
        # as stated, a throw takes one short frame: its steps are the move over 45 samples
        assert np.abs(np.diff(stated)).max() == pytest.approx(move / 45.0, rel=0.02)
        # held, no step is larger than the move over the window ...
        assert np.abs(np.diff(held)).max() <= move / 36.0 * 1.0001
        # ... and the track is still on its way when the long frame begins (a window of the long frame's own,
        # one, would have put it on the stated value at once)
        for start in (135, 404):
            assert abs(held[start] - stated[start]) > move * 0.2
            assert abs(held[start + 40] - stated[start + 40]) < move * 1e-9
    # the first frame begins where it states: nothing before it to glide from
    assert np.array_equal(_joined(got, 3, 1)[:45], _joined(raw, 3, 1)[:45])
