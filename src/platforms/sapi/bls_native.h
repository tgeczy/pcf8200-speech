/* bls_native.h -- the SAPI engine's side of the BraiLab voice table (src/voices/csrc/brailab_voices.h): talkhun.dll
 * found beside the caller and loaded, the one bank of voices opened from the files of an installation, a SAPI
 * request's rate, pitch and volume put on the table's scales, and the settings the settings program keeps in its
 * two files (furcsa, the sound, intonation) read and handed to a voice that takes them.  Shared by the engine DLL (brailab_sapi.cpp) and the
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
    int (*plain)(int i);
    int (*takes_furcsa)(int i);
    int (*takes_bright)(int i);
    int (*takes_intonation)(int i);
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

/* The settings SAPI's own requests cannot carry.  The settings program (settings.ps1) keeps them in two files, and
   the engine reads them from there -- never from the registry, which holds nothing of this engine but what SAPI
   itself needs (the COM class, the voice tokens):

     this user's     %APPDATA%\BraiLab SAPI\settings.toml         a person's own choice
     the machine's   %ProgramData%\BraiLab SAPI\settings.toml     what an account that chose nothing speaks with:
                                                                  the Windows sign-in screen above all, which
                                                                  speaks as SYSTEM and has no user file.  The
                                                                  settings program writes each change to both.

   Flat TOML, UTF-8: "Name = number" a line, "#" begins a comment, `true` and `false` read as 1 and 0.

     Furcsa       0 | 1        the weird voice                                          default 0
     Sound        0 | 1 | 2    original | bright | bright with the vowels' mirror images    default 0
     Intonation   0 | 1        0: each clause held at its start pitch                   default 1
     Diagnostics  0 | 1        1: the diagnostic log is written                         default 0

   Each value is looked up on its own: this user's file, then the machine's, then the default.  In a file the last
   line that names the value counts.  A line that cannot be read (no "=", a name with other characters, a value that
   is neither a number nor a quoted word) is no line at all; a value that is not one of those above -- a quoted word
   where a number belongs, a number outside the list -- is passed over and the next source asked.  So a file that
   is not there, an empty one and a damaged one all speak as the table's own defaults do, and one bad line takes
   no other setting with it.

   The files are looked at on every lookup (their size and time of writing; the three options are one lookup) and
   read again only when one has changed, so a change reaches the next thing spoken and an unchanged file costs a
   look.  One lock: the
   engine's objects live on any thread.  (Two changes of the same length inside one tick of the file system's
   clock, a millisecond or so, would be seen as one; no person saves that fast.)

   The settings program writes a new file beside the old one (settings.toml.tmp) and swaps it in, and for a moment
   of that swap there is no settings.toml at all -- measured: about a tenth of a millisecond, however Windows
   PowerShell is asked to do it.  A lookup in that moment would read "no file" as "no settings", and an engine
   object made in it would keep the wrong sound for its life.  So a file that is not there while a fresh
   settings.toml.tmp is (written in the last five seconds) is being swapped: the lookup waits a millisecond and
   looks again, for a fifth of a second at the very most. */
#define BLS_SETTINGS_FILE L"settings.toml"
#define BLS_FURCSA "Furcsa"
#define BLS_SOUND "Sound"
#define BLS_INTONATION "Intonation"
#define BLS_DIAGNOSTICS "Diagnostics"
typedef struct {
    int furcsa, sound, intonation;
} bls_options;
void bls_options_defaults(bls_options *o);
/* Where a settings file is by default: <the folder Windows keeps for it>\<folder>\settings.toml -- which 0: this
   user's roaming application data; which 1: the machine's program data.  1, or 0 when Windows names no such
   folder (out is then ""). */
int bls_settings_default(int which, const wchar_t *folder, wchar_t *out, int cap);
/* The two files, said once, before the first setting is read (what is said later changes nothing); NULL or "":
   there is no such file.  bls_settings_placed: 1 once they are said. */
void bls_settings_files(const wchar_t *user, const wchar_t *machine);
int bls_settings_placed(void);
/* One value: a number from 0 to max, else def, looked up as said above. */
long bls_setting(const char *name, long max, long def);
/* Furcsa, the sound and intonation.  `how`: BLS_READ; or one of the tests' controls --
     BLS_READ_ANY            no look at a value's kind or range: the first number in whatever stands after the "=",
                             held to 0..max
     BLS_READ_ON             a value that is nowhere read as 1
     BLS_READ_MACHINE_FIRST  the machine's file asked before the user's
     BLS_READ_USER_ONLY      the machine's file never asked
     BLS_READ_KEY_STOPS      a value in a file that is not one of the list ends the lookup: the default
     BLS_READ_NO_WAIT        a file that is not there is not there, swap or no swap */
enum { BLS_READ, BLS_READ_ANY, BLS_READ_ON, BLS_READ_MACHINE_FIRST, BLS_READ_USER_ONLY, BLS_READ_KEY_STOPS,
       BLS_READ_NO_WAIT };
void bls_options_read(bls_options *o, int how);

/* What a row of the table takes of them (blv_takes_...): the table's answer, never worked out here. */
typedef struct {
    int furcsa, bright, intonation;
} bls_takes;
/* An utterance's settings: the table's defaults with that rate and pitch, and of the options what the row takes.
   `sound` is handed over on its own: it decides the sample rate, which SAPI is told once, so the engine keeps the
   one an engine object began with (brailab_sapi.cpp) rather than the one in the files now. */
void bls_settings(const bls_api *api, long sapi_rate, long middle_adj, const bls_takes *takes, const bls_options *o,
                  int sound, blv_settings *s);

#ifdef __cplusplus
}
#endif
#endif
