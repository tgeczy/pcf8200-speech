"""What Windows' speech layers do with the rates the BraiLab voices speak at -- measured, not assumed.

The emulated voice speaks at 10,000 Hz (48,000 Hz with the bright sound, which is a setting now: this script speaks
each listed voice with no settings, so it measures the 10,000 Hz format only), and 10,000 Hz is none of SAPI's own SPSF_
formats: the engine declares it as a plain WAVEFORMATEX.  This registers the DEVELOPMENT build (build.ps1 -Dev: its
own COM class, tokens named "... (development)") machine-wide, has every voice speak into wave files from a 64-bit
and from a 32-bit PowerShell (test_sapi.ps1; nothing goes to a device) -- through SAPI itself (sapi.dll's SpVoice)
and through System.Speech, which has an engine site and a converter of its own -- takes the registration away again
whatever happened, and shows that the voice tokens and the COM class are as they were.  Then it reads the files:

  accepted     Speak succeeded on each layer, and the engine's own log (BRAILAB_SAPI_TEST_LOG) shows which rate it
               was asked for, which rate it declared, and that Speak was handed the declared one every time;
  native       a wave file asked for at the engine's own rate holds the engine's samples byte for byte (the same
               request through sapi_harness.exe), so the layer passed them through;
  default      the layer's own wave format, where its converter does the work: its rate, and for a 10 kHz voice how
               much of the file's energy lies above 5 kHz (the source has none there: whatever is there is the
               converter's images), against a band-limited conversion of the same samples and against straight-line
               interpolation; for a 48 kHz voice, how far the file is from a band-limited conversion.

This is the wave-file path.  What a program's own audio output does with 10 kHz is that program's (NVDA from 2025.1
takes the engine's format as it is and plays it through its own player).

Run elevated (it writes HKLM), with numpy and scipy in the Python that runs it:

    python src/platforms/sapi/test/measure_sapi_format.py [--keep <folder for the wave files>]
"""
import ctypes
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
import winreg

import numpy as np
from scipy.signal import correlate, resample_poly

from harness import ARCHES, STAGE, S, req, speak, voices

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = "Ez egy hosszabb mondat a BraiLab hangjan, hogy legyen mit merni."      # test_sapi.ps1's
DEV_CLSID = "{03d5069c-7e7f-4c7a-8b8c-d1e4150efbce}"
WINDIR = os.environ["SystemRoot"]
POWERSHELL = {64: os.path.join(WINDIR, "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
              32: os.path.join(WINDIR, "SysWOW64", "WindowsPowerShell", "v1.0", "powershell.exe")}
LAYERS = (("sapi", "SAPI (sapi.dll)"), ("net", "System.Speech"))


def registry_state():
    """Every voice token's name and whether the development class is there, in both registry views."""
    out = []
    for view, flag in (("64", winreg.KEY_WOW64_64KEY), ("32", winreg.KEY_WOW64_32KEY)):
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Speech\Voices\Tokens", 0,
                            winreg.KEY_READ | flag) as k:
            names = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Classes\CLSID" + "\\" + DEV_CLSID, 0,
                                           winreg.KEY_READ | flag))
            cls = True
        except OSError:
            cls = False
        out.append((view, sorted(names), cls))
    return out


