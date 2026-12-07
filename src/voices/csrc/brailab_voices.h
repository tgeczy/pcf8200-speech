/* brailab_voices.h -- every BraiLab voice behind one small C interface: the voice table the front ends without
 * Python share (Android; next the SAPI 5 engine and the speech-dispatcher module), so each of them lists and
 * speaks a voice the same way and none keeps its own copy of the names or of what a slider means.
 *
 * The voices, by the ids a front end stores:
 *
 *     brailab:pc                 BraiLab PC (PCF8200 emulation)           the BraiLab PC's own program, TALKHUN0,
 *     brailab:pc-furcsa          ..., furcsa: the weird voice             on an emulated 8086 through a model of
 *     brailab:pc-bright          ..., bright: 48 kHz, the hiss carried    its chip, the Philips PCF8200
 *     brailab:pc-bright-furcsa   on above 5 kHz                           (brailab_voice.h)
 *     brailab:tts                BraiLab (software reconstruction)        the later software voice, through the
 *                                                                         optional binary plug-in
 *                                                                         (brailab_tts_plugin.h); it has neither
 *                                                                         a furcsa nor a bright form
 *
 * More voices can be compiled in: an engine is five functions and its rows (blv_engine), registered by a build
 * that names a plug-in folder (tools/plugins.py); a plain build has none (brailab_plugins_none.c).
 *
 * Settings come on NVDA's scales with the NVDA driver's defaults (blv_defaults), so a front end that maps its own
 * requests onto them speaks as the add-on does.  TALKHUN0 itself and the plug-in are not part of this source: the
 * program comes as bytes, the plug-in as a library the front end names.
 *
 * Not thread-safe: one caller at a time, and one bank per process (the plug-in is one voice per process).  MIT.
 */
#ifndef BRAILAB_VOICES_H
#define BRAILAB_VOICES_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#if defined(_WIN32)
#define BLV_API __declspec(dllexport)
#else
#define BLV_API __attribute__((visibility("default")))
#endif

#define BLV_EMULATED 0             /* TALKHUN0 through the PCF8200 model (brailab_voice.h) */
#define BLV_PLUGIN 1               /* the software reconstruction (brailab_tts_plugin.h) */
#define BLV_EXTRA 2                /* the first engine a build registered; the next is 3, ... */

/* bright: brailab_voice.h's BRAILAB_VOICE_ORIGINAL, _BRIGHT and _BRIGHT_IMAGES */
typedef struct {
    const char *id;                /* "brailab:pc": what a front end stores */
    const char *name;              /* in English, UTF-8 */
    const char *name_hu;           /* in Hungarian, UTF-8 */
    const char *lang;              /* "hu" */
    int engine;                    /* BLV_EMULATED, BLV_PLUGIN, or a registered engine's */
    int furcsa;                    /* 1: this row is the weird voice */
    int bright;                    /* 1: this row is the bright voice */
} blv_info;

/* The table: every voice, in the order above, then the registered engines' rows. */
BLV_API int blv_count(void);
BLV_API const blv_info *blv_voice_info(int i);          /* NULL outside 0..blv_count()-1 */
BLV_API int blv_find(const char *id);                   /* its index, or -1 */

/* Plain voices and their forms, said once here so that no front end works it out from an id or a name.  A front
 * end may list every row (the Linux module does), or only the plain voices and offer furcsa and the sound as
 * settings of them (Android, the SAPI engine): a plain voice with the setting is, sample for sample, the row that
 * carries it.
 *
 * blv_plain: the plain voice row i is a form of -- i itself for a plain voice, -1 outside the table.  The emulated
 * voice's furcsa and bright rows are forms of "brailab:pc"; the reconstruction is a plain voice; so is every row of
 * an engine a build registered (blv_register).
 *
 * blv_takes_...: 1 when that field of blv_settings can change what row i says, else 0 (and 0 outside the table):
 *                              furcsa   bright   intonation
 *   brailab:pc                    1        1         1
 *   brailab:pc-furcsa             0        1         1        it is furcsa already
 *   brailab:pc-bright             1        1         1        bright already: only 2, the mirror images, adds to it
 *   brailab:pc-bright-furcsa      0        1         1
 *   brailab:tts                   0        0         0        the plug-in has none of the three
 *   a registered engine's row     0        0         0        its settings are its own; the table cannot ask it
 * A front end shows a setting unchecked and switched off for a voice that does not take it, and keeps what was
 * set. */
BLV_API int blv_plain(int i);
BLV_API int blv_takes_furcsa(int i);
BLV_API int blv_takes_bright(int i);
BLV_API int blv_takes_intonation(int i);

/* An utterance's settings, NVDA's scales. */
typedef struct {
    int rate, pitch, volume;       /* 0-100; 50, 50, 90 are the NVDA driver's defaults */
    int intonation;                /* 0: each clause held at its start pitch (1) */
    int furcsa;                    /* 1: the weird voice, on a row that is not it too (0) */
    int bright;                    /* on top of the row's: 1 bright, 2 bright with the vowels' mirror images,
                                      experimental (0) */
} blv_settings;                    /* which of the last three a row takes: blv_takes_... above */
BLV_API void blv_defaults(blv_settings *s);

