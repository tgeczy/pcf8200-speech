/*
 * brailab_voices.c -- the BraiLab voice table (brailab_voices.h): its rows, what the sliders mean, and one way
 * to say a text with any of them.  MIT.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "brailab_voices.h"

#ifndef BLV_NO_BRAILAB
#include "brailab_plugin.h"
#include "brailab_text.h"
#include "brailab_voice.h"
#endif

#define MAX_ROWS 32
#define MAX_ENGINES 8

static blv_info table[MAX_ROWS];
static int n_rows = -1;                              /* -1: not yet put together */
static blv_engine extra[MAX_ENGINES];
static int n_extra;
static int registering;                              /* blv_static_plugins is running */

#ifndef BLV_NO_BRAILAB
static const blv_info BUILT_IN[] = {
    {"brailab:pc", "BraiLab PC (PCF8200 emulation)", "BraiLab PC (PCF8200 emul\xC3\xA1" "ci\xC3\xB3)", "hu",
     BLV_EMULATED, 0, 0},
    {"brailab:pc-furcsa", "BraiLab PC (PCF8200 emulation, furcsa)",
     "BraiLab PC (PCF8200 emul\xC3\xA1" "ci\xC3\xB3, furcsa hang)", "hu", BLV_EMULATED, 1, 0},
    {"brailab:pc-bright", "BraiLab PC (PCF8200 emulation, bright)",
     "BraiLab PC (PCF8200 emul\xC3\xA1" "ci\xC3\xB3, f\xC3\xA9nyes)", "hu", BLV_EMULATED, 0, 1},
    {"brailab:pc-bright-furcsa", "BraiLab PC (PCF8200 emulation, bright, furcsa)",
     "BraiLab PC (PCF8200 emul\xC3\xA1" "ci\xC3\xB3, f\xC3\xA9nyes, furcsa hang)", "hu", BLV_EMULATED, 1, 1},
    {"brailab:tts", "BraiLab (software reconstruction)", "BraiLab (szoftveres rekonstrukci\xC3\xB3)", "hu",
     BLV_PLUGIN, 0, 0},
};
#endif

static void put_together(void)
{
    int e, r;
    if (n_rows >= 0)
        return;
    n_rows = 0;
#ifndef BLV_NO_BRAILAB
    for (r = 0; r < (int)(sizeof BUILT_IN / sizeof BUILT_IN[0]); r++)
        table[n_rows++] = BUILT_IN[r];
#endif
    registering = 1;
    blv_static_plugins();
    registering = 0;
    for (e = 0; e < n_extra; e++)
        for (r = 0; r < extra[e].n_rows && n_rows < MAX_ROWS; r++) {
            extra[e].rows[r].engine = BLV_EXTRA + e;
            table[n_rows++] = extra[e].rows[r];
        }
}

int blv_register(const blv_engine *e)
{
    if ((n_rows >= 0 && !registering) || n_extra == MAX_ENGINES || !e || !e->rows || e->n_rows < 1 || !e->open || !e->sample_rate ||
        !e->say || !e->close)
        return -1;
    extra[n_extra++] = *e;
    return 0;
}

int blv_count(void)
{
    put_together();
    return n_rows;
}

const blv_info *blv_voice_info(int i)
{
    put_together();
    return i >= 0 && i < n_rows ? &table[i] : NULL;
}

int blv_find(const char *id)
{
    int i;
    put_together();
    for (i = 0; id && i < n_rows; i++)
        if (!strcmp(table[i].id, id))
            return i;
    return -1;
}

int blv_plain(int i)
{
    const blv_info *v = blv_voice_info(i);
    if (!v)
        return -1;
#ifndef BLV_NO_BRAILAB
    if (v->engine == BLV_EMULATED && (v->furcsa || v->bright)) {
        int j;
        for (j = 0; j < n_rows; j++)
            if (table[j].engine == BLV_EMULATED && !table[j].furcsa && !table[j].bright)
                return j;
    }
#endif
    return i;                                        /* the reconstruction, and a registered engine's rows */
}

