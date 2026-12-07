/*
 * sd_brailab -- a speech-dispatcher output module: the BraiLab PC's voice, as in the NVDA add-on, in one process
 * with no Python.  The 1991 TALKHUN0.COM runs on MAME's 8086 and drives a model of the Philips PCF8200
 * (src/talkhun_emu/csrc/brailab_voice.c).  This file is the module: its settings, its voices and its command loop.
 * The protocol's plumbing is sd_io.c, the text's preparation sd_text.c, the optional second voice sd_plugin.c.
 *
 * The protocol and its audio (705 blocks, HDLC-escaped, played and flushed by the server) follow speech-dispatcher's
 * module_process.c, as ssi263-speech's sd_ssi263 does, which this is modelled on; every reply line is the one
 * speech-dispatcher's own modules give, which has not changed from 0.11.0 to 0.12.1.  0.11 is the oldest server
 * this can speak on: it is the first that plays a module's audio.  Synthesis is synchronous: stdin
 * is polled for STOP and PAUSE between blocks, both answered 703, on which the server speaks a paused message again
 * on RESUME (sd_io.c says why not 704).  Rate, pitch and volume come from SSIP, mapped as the NVDA driver maps its
 * sliders.
 *
 * Two voices, Hungarian, named by the voice table every front end shares (brailab_voices.h): the BraiLab PC voice
 * (brailab:pc) and the software reconstruction voice (brailab:tts).  The second is offered when an optional binary
 * plug-in is in the data folder with its two data files (brailab_tts_plugin.h; the plug-in is not built from this
 * repository).  Either part may be missing: the module loads with whichever voices it finds, and fails only with
 * none.  TALKHUN's "furcsa" (weird) voice and the bright sound are not voices here but settings of the BraiLab PC
 * voice, in the config; the reconstruction has neither.  The three names this module listed up to 2026-12-07 are
 * still taken in SET (OLD_NAMES).
 *
 * Config (argv[1], speech-dispatcher's module config; then this user's own file, whose keys win:
 * $XDG_CONFIG_HOME/brailab/sd_brailab.conf, else ~/.config/brailab/sd_brailab.conf; every key optional):
 *   BrailabDataDir "/usr/local/share/brailab"   where TALKHUN0.COM is
 *   BrailabIntonation 1                         0: each clause held at its start pitch
 *   BrailabFurcsa 0                             1: the BraiLab PC voice is TALKHUN's furcsa (weird) voice
 *   BrailabSound original                       the BraiLab PC voice's sound: original (the chip's own, 10 kHz),
 *                                               bright (48 kHz, the hiss carried on above 5 kHz) or bright-images
 *                                               (that with the vowels' mirror images, experimental); 0, 1, 2 too
 *   BrailabTtsPlugin "/path/to/the/plug-in"     default: libbrailab_tts.so in the data folder
 * A key that is there wins, whatever its value.  For BrailabFurcsa and BrailabSound a value that is none of the
 * key's own is the key's default.
 * BRAILAB_DATADIR overrides the data folder.  TALKHUN0.COM is Arató András's program and not part of this one.
 * MIT.
 */
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>

#include "brailab_text.h"
#include "brailab_voice.h"
#include "brailab_voices.h"
#include "sd_io.h"
#include "sd_plugin.h"
#include "sd_text.h"

/* ---- config ---------------------------------------------------------------------------------------------------- */
static char datadir[1024];
static char tts_plugin[1024];
static int intonation = 1;
static int furcsa = 0;                               /* BrailabFurcsa */
static int sound = BRAILAB_VOICE_ORIGINAL;           /* BrailabSound */
static const char *const SOUNDS[] = {"original", "bright", "bright-images"};    /* by brailab_voice.h's numbers */

/* BrailabSound's value: a name, or its number.  Anything else is the default, as the key's absence is. */
static int sound_of(const char *val)
{
    int i;
    for (i = 0; i < (int)(sizeof SOUNDS / sizeof SOUNDS[0]); i++)
        if (!strcasecmp(val, SOUNDS[i]) || (val[0] == '0' + i && !val[1]))
            return i;
    return BRAILAB_VOICE_ORIGINAL;
}

