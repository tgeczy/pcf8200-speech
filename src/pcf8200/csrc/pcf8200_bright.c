/* pcf8200_bright.c -- see pcf8200_bright.h, and ../bright.py for what this does and why.
 *
 * The stage works in steps of 50 samples in and 240 out (5 ms), 12 steps behind its input.
 * Every buffer below is a window that slides one step at a time, newest samples last.  In the
 * comments a sample's number is its place in the utterance at 10 kHz, t is the step that has
 * just come in (samples 50t to 50t+49) and s = t - 12 is the step going out.
 *
 * Every sum is made in the order bright.py makes it, so the two agree to the last bit wherever
 * the C library's log10 does.  A filter's sum is made in eight lanes, tap j into lane j mod 8, and
 * the lanes are then added pairwise: in one chain each addition waits for the one before it, and
 * that was most of the stage's time.
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "pcf8200_bright.h"
#include "pcf8200_bright_tables.h"

#define IN BRIGHT_STEP_IN
#define OUT BRIGHT_STEP_OUT
#define LAT BRIGHT_LATENCY_STEPS
#define HY (14 * IN)        /* y and the pitch: samples 50s-50 to 50s+649, so sample 50s+x is [x+50] */
#define HX 256              /* the two parts, for the band filters */
#define HB (3 * IN)         /* the hiss bands, squared */
#define HE (11 * IN)        /* the hiss's density and lean: sample 50s+x is [x+50] */
#define NW (BRIGHT_NOISE_TAPS - 1)
#define KT (2 * BRIGHT_RESTART_HALF + 2)    /* the dip around a fresh start of the cycle */
#define SINE_SHIFT (32 - BRIGHT_SINE_BITS)

typedef char bright_sizes_fit[(BRIGHT_BAND_TAPS == 129 && BRIGHT_FAST_TAPS == 81 && IN == 50 && OUT == 240
                               && LAT == 12 && BRIGHT_UP_FACTOR == 24 && BRIGHT_DOWN_FACTOR == 5
                               && BRIGHT_UP_CENTRE >= 24 * IN && BRIGHT_UP_CENTRE < 24 * (IN + 1)
                               && BRIGHT_UP_TAPS <= 24 * 2 * IN + 24 && (BRIGHT_NOISE_TAPS & 1)
                               && BRIGHT_RESTART_HALF >= 1 && BRIGHT_RESTART_HALF <= 56) ? 1 : -1];

struct pcf8200_bright {
    double part[5][IN];     /* a step being filled: y, voiced, hiss, pitch, cycle */
    int fill;
    int locked;             /* the cycle is given, not counted here from the pitch */
    long long total_in, total_out;
    long steps;             /* steps taken in */
    uint32_t phase;         /* the voice's cycle as a 32-bit count */
    uint32_t noise_at;      /* the 48 kHz sample the noise windows start at, less half a filter */

    double y[HY], p[HY], w[HY];
    double xv[HX], xn[HX];
    double b2s[HB], b2h[HB], b2l[HB];
    double dn[HE], lean[HE];
    double fresh[HX];       /* 1 where the cycle starts afresh */
    double gate[HE];        /* the voiced additions' dip around those: sample 50s+x is [x+50] */
    double kernel[KT];
    double S[5], A[11], M[5], F[3];     /* the voiced level's hops: sums, averages, medians, smoothed */
    double wb[NW + OUT], wh[NW + OUT];  /* white noise for the breath and for the hiss */
};

/* The same value for the same index, always: bright.py's white(). */
static double white(uint32_t index, uint32_t seed)
{
    uint32_t x = index * 0x9E3779B9U + seed;
    x ^= x >> 16;
    x *= 0x85EBCA6BU;
    x ^= x >> 13;
    x *= 0xC2B2AE35U;
    x ^= x >> 16;
    return (double)(int32_t)x * (1.0 / 2147483648.0);
}

static void slide(double *window, int size, const double *in, int n)
{
    memmove(window, window + n, (size_t)(size - n) * sizeof(double));
    memcpy(window + size - n, in, (size_t)n * sizeof(double));
}

