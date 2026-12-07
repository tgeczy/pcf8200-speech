/* tts_stand_in.c -- a stand-in for the optional voice plug-in (src/voices/csrc/brailab_tts_plugin.h), for the tests
 * only: its six functions, and tones instead of a voice.  build.ps1 -Dev builds it beside the test tool
 * (build\sapi-tools\<arch>\stand-in\brailab_tts.dll), never into a stage; test_sapi_plugin.py puts it beside a copy
 * of the development engine, so that the engine and the voice table can be held to what they do with a voice that
 * takes none of the settings, where the real plug-in is not at hand.
 *
 * It says nothing about how the reconstruction sounds.  Each byte of the text is a tone: 8,000 Hz samples -- a rate
 * neither of the emulated voice's, so a rate declared for the wrong voice shows -- the tone's length set by the
 * tempo, its height by the byte and the pitch, as far as a test needs them to differ.  MIT.
 */
#include <string.h>

#include "brailab_tts_plugin.h"

#define RATE 8000
/* the six are exported by name: tts_stand_in.def */

static int tempo = 4, pitch;

int brailab_tts_api_version(void)
{
    return BRAILAB_TTS_API;
}

int brailab_tts_open(const char *data_dir)
{
    (void)data_dir;                                  /* it has no data files */
    return 0;
}

void brailab_tts_close(void)
{
}

int brailab_tts_sample_rate(void)
{
    return RATE;
}

int brailab_tts_set(int t, int p, int v)
{
    (void)v;
    tempo = t < 0 ? 0 : t > 9 ? 9 : t;
    pitch = p < -1 ? -1 : p > 1 ? 1 : p;
    return 0;
}

int brailab_tts_say(const char *utf8, brailab_tts_sink sink, void *user)
{
    int16_t pcm[64];
    const unsigned char *c;
    if (!utf8 || !sink)
        return -1;
    for (c = (const unsigned char *)utf8; *c; c++) {
        /* a square wave: its half period from the byte and the pitch, 4 to 19 samples; (14 - tempo) blocks of it */
        const int half = 4 + (*c & 15) - pitch;
        int block, i, at = 0;
        if (*c == ' ')
            continue;
        for (block = 0; block < 14 - tempo; block++) {
            for (i = 0; i < 64; i++, at++)
                pcm[i] = (int16_t)((at / half) & 1 ? -6000 : 6000);
            if (sink(user, pcm, 64))
                return 1;
        }
    }
    return 0;
}
