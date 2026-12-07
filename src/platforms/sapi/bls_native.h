/* bls_native.h -- the SAPI engine's side of the BraiLab voice table (src/voices/csrc/brailab_voices.h): talkhun.dll
 * found beside the caller and loaded, the one bank of voices opened from the files of an installation, and a SAPI
 * request's rate, pitch and volume put on the table's scales.  Shared by the engine DLL (brailab_sapi.cpp) and the
 * test and build tool (sapi_harness.cpp), so the tool lists the voices with the engine's own loading code.
 *
 * Plain C, Windows only.  MIT.
 */
#ifndef BLS_NATIVE_H
#define BLS_NATIVE_H

#include <windows.h>
#include "../../voices/csrc/brailab_voices.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The voice table's functions, from talkhun.dll. */
typedef struct {
    HMODULE dll;
    int (*count)(void);
    const blv_info *(*info)(int i);
    int (*find)(const char *id);
    void (*defaults)(blv_settings *s);
    blv_bank *(*open)(const blv_source *src);
    void (*close)(blv_bank *k);
    int (*available)(const blv_bank *k, int i);
    const char *(*why)(const blv_bank *k, int i);
    int (*sample_rate)(const blv_bank *k, int i, const blv_settings *s);
    int (*say)(blv_bank *k, int i, const blv_settings *s, const char *utf8, blv_sink sink, void *user);
    int (*say_marked)(blv_bank *k, int i, const blv_settings *s, const char *utf8, const int *marks, int n_marks,
                      blv_sink sink, blv_reached reached, void *user);
} bls_api;

/* Loads dir\talkhun.dll (dir: a folder, no trailing backslash) by its full path and resolves every function.
   1, or 0 with the reason in err (the API then all NULL). */
int bls_load(bls_api *api, const wchar_t *dir, char *err, int errlen);

/* The plug-in's file name: the software reconstruction is offered when this library is in dll_dir, with its two
   data files beside it (a plain build carries none of the three). */
#define BLS_PLUGIN_DLL L"brailab_tts.dll"

/* The bank of an installation: TALKHUN0.COM read from data_dir (its bytes are handed to the table, which never
   opens a file itself), and the plug-in named when dll_dir holds it -- its library by its full path (UTF-8, as the
   table's loader takes it), its folder in the ANSI form (the plug-in opens its data files with the C library's
   fopen; it looks beside itself first, then in data_dir).  What could not be made is simply not available (blv_available, blv_why); `note` gets what this function
   itself has to say ("" when nothing): TALKHUN0.COM unreadable, or a plug-in folder with no ANSI name.
   NULL only when out of memory. */
blv_bank *bls_open(const bls_api *api, const wchar_t *dll_dir, const wchar_t *data_dir, char *note, int notelen);

/* A folder's name as the C library's fopen takes it (the ANSI code page; its 8.3 name when it has one, so a name
   outside the code page still opens).  1, or 0 when it cannot be said. */
int bls_ansi_path(const wchar_t *path, char *out, int cap);

/* SAPI's scales onto the table's (NVDA's 0-100), linearly, so that SAPI's own defaults are the table's:
     rate    -10..10 -> 0..100, 0 -> 50     (ISpVoice::SetRate plus a fragment's RateAdj, the sum held to -10..10)
     pitch   -10..10 -> 0..100, 0 -> 50     (a fragment's PitchAdj.MiddleAdj)
   SAPI's volume is not put on the table's slider: that one is not a plain gain from zero (blv_gain: 0.25 at 0), and
   SAPI's volume is a share of full that reaches silence at 0, as it does on Microsoft's voices and on the sibling
   engines.  So the voice speaks at the table's own default, and its samples are scaled afterwards:
     volume  the program's 0..100 times the fragment's share 0..100 -> a percentage, to the nearest (one rounding
             of the product, so 50 of 50 is 25); 100 leaves the samples as the table made them */
int bls_sapi_rate(long sapi_rate);
int bls_sapi_pitch(long middle_adj);
int bls_sapi_volume(int program, int fragment);
/* Samples at that percentage of themselves, in place, each to the nearest; 100 changes nothing. */
void bls_scale(int16_t *pcm, int n, int percent);
/* An utterance's settings: the table's defaults with that rate and pitch. */
void bls_settings(const bls_api *api, long sapi_rate, long middle_adj, blv_settings *s);

#ifdef __cplusplus
}
#endif
#endif