/* sum of h[j * stride] * x[-j], in eight lanes: x points at the newest sample the filter takes */
static double fir(const double *h, int stride, int taps, const double *x)
{
    double a0 = 0.0, a1 = 0.0, a2 = 0.0, a3 = 0.0, a4 = 0.0, a5 = 0.0, a6 = 0.0, a7 = 0.0;
    int j = 0;
    for (; j + 8 <= taps; j += 8) {
        a0 += h[j * stride] * x[-j];
        a1 += h[(j + 1) * stride] * x[-j - 1];
        a2 += h[(j + 2) * stride] * x[-j - 2];
        a3 += h[(j + 3) * stride] * x[-j - 3];
        a4 += h[(j + 4) * stride] * x[-j - 4];
        a5 += h[(j + 5) * stride] * x[-j - 5];
        a6 += h[(j + 6) * stride] * x[-j - 6];
        a7 += h[(j + 7) * stride] * x[-j - 7];
    }
    switch (taps - j) {         /* what is left goes into lanes 0 upward */
    case 7: a6 += h[(j + 6) * stride] * x[-j - 6];  /* fall through */
    case 6: a5 += h[(j + 5) * stride] * x[-j - 5];  /* fall through */
    case 5: a4 += h[(j + 4) * stride] * x[-j - 4];  /* fall through */
    case 4: a3 += h[(j + 3) * stride] * x[-j - 3];  /* fall through */
    case 3: a2 += h[(j + 2) * stride] * x[-j - 2];  /* fall through */
    case 2: a1 += h[(j + 1) * stride] * x[-j - 1];  /* fall through */
    case 1: a0 += h[j * stride] * x[-j];
    }
    return ((a0 + a1) + (a2 + a3)) + ((a4 + a5) + (a6 + a7));
}

static double sine(uint32_t phase)
{
    const uint32_t i = phase >> SINE_SHIFT;
    const double frac = (double)(phase & ((1U << SINE_SHIFT) - 1U)) * (1.0 / (double)(1U << SINE_SHIFT));
    return BRIGHT_SINE[i] + (BRIGHT_SINE[i + 1] - BRIGHT_SINE[i]) * frac;
}

static double median11(const double *a)
{
    double v[11];
    int i, j;
    for (i = 0; i < 11; i++) {
        const double x = a[i];
        for (j = i; j > 0 && v[j - 1] > x; j--)
            v[j] = v[j - 1];
        v[j] = x;
    }
    return v[5];
}

static void push1(double *window, int size, double value)
{
    memmove(window, window + 1, (size_t)(size - 1) * sizeof(double));
    window[size - 1] = value;
}

void pcf8200_bright_reset(pcf8200_bright *b)
{
    const int half = NW / 2;
    int i;
    memset(b, 0, sizeof *b);
    for (i = 0; i < KT; i++) {      /* 1 on the two samples a fresh start lies between, 0 HALF away */
        const int d = i - (BRIGHT_RESTART_HALF + 1), away = d < -1 ? -1 - d : d > 0 ? d : 0;
        b->kernel[i] = (BRIGHT_RESTART_HALF - away) / (double)BRIGHT_RESTART_HALF;
    }
    b->noise_at = (uint32_t)0 - (uint32_t)half;
    for (i = 0; i < NW; i++) {
        b->wb[i] = white(b->noise_at + (uint32_t)i, BRIGHT_SEED_BREATH);
        b->wh[i] = white(b->noise_at + (uint32_t)i, BRIGHT_SEED_HISS);
    }
}

pcf8200_bright *pcf8200_bright_create(void)
{
    pcf8200_bright *b = (pcf8200_bright *)malloc(sizeof *b);
    if (b)
        pcf8200_bright_reset(b);
    return b;
}

void pcf8200_bright_destroy(pcf8200_bright *b)
{
    free(b);
}

