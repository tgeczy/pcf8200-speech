/*
 * bla_map.c -- Android's request on top of the app's sliders.  A SynthesisRequest carries a speech rate and a
 * pitch in percent (100 = normal: the system's own text-to-speech sliders, and what a screen reader adds, such
 * as a raised pitch for a capital letter).  The voices take NVDA's 0-100 sliders (brailab_voices.h), so the
 * request is folded into the slider value that gives the same sound.  MIT.
 */
#include <math.h>

#include "bla_map.h"
#include "brailab_voices.h"

static int held(double v)
{
    return v < 0.0 ? 0 : v > 100.0 ? 100 : (int)(v + 0.5);
}

int bla_rate(int slider, int request_percent)
{
    const double fastest = blv_time_scale(100), slowest = blv_time_scale(0);
    double scale;
    if (request_percent < 10)
        request_percent = 10;
    scale = blv_time_scale(slider) * 100.0 / request_percent;
    return held((slowest - scale) / (slowest - fastest) * 100.0);
}

int bla_pitch(int slider, int request_percent)
{
    if (request_percent < 10)
        request_percent = 10;
    return held(50.0 + 100.0 * log2(blv_pitch_factor(slider) * request_percent / 100.0));
}
