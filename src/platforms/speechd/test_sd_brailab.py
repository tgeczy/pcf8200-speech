"""sd_brailab against speech-dispatcher's module protocol, every message's audio checked byte for byte.

The harness (sd_protocol.py) plays the server.  The reference is brailab_voice.py on the library the NVDA add-on uses, given what the NVDA
driver would give it, so the module must be the add-on's voice:

  init     INIT loads, LIST VOICES has the one voice a module without the plug-in has, by the voice table's name, in
           Hungarian
  speak    messages whole, including every Hungarian letter, typographic punctuation (UTF-8 to CWI-2 in C,
           against Python's codec) and a lone capital
  set      rate, pitch and volume from SET (SSIP -100..100 to the driver's 0..100)
  names    SET synthesis_voice takes the listed name and the three names the module listed up to 2026-12-07; the
           old furcsa name is the BraiLab PC voice and does not switch furcsa on
  stop     STOP after two blocks ends the message with 703, PAUSE too (#22), and the next message is whole and clean
  char     CHAR and KEY: key names in Hungarian words (#28), "<" said and not taken for SSML (#23)
  conf     BrailabIntonation 0 in the module's file, and this user's file winning over it
  furcsa   BrailabFurcsa 1 is the furcsa (weird) voice: the samples the "BraiLab PC furcsa" voice gave
  sound    BrailabSound bright and bright-images (and 1, 2): every block at 48 kHz, the reference's bright samples;
           with furcsa too; this user's file winning over the module's for both keys, either way round; a value
           that is none of a key's own is the key's default; STOP and PAUSE in a bright message, and the next one
           whole and clean

    python3 test_sd_brailab.py <sd_brailab> <folder with TALKHUN0.COM>
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "talkhun_emu"))
sys.path.insert(0, HERE)
import brailab_voice                                        # noqa: E402
import sd_protocol                                          # noqa: E402

MODULE, DATA = sys.argv[1], sys.argv[2]
with open(os.path.join(DATA, "TALKHUN0.COM"), "rb") as f:
    REF = brailab_voice.Voice(f.read())
failures = []
ORIGINAL, BRIGHT, IMAGES = brailab_voice.ORIGINAL, brailab_voice.BRIGHT, brailab_voice.BRIGHT_IMAGES


def to100(ssip):
    return max(0, min(100, (ssip + 100) // 2))


def reference(text, rate=0, pitch=0, volume=100, furcsa=False, intonation=True, bright=ORIGINAL):
    r, p, v = to100(rate), to100(pitch), to100(volume)
    return b"".join(REF.stream(text, pitch=2.0 ** ((p - 50.0) / 100.0), time_scale=0.9 - 0.55 * (r / 100.0),
                               furcsa=furcsa, intonation=intonation, gain=0.25 + v / 100.0, bright=bright))


def Module(conf=None, user_conf=None):
    return sd_protocol.Module(MODULE, DATA, conf, user_conf)


def check(label, ok, detail=""):
    print("%-8s %s %s" % (label, "ok" if ok else "FAIL", detail))
    if not ok:
        failures.append(label)


def same(label, got, want):
    check(label, got == want and len(want) > 1000, "%d samples" % (len(want) // 2)
          if got == want else "got %d, want %d samples" % (len(got) // 2, len(want) // 2))


def sent_at(label, m, hz, largest):
    """The last message's blocks: every one at `hz`, none longer than `largest` samples."""
    check(label, m.rates == {hz} and 0 < max(m.blocks) <= largest,
          "%d blocks at %s Hz, the longest %d samples" % (len(m.blocks), sorted(m.rates), max(m.blocks or [0])))


TEXTS = ["Jó napot kívánok.", "árvíztűrő tükörfúrógép, ÁRVÍZTŰRŐ TÜKÖRFÚRÓGÉP!",
         "Ez – mondta – „idézet”… tovább.", "A", "1234, 56. Mennyi az idő? Fél öt."]
PC = "BraiLab PC (PCF8200 emulation)"                   # the voice table's name for brailab:pc
LISTED = b"200 OK VOICE LIST SENT"

m = Module()
check("init", m.init[-1] == b"299 OK LOADED SUCCESSFULLY", m.init[-1].decode())
check("init_set", b"299-the BraiLab PC voice's settings: BrailabFurcsa 0, BrailabSound original" in m.init,
      "the greeting says what the settings came to")
voices = m.voices()
check("voices", voices == [b"200-" + PC.encode() + b"\thu\t", LISTED], repr(voices))      # no variant (#24)
for i, text in enumerate(TEXTS):
    pcm, end = m.speak(text)
    same("speak%d" % i, pcm, reference(text))
    check("end%d" % i, end == b"702 END", end.decode())