/* What the sliders mean, for a front end that speaks through brailab_voice.h or the plug-in itself (the NVDA
 * driver's _timeScale, _pitchFactor and gain; the plug-in's ten tempos and three pitches). */
BLV_API double blv_time_scale(int rate);                /* 0.9 at 0 to 0.35 at 100 */
BLV_API double blv_pitch_factor(int pitch);             /* an octave: half below at 0, half above at 100 */
BLV_API double blv_gain(int volume);                    /* 0.25 at 0 to 1.25 at 100 */
BLV_API int blv_plugin_tempo(int rate);                 /* 0..9 */
BLV_API int blv_plugin_pitch(int pitch);                /* -1 up to 25, 1 from 75, else 0 */

/* Where the voices come from. */
typedef struct {
    const unsigned char *talkhun;  /* TALKHUN0.COM's bytes (copied), or NULL: no emulated voice */
    int talkhun_len;
    const char *plugin;            /* the reconstruction's library, as brailab_plugin_open takes it: a path, or a
                                      bare name in an Android app; NULL or "": none */
    const char *plugin_dir;        /* its own folder, where its data files are looked for first (NULL: data_dir) */
    const char *data_dir;          /* the data folder: the plug-in's data files, a registered engine's files */
} blv_source;

typedef struct blv_bank blv_bank;
/* Makes what can be made; NULL only when out of memory.  A voice that could not be made is not available, and
 * blv_why says why. */
BLV_API blv_bank *blv_open(const blv_source *src);
BLV_API void blv_close(blv_bank *k);
BLV_API int blv_available(const blv_bank *k, int i);
BLV_API const char *blv_why(const blv_bank *k, int i);  /* "" or why voice i is not available */
/* The sample rate voice i speaks at with these settings (NULL: the defaults): 10000, 48000 when bright, or the
 * plug-in's.  0 when the voice is not available. */
BLV_API int blv_sample_rate(const blv_bank *k, int i, const blv_settings *s);

/* Samples as they are made: 16-bit mono at blv_sample_rate.  Return nonzero to stop the utterance. */
typedef int (*blv_sink)(void *user, const int16_t *pcm, int n);
/* Says UTF-8 text with voice i and these settings (NULL: the defaults) through the sink, and returns when it is
 * said.  0: said to the end; 1: the sink stopped it (the next say starts clean); -1: nothing was said. */
BLV_API int blv_say(blv_bank *k, int i, const blv_settings *s, const char *utf8, blv_sink sink, void *user);

/* Marks: places in the text a screen reader wants to be told of when speech reaches them (SAPI's bookmarks,
 * NVDA's indexes).  blv_say_marked says the text as ONE utterance, so its intonation is the text's own, and calls
 * `reached` for each mark, in order, right before the audio at its place goes to the sink.
 *   marks: byte offsets into utf8, in rising order (a mark past the end is at the end).
 *   No voice here has marks of its own, so a mark's place is an estimate: its share of the text's bytes, as that
 *   share of the utterance's samples.  The utterance's length must be known for that, so with marks the whole
 *   utterance is made before its first sample is handed on; while it is being made the sink is called with 0
 *   samples from time to time, only to ask whether to go on (so a sink must take n == 0).
 *   With no marks it IS blv_say: nothing is made ahead, the audio the same sample for sample.
 * Every mark is reported exactly once when the text is said to the end: one at the very start before any audio,
 * one at the end after the last; a text that makes no sound gives all its marks at once.  After a stop none of the
 * marks not yet reached is reported.  Returns as blv_say. */
typedef void (*blv_reached)(void *user, int mark);
BLV_API int blv_say_marked(blv_bank *k, int i, const blv_settings *s, const char *utf8, const int *marks, int n_marks,
                           blv_sink sink, blv_reached reached, void *user);

/* An engine a build compiles in beside the two above.  Its rows' `engine` is filled in on registration. */
typedef struct {
    blv_info *rows;
    int n_rows;
    void *(*open)(const blv_source *src, char *why, int whylen);           /* NULL when it cannot: why says */
    int (*sample_rate)(void *state, int row, const blv_settings *s);
    int (*say)(void *state, int row, const blv_settings *s, const char *utf8, blv_sink sink, void *user);
    void (*close)(void *state);
} blv_engine;
/* Before the table is first looked at.  0, or -1 when there is no room (8 engines, 32 rows in all). */
BLV_API int blv_register(const blv_engine *e);
/* The engines this build compiles in: called once, before the table is first looked at.  A plain build's does
 * nothing (brailab_plugins_none.c); a build with plug-in folders gets one that calls each one's register
 * function (tools/plugins.py writes it). */
void blv_static_plugins(void);

#ifdef __cplusplus
}
#endif
#endif