/* The 240 samples of step s = t - 12. */
static void emit(pcf8200_bright *b, double *out)
{
    int u, i;
    for (i = 0; i < OUT; i++) {
        b->wb[NW + i] = white(b->noise_at + (uint32_t)(NW + i), BRIGHT_SEED_BREATH);
        b->wh[NW + i] = white(b->noise_at + (uint32_t)(NW + i), BRIGHT_SEED_HISS);
    }
    for (u = 0; u < OUT; u++) {
        const int q = (5 * u) / 24, r = (5 * u) % 24;
        const double frac = r / 24.0;
        const int v = 5 * u + BRIGHT_UP_CENTRE, jj = v / 24, rr = v % 24;
        const double xr = q + r / 24.0;
        const int early = xr < 24.5;
        const double fa = early ? b->F[0] : b->F[1], fb = early ? b->F[1] : b->F[2];
        const double ev = fa + (fb - fa) * ((early ? xr + 25.5 : xr - 24.5) / 50.0);
        const double p48 = b->p[q + IN] + (b->p[q + IN + 1] - b->p[q + IN]) * frac;
        const double dn48 = b->dn[q + IN] + (b->dn[q + IN + 1] - b->dn[q + IN]) * frac;
        const double gate = b->gate[q + IN] + (b->gate[q + IN + 1] - b->gate[q + IN]) * frac;
        const int live = ev >= BRIGHT_LIVE;
        /* the low band: y between its samples, by every 24th tap from rr on */
        const double low = fir(BRIGHT_UP + rr, 24, (BRIGHT_UP_TAPS - 1 - rr) / 24 + 1, b->y + IN + jj);
        double harm = 0.0, breath = 0.0, band = 0.0;

        if (b->locked) {        /* the voice's own cycle, between its samples */
            const double jump = b->w[q + IN + 1] - b->w[q + IN];
            const double at = b->w[q + IN] + frac * (jump - floor(jump));
            b->phase = (uint32_t)((at - floor(at)) * 4294967296.0);
        } else {
            b->phase += (uint32_t)(p48 * (4294967296.0 / BRIGHT_RATE_OUT));
        }

        if (live && p48 >= BRIGHT_MIN_PITCH) {
            const double amp = sqrt(ev * p48 * (2.0 / BRIGHT_SEAM_WIDTH));
            int k = (int)(BRIGHT_CROSS_LO / p48);
            for (k = k < 1 ? 1 : k;; k++) {
                const double f = k * p48;
                double x, gain;
                int gi;
                if (f >= BRIGHT_TOP_HI)
                    break;
                if (!(f > BRIGHT_CROSS_LO))
                    continue;
                x = (f - BRIGHT_CROSS_LO) * BRIGHT_GAIN_PER_HZ;
                gi = (int)x;
                gain = BRIGHT_GAIN[gi] + (BRIGHT_GAIN[gi + 1] - BRIGHT_GAIN[gi]) * (x - gi);
                harm += amp * gain * sine((uint32_t)k * b->phase);
            }
            if (b->locked)
                harm = harm * gate;
        }
        if (live) {
            const double pulse = (1.0 + BRIGHT_PULSE_DEPTH * sine(b->phase + 0x40000000U)) * BRIGHT_PULSE_NORM;
            breath = sqrt(ev / BRIGHT_SEAM_WIDTH) * fir(BRIGHT_NOISE_BREATH, 1, BRIGHT_NOISE_TAPS, b->wb + u + NW)
                     * pulse;
            if (b->locked)
                breath = breath * gate;
        }
        if (dn48 * BRIGHT_SEAM_WIDTH >= BRIGHT_LIVE) {
            const double lean = b->lean[q + IN] + (b->lean[q + IN + 1] - b->lean[q + IN]) * frac;
            const double flat = fir(BRIGHT_NOISE_FLAT, 1, BRIGHT_NOISE_TAPS, b->wh + u + NW);
            const double fall = fir(BRIGHT_NOISE_FALL, 1, BRIGHT_NOISE_TAPS, b->wh + u + NW);
            band = sqrt(dn48) * (lean * flat + (1.0 - lean) * fall);
        }
        out[u] = ((low + BRIGHT_HARM * harm) + BRIGHT_BREATH * breath) + BRIGHT_HISS * band;
    }
    memmove(b->wb, b->wb + OUT, (size_t)NW * sizeof(double));
    memmove(b->wh, b->wh + OUT, (size_t)NW * sizeof(double));
    b->noise_at += (uint32_t)OUT;
}

