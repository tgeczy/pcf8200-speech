/* beep.c -- the tests' stand-in for a voice a plug-in folder compiles in: one row, which says every text as a
 * square wave of BEEP_HZ, one cycle per byte of the text.  MIT. */
#include <stdlib.h>

#include "beep.h"
#include "brailab_voices.h"

static blv_info rows[] = {{"beep:beep", "Beep (test)", "S\xC3\xADp (teszt)", "en", 0, 0, 0}};
static int opened;

static void *beep_open(const blv_source *src, char *why, int whylen)
{
    (void)src;
    (void)why;
    (void)whylen;
    opened++;
    return &opened;
}

static int beep_rate(void *state, int row, const blv_settings *s)
{
    (void)state;
    (void)row;
    (void)s;
    return BEEP_RATE;
}

static int beep_say(void *state, int row, const blv_settings *s, const char *utf8, blv_sink sink, void *user)
{
    const int half = BEEP_RATE / BEEP_HZ / 2;
    int16_t cycle[BEEP_RATE / 20];
    int i;
    (void)state;
    (void)row;
    for (i = 0; i < 2 * half; i++)
        cycle[i] = (int16_t)((i < half ? 100 : -100) * s->volume);
    for (; *utf8; utf8++)
        if (sink(user, cycle, 2 * half))
            return 1;
    return 0;
}

static void beep_close(void *state)
{
    (void)state;
    opened--;
}

void beep_register(void)
{
    static const blv_engine engine = {rows, 1, beep_open, beep_rate, beep_say, beep_close};
    blv_register(&engine);
}
