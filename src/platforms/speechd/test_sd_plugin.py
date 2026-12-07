"""sd_brailab's optional voice plug-in, tested with a stand-in (test_tts_stub.c) whose samples say what it was
given.  Needs no TALKHUN0.COM and no real plug-in, so it runs anywhere the module builds:

  alone    with only a plug-in in the data folder the module loads, and the software reconstruction voice, by the
           voice table's name, is its one voice; the name the module gave it up to 2026-12-07 is still taken
  speak    the text reaches the plug-in as UTF-8 with SSML taken off, in blocks, at the plug-in's sample rate
  set      SSIP rate to the ten tempos (0 is the voice's own, 4), pitch to the three pitches, volume as a gain
           here, the plug-in's own volume left alone
  stop     STOP after a block ends the message with 703, and PAUSE too (#22); the next message is whole
  replies  every reply line is the one speech-dispatcher's own modules give (0.11.0 to 0.12.1): voices, also
           asked for with a language as 0.12 does, AUDIO, LOGLEVEL, SET
  lines    DEBUG ON and OFF are answered; a command that merely holds the word STOP does not stop the message;
           an unknown command and QUIT are answered
  absent   no plug-in, another interface version, a file that is no plug-in, missing data: no such voice, and
           the reason in the module's greeting when a file was there
  conf     BrailabTtsPlugin names a plug-in somewhere else
  keys     BrailabFurcsa and BrailabSound are the BraiLab PC voice's: this voice is the same with them and without
  two      (with a TALKHUN0.COM folder as the fourth argument) both voices, switching between them by the listed
           names and by the three old ones, none of which switches furcsa on; with both keys set the BraiLab PC
           voice is another sound at 48 kHz and this voice is sample for sample what it was, at its own rate

    python3 test_sd_plugin.py <sd_brailab> <stub .so> <stub of another version .so> [folder with TALKHUN0.COM]
"""
import os
import shutil
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sd_protocol import Module                              # noqa: E402

MODULE, STUB, STUB_OTHER = sys.argv[1], sys.argv[2], sys.argv[3]
TALKHUN = sys.argv[4] if len(sys.argv) > 4 else None
failures = []


def check(label, ok, detail=""):
    print("%-8s %s %s" % (label, "ok" if ok else "FAIL", detail))
    if not ok:
        failures.append(label)