static void read_config(const char *path)
{
    FILE *f = fopen(path, "r");
    char line[1200], key[128], val[1024];
    if (!f)
        return;
    while (fgets(line, sizeof line, f)) {
        if (!strchr(line, '\n') && !feof(f)) {      /* longer than the buffer: skip it whole, not read its rest as a line */
            int c;
            while ((c = fgetc(f)) != EOF && c != '\n')
                ;
            continue;
        }
        if (line[0] == '#')
            continue;
        if (sscanf(line, "%127s \"%1023[^\"]\"", key, val) != 2 && sscanf(line, "%127s %1023s", key, val) != 2)
            continue;
        if (!strcmp(key, "BrailabDataDir"))
            snprintf(datadir, sizeof datadir, "%s", val);
        else if (!strcmp(key, "BrailabIntonation"))
            intonation = atoi(val) != 0;
        else if (!strcmp(key, "BrailabFurcsa"))
            furcsa = atoi(val) != 0;
        else if (!strcmp(key, "BrailabSound"))
            sound = sound_of(val);
        else if (!strcmp(key, "BrailabTtsPlugin"))
            snprintf(tts_plugin, sizeof tts_plugin, "%s", val);
    }
    fclose(f);
}

static void read_user_config(void)
{
    char p[1200];
    const char *xdg = getenv("XDG_CONFIG_HOME"), *home = getenv("HOME");
    if (xdg && *xdg)
        snprintf(p, sizeof p, "%s/brailab/sd_brailab.conf", xdg);
    else if (home && *home)
        snprintf(p, sizeof p, "%s/.config/brailab/sd_brailab.conf", home);
    else
        return;
    read_config(p);
}

static unsigned char *load_talkhun(int *len)
{
    const char *env = getenv("BRAILAB_DATADIR");
    char path[1100];
    FILE *f;
    unsigned char *image;
    long n;
    if (env && *env)
        snprintf(datadir, sizeof datadir, "%s", env);
    if (!*datadir)
        snprintf(datadir, sizeof datadir, "/usr/local/share/brailab");
    snprintf(path, sizeof path, "%s/TALKHUN0.COM", datadir);
    f = fopen(path, "rb");
    if (!f)
        return NULL;
    fseek(f, 0, SEEK_END);
    n = ftell(f);
    fseek(f, 0, SEEK_SET);
    image = (unsigned char *)malloc(n > 0 ? (size_t)n : 1);
    if (!image || n <= 0 || fread(image, 1, (size_t)n, f) != (size_t)n) {
        free(image);
        fclose(f);
        return NULL;
    }
    fclose(f);
    *len = (int)n;
    return image;
}

/* ---- speaking -------------------------------------------------------------------------------------------------- */
enum { PC, TTS, NVOICES };
static const char *const IDS[NVOICES] = {"brailab:pc", "brailab:tts"};      /* the voice table's rows */
static const char *VOICES[NVOICES];                  /* their names there, which LIST VOICES gives (voice_names) */
/* What this module listed up to 2026-12-07.  Orca stores a voice by its name, so these are still taken in SET, and
 * never listed.  The furcsa name is the BraiLab PC voice and no more: furcsa is BrailabFurcsa's now. */
static const struct {
    const char *name;
    int voice;
} OLD_NAMES[] = {{"BraiLab PC", PC}, {"BraiLab PC furcsa", PC}, {"BraiLab TTS", TTS}};
static brailab_voice *voice;
static int which = PC;
static int ssip_rate = 0, ssip_pitch = 0, ssip_volume = 100;

static int have(int v)
{
    return v == TTS ? sd_plugin_loaded() : voice != NULL;
}

static int default_voice(void)
{
    return voice ? PC : TTS;
}

static void voice_names(void)
{
    int v;
    for (v = 0; v < NVOICES; v++) {
        const blv_info *row = blv_voice_info(blv_find(IDS[v]));
        VOICES[v] = row ? row->name : IDS[v];        /* the table has both rows: the tests hold the names */
    }
}

