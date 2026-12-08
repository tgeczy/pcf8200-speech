# -*- coding: utf-8 -*-
"""The audio core in C (csrc/pcf8200.c), with the same interface as pcf8200_core.Core.

pcf8200_core.py stays the reference: research and tuning happen there, and
tests/test_native.py holds the two together.  The parameters are the reference's,
passed down as one struct, so there is nothing to keep in step by hand.
"""
import ctypes
import os
import platform
import struct

import numpy as np

try:
    from . import pcf8200_core as core
except ImportError:
    import pcf8200_core as core

MAX_FORMANTS = 5
_c_double_p = ctypes.POINTER(ctypes.c_double)


class _Params(ctypes.Structure):
    """Mirror of pcf8200_params (csrc/pcf8200.h): all doubles, in the header's order."""
    _fields_ = [("rate", ctypes.c_double), ("source_tilt_hz", ctypes.c_double),
                ("noise_gain", ctypes.c_double),
                ("noise_lowpass_hz", ctypes.c_double * core.NOISE_POLES),
                ("clean_from_hz", ctypes.c_double),
                ("clean_to_hz", ctypes.c_double), ("harmonic_fade", ctypes.c_double),
                ("lowpass", ctypes.c_double), ("lp_sos", ctypes.c_double * 10),
                ("highpass_hz", ctypes.c_double), ("gain", ctypes.c_double),
                ("knee", ctypes.c_double), ("seed", ctypes.c_double)]


def params(source_tilt=core.TILT_HZ, noise_gain=core.NOISE_GAIN, seed=core.SEED,
           lowpass=False, highpass=core.HIGHPASS_HZ, gain=1.0, knee=0.0,
           noise_lowpass=core.NOISE_LOWPASS_HZ):
    """The struct for these Core arguments."""
    p = _Params()
    p.rate = core.RATE
    p.source_tilt_hz = source_tilt or 0.0
    p.noise_gain = noise_gain
    corners = [float(hz) for hz in (noise_lowpass or ()) if hz]
    if len(corners) > core.NOISE_POLES:
        raise ValueError("noise_lowpass: at most %d corners" % core.NOISE_POLES)
    p.noise_lowpass_hz[:] = corners + [0.0] * (core.NOISE_POLES - len(corners))
    p.clean_from_hz = core.CLEAN_FROM_HZ
    p.clean_to_hz = core.CLEAN_TO_HZ
    p.harmonic_fade = core.HARMONIC_FADE
    p.lowpass = 1.0 if lowpass else 0.0
    p.lp_sos[:] = core.LP_SOS[0] + core.LP_SOS[1]
    p.highpass_hz = highpass or 0.0
    p.gain = gain
    p.knee = knee or 0.0
    p.seed = seed & 0xFFFFFFFF
    return p


def _lib_path():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_bin")
    if os.name == "nt":
        return os.path.join(here, "x64" if struct.calcsize("P") == 8 else "x86", "pcf8200.dll")
    return os.path.join(here, "linux-" + platform.machine(), "libpcf8200.so")


_lib = None