def to100(ssip):
    return max(0, min(100, (ssip + 100) // 2))


def stub(text, rate=0, pitch=0, volume=100):
    """What the module must send for `text`: the stand-in's samples for the settings the module should hand it,
    turned by the module's gain."""
    r, p = to100(rate), to100(pitch)
    tempo = (r * 9 + 49) // 100
    pit = -1 if p <= 25 else 1 if p >= 75 else 0
    gain = 0.25 + to100(volume) / 100.0
    out = []
    for b in text.encode("utf-8"):
        v = b * 64 + tempo * 4 + (pit + 1)
        for i in range(80):
            x = max(-32767.0, min(32767.0, (-v if i & 1 else v) * gain))
            out.append(int(x + 0.5) if x >= 0 else -int(-x + 0.5))
    return struct.pack("<%dh" % len(out), *out)


def folder(plugin=STUB, data=True, talkhun=False, name="libbrailab_tts.so"):
    d = tempfile.mkdtemp(prefix="sdplugin")
    if plugin:
        shutil.copy(plugin, os.path.join(d, name))
    if data:
        with open(os.path.join(d, "binadata.bin"), "wb") as f:
            f.write(b"stand-in")
    if talkhun:
        shutil.copy(os.path.join(TALKHUN, "TALKHUN0.COM"), d)
    return d


def same(label, got, want):
    check(label, got == want and len(want) > 1000, "%d samples" % (len(want) // 2)
          if got == want else "got %d, want %d samples" % (len(got) // 2, len(want) // 2))


TTS_NAME = "BraiLab (software reconstruction)"          # the voice table's name for brailab:tts
PC_NAME = "BraiLab PC (PCF8200 emulation)"              # and for brailab:pc
TTS = b"200-" + TTS_NAME.encode() + b"\thu\t"           # no variant: Orca 51 shows it as the name (#24)
KEYS = "BrailabFurcsa 1\nBrailabSound bright\n"
LISTED = b"200 OK VOICE LIST SENT"
TEXT = "Jó napot kívánok, árvíztűrő tükörfúrógép."

m = Module(MODULE, folder())
check("alone", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and any(b"plug-in is loaded" in l for l in m.init),
      b" | ".join(m.init).decode())
check("voices", m.voices() == [TTS, LISTED])
check("voices12", m.voices("hu") == [TTS, LISTED] and m.voices("hu-HU none") == [TTS, LISTED]
      and m.voices("en") == [b"304 CANT LIST VOICES"] and m.voices("hun") == [b"304 CANT LIST VOICES"],
      "LIST VOICES with a language, as speech-dispatcher 0.12 sends it")
check("audio", m.block("AUDIO", "audio_output_method=server") == (b"207 OK RECEIVING AUDIO SETTINGS", b"203 OK AUDIO INITIALIZED"))
check("loglevel", m.block("LOGLEVEL", "log_level=3") == (b"207 OK RECEIVING LOGLEVEL SETTINGS", b"203 OK LOGLEVEL SET"))
pcm, end = m.speak(TEXT)
same("speak", pcm, stub(TEXT))
check("end", end == b"702 END" and m.rate == 10000, "%s at %s Hz" % (end.decode(), m.rate))
pcm, end = m.speak("<speak>Egy &amp; <mark name=\"x\"/>kettő &lt;három&gt;</speak>")
same("ssml", pcm, stub("Egy & kettő <három>"))
long_text = "Hosszabb szöveg, több blokkra. " * 12
same("blocks", m.speak(long_text)[0], stub(long_text))
for rate, tempo in ((-100, 0), (-80, 1), (0, 4), (12, 5), (100, 9)):
    m.set(rate=rate)
    pcm = m.speak(TEXT)[0]
    same("rate%d" % rate, pcm, stub(TEXT, rate=rate))
    check("tempo%d" % tempo, struct.unpack("<h", pcm[:2])[0] == int((ord("J") * 64 + tempo * 4 + 1) * 1.25 + 0.5))
m.set(rate=0)
for pitch in (-100, -50, -48, 0, 48, 50, 100):
    m.set(pitch=pitch)
    same("pitch%d" % pitch, m.speak(TEXT)[0], stub(TEXT, pitch=pitch))
m.set(pitch=0)
for volume in (-100, -40, 0, 60, 100):
    m.set(volume=volume)
    same("vol%d" % volume, m.speak(TEXT)[0], stub(TEXT, volume=volume))
m.set(volume=100)
stop_text = "Ezt a hosszú üzenetet megállítjuk, mielőtt a végére érne. " * 40
pcm, end = m.speak(stop_text, stop_after=1)
check("stop", end == b"703 STOP" and 0 < len(pcm) < len(stub(stop_text)), "%s after %d of %d samples"
      % (end.decode(), len(pcm) // 2, len(stub(stop_text)) // 2))
same("after", m.speak(TEXT)[0], stub(TEXT))
pcm, end = m.speak(stop_text, stop_after=1, stop_with="PAUSE")
check("pause", end == b"703 STOP" and 0 < len(pcm) < len(stub(stop_text)), "%s after %d of %d samples"
      % (end.decode(), len(pcm) // 2, len(stub(stop_text)) // 2))
same("p_after", m.speak(TEXT)[0], stub(TEXT))
check("debug", m.command("DEBUG ON /tmp/sd_brailab.log") == b"200 OK DEBUGGING ON"
      and m.command("DEBUG OFF") == b"200 OK DEBUGGING OFF" and m.command("DEBUG") == b"302 ERROR BAD SYNTAX")
# a command that only holds the words, arriving while the module speaks: the message is said to the end
pcm, end = m.speak(long_text, stop_after=1, stop_with="DEBUG ON /tmp/STOP-PAUSE-CANCEL.log")
same("dbg_mid", pcm, stub(long_text))
check("dbg_end", end == b"702 END" and m.line() == b"200 OK DEBUGGING ON", end.decode())
check("unknown", m.command("NO SUCH COMMAND") == b"300 ERR UNKNOWN COMMAND")
same("char", m.speak("b" * 20, cmd="CHAR")[0], stub("b" * 20))
same("key", m.speak("control_alt_delete", cmd="KEY")[0], stub("kontrol alt dilít"))      # Hungarian words (#28)
same("key_kp", m.speak("shift_kp-5", cmd="KEY")[0], stub("sift numerikus 5"))
same("key__", m.speak("_", cmd="KEY")[0], stub("aláhúzás"))
check("key_lt", m.speak("<", cmd="KEY")[0] == stub("<") != b"", "KEY < is said, not taken for SSML (#23)")
same("char_sp", m.speak("space", cmd="CHAR")[0], stub("szóköz"))
check("char_lt", m.speak("a<b&c", cmd="CHAR")[0] == stub("a<b&c"), "CHAR a<b&c whole, no SSML taken off")
pcm, end = m.speak("")
check("empty", pcm == b"" and end == b"702 END")
for label, name in (("novoice", "BraiLab PC"),          # a voice this module hasn't got: its default
                    ("novoice2", PC_NAME), ("name", TTS_NAME), ("old_name", "BraiLab TTS")):
    m.set(synthesis_voice=name)
    same(label, m.speak(TEXT)[0], stub(TEXT))
check("quit", m.quit() == b"210 OK QUIT" and m.p.returncode == 0)
# the BraiLab PC voice's two settings, with no BraiLab PC voice: the module loads and this voice is as it was
m = Module(MODULE, folder(), conf=KEYS)
check("keys", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and m.voices() == [TTS, LISTED], b" | ".join(m.init).decode())
same("keys_say", m.speak(TEXT)[0], stub(TEXT))
check("keys_hz", m.rates == {10000} and max(m.blocks) <= 4000, "blocks at %s Hz, the longest %d samples"
      % (sorted(m.rates), max(m.blocks)))
m.quit()

for label, d, want in (("absent", folder(plugin=None), None),
                       ("version", folder(plugin=STUB_OTHER), b"version"),
                       ("notlib", folder(plugin=__file__), b"the software reconstruction voice"),
                       ("nodata", folder(data=False), b"did not open")):
    m = Module(MODULE, d)
    why = b" | ".join(m.init)
    ok = m.init[-1] == b"399 ERR CANT INIT MODULE" and (want is None and b"reconstruction" not in why
                                                         or want is not None and want in why)
    check(label, ok, why.decode(errors="replace")[:150])
    m.p.wait(10)

elsewhere = folder(name="another_name.so")
m = Module(MODULE, folder(plugin=None), conf='BrailabTtsPlugin "%s"\n' % os.path.join(elsewhere, "another_name.so"))
check("conf", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and m.voices() == [TTS, LISTED])
same("confsay", m.speak(TEXT)[0], stub(TEXT))
m.quit()
# its data files beside it, none in the data folder: found there (#31)
m = Module(MODULE, folder(plugin=None, data=False),
           conf='BrailabTtsPlugin "%s"\n' % os.path.join(elsewhere, "another_name.so"))
check("conf_own", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and m.voices() == [TTS, LISTED],
      b" | ".join(m.init).decode()[:160])
m.quit()
# a path that is not there, and a bare name: refused with a reason (#31)
for label, path, want in (("conf_gone", "/nonexistent/libbrailab_tts.so", b"is not there"),
                          ("conf_bare", "libbrailab_tts.so", b"not a path")):
    m = Module(MODULE, folder(plugin=None, data=False), conf='BrailabTtsPlugin "%s"\n' % path)
    why = b" | ".join(m.init)
    check(label, m.init[-1] == b"399 ERR CANT INIT MODULE" and want in why, why.decode(errors="replace")[:160])
    m.p.wait(10)
# a config line longer than the reader's buffer (1,199 characters) is skipped whole (#32): read in two, its tail
# was a line of its own, here one that names a plug-in that is not there, after the good one
m = Module(MODULE, folder(plugin=None, data=False),
           conf='BrailabTtsPlugin "%s"\n' % os.path.join(elsewhere, "another_name.so")
           + "#" + "x" * 1198 + 'BrailabTtsPlugin "/nonexistent/x.so"\n')
check("conf_long", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and m.voices() == [TTS, LISTED],
      b" | ".join(m.init).decode()[:160])
m.quit()

if TALKHUN:
    PC = b"200-" + PC_NAME.encode() + b"\thu\t"
    m = Module(MODULE, folder(talkhun=True))
    voices = m.voices()
    check("two", voices == [PC, TTS, LISTED], repr(voices))
    first, end = m.speak(TEXT)                          # the default voice is still the BraiLab PC
    check("default", first != stub(TEXT) and len(first) > 20000 and m.rates == {10000})
    m.set(synthesis_voice=TTS_NAME)
    same("switch", m.speak(TEXT)[0], stub(TEXT))
    m.set(synthesis_voice=PC_NAME)
    check("back", m.speak(TEXT)[0] == first, "the first voice says it as it did before")
    # the names the module listed up to 2026-12-07, which a client may have stored: each is still its voice, and
    # the furcsa one is the BraiLab PC voice as it is set, not furcsa
    m.set(synthesis_voice="BraiLab TTS")
    same("old_tts", m.speak(TEXT)[0], stub(TEXT))
    m.set(synthesis_voice="BraiLab PC furcsa")
    check("old_furc", m.speak(TEXT)[0] == first, "the old furcsa name is the BraiLab PC voice, furcsa off")
    m.set(synthesis_voice="BraiLab TTS")
    m.speak(TEXT)
    m.set(synthesis_voice="BraiLab PC")
    check("old_pc", m.speak(TEXT)[0] == first, "the old name is the BraiLab PC voice")
    m.set(synthesis_voice=TTS_NAME)
    m.speak(TEXT)
    m.set(synthesis_voice="NULL")                       # a client that names no voice: the default, not the last (#24)
    check("null", m.speak(TEXT)[0] == first, "synthesis_voice=NULL is the default voice")
    m.quit()
    # both keys set: the BraiLab PC voice is furcsa and bright, at 48 kHz; the reconstruction is what it was, sample
    # for sample, at its own rate and in its own blocks; and back
    m = Module(MODULE, folder(talkhun=True), conf=KEYS)
    check("k_two", m.voices() == [PC, TTS, LISTED])
    pc, end = m.speak(TEXT)
    check("k_pc", pc != first and len(pc) > 4 * 20000 and m.rates == {48000},
          "%d samples at %s Hz (%d without the keys)" % (len(pc) // 2, sorted(m.rates), len(first) // 2))
    for label, name in (("k_tts", TTS_NAME), ("k_old", "BraiLab TTS")):
        m.set(synthesis_voice=name)
        same(label, m.speak(TEXT)[0], stub(TEXT))
        check(label + "_hz", m.rates == {10000} and max(m.blocks) <= 4000, "blocks at %s Hz, the longest %d samples"
              % (sorted(m.rates), max(m.blocks)))
    for rate, pitch, volume in ((40, -100, 20), (-100, 100, -40)):
        m.set(rate=rate, pitch=pitch, volume=volume)
        same("k_set%d" % rate, m.speak(TEXT)[0], stub(TEXT, rate=rate, pitch=pitch, volume=volume))
    m.set(rate=0, pitch=0, volume=100)
    pcm, end = m.speak(stop_text, stop_after=1)
    check("k_stop", end == b"703 STOP" and 0 < len(pcm) < len(stub(stop_text)), end.decode())
    same("k_after", m.speak(TEXT)[0], stub(TEXT))
    m.set(synthesis_voice=PC_NAME)
    check("k_back", m.speak(TEXT)[0] == pc and m.rates == {48000}, "the BraiLab PC voice as it was set, at 48 kHz")
    m.quit()
    m = Module(MODULE, folder(plugin=STUB_OTHER, talkhun=True))
    check("refused", m.init[-1] == b"299 OK LOADED SUCCESSFULLY" and m.voices() == [PC, LISTED]
          and any(b"not offered" in l and b"version" in l for l in m.init), b" | ".join(m.init).decode()[:160])
    m.quit()

print("FAILED: " + ", ".join(failures) if failures else "all passed")
sys.exit(1 if failures else 0)
