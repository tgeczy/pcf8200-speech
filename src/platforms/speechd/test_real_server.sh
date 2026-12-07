#!/bin/sh
# sd_brailab under speech-dispatcher itself: a private server (its own config, socket and log; the system's is left
# alone) with this module as its only one, its audio into a null sink so nothing is heard.  Two sessions.  In the
# first a client lists the voices, speaks a long message, pauses it, resumes it and quits.  In the second the module
# has "BrailabSound bright", and the client chooses each voice by the name it was listed under and speaks a short
# message with it.  What the server made of the module's answers is read from its own log.  Adapted from
# tgeczy/ssi263-speech's test_real_server.sh, which measured the PAUSE below.
#
#   src/platforms/speechd/test_real_server.sh <sd_brailab> <folder with TALKHUN0.COM>
#
#   pause and resume   after PAUSE and RESUME the server speaks the message again (two "Module speak!", and its
#                      "Resume requested").  With the module answering 704 PAUSE it never does: the server waits for
#                      an index mark the module does not report, and the rest of the message is lost (#22).
#   voices             LIST SYNTHESIS_VOICES gives a client every voice by name and language, none with a variant
#                      (Orca 51 shows a variant in place of the name: the voices read MALE1, MALE2; #24)
#   quit               the server closes the module on its "210 OK QUIT", no broken pipe
#   voice by name      SET self SYNTHESIS_VOICE with each listed name is taken, and the server hands the module that
#                      name whole: the names have spaces and brackets in them
#   bright             with the setting the server is given audio at 48000 Hz; in the first session, without it,
#                      none (the control: a module that takes no notice of the setting fails here)
#
# Control: SD_BRAILAB_TEST_PAUSE_704=1, the module answers a PAUSE with 704 as it did up to 2026-11-21 -- pause and
# resume must FAIL.  Needs speech-dispatcher, python3 and a PulseAudio (or PipeWire) server for the null sink:
# without one of them it says "skip" and exits 0, which is not a pass.
MOD="$1"; DATA="$(cd "$2" && pwd)"
command -v speech-dispatcher > /dev/null || { echo "skip  real server: speech-dispatcher is not installed"; exit 0; }
command -v pactl > /dev/null || { echo "skip  real server: no pactl (PulseAudio or PipeWire) here"; exit 0; }
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
SINK="brailabtest$$"
SINK_ID="$(timeout 10 pactl load-module module-null-sink sink_name=$SINK 2>/dev/null)"
[ -n "$SINK_ID" ] || { echo "skip  real server: no sound server answers here"; exit 0; }
DIR="$(mktemp -d)"; SERVER=""
cleanup() {
    [ -n "$SERVER" ] && kill "$SERVER" 2>/dev/null
    timeout 10 pactl unload-module "$SINK_ID" 2>/dev/null
    rm -rf "$DIR"
}
trap cleanup EXIT INT TERM

serve() {   # serve NAME [a line for the module's settings file]: a private server in $DIR/NAME
    RUN="$DIR/$1"; SOCK="$RUN/speechd.sock"; LOG="$RUN/log/speech-dispatcher.log"
    mkdir -p "$RUN/conf/modules" "$RUN/modules" "$RUN/log"
    cp "$MOD" "$RUN/modules/sd_brailab"
    cat > "$RUN/conf/speechd.conf" <<EOF
CommunicationMethod "unix_socket"
AudioOutputMethod "pulse"
LogLevel 5
AddModule "brailab" "sd_brailab" "brailab.conf"
DefaultModule brailab
DefaultLanguage "hu"
EOF
    printf 'BrailabDataDir "%s"\n%s\n' "$DATA" "${2:-}" > "$RUN/conf/modules/brailab.conf"
    # the module's own user file must not come from the account running the test
    HOME="$RUN" PULSE_SINK=$SINK speech-dispatcher -s -c unix_socket -S "$SOCK" -P "$RUN/speechd.pid" -C "$RUN/conf" \
        -m "$RUN/modules" -L "$RUN/log" -t 60 > /dev/null 2>&1 &
    SERVER=$!
    i=0; while [ ! -S "$SOCK" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
    [ -S "$SOCK" ] || { echo "FAIL  real server: the private speech-dispatcher did not start"; exit 1; }
}
served() {  # the client is done: the server is ended, so that its log is whole
    sleep 0.5
    kill "$SERVER" 2>/dev/null; wait "$SERVER" 2>/dev/null; SERVER=""
}
n() { grep -c -- "$1" "$LOG"; }
FAIL=0

# ---- the first session: the module as it is installed, no setting ------------------------------------------------
serve plain
python3 - "$SOCK" <<'EOF'
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); f = s.makefile("rwb")
def cmd(line):
    f.write(line.encode() + b"\r\n"); f.flush()
    while True:
        r = f.readline().decode("utf-8", "replace").rstrip()
        if len(r) < 4 or r[3] == " ":
            return r
cmd("SET self CLIENT_NAME test:sd_brailab:main")
cmd("SET self OUTPUT_MODULE brailab")
# the voices as a client is given them: one line each, name TAB language TAB variant
f.write(b"LIST SYNTHESIS_VOICES\r\n"); f.flush()
voices = []
while True:
    r = f.readline().decode("utf-8", "replace").rstrip("\r\n")
    if len(r) < 4 or r[3] == " ":
        break
    voices.append(r[4:].split("\t"))
with open(sys.argv[1] + ".voices", "w") as out:
    out.write("%d %d %d\n" % (len(voices), sum(1 for v in voices if len(v) == 3 and v[0] and v[1]),
                              sum(1 for v in voices if len(v) > 2 and v[2].strip())))