/* One step in; 240 samples out once the stage has its look-ahead.  Returns how many. */
static int step(pcf8200_bright *b, const double *y, const double *voiced, const double *hiss,
                const double *pitch, const double *cycle, double *out)
{
    double clean[IN], where[IN], fresh[IN], sq[3][IN], level[IN], lean[IN], sum = 0.0;
    int i;

    for (i = 0; i < IN; i++) {
        const double p = isfinite(pitch[i]) ? fabs(pitch[i]) : 0.0;
        clean[i] = p > BRIGHT_MAX_PITCH ? BRIGHT_MAX_PITCH : p;
        where[i] = isfinite(cycle[i]) ? cycle[i] : 0.0;
        fresh[i] = 0.0;
        if (b->locked && (b->steps || i)) {
            /* a fresh start: the cycle is not where the pitch says the sample before it leads */
            const double off = (where[i] - (i ? where[i - 1] : b->w[HY - 1])) - clean[i] / BRIGHT_RATE_IN;
            fresh[i] = fabs(off - floor(off + 0.5)) > BRIGHT_RESTART_TOL ? 1.0 : 0.0;
        }
    }
    slide(b->fresh, HX, fresh, IN);
    slide(b->y, HY, y, IN);
    slide(b->p, HY, clean, IN);
    slide(b->w, HY, where, IN);
    slide(b->xv, HX, voiced, IN);
    slide(b->xn, HX, hiss, IN);

    /* the bands, for the hop two steps back (the filters reach 64 samples ahead): sample
     * 50(t-2)+i takes x up to 50(t-2)+i+64, which is [HX - 86 + i] */
    for (i = 0; i < IN; i++) {
        const double bv = fir(BRIGHT_BAND_SEAM, 1, BRIGHT_BAND_TAPS, b->xv + HX - 86 + i);
        const double bs = fir(BRIGHT_BAND_SEAM, 1, BRIGHT_BAND_TAPS, b->xn + HX - 86 + i);
        const double bh = fir(BRIGHT_BAND_HIGH, 1, BRIGHT_BAND_TAPS, b->xn + HX - 86 + i);
        const double bl = fir(BRIGHT_BAND_LOW, 1, BRIGHT_BAND_TAPS, b->xn + HX - 86 + i);
        sum += bv * bv;
        sq[0][i] = bs * bs;
        sq[1][i] = bh * bh;
        sq[2][i] = bl * bl;
    }
    slide(b->b2s, HB, sq[0], IN);
    slide(b->b2h, HB, sq[1], IN);
    slide(b->b2l, HB, sq[2], IN);

    /* the hiss, followed quickly, for the hop three steps back: sample 50(t-3)+i takes the
     * squares up to 40 samples ahead of it, which is [90 + i] */
    for (i = 0; i < IN; i++) {
        const double es = fir(BRIGHT_FAST, 1, BRIGHT_FAST_TAPS, b->b2s + 90 + i);
        const double eh = fir(BRIGHT_FAST, 1, BRIGHT_FAST_TAPS, b->b2h + 90 + i);
        const double el = fir(BRIGHT_FAST, 1, BRIGHT_FAST_TAPS, b->b2l + 90 + i);
        const double tilt = 10.0 * log10((eh + 1e-20) / (el + 1e-20));
        const double l = (tilt + BRIGHT_TILT_OFFSET) / BRIGHT_TILT_SPAN;
        level[i] = es / BRIGHT_SEAM_WIDTH;
        lean[i] = l < 0.0 ? 0.0 : l > 1.0 ? 1.0 : l;
    }
    slide(b->dn, HE, level, IN);
    slide(b->lean, HE, lean, IN);

    /* the dip around fresh starts, for that same hop: sample 50(t-3)+i takes the starts up to
     * HALF+1 samples ahead of it, which is [HX - 199 + HALF + i] */
    for (i = 0; i < IN; i++) {
        const double dip = 1.0 - fir(b->kernel, 1, KT, b->fresh + HX - 199 + BRIGHT_RESTART_HALF + i);
        level[i] = dip < 0.0 ? 0.0 : dip;
    }
    slide(b->gate, HE, level, IN);

    /* the voiced part, followed slowly: hop t-2's sum, hop t-4's 20 ms average, hop t-9's
     * median of eleven, hop t-11's smoothed value */
    push1(b->S, 5, sum);
    push1(b->A, 11, (0.5 * b->S[0] + b->S[1] + b->S[2] + b->S[3] + 0.5 * b->S[4]) / 200.0);
    push1(b->M, 5, median11(b->A));
    push1(b->F, 3, (0.25 * b->M[0] + 0.75 * b->M[1] + b->M[2] + 0.75 * b->M[3] + 0.25 * b->M[4]) / 3.0);

    if (b->steps++ < LAT)
        return 0;
    emit(b, out);
    return OUT;
}

int pcf8200_bright_push(pcf8200_bright *b, const double *y, const double *voiced,
                        const double *hiss, const double *pitch, const double *cycle,
                        int n, double *out)
{
    const double *in[5];
    int at = 0, written = 0, i;
    in[0] = y;
    in[1] = voiced;
    in[2] = hiss;
    in[3] = pitch;
    in[4] = cycle;
    if (n <= 0)
        return 0;
    if (!b->total_in)
        b->locked = cycle != NULL;
    b->total_in += n;
    while (at < n) {
        int take = IN - b->fill;
        if (take > n - at)
            take = n - at;
        for (i = 0; i < 5; i++) {
            if (in[i])
                memcpy(b->part[i] + b->fill, in[i] + at, (size_t)take * sizeof(double));
            else
                memset(b->part[i] + b->fill, 0, (size_t)take * sizeof(double));
        }
        b->fill += take;
        at += take;
        if (b->fill == IN) {
            b->fill = 0;
            written += step(b, b->part[0], b->part[1], b->part[2], b->part[3], b->part[4], out + written);
        }
    }
    b->total_out += written;
    return written;
}

int pcf8200_bright_flush(pcf8200_bright *b, double *out)
{
    static const double silence[IN];
    const long long total = (b->total_in * BRIGHT_UP_FACTOR + BRIGHT_DOWN_FACTOR - 1) / BRIGHT_DOWN_FACTOR;
    long long left = total - b->total_out;
    int written = 0, i;
    if (b->fill) {
        for (i = 0; i < 5; i++)
            memset(b->part[i] + b->fill, 0, (size_t)(IN - b->fill) * sizeof(double));
        written += step(b, b->part[0], b->part[1], b->part[2], b->part[3], b->part[4], out + written);
    }
    for (i = 0; i < LAT && written < left; i++)
        written += step(b, silence, silence, silence, silence, silence, out + written);
    if (left > written)
        left = written;
    pcf8200_bright_reset(b);
    return (int)left;
}