/* What say_emulated does with each setting is the whole of these three: furcsa is the row's or the setting's,
 * bright the higher of the two (bright_of), and intonation is handed on; the plug-in is given none of them. */
int blv_takes_furcsa(int i)
{
#ifndef BLV_NO_BRAILAB
    const blv_info *v = blv_voice_info(i);
    return v && v->engine == BLV_EMULATED && !v->furcsa;
#else
    (void)i;
    return 0;
#endif
}

int blv_takes_bright(int i)
{
#ifndef BLV_NO_BRAILAB
    const blv_info *v = blv_voice_info(i);
    return v && v->engine == BLV_EMULATED;
#else
    (void)i;
    return 0;
#endif
}

int blv_takes_intonation(int i)
{
#ifndef BLV_NO_BRAILAB
    const blv_info *v = blv_voice_info(i);
    return v && v->engine == BLV_EMULATED;
#else
    (void)i;
    return 0;
#endif
}

void blv_defaults(blv_settings *s)
{
    s->rate = 50;
    s->pitch = 50;
    s->volume = 90;
    s->intonation = 1;
    s->furcsa = 0;
    s->bright = 0;
}

static int in100(int v)
{
    return v < 0 ? 0 : v > 100 ? 100 : v;
}

double blv_time_scale(int rate)
{
    return 0.9 - 0.55 * (in100(rate) / 100.0);
}

double blv_pitch_factor(int pitch)
{
    return pow(2.0, (in100(pitch) - 50.0) / 100.0);
}

double blv_gain(int volume)
{
    return 0.25 + in100(volume) / 100.0;
}

int blv_plugin_tempo(int rate)
{
    return (in100(rate) * 9 + 49) / 100;
}

int blv_plugin_pitch(int pitch)
{
    pitch = in100(pitch);
    return pitch <= 25 ? -1 : pitch >= 75 ? 1 : 0;
}

struct blv_bank {
#ifndef BLV_NO_BRAILAB
    brailab_voice *pc;
    int plugin;                                      /* this bank opened the plug-in */
    char why_pc[200], why_plugin[400];
#endif
    void *state[MAX_ENGINES];
    char why_extra[MAX_ENGINES][400];
};

blv_bank *blv_open(const blv_source *src)
{
    blv_bank *k = (blv_bank *)calloc(1, sizeof *k);
    int e;
    if (!k)
        return NULL;
    put_together();
#ifndef BLV_NO_BRAILAB
    if (!src->talkhun || src->talkhun_len <= 0)
        snprintf(k->why_pc, sizeof k->why_pc, "TALKHUN0.COM is not here");
    else if (!(k->pc = brailab_voice_create(src->talkhun, src->talkhun_len)))
        snprintf(k->why_pc, sizeof k->why_pc, "TALKHUN0.COM did not install");
    if (!src->plugin || !*src->plugin) {
        snprintf(k->why_plugin, sizeof k->why_plugin, "this build has no plug-in for it");
    } else {
        const char *own = src->plugin_dir && *src->plugin_dir ? src->plugin_dir : src->data_dir;
        if (own && brailab_plugin_open(src->plugin, own, src->data_dir))
            k->plugin = 1;
        else
            snprintf(k->why_plugin, sizeof k->why_plugin, "%s", own ? brailab_plugin_why() : "no data folder");
    }
#endif
    for (e = 0; e < n_extra; e++)
        k->state[e] = extra[e].open(src, k->why_extra[e], (int)sizeof k->why_extra[e]);
    return k;
}

void blv_close(blv_bank *k)
{
    int e;
    if (!k)
        return;
#ifndef BLV_NO_BRAILAB
    if (k->pc)
        brailab_voice_destroy(k->pc);
    if (k->plugin)
        brailab_plugin_close();
#endif
    for (e = 0; e < n_extra; e++)
        if (k->state[e])
            extra[e].close(k->state[e]);
    free(k);
}