def load():
    """The library, or None if it isn't here."""
    global _lib
    if _lib is None:
        path = _lib_path()
        if not os.path.exists(path):
            return None
        lib = ctypes.CDLL(path)
        lib.pcf8200_init.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(_Params)]
        lib.pcf8200_run.argtypes = [ctypes.c_void_p, _c_double_p, _c_double_p, _c_double_p,
                                    _c_double_p, _c_double_p, ctypes.c_int, _c_double_p]
        lib.pcf8200_run.restype = None
        lib.pcf8200_phase.argtypes = [ctypes.c_void_p]
        lib.pcf8200_phase.restype = ctypes.c_double
        lib.pcf8200_noise_state.argtypes = [ctypes.c_void_p]
        lib.pcf8200_noise_state.restype = ctypes.c_uint32
        lib.pcf8200_tracker_init.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Params), ctypes.c_int,
                                             ctypes.c_int, ctypes.c_int, ctypes.c_double,
                                             ctypes.c_int]
        lib.pcf8200_tracker_init.restype = None
        lib.pcf8200_tracker_pitch.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.pcf8200_tracker_pitch.restype = None
        lib.pcf8200_tracker_speed.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.pcf8200_tracker_speed.restype = None
        lib.pcf8200_tracker_hold.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.pcf8200_tracker_hold.restype = None
        lib.pcf8200_tracker_length.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.pcf8200_tracker_frame.argtypes = [ctypes.c_void_p, ctypes.c_char_p, _c_double_p,
                                              _c_double_p, _c_double_p, _c_double_p, _c_double_p,
                                              ctypes.c_int]
        lib.pcf8200_run_split.argtypes = [ctypes.c_void_p] * 3 + [_c_double_p] * 5 + [ctypes.c_int] \
            + [_c_double_p] * 3
        lib.pcf8200_run_split.restype = None
        lib.pcf8200_bright_create.restype = ctypes.c_void_p
        lib.pcf8200_bright_destroy.argtypes = [ctypes.c_void_p]
        lib.pcf8200_bright_destroy.restype = None
        lib.pcf8200_bright_reset.argtypes = [ctypes.c_void_p]
        lib.pcf8200_bright_reset.restype = None
        lib.pcf8200_bright_push.argtypes = [ctypes.c_void_p, _c_double_p, _c_double_p, _c_double_p,
                                            ctypes.c_int, _c_double_p]
        lib.pcf8200_bright_flush.argtypes = [ctypes.c_void_p, _c_double_p]
        _lib = lib
    return _lib


def _doubles(a):
    return a.ctypes.data_as(_c_double_p)


class NativeTracker:
    """Frames to per-sample parameters, in C.  honour_fs=True is what the library's
    PCF8200 does; honour_fs=False is the add-on's voice, which ignores the FS bits."""

    def __init__(self, female=False, honour_fs=True, flat_pitch=False, time_scale=1.0,
                 pitch_byte=46):
        self.lib = load()
        self.nf = 4 if female else 5
        self._state = ctypes.create_string_buffer(self.lib.pcf8200_tracker_size())
        self._params = params()
        self.lib.pcf8200_tracker_init(self._state, ctypes.byref(self._params), int(female),
                                      int(honour_fs), int(flat_pitch), time_scale, pitch_byte)

    def pitch(self, byte):
        self.lib.pcf8200_tracker_pitch(self._state, byte)

    def speed(self, fs):
        self.lib.pcf8200_tracker_speed(self._state, fs)

    def hold(self, samples):
        """No formant moves faster than across a standard frame of `samples` samples
        (csrc/pcf8200.h, pcf8200_tracker_hold); 0 is the chip itself.  The window is set
        by the speed and time scale in force at this call."""
        self.lib.pcf8200_tracker_hold(self._state, int(samples))

    def frame(self, data):
        """(voice_amp, pitch, noise_amp, fc, bw) for one 5-byte frame."""
        data = bytes(data)
        if len(data) != 5:                  # the C reads five bytes, whatever it is given (#42)
            raise ValueError("a PCF8200 frame is 5 bytes")
        n = self.lib.pcf8200_tracker_length(self._state, data)
        voice_amp = np.empty(n)
        noise_amp = np.empty(n)
        pitch = np.empty(n)
        fc = np.empty((self.nf, n))
        bw = np.empty((self.nf, n))
        self.lib.pcf8200_tracker_frame(self._state, data, _doubles(voice_amp),
                                       _doubles(noise_amp), _doubles(pitch), _doubles(fc),
                                       _doubles(bw), n)
        return voice_amp, pitch, noise_amp, fc, bw