f.write(b"SPEAK\r\n"); f.flush(); f.readline()
f.write("Ez egy hosszú üzenet a szüneteltetés próbájához, egy-két vesszővel, és jóval tovább tart annál a "
        "pillanatnál, amikor a kliens szünetet kér. Van egy második mondata is, és utána egy harmadik.\r\n.\r\n"
        .encode("utf-8")); f.flush()
while f.readline().decode("utf-8", "replace")[3:4] != " ":
    pass
time.sleep(1.0)
cmd("PAUSE self")
time.sleep(1.5)
cmd("RESUME self")
time.sleep(6.0)
cmd("QUIT")
EOF
served
if [ "$(n 'Module pause!')" = 1 ] && [ "$(n 'Resume requested')" = 1 ] && [ "$(n 'Module speak!')" = 2 ]; then
    echo "ok    pause and resume: the server spoke the message again after RESUME"
else
    echo "FAIL  pause and resume: $(n 'Module pause!') pause, $(n 'Resume requested') resume taken up, $(n 'Module speak!') speak (want 1, 1, 2); the module's answers: $(n 'got paused') paused, $(n 'got stopped') stopped"
    FAIL=1
fi
read -r V_ALL V_NAMED V_VARIANT < "$SOCK.voices" 2>/dev/null || { V_ALL=0; V_NAMED=0; V_VARIANT=0; }
if [ "$V_ALL" -gt 0 ] && [ "$V_NAMED" = "$V_ALL" ] && [ "$V_VARIANT" = 0 ]; then
    echo "ok    voices: $V_ALL listed to a client by name and language, none with a variant"
else
    echo "FAIL  voices: $V_ALL listed to a client, $V_NAMED with a name and a language, $V_VARIANT with a variant (want none)"
    FAIL=1
fi
if [ "$(n 'module closed successfully')" = 1 ] && [ "$(n 'Broken pipe to module')" = 0 ]; then
    echo "ok    quit: the server closed the module on its answer"
else
    echo "FAIL  quit: $(n 'module closed successfully') clean close, $(n 'Broken pipe to module') broken pipe"
    FAIL=1
fi
PLAIN_10="$(n 'Got audio parameter sample_rate 10000')"; PLAIN_48="$(n 'Got audio parameter sample_rate 48000')"

# ---- the second session: the bright sound, and each voice chosen by its listed name ------------------------------
serve bright "BrailabSound bright"
python3 - "$SOCK" <<'EOF'
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); f = s.makefile("rwb")
def cmd(line):
    f.write(line.encode() + b"\r\n"); f.flush()
    while True:
        r = f.readline().decode("utf-8", "replace").rstrip()
        if len(r) < 4 or r[3] == " ":
            return r
cmd("SET self CLIENT_NAME test:sd_brailab:bright")
cmd("SET self OUTPUT_MODULE brailab")
f.write(b"LIST SYNTHESIS_VOICES\r\n"); f.flush()
names = []
while True:
    r = f.readline().decode("utf-8", "replace").rstrip("\r\n")
    if len(r) < 4 or r[3] == " ":
        break
    names.append(r[4:].split("\t")[0])
with open(sys.argv[1] + ".names", "w", encoding="utf-8") as out:
    for name in names:
        # the server's answer to the name, and a message, with which the server sends the module its settings
        out.write("%s\t%s\n" % (cmd("SET self SYNTHESIS_VOICE " + name)[:3], name))
        f.write(b"SPEAK\r\n"); f.flush(); f.readline()
        f.write("Jó napot kívánok.\r\n.\r\n".encode("utf-8")); f.flush()
        while f.readline().decode("utf-8", "replace")[3:4] != " ":
            pass
        time.sleep(3.0)
cmd("QUIT")
EOF
served
NAMES=0; TAKEN=0
while IFS="$(printf '\t')" read -r code name; do
    NAMES=$((NAMES + 1))
    # the name on a line of its own among the settings the server sent the module: whole, not cut at a space
    [ "$code" = 209 ] && grep -q -x -F -- "synthesis_voice=$name" "$LOG" && TAKEN=$((TAKEN + 1))
done < "$SOCK.names"
if [ "$NAMES" -gt 0 ] && [ "$TAKEN" = "$NAMES" ] && [ "$(n 'Module speak!')" = "$NAMES" ]; then
    echo "ok    voice by name: $NAMES chosen by the name listed, each handed to the module whole and spoken with"
else
    echo "FAIL  voice by name: $NAMES listed, $TAKEN taken and handed to the module whole, $(n 'Module speak!') spoken with: $(tr '\n\t' '| ' < "$SOCK.names")"
    FAIL=1
fi
BRIGHT_48="$(n 'Got audio parameter sample_rate 48000')"
if [ "$BRIGHT_48" -gt 0 ] && [ "$PLAIN_48" = 0 ] && [ "$PLAIN_10" -gt 0 ]; then
    echo "ok    bright: the server was given $BRIGHT_48 blocks at 48000 Hz with the setting; without it $PLAIN_10 at 10000 Hz and none at 48000"
else
    echo "FAIL  bright: $BRIGHT_48 blocks at 48000 Hz with the setting (want some); without it $PLAIN_48 at 48000 (want none) and $PLAIN_10 at 10000 (want some)"
    FAIL=1
fi
if [ $FAIL = 0 ]; then echo "real server: all passed"; else echo "real server: FAILED"; exit 1; fi
