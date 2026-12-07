/* brailab_plugin.h -- loading the optional voice plug-in (brailab_tts_plugin.h) and speaking through it: the one
 * copy every front end shares (brailab_plugin.c).  Which file to look for, and where, is each front end's own
 * business; this takes the library it is given.  One plug-in per process, one caller at a time.  MIT. */
#ifndef BRAILAB_PLUGIN_H
#define BRAILAB_PLUGIN_H

#include "brailab_tts_plugin.h"

#ifdef __cplusplus
extern "C" {
#endif

/* library: what the system's loader is given: a path, or a bare name where the program's own libraries are found
 * by name (an Android app's).  dir1, dir2: the folders its two data files are looked for in, in that order (dir2
 * may be NULL or the same).  1 with the plug-in open; 0 without, the reason in brailab_plugin_why(). */
int brailab_plugin_open(const char *library, const char *dir1, const char *dir2);
int brailab_plugin_loaded(void);
const char *brailab_plugin_why(void);                /* "" or why the plug-in was not taken */
int brailab_plugin_rate(void);                       /* its sample rate */

/* Says UTF-8 text through the sink: tempo 0..9, pitch -1..1; the voice is left at its own level.  The plug-in's
 * own answer: 0 said to the end, 1 the sink stopped it, negative nothing was said. */
int brailab_plugin_say(const char *utf8, int tempo, int pitch, brailab_tts_sink sink, void *user);
void brailab_plugin_close(void);

#ifdef __cplusplus
}
#endif
#endif