class NativeCore:
    """core.Core, in C."""

    def __init__(self, nf, **kw):
        self.lib = load()
        if self.lib is None:
            raise OSError("no native library at " + _lib_path())
        self.nf = nf
        self._state = ctypes.create_string_buffer(self.lib.pcf8200_core_size())
        self._params = params(**kw)
        if int(nf) < 1:
            raise ValueError("nf must be at least 1 (a chip has formants)")
        if self.lib.pcf8200_init(self._state, nf, ctypes.byref(self._params)):
            raise ValueError("nf must be 1 to %d" % MAX_FORMANTS)

    @property
    def phase(self):
        return self.lib.pcf8200_phase(self._state)

    @property
    def noise_state(self):
        return self.lib.pcf8200_noise_state(self._state)

    def run(self, amp, pitch, voiced, fc, bw, noise_amp=None):
        n = len(amp)
        if n == 0:
            return np.zeros(0)
        if noise_amp is None:               # one amplitude, for the source `voiced` names
            voiced = np.asarray(voiced, bool)
            noise_amp = np.where(voiced, 0.0, amp)
            amp = np.where(voiced, amp, 0.0)
        amp = np.ascontiguousarray(amp, dtype=float)
        noise_amp = np.ascontiguousarray(noise_amp, dtype=float)
        pitch = np.ascontiguousarray(pitch, dtype=float)
        fc = np.ascontiguousarray(fc, dtype=float)
        bw = np.ascontiguousarray(bw, dtype=float)
        out = np.empty(n)
        self.lib.pcf8200_run(self._state, _doubles(amp), _doubles(noise_amp), _doubles(pitch),
                             _doubles(fc), _doubles(bw), n, _doubles(out))
        return out


def run_split(c, voiced, hiss, amp, pitch, fc, bw, noise_amp):
    """c.run(amp, pitch, None, fc, bw, noise_amp), and what each source gives alone, from three
    NativeCores made alike: (the audio, the voiced part, the hiss).  csrc/pcf8200.h, pcf8200_run_split."""
    n = len(amp)
    amp, noise_amp, pitch, fc, bw = (np.ascontiguousarray(a, dtype=float) for a in (amp, noise_amp, pitch, fc, bw))
    out, out_voiced, out_hiss = np.empty(n), np.empty(n), np.empty(n)
    if n:
        c.lib.pcf8200_run_split(c._state, voiced._state, hiss._state, _doubles(amp), _doubles(noise_amp),
                                _doubles(pitch), _doubles(fc), _doubles(bw), n, _doubles(out),
                                _doubles(out_voiced), _doubles(out_hiss))
    return out, out_voiced, out_hiss


class NativeBright:
    """The bright stage in C (csrc/pcf8200_bright.c): bright.render, a block at a time."""

    FLUSH_ROOM = 13 * 240

    def __init__(self):
        self.lib = load()
        if self.lib is None:
            raise OSError("no native library at " + _lib_path())
        self._state = self.lib.pcf8200_bright_create()
        if not self._state:
            raise MemoryError("pcf8200_bright_create")

    def __del__(self):
        if getattr(self, "_state", None):
            self.lib.pcf8200_bright_destroy(self._state)
            self._state = None

    def reset(self):
        self.lib.pcf8200_bright_reset(self._state)

    def push(self, y, hiss, voiced=None):
        """The next samples of the utterance, at 10 kHz; what is ready, at 48 kHz.  voiced: bright.render's."""
        y, hiss = np.ascontiguousarray(y, dtype=float), np.ascontiguousarray(hiss, dtype=float)
        n = len(y)
        if voiced is not None:
            voiced = np.ascontiguousarray(voiced, dtype=float)
        if len(hiss) != n or (voiced is not None and len(voiced) != n):
            raise ValueError("the inputs are one length")
        out = np.empty((n + 49) // 50 * 240)
        got = self.lib.pcf8200_bright_push(self._state, _doubles(y), _doubles(hiss),
                                           None if voiced is None else _doubles(voiced), n, _doubles(out))
        return out[:got]

    def flush(self):
        """The rest of the utterance; the stage is then ready for the next."""
        out = np.empty(self.FLUSH_ROOM)
        return out[:self.lib.pcf8200_bright_flush(self._state, _doubles(out))]

    def render(self, y, hiss, voiced=None, block=None):
        """One utterance, pushed `block` samples at a time (all at once when None)."""
        n = len(y)
        block = block or max(n, 1)
        out = [self.push(y[i:i + block], hiss[i:i + block], None if voiced is None else voiced[i:i + block])
               for i in range(0, n, block)]
        return np.concatenate(out + [self.flush()])