/* A name from SET: a voice offered here, or the default (set_param says when). */
static int voice_named(const char *name)
{
    int v;
    size_t i;
    for (v = 0; v < NVOICES; v++)
        if (have(v) && !strcmp(name, VOICES[v]))
            return v;
    for (i = 0; i < sizeof OLD_NAMES / sizeof OLD_NAMES[0]; i++)
        if (have(OLD_NAMES[i].voice) && !strcmp(name, OLD_NAMES[i].name))
            return OLD_NAMES[i].voice;
    return default_voice();
}

static int to100(int ssip)                           /* SSIP -100..100 to the NVDA driver's 0..100 (0 is 50) */
{
    int v = (ssip + 100) / 2;
    return v < 0 ? 0 : v > 100 ? 100 : v;
}

/* The NVDA driver's sliders for this voice: ten tempos (SSIP 0 is the voice's own, 4) and three pitches.  The voice
 * is left at its own level and the samples are turned by the gain the BraiLab PC voice gets.  BrailabFurcsa and
 * BrailabSound are not this voice's: nothing here looks at them. */
static void speak_tts(char *text)
{
    const int rate = to100(ssip_rate), pitch = to100(ssip_pitch);
    int stopped;

    sd_send_line("200 OK SPEAKING");
    sd_send_line("701 BEGIN");
    if ((stopped = sd_poll_stop()) != SD_GO) {          /* already stopped (key repeat): nothing to say */
        sd_send_end(stopped);
        return;
    }
    stopped = sd_plugin_say(text, blv_plugin_tempo(rate), blv_plugin_pitch(pitch), blv_gain(to100(ssip_volume)));
    sd_send_end(stopped);
}

/* ssml: the text is SSML (SPEAK).  CHAR and KEY come bare, a "<" or "&" among them, as speech-dispatcher 0.11.1 was
 * seen to send them (tgeczy/ssi263-speech#47); taken for SSML, a "<" was a tag and said nothing (#23). */
static void speak(char *text, int ssml)
{
    static int16_t pcm[BRAILAB_VOICE_BRIGHT_BLOCK];     /* room for a bright block; the original's are 4,000 */
    const int rate = to100(ssip_rate), pitch = to100(ssip_pitch), volume = to100(ssip_volume);
    int len, n, stopped = 0;

    if (ssml)
        sd_strip_ssml(text);
    if (which == TTS) {
        speak_tts(text);
        return;
    }
    len = brailab_to_cwi2(text);
    if ((stopped = sd_poll_stop()) != SD_GO) {          /* already stopped (key repeat): nothing to say */
        sd_send_line("200 OK SPEAKING");
        sd_send_line("701 BEGIN");
        sd_send_end(stopped);
        return;
    }
    sd_send_line("200 OK SPEAKING");
    sd_send_line("701 BEGIN");
    /* the NVDA driver's _timeScale, _pitchFactor and gain (brailab_voices.c) */
    if (brailab_voice_begin(voice, (const uint8_t *)text, len, blv_pitch_factor(pitch), blv_time_scale(rate),
                            furcsa, intonation, blv_gain(volume)) == 0) {
        /* One read is one 705 block at the utterance's own rate, and STOP is looked for after each.  A read is at
         * most 4,000 of the chip's samples whatever the sound: 0.4 s, as 4,000 samples at 10 kHz or as 19,200 at
         * 48 kHz (an utterance's last bright block up to 22,320, 0.465 s).  So the bright sound is asked about
         * STOP as often per second of speech as the original.  Cutting a bright block into smaller ones would
         * ask between samples that are already made, and stop nothing sooner. */
        const int hz = brailab_voice_rate(voice);
        while ((n = brailab_voice_read(voice, pcm, BRAILAB_VOICE_BRIGHT_BLOCK)) > 0) {
            sd_send_audio(pcm, n, hz);
            if ((stopped = sd_poll_stop()) != SD_GO)
                break;
        }
    }
    sd_send_end(stopped);
}

static char *read_text(void)
{
    char *text = (char *)calloc(1, 1), *line;
    size_t n = 0;
    while ((line = sd_readline()) != NULL) {
        const char *s = line;
        size_t k;
        if (!strcmp(line, ".")) {
            free(line);
            break;
        }
        if (s[0] == '.')                             /* a leading dot is escaped as two */
            s++;
        k = strlen(s);
        {
            char *grown = text ? (char *)realloc(text, n + k + 2) : NULL;
            if (!grown) {                            /* out of memory: read the message to its end, keep nothing */
                free(text);
                text = NULL;
                free(line);
                continue;
            }
            text = grown;
        }
        if (n)
            text[n++] = ' ';
        memcpy(text + n, s, k);
        n += k;
        text[n] = 0;
        free(line);
    }
    return text;
}

