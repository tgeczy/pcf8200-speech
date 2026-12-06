"""The bright stage's numbers: its filters and its mix.

    python pcf8200/csrc/gen_bright_tables.py           rewrite pcf8200_bright_tables.h from bright_tables.py
    python pcf8200/csrc/gen_bright_tables.py --check   exit 1 if the header is stale
    python pcf8200/csrc/gen_bright_tables.py --design  design everything again (needs scipy), rewrite both

bright_tables.py is the one copy: bright.py (the reference) imports it, and the header is its numbers written
out for C, so the two sides can not drift.  repr() gives the shortest decimal that reads back as the same double.
Designing again may move a last digit from one machine to the next; that is why it is its own step, done by hand
when the recipe changes, and why tests/test_bright.py compares a fresh design to the stored one with a tolerance.

What the stage does, and why each number is what it is, is in ../bright.py.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
TABLES = os.path.join(PACKAGE, "bright_tables.py")
HEADER = os.path.join(HERE, "pcf8200_bright_tables.h")

RATE_IN, RATE_OUT = 10000, 48000
UP, DOWN = 24, 5                      # 48000 / 10000
CROSS_LO, CROSS_HI = 4750.0, 5250.0   # the crossover between today's voice and the new band
TOP_LO, TOP_HI = 9500.0, 11000.0      # where the new band fades out
SEAM = (4400.0, 4900.0)               # the top of today's band, which the new band is scaled from
TILT_HIGH, TILT_LOW = (3600.0, 4700.0), (2200.0, 3300.0)
BAND_TAPS = 129
FAST_MS = 8.0
NOISE_TAPS = 383

#: The hiss band against continuing the hiss at the density it has at the top of today's band.  Chosen by ear,
#: 2026-11-29: at 1.0 it was "way too sharp".
HISS = 0.4

#: The level-to-8-kHz kind of hiss (sz) against the falling kind (s, cs), on top of HISS.  At 1.0 sz alone stood
#: out above the voice ("like a sore thumb", most of all in "csésze"); 9 dB down it blends in.  Chosen by ear,
#: 2026-12-06, from 1.0, 0.7, 0.5 and 0.35.
HISS_FLAT = 0.35

#: The mirror images (the second mode, experimental).  A D/A converter gives the voice's images above 5 kHz: at f,
#: what the voice has at 10 kHz - f.  The real box lets a little of them out: IMAGE_AT dB down at 6.25 kHz and
#: IMAGE_SLOPE dB more for each kilohertz, measured on recordings of it.  That slope is kept and the level turned
#: up by IMAGES, the level heard and passed as "experimental: brighter vowels, with aliasing" on 2026-11-29.
IMAGE_AT, IMAGE_SLOPE = 24.0, 8.5
IMAGE_FROM, IMAGE_FADE = (5000.0, 5250.0), (8500.0, 9500.0)   # gone before the image of the first formant
IMAGES = 13.0


def xfade_up(f):
    import numpy as np
    return np.where(f <= CROSS_LO, 0.0, np.where(f >= CROSS_HI, 1.0,
                    0.5 - 0.5 * np.cos(np.pi * (f - CROSS_LO) / (CROSS_HI - CROSS_LO))))


def top_fade(f):
    import numpy as np
    return np.where(f <= TOP_LO, 1.0, np.where(f >= TOP_HI, 0.0,
                    0.5 + 0.5 * np.cos(np.pi * (f - TOP_LO) / (TOP_HI - TOP_LO))))


def noise_shapes(f):
    """The hiss's two spectra: level to 8 kHz then falling (sz), and falling from 5 kHz on (s, cs)."""
    import numpy as np
    g = xfade_up(f) * top_fade(f)
    return {"NOISE_FLAT": g * np.where(f > 8000.0, (8000.0 / np.maximum(f, 1.0)) ** 2, 1.0),
            "NOISE_FALL": g * (5000.0 / np.maximum(f, 5000.0)) ** 2}