sent_at("hz", m, 10000, brailab_voice.BLOCK)
m.set(rate=40, pitch=-30, volume=20)
same("set", m.speak(TEXTS[0])[0], reference(TEXTS[0], rate=40, pitch=-30, volume=20))
m.set(rate=0, pitch=0, volume=100)
# every name a client may have stored is this voice, and none of them is furcsa
for label, name in (("name", PC), ("old_pc", "BraiLab PC"), ("old_furc", "BraiLab PC furcsa"), ("old_tts", "BraiLab TTS")):
    m.set(synthesis_voice=name)
    same(label, m.speak(TEXTS[0])[0], reference(TEXTS[0]))
check("furc_on", reference(TEXTS[0], furcsa=True) != reference(TEXTS[0]), "furcsa would have been other samples")
long_text = " ".join(["Egy hosszabb mondat, amely sokáig tart, és közben megállítjuk."] * 4)
pcm, end = m.speak(long_text, stop_after=2)
check("stop", end == b"703 STOP" and len(pcm) < len(reference(long_text)), end.decode())
same("after", m.speak(TEXTS[0])[0], reference(TEXTS[0]))
pcm, end = m.speak(long_text, stop_after=2, stop_with="PAUSE")
check("pause", end == b"703 STOP" and len(pcm) < len(reference(long_text)), end.decode())
same("p_after", m.speak(TEXTS[0])[0], reference(TEXTS[0]))
same("char", m.speak("b", cmd="CHAR")[0], reference("b"))
same("key", m.speak("shift_a", cmd="KEY")[0], reference("sift a"))
same("key_esc", m.speak("escape", cmd="KEY")[0], reference("eszkép"))
same("key__", m.speak("_", cmd="KEY")[0], reference("aláhúzás"))
key_lt = m.speak("<", cmd="KEY")[0]
check("key_lt", key_lt == reference("<") and len(key_lt) > 1000, "%d samples" % (len(key_lt) // 2))
char_lt = m.speak("a<b", cmd="CHAR")[0]
check("char_lt", char_lt == reference("a<b") and char_lt != reference("a"), "CHAR a<b is not CHAR a")
same("char_sp", m.speak("space", cmd="CHAR")[0], reference("szóköz"))
same("ssml", m.speak('<speak>Jó <mark name="x"/>napot &amp; kívánok.</speak>')[0], reference("Jó napot & kívánok."))
m.set(synthesis_voice="BraiLab PC furcsa")
m.speak(TEXTS[0])
m.set(synthesis_voice="NULL")
same("null", m.speak(TEXTS[0])[0], reference(TEXTS[0]))
m.quit()

m = Module(conf='BrailabIntonation 0\n')
same("conf", m.speak(TEXTS[0])[0], reference(TEXTS[0], intonation=False))
check("conf_on", reference(TEXTS[0], intonation=False) != reference(TEXTS[0]), "the setting changes the sound")
m.quit()
m = Module(conf='BrailabIntonation 0\n', user_conf='BrailabIntonation 1\n')
same("user", m.speak(TEXTS[0])[0], reference(TEXTS[0]))
m.quit()

# ---- furcsa and the sound: two settings of this voice, from the two files ---------------------------------------
# the five sounds a pair of settings can come to are five different messages, or the checks below would tell nothing
five = [reference(TEXTS[0], furcsa=f, bright=b)
        for f, b in ((False, ORIGINAL), (True, ORIGINAL), (False, BRIGHT), (False, IMAGES), (True, BRIGHT))]
check("five", len(set(five)) == 5, "plain, furcsa, bright, bright-images and bright furcsa all differ")

CASES = (  # label, the module's file, this user's file, furcsa, the sound
    ("furcsa", "BrailabFurcsa 1\n", None, True, ORIGINAL),
    ("bright", "BrailabSound bright\n", None, False, BRIGHT),
    ("images", "BrailabSound bright-images\n", None, False, IMAGES),
    ("both", "BrailabFurcsa 1\nBrailabSound bright\n", None, True, BRIGHT),
    ("both_im", "BrailabFurcsa 1\nBrailabSound bright-images\n", None, True, IMAGES),
    ("num1", "BrailabSound 1\n", None, False, BRIGHT),
    ("num2", "BrailabSound 2\n", None, False, IMAGES),
    ("quoted", 'BrailabSound "bright"\nBrailabFurcsa "1"\n', None, True, BRIGHT),
    ("capital", "BrailabSound Bright-Images\n", None, False, IMAGES),
    ("in_user", None, "BrailabFurcsa 1\nBrailabSound bright\n", True, BRIGHT),
    # this user's file wins, for both keys, switching on and switching off
    ("user_on", "BrailabFurcsa 0\nBrailabSound original\n", "BrailabFurcsa 1\nBrailabSound bright-images\n", True, IMAGES),
    ("user_off", "BrailabFurcsa 1\nBrailabSound bright\n", "BrailabFurcsa 0\nBrailabSound original\n", False, ORIGINAL),
    ("user_0", "BrailabSound bright\n", "BrailabSound 0\n", False, ORIGINAL),
    ("user_f", "BrailabFurcsa 1\nBrailabSound bright\n", "BrailabFurcsa 0\n", False, BRIGHT),
    ("user_s", "BrailabFurcsa 1\nBrailabSound bright\n", "BrailabSound original\n", True, ORIGINAL),
    # a key this user's file does not name stays as the module's file has it
    ("user_no", "BrailabFurcsa 1\nBrailabSound bright\n", "BrailabIntonation 1\n", True, BRIGHT),
    # a value that is none of the key's own is the key's default; and such a key still wins over the other file
    ("unknown", "BrailabFurcsa yes\nBrailabSound loud\n", None, False, ORIGINAL),
    ("unk_3", "BrailabSound 3\n", None, False, ORIGINAL),
    ("unk_10", "BrailabSound 10\n", None, False, ORIGINAL),
    ("unk_user", "BrailabFurcsa 1\nBrailabSound bright\n", "BrailabFurcsa igen\nBrailabSound brighter\n", False, ORIGINAL),
)
for label, conf, user_conf, furcsa, bright in CASES:
    m = Module(conf=conf, user_conf=user_conf)
    same(label, m.speak(TEXTS[1])[0], reference(TEXTS[1], furcsa=furcsa, bright=bright))
    if bright:
        sent_at(label + "_hz", m, 48000, brailab_voice.BRIGHT_BLOCK)
    else:
        sent_at(label + "_hz", m, 10000, brailab_voice.BLOCK)
    says = "299-the BraiLab PC voice's settings: BrailabFurcsa %d, BrailabSound %s" % (
        furcsa, ("original", "bright", "bright-images")[bright])
    check(label + "_is", says.encode() in m.init, says[4:])
    m.quit()

# a bright session whole: the settings from SET, the old furcsa name (still not furcsa), a stop and a pause in the
# middle of a message, each followed by a message that is whole and has nothing of the stopped one in it
m = Module(conf="BrailabSound bright\n")
for i, text in enumerate(TEXTS):
    pcm, end = m.speak(text)
    same("b_speak%d" % i, pcm, reference(text, bright=BRIGHT))
    check("b_end%d" % i, end == b"702 END", end.decode())
m.set(rate=40, pitch=-30, volume=20)
same("b_set", m.speak(TEXTS[0])[0], reference(TEXTS[0], rate=40, pitch=-30, volume=20, bright=BRIGHT))
m.set(rate=0, pitch=0, volume=100, synthesis_voice="BraiLab PC furcsa")
same("b_old", m.speak(TEXTS[0])[0], reference(TEXTS[0], bright=BRIGHT))
whole = reference(long_text, bright=BRIGHT)
pcm, end = m.speak(long_text, stop_after=2)
check("b_stop", end == b"703 STOP" and 0 < len(pcm) < len(whole) and whole.startswith(pcm),
      "%s after %d blocks, %d of %d samples" % (end.decode(), len(m.blocks), len(pcm) // 2, len(whole) // 2))
sent_at("b_stophz", m, 48000, brailab_voice.BRIGHT_BLOCK)
same("b_after", m.speak(TEXTS[0])[0], reference(TEXTS[0], bright=BRIGHT))
pcm, end = m.speak(long_text, stop_after=2, stop_with="PAUSE")
check("b_pause", end == b"703 STOP" and 0 < len(pcm) < len(whole) and whole.startswith(pcm),
      "%s after %d blocks, %d of %d samples" % (end.decode(), len(m.blocks), len(pcm) // 2, len(whole) // 2))
same("b_pafter", m.speak(TEXTS[0])[0], reference(TEXTS[0], bright=BRIGHT))
pcm, end = m.speak(long_text)
same("b_long", pcm, whole)
sent_at("b_longhz", m, 48000, brailab_voice.BRIGHT_BLOCK)
m.quit()

m = Module()
os.environ["BRAILAB_DATADIR"] = "/nonexistent"
bad = subprocess.Popen([MODULE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                       env=dict(os.environ, BRAILAB_DATADIR="/nonexistent"))
out = bad.communicate(b"INIT\n", timeout=10)[0]
check("nodata", out.rstrip().endswith(b"399 ERR CANT INIT MODULE"), out.decode().splitlines()[0])
m.quit()

print("FAILED: " + ", ".join(failures) if failures else "all passed")
sys.exit(1 if failures else 0)