static void set_param(char *key, const char *val)
{
    char *k;
    for (k = key; *k; k++)
        *k = (char)(*k >= 'A' && *k <= 'Z' ? *k + 32 : *k);
    if (!strcmp(key, "rate"))
        ssip_rate = atoi(val);
    else if (!strcmp(key, "pitch"))
        ssip_pitch = atoi(val);
    else if (!strcmp(key, "volume"))
        ssip_volume = atoi(val);
    else if (!strcmp(key, "synthesis_voice")) {
        /* The server sends every message's settings whole (its output.c), synthesis_voice=NULL for a client that
         * named none: that is the default voice, not the last client's choice (#24).  A name not offered here is
         * a voice of another module: the default too.  "voice=MALE1" (a voice type) is not looked at: the voices
         * are not male, female and child. */
        which = voice_named(val);
    }
}

int main(int argc, char **argv)
{
    char *cmd;
    unsigned char *image;
    int len = 0;

    setvbuf(stdout, NULL, _IOFBF, 1 << 16);
    signal(SIGPIPE, SIG_IGN);
    voice_names();
    if (argc > 1)
        read_config(argv[1]);
    read_user_config();
    cmd = sd_readline();
    if (!cmd || strcmp(cmd, "INIT"))
        return 1;
    free(cmd);
    image = load_talkhun(&len);
    voice = image ? brailab_voice_create(image, len) : NULL;
    sd_plugin_load(tts_plugin, datadir);
    if (!voice && !sd_plugin_loaded()) {
        char msg[1200];
        snprintf(msg, sizeof msg, image ? "399-TALKHUN0.COM in %s did not install"
                                        : "399-no TALKHUN0.COM in the data folder %s", datadir);
        free(image);
        sd_send_line(msg);
        if (*sd_plugin_why()) {
            snprintf(msg, sizeof msg, "399-the software reconstruction voice: %s", sd_plugin_why());
            sd_send_line(msg);
        }
        sd_send_line("399 ERR CANT INIT MODULE");
        return 1;
    }
    free(image);
    if (voice) {
        char msg[200];
        sd_send_line("299-the BraiLab PC: TALKHUN0 on an emulated 8086, through a model of the PCF8200");
        if (brailab_voice_bright(voice, sound) != 0) {  /* no memory for the bright sound: speak as the chip does */
            sd_send_line("299-the bright sound could not be made: the original sound is used");
            sound = BRAILAB_VOICE_ORIGINAL;
            brailab_voice_bright(voice, sound);
        }
        /* what the two files came to: the one place that says which settings this session really has */
        snprintf(msg, sizeof msg, "299-the BraiLab PC voice's settings: BrailabFurcsa %d, BrailabSound %s", furcsa,
                 SOUNDS[sound]);
        sd_send_line(msg);
    } else {
        which = TTS;
    }
    if (sd_plugin_loaded()) {
        sd_send_line("299-the software reconstruction voice: its optional plug-in is loaded");
    } else if (*sd_plugin_why()) {
        char msg[500];
        snprintf(msg, sizeof msg, "299-the software reconstruction voice is not offered: %s", sd_plugin_why());
        sd_send_line(msg);
    }
    sd_send_line("299 OK LOADED SUCCESSFULLY");
    while ((cmd = sd_readline()) != NULL) {
        if (!strcmp(cmd, "SPEAK") || !strcmp(cmd, "CHAR") || !strcmp(cmd, "KEY") || !strcmp(cmd, "SOUND_ICON")) {
            const int is_key = !strcmp(cmd, "KEY"), is_char = !strcmp(cmd, "CHAR"), icon = !strcmp(cmd, "SOUND_ICON");
            char *text;
            sd_send_line("202 OK RECEIVING MESSAGE");
            text = read_text();
            if (text && (is_key || is_char)) {       /* a key's name, or the word for a space, in Hungarian */
                char *said = is_key ? sd_key_text(text) : sd_char_text(text);
                free(text);
                text = said;
            }
            if (!text) {                             /* out of memory: the message is answered, not spoken */
                sd_send_line("301 ERROR CANT SPEAK");
            } else if (icon || !*text) {             /* no sound icons: an empty message still completes */
                sd_send_line("200 OK SPEAKING");
                sd_send_line("701 BEGIN");
                sd_send_line("702 END");
            } else {
                speak(text, !is_key && !is_char);
            }
            free(text);
        } else if (!strcmp(cmd, "STOP") || !strcmp(cmd, "CANCEL") || !strcmp(cmd, "PAUSE")) {
            /* only between messages here (during one, speak() catches it): nothing is playing */
        } else if (!strcmp(cmd, "SET")) {
            char *line;
            sd_send_line("203 OK RECEIVING SETTINGS");
            while ((line = sd_readline()) != NULL) {
                char *eq;
                if (!strcmp(line, ".")) {
                    free(line);
                    break;
                }
                eq = strchr(line, '=');
                if (eq) {
                    *eq = 0;
                    set_param(line, eq + 1);
                }
                free(line);
            }
            sd_send_line("203 OK SETTINGS RECEIVED");
        } else if (!strncmp(cmd, "DEBUG", 5)) {
            /* "DEBUG ON <file>" or "DEBUG OFF", on one line, answered as speech-dispatcher's own modules answer.
             * This module keeps no log of its own, so there is nothing to switch. */
            char word[16] = "", on[8] = "";
            sscanf(cmd, "%15s %7s", word, on);
            if (!strcmp(word, "DEBUG") && !strcmp(on, "ON"))
                sd_send_line("200 OK DEBUGGING ON");
            else if (!strcmp(word, "DEBUG") && !strcmp(on, "OFF"))
                sd_send_line("200 OK DEBUGGING OFF");
            else
                sd_send_line("302 ERROR BAD SYNTAX");
        } else if (!strcmp(cmd, "AUDIO") || !strcmp(cmd, "LOGLEVEL")) {
            /* The server offers to play the audio itself (audio_output_method=server), which is the only way
             * this module speaks; and its log level, which this module has no use for. */
            const int audio = !strcmp(cmd, "AUDIO");
            char *line;
            sd_send_line(audio ? "207 OK RECEIVING AUDIO SETTINGS" : "207 OK RECEIVING LOGLEVEL SETTINGS");
            while ((line = sd_readline()) != NULL) {
                int end = !strcmp(line, ".");
                free(line);
                if (end)
                    break;
            }
            sd_send_line(audio ? "203 OK AUDIO INITIALIZED" : "203 OK LOGLEVEL SET");
        } else if (!strncmp(cmd, "LIST VOICES", 11) && (!cmd[11] || cmd[11] == ' ')) {
            /* "LIST VOICES", and from speech-dispatcher 0.12 "LIST VOICES <language> [<variant>]".  Every voice here
             * is Hungarian: a request for hu (hu-HU, HU_hu) gets them all, one for another language none.  The
             * variant is not looked at, and none is given: Orca 51 shows a voice's variant in place of its name,
             * so "MALE1" there listed the voices as MALE1, MALE2, MALE3 (#24; tgeczy/ssi263-speech PR 29). */
            char lang[16] = "";
            int v, any = 0;
            sscanf(cmd + 11, "%15s", lang);
            if (!*lang || ((lang[0] | 32) == 'h' && (lang[1] | 32) == 'u' && (!lang[2] || lang[2] == '-' || lang[2] == '_')))
                for (v = 0; v < NVOICES; v++)
                    if (have(v)) {
                        printf("200-%s\thu\t\n", VOICES[v]);
                        any = 1;
                    }
            sd_send_line(any ? "200 OK VOICE LIST SENT" : "304 CANT LIST VOICES");
        } else if (!strcmp(cmd, "QUIT")) {
            sd_send_line("210 OK QUIT");             /* the server waits for it */
            free(cmd);
            break;
        } else {
            sd_send_line("300 ERR UNKNOWN COMMAND");
        }
        free(cmd);
    }
    if (voice)
        brailab_voice_destroy(voice);
    sd_plugin_close();
    return 0;
}