def _sampled_fir(mag, taps, beta):
    """A linear-phase FIR with the magnitude `mag` (on rfft's grid), by frequency sampling."""
    import numpy as np
    h = np.fft.irfft(mag)
    h = np.roll(h, taps // 2)[:taps]
    return h * np.kaiser(taps, beta)


def design():
    import numpy as np
    from scipy.signal import butter, sosfreqz, firwin, kaiserord
    t = {}
    # 10 kHz to 48 kHz: one steep low-pass at 240 kHz, gain 24 for the zeros between the samples
    n, beta = kaiserord(80.0, (CROSS_HI - CROSS_LO) / (0.5 * RATE_IN * UP))
    n |= 1
    t["UP"] = firwin(n, 0.5 * (CROSS_LO + CROSS_HI), window=("kaiser", beta), fs=RATE_IN * UP) * UP
    # the bands the follower listens in: a 4-pole Butterworth band-pass run both ways, as one FIR
    nfft = 4096
    for name, (lo, hi) in (("BAND_SEAM", SEAM), ("BAND_HIGH", TILT_HIGH), ("BAND_LOW", TILT_LOW)):
        _, h = sosfreqz(butter(4, [lo, hi], "band", fs=RATE_IN, output="sos"),
                        worN=np.linspace(0, np.pi, nfft // 2 + 1))
        t[name] = _sampled_fir(np.abs(h) ** 2, BAND_TAPS, 6.0)
    w = np.hanning(int(FAST_MS * RATE_IN / 1000.0) | 1)
    t["FAST"] = w / w.sum()
    # the noises: white noise in (uniform, variance 1/3), a density of 1 per hertz just above the crossover out
    nfft = 16384
    f = np.fft.rfftfreq(nfft, 1.0 / RATE_OUT)
    ref = (f >= 5300.0) & (f < 5700.0)
    for name, shape in noise_shapes(f).items():
        scale = math.sqrt(3.0 * (RATE_OUT / 2.0) / np.mean(shape[ref] ** 2))
        t[name] = _sampled_fir(shape * scale, NOISE_TAPS, 6.0)
    # the mirror images: the same kind of filter as UP (at 240 kHz, the same length and centre, so the two
    # stay in step), passing 5 to 9.5 kHz where UP passes 0 to 5
    nfft = 1 << 18
    f = np.fft.rfftfreq(nfft, 1.0 / (RATE_IN * UP))
    shape = np.where((f > IMAGE_FROM[0]) & (f < 2 * 0.5 * RATE_IN),
                     10 ** (-(IMAGE_AT + IMAGE_SLOPE * (f - 6250.0) / 1000.0) / 20.0), 0.0)
    shape = shape * np.clip((f - IMAGE_FROM[0]) / (IMAGE_FROM[1] - IMAGE_FROM[0]), 0.0, 1.0) \
        * (1.0 - np.clip((f - IMAGE_FADE[0]) / (IMAGE_FADE[1] - IMAGE_FADE[0]), 0.0, 1.0))
    t["IMAGE"] = _sampled_fir(shape * UP, len(t["UP"]), 0.1102 * (100.0 - 8.7))
    return {k: [float(v) for v in a] for k, a in t.items()}


def constants(t):
    step_in = 50
    return [("RATE_IN", RATE_IN), ("RATE_OUT", RATE_OUT), ("UP_FACTOR", UP), ("DOWN_FACTOR", DOWN),
            ("STEP_IN", step_in), ("STEP_OUT", step_in * UP // DOWN), ("LATENCY_STEPS", 12),
            ("UP_TAPS", len(t["UP"])), ("UP_CENTRE", (len(t["UP"]) - 1) // 2),
            ("BAND_TAPS", BAND_TAPS), ("FAST_TAPS", len(t["FAST"])), ("NOISE_TAPS", NOISE_TAPS),
            ("SEAM_WIDTH", SEAM[1] - SEAM[0]),
            ("LIVE", 1e-14), ("TILT_OFFSET", 3.0), ("TILT_SPAN", 15.0),
            ("HISS", HISS), ("HISS_FLAT", HISS_FLAT), ("SEED_HISS", 0x7A3C59D1), ("IMAGE_TAPS", len(t["IMAGE"])), ("IMAGES", IMAGES)]


ARRAYS = ("UP", "BAND_SEAM", "BAND_HIGH", "BAND_LOW", "FAST", "NOISE_FLAT", "NOISE_FALL", "IMAGE")


def _wrap(values, indent):
    lines, line = [], indent
    for v in values:
        s = repr(v) + ", "
        if len(line) + len(s) > 118:
            lines.append(line.rstrip())
            line = indent
        line += s
    lines.append(line.rstrip().rstrip(","))
    return "\n".join(lines)


def tables_text(t):
    out = ['"""Generated by csrc/gen_bright_tables.py --design: do not edit.  The bright stage\'s numbers."""\n']
    for name, value in constants(t):
        out.append("%s = %s\n" % (name, ("0x%08X" % value) if name.startswith("SEED") else repr(value)))
    for name in ARRAYS:
        out.append("%s = [\n%s]\n" % (name, _wrap(t[name], "    ")))
    return "".join(out)


def header_text(mod):
    out = ["/* Generated by gen_bright_tables.py from ../bright_tables.py: do not edit. */\n",
           "#ifndef PCF8200_BRIGHT_TABLES_H\n#define PCF8200_BRIGHT_TABLES_H\n\n"]
    arrays = {name: getattr(mod, name) for name in ARRAYS}
    for name, _ in constants(arrays):
        value = getattr(mod, name)
        out.append("#define BRIGHT_%s %s\n" % (name, ("0x%08XU" % value) if name.startswith("SEED") else repr(value)))
    for name in ARRAYS:
        out.append("static const double BRIGHT_%s[%d] = {\n%s\n};\n" % (name, len(arrays[name]),
                                                                       _wrap(arrays[name], "    ")))
    out.append("\n#endif\n")
    return "".join(out)


def stored():
    sys.path.insert(0, os.path.dirname(PACKAGE))
    from pcf8200 import bright_tables
    return bright_tables


if __name__ == "__main__":
    if "--design" in sys.argv:
        with open(TABLES, "w", encoding="ascii", newline="\n") as f:
            f.write(tables_text(design()))
        print(TABLES)
    if "--check" in sys.argv:
        with open(HEADER, encoding="ascii", newline="") as f:
            if f.read().replace("\r\n", "\n") != header_text(stored()):
                sys.exit("pcf8200_bright_tables.h is stale: run gen_bright_tables.py")
    else:
        with open(HEADER, "w", encoding="ascii", newline="\n") as f:
            f.write(header_text(stored()))
        print(HEADER)