int blv_available(const blv_bank *k, int i)
{
    const blv_info *v = blv_voice_info(i);
    if (!k || !v)
        return 0;
#ifndef BLV_NO_BRAILAB
    if (v->engine == BLV_EMULATED)
        return k->pc != NULL;
    if (v->engine == BLV_PLUGIN)
        return k->plugin;
#endif
    return k->state[v->engine - BLV_EXTRA] != NULL;
}

const char *blv_why(const blv_bank *k, int i)
{
    const blv_info *v = blv_voice_info(i);
    if (!k || !v)
        return "no such voice";
    if (blv_available(k, i))
        return "";
#ifndef BLV_NO_BRAILAB
    if (v->engine == BLV_EMULATED)
        return k->why_pc;
    if (v->engine == BLV_PLUGIN)
        return k->why_plugin;
#endif
    return k->why_extra[v->engine - BLV_EXTRA];
}

/* which row of its engine voice i is */
static int row_of(int i)
{
    int r = 0, j;
    for (j = 0; j < i; j++)
        if (table[j].engine == table[i].engine)
            r++;
    return r;
}

#ifndef BLV_NO_BRAILAB
static int bright_of(const blv_info *v, const blv_settings *s)
{
    const int asked = s->bright < 0 ? 0 : s->bright > BRAILAB_VOICE_BRIGHT_IMAGES ? BRAILAB_VOICE_BRIGHT_IMAGES : s->bright;
    return asked > v->bright ? asked : v->bright;
}
#endif

int blv_sample_rate(const blv_bank *k, int i, const blv_settings *s)
{
    const blv_info *v = blv_voice_info(i);
    blv_settings d;
    if (!blv_available(k, i))
        return 0;
    if (!s) {
        blv_defaults(&d);
        s = &d;
    }
#ifndef BLV_NO_BRAILAB
    if (v->engine == BLV_EMULATED)
        return bright_of(v, s) ? 48000 : 10000;
    if (v->engine == BLV_PLUGIN)
        return brailab_plugin_rate();
#endif
    return extra[v->engine - BLV_EXTRA].sample_rate(k->state[v->engine - BLV_EXTRA], row_of(i), s);
}

#ifndef BLV_NO_BRAILAB
/* the plug-in is left at its own level: its samples are turned by the gain the emulated voice gets */
struct turned {
    blv_sink sink;
    void *user;
    double gain;
    int16_t pcm[2048];
};

static int turn(void *user, const int16_t *pcm, int n)
{
    struct turned *t = (struct turned *)user;
    while (n > 0) {
        const int m = n > (int)(sizeof t->pcm / sizeof t->pcm[0]) ? (int)(sizeof t->pcm / sizeof t->pcm[0]) : n;
        int j;
        for (j = 0; j < m; j++) {
            double x = pcm[j] * t->gain;
            x = x > 32767.0 ? 32767.0 : x < -32767.0 ? -32767.0 : x;
            t->pcm[j] = (int16_t)(x >= 0.0 ? x + 0.5 : x - 0.5);
        }
        if (t->sink(t->user, t->pcm, m))
            return 1;
        pcm += m;
        n -= m;
    }
    return 0;
}

static int say_emulated(blv_bank *k, const blv_info *v, const blv_settings *s, const char *utf8, blv_sink sink,
                        void *user)
{
    static int16_t pcm[BRAILAB_VOICE_BRIGHT_BLOCK];
    const int bright = bright_of(v, s);
    const int block = bright ? BRAILAB_VOICE_BRIGHT_BLOCK : BRAILAB_VOICE_BLOCK;
    char *text = (char *)malloc(strlen(utf8) + 1);
    int len, n, ret = 0;
    if (!text)
        return -1;
    strcpy(text, utf8);
    len = brailab_to_cwi2(text);
    if (brailab_voice_bright(k->pc, bright) != 0 ||
        brailab_voice_begin(k->pc, (const uint8_t *)text, len, blv_pitch_factor(s->pitch), blv_time_scale(s->rate),
                            v->furcsa || s->furcsa, s->intonation != 0, blv_gain(s->volume)) != 0) {
        free(text);
        return -1;
    }
    free(text);
    while ((n = brailab_voice_read(k->pc, pcm, block)) > 0)
        if (sink(user, pcm, n)) {
            ret = 1;
            break;
        }
    if (n < 0)
        ret = -1;
    return ret;                                      /* a stopped one's rest is dropped by the next begin */
}
#endif

