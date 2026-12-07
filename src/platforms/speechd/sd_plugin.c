/*
 * sd_plugin.c -- the optional voice plug-in (brailab_tts_plugin.h) as this module uses it: where it looks for it,
 * and how its samples go out.  Loading it and speaking through it is src/voices/csrc/brailab_plugin.c, which every
 * front end shares.  The plug-in is a binary that is not built from this repository; when there is none, none of
 * this runs.  Its samples come back through a callback, are turned by the volume, and go out in the module's
 * usual blocks, with a look for STOP after each.  MIT.
 */
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "brailab_plugin.h"
#include "sd_io.h"
#include "sd_plugin.h"

static char why[400];                                /* a plug-in was named or there and was not taken: the reason */

int sd_plugin_load(const char *file, const char *datadir)
{
    char path[1100], own[1100], *slash;
    const int given = file && *file;
    why[0] = 0;
    if (given)
        snprintf(path, sizeof path, "%s", file);
    else
        snprintf(path, sizeof path, "%s/libbrailab_tts.so", datadir);
    if (!strchr(path, '/')) {                        /* a bare name would be searched for: never that */
        snprintf(why, sizeof why, "BrailabTtsPlugin \"%.300s\" is not a path (it needs a /)", path);
        return 0;
    }
    if (access(path, R_OK) != 0) {
        if (given)                                   /* none in the data folder is the usual case: said only if named */
            snprintf(why, sizeof why, "BrailabTtsPlugin \"%.300s\" is not there", path);
        return 0;
    }
    /* the plug-in's own folder, where its data files are looked for first (#31) */
    snprintf(own, sizeof own, "%s", path);
    slash = strrchr(own, '/');
    if (slash == own)
        own[1] = 0;
    else
        *slash = 0;
    if (brailab_plugin_open(path, own, datadir))
        return 1;
    snprintf(why, sizeof why, "%s", brailab_plugin_why());
    return 0;
}

/* The plug-in's samples, turned by the volume and gathered into blocks; STOP is polled after each block. */
static struct {
    int16_t pcm[SD_AUDIO_BLOCK];
    int n, stopped;
    double gain;
} out;

static int tts_sink(void *user, const int16_t *pcm, int n)
{
    int i;
    (void)user;
    for (i = 0; i < n; i++) {
        double v = pcm[i] * out.gain;
        v = v > 32767.0 ? 32767.0 : v < -32767.0 ? -32767.0 : v;
        out.pcm[out.n++] = (int16_t)(v >= 0.0 ? v + 0.5 : v - 0.5);
        if (out.n == SD_AUDIO_BLOCK) {
            sd_send_audio(out.pcm, out.n, brailab_plugin_rate());
            out.n = 0;
            if ((out.stopped = sd_poll_stop()) != SD_GO)
                return 1;
        }
    }
    return 0;
}


int sd_plugin_loaded(void)
{
    return brailab_plugin_loaded();
}

const char *sd_plugin_why(void)
{
    return why;
}

int sd_plugin_say(const char *utf8, int tempo, int pitch, double gain)
{
    out.n = out.stopped = 0;
    out.gain = gain;
    brailab_plugin_say(utf8, tempo, pitch, tts_sink, NULL);
    if (!out.stopped && out.n)
        sd_send_audio(out.pcm, out.n, brailab_plugin_rate());
    return out.stopped;
}

void sd_plugin_close(void)
{
    brailab_plugin_close();
}