def register(how):
    r = subprocess.run([POWERSHELL[64], "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(STAGE, "register.ps1"), how, "-Dev"], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def read_wav(path):
    """(rate, the data chunk).  Read by hand: SAPI writes an 18-byte format chunk, and a file a request never
    finished has no lengths in its header."""
    with open(path, "rb") as f:
        b = f.read()
    at = b.find(b"data")
    if b[:4] != b"RIFF" or at < 0 or int.from_bytes(b[22:24], "little") != 1 or int.from_bytes(b[34:36], "little") != 16:
        raise ValueError("%s is not a 16-bit mono wave file" % path)
    n = int.from_bytes(b[at + 4:at + 8], "little")
    return int.from_bytes(b[24:28], "little"), b[at + 8:at + 8 + n]


def db(x):
    return 10.0 * math.log10(max(x, 1e-30))


def above(x, rate, hz):
    """The share of x's energy above hz, in dB."""
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    freq = np.fft.rfftfreq(len(x), 1.0 / rate)
    return db(spec[freq > hz].sum() / max(spec.sum(), 1e-30))


def distance(got, model):
    """How far `got` is from `model`, in dB of the model's energy, once the two are lined up (a converter delays
    its output by some samples: the shift that fits best, found by correlation, within a tenth of a second)."""
    n = min(len(got), len(model))
    if n < 4096:
        return 0.0
    reach = min(n // 4, 4410)
    m = model[reach:n - reach]
    corr = correlate(got[:n], m, mode="valid")              # corr[k]: got[k:k+len(m)] against m
    lag = int(np.argmax(corr))
    g = got[lag:lag + len(m)]
    return db(((g - m) ** 2).sum() / max((m ** 2).sum(), 1e-30))


def main():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("run this elevated: it registers the development build machine-wide, and takes it away again")
    if not os.path.isfile(os.path.join(STAGE, "DEVELOPMENT.txt")):
        sys.exit("build the development stage first: powershell -File src\\platforms\\sapi\\build.ps1 -Dev")
    keep = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else None
    tmp = tempfile.mkdtemp(prefix="brailab_sapi_format_")
    before = registry_state()
    said = {}
    try:
        code, out = register("-Register")
        print("registered the development build (%d): %s" % (code, out.replace("\n", "; ")))
        if code:
            sys.exit("registration failed")
        for bits in (64, 32):
            log = os.path.join(tmp, "engine_%d.log" % bits)
            try:
                r = subprocess.run([POWERSHELL[bits], "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                    os.path.join(HERE, "test_sapi.ps1"), "-Stage", STAGE, "-OutDir", tmp, "-Dev"],
                                   capture_output=True, text=True, timeout=240,
                                   env=dict(os.environ, BRAILAB_SAPI_TEST_LOG=log))
                said[bits] = (r.returncode, r.stdout.strip().splitlines(), r.stderr.strip())
            except subprocess.TimeoutExpired:
                said[bits] = (-1, [], "no end after four minutes")
    finally:
        code, out = register("-Unregister")
        after = registry_state()
        print("unregistered (%d): %s" % (code, out.replace("\n", "; ")))
        print("the registry's voice tokens and the development class are as they were: %s" % (
            "yes" if after == before and not any(cls for _v, _n, cls in after) else "NO -- LOOK: %r" % (after,)))
    bad = 0
    for bits in (64, 32):
        arch = ARCHES[0] if bits == 64 else ARCHES[1]
        code, lines, err = said[bits]
        print("\n%d-bit PowerShell (exit %d)%s" % (bits, code, ": " + err if err else ""))
        for line in lines:
            print("   " + line)
        bad += code != 0
        log = []
        if os.path.isfile(os.path.join(tmp, "engine_%d.log" % bits)):
            with open(os.path.join(tmp, "engine_%d.log" % bits), encoding="utf-8") as f:
                log = f.read().splitlines()
        asked = sorted({ln.split("format: ")[1] for ln in log if "format: " in ln})
        refused = [ln for ln in log if "SAPI asked for" in ln]
        counts = sorted({ln.split("count=")[1] for ln in log if "write: " in ln})
        print("   the engine's log: %s" % "; ".join(asked))
        print("   Speak was handed a format other than the declared one %d times" % len(refused))
        print("   the count a request's first Writes came back with (4294967295: the site never said): %s" % ", ".join(counts))
        bad += len(refused)
        for voice, rate in voices().items():
            name = "%d_%s" % (bits, "".join(c if c.isalnum() else "_" for c in voice))
            spoke = sum(1 for ln in log if "speak done: voice=%s " % voice in ln and "ok=1 aborted=0" in ln)
            engine = speak(arch, [req([S(TEXT)], voice=voice)], tmp, name)[0]["pcm"]
            src = np.frombuffer(engine, dtype="<i2").astype(float)
            print("   %s (speaks %d Hz): %d requests reached the engine and were spoken to the end" % (voice, rate, spoke))
            bad += spoke < 6                     # three through each layer
            for layer, title in LAYERS:
                try:
                    nrate, native = read_wav(os.path.join(tmp, "%s_%s_native.wav" % (name, layer)))
                    drate, default = read_wav(os.path.join(tmp, "%s_%s_default.wav" % (name, layer)))
                except (OSError, ValueError) as e:
                    print("      %s: no wave file to read (%s)" % (title, e))
                    bad += 1
                    continue
                same = native == engine
                bad += not same or nrate != rate
                print("      %s, a file at the engine's rate: %d Hz, %d bytes; the engine's own %d bytes: %s" % (
                    title, nrate, len(native), len(engine), "the same, byte for byte" if same else "DIFFERENT"))
                got = np.frombuffer(default, dtype="<i2").astype(float)
                g = math.gcd(drate, rate)
                ideal = resample_poly(src, drate // g, rate // g)
                line = np.interp(np.arange(int(len(src) * drate / rate)) * (rate / drate), np.arange(len(src)), src)
                print("      %s, its own format: %d Hz, %d samples (the engine's %d at %d Hz are %d there)" % (
                    title, drate, len(got), len(src), rate, round(len(src) * drate / rate)))
                if drate > rate:
                    print("         energy above %d Hz: the file %.1f dB, a band-limited conversion %.1f dB, "
                          "straight-line interpolation %.1f dB (each of its own whole)" % (
                              rate // 2, above(got, drate, rate / 2), above(ideal, drate, rate / 2),
                              above(line, drate, rate / 2)))
                else:
                    print("         the engine's energy above %d Hz (what cannot fit in the file): %.1f dB of its whole" % (
                        drate // 2, above(src, rate, drate / 2)))
                print("         the file is %.1f dB from the band-limited conversion, %.1f dB from straight-line "
                      "interpolation" % (distance(got, ideal), distance(got, line)))
    if keep:
        os.makedirs(keep, exist_ok=True)
        for f in os.listdir(tmp):
            if f.endswith((".wav", ".log")):
                shutil.copy(os.path.join(tmp, f), keep)
        print("\nthe wave files and the engine's logs are in %s" % keep)
    shutil.rmtree(tmp, ignore_errors=True)
    print("\nmeasured: %s" % ("every voice spoke through both layers on both widths" if not bad else "%d things wrong" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