int blv_say(blv_bank *k, int i, const blv_settings *s, const char *utf8, blv_sink sink, void *user)
{
    const blv_info *v = blv_voice_info(i);
    blv_settings d;
    if (!blv_available(k, i) || !utf8 || !sink)
        return -1;
    if (!s) {
        blv_defaults(&d);
        s = &d;
    }
#ifndef BLV_NO_BRAILAB
    if (v->engine == BLV_EMULATED)
        return say_emulated(k, v, s, utf8, sink, user);
    if (v->engine == BLV_PLUGIN) {
        struct turned *t = (struct turned *)malloc(sizeof *t);
        int ret;
        if (!t)
            return -1;
        t->sink = sink;
        t->user = user;
        t->gain = blv_gain(s->volume);
        ret = brailab_plugin_say(utf8, blv_plugin_tempo(s->rate), blv_plugin_pitch(s->pitch), turn, t);
        free(t);
        return ret < 0 ? -1 : ret;
    }
#endif
    return extra[v->engine - BLV_EXTRA].say(k->state[v->engine - BLV_EXTRA], row_of(i), s, utf8, sink, user);
}

/* ---- marks ------------------------------------------------------------------------------------------------------ */
struct whole {
    int16_t *pcm;
    long n, cap;
    blv_sink sink;
    void *user;
    int failed;
};

static int gather(void *user, const int16_t *pcm, int n)
{
    struct whole *w = (struct whole *)user;
    if (w->n + n > w->cap) {
        const long cap = (w->n + n) * 2 + 16384;
        int16_t *grown = (int16_t *)realloc(w->pcm, (size_t)cap * sizeof(int16_t));
        if (!grown) {
            w->failed = 1;
            return 1;
        }
        w->pcm = grown;
        w->cap = cap;
    }
    memcpy(w->pcm + w->n, pcm, (size_t)n * sizeof(int16_t));
    w->n += n;
    return w->sink(w->user, pcm, 0);                 /* no samples: only "go on?" */
}

int blv_say_marked(blv_bank *k, int i, const blv_settings *s, const char *utf8, const int *marks, int n_marks,
                   blv_sink sink, blv_reached reached, void *user)
{
    struct whole w;
    long len, at = 0;
    int m = 0, ret;
    if (n_marks <= 0 || !marks || !reached)
        return blv_say(k, i, s, utf8, sink, user);
    if (!utf8 || !sink)
        return -1;
    memset(&w, 0, sizeof w);
    w.sink = sink;
    w.user = user;
    ret = blv_say(k, i, s, utf8, gather, &w);
    if (ret != 0 || w.failed) {
        free(w.pcm);
        return w.failed ? -1 : ret;
    }
    len = (long)strlen(utf8);
    while (at < w.n || m < n_marks) {
        /* the next mark's place, and the audio up to it in blocks a sink can take a stop between */
        long upto = w.n;
        if (m < n_marks) {
            const long off = marks[m] < 0 ? 0 : marks[m] > len ? len : marks[m];
            upto = len > 0 ? (long)((double)w.n * (double)off / (double)len) : 0;
            if (upto < at)
                upto = at;
        }
        while (at < upto) {
            const int n = upto - at > 2048 ? 2048 : (int)(upto - at);
            if (sink(user, w.pcm + at, n)) {
                free(w.pcm);
                return 1;
            }
            at += n;
        }
        if (m < n_marks)
            reached(user, m++);
    }
    free(w.pcm);
    return 0;
}
