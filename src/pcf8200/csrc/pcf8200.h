/* pcf8200.h -- the PCF8200 audio core in plain C.
 *
 * The same model as pcf8200_core.py, which stays the reference: per-sample
 * parameters in, audio out, in any block size.  The tests hold the two together.
 * MIT, see ../LICENSE.
 */
#ifndef PCF8200_H
#define PCF8200_H

#include <stdint.h>

#ifdef _WIN32
#define PCF8200_API __declspec(dllexport)
#else
#define PCF8200_API __attribute__((visibility("default")))
#endif

#define PCF8200_MAX_FORMANTS 5
#define PCF8200_HIGHPASS_POLES 3
#define PCF8200_NOISE_POLES 3
#define PCF8200_HOLD_MAX 256    /* the longest window of pcf8200_tracker_hold, in samples */

/* All doubles, in this order: the Python side and pcf8200_defaults.h both write
 * this as one flat array. */
typedef struct {
    double rate;            /* internal speech rate, Hz */
    double source_tilt_hz;  /* 0 = no glottal tilt */
    double noise_gain;
    double noise_lowpass_hz[PCF8200_NOISE_POLES];   /* one-pole low-passes on the noise; 0 = unused */
    double clean_from_hz;   /* between these two pitches the source is the band-limited sawtooth; */
    double clean_to_hz;     /* below half the first and above twice the second, the chip's plain counter */
    double harmonic_fade;
    double lowpass;         /* non-zero runs lp_sos in the loop */
    double lp_sos[10];      /* two sections: b0 b1 b2 a1 a2 */
    double highpass_hz;     /* 0 = none */
    double gain;
    double knee;            /* 0 = none */
    double seed;            /* a 32-bit unsigned value */
} pcf8200_params;

typedef struct {
    pcf8200_params p;
    int nf;
    double tilt;            /* the tilt pole, when source_tilt_hz is set */
    double ha;              /* the high-pass pole, when highpass_hz is set */
    double phase;           /* unwrapped: the running sum of pitch / rate */
    double ty;
    double y1[PCF8200_MAX_FORMANTS], y2[PCF8200_MAX_FORMANTS];
    double lz[4];
    double hx[PCF8200_HIGHPASS_POLES], hy[PCF8200_HIGHPASS_POLES];
    double na[PCF8200_NOISE_POLES], nz[PCF8200_NOISE_POLES];   /* the noise low-passes in use */
    int nn;                 /* how many of them */
    uint32_t noise;
} pcf8200_core;

/* Turns the chip's 5-byte frames into the per-sample parameters pcf8200_run takes:
 * each frame glides from the one before it. */
typedef struct {
    double rate;
    int female;             /* the four-formant table */
    int nf;
    int honour_fs;          /* 0: every standard frame is 12.8 ms, whatever the FS bits say */
    int flat_pitch;         /* hold the start pitch: no intonation */
    int fs;
    double time_scale;
    double anchor, pitch;
    int have_prev;
    int prev_noise;         /* the frame before was hiss */
    double prev_amp, prev_fc[PCF8200_MAX_FORMANTS], prev_bw[PCF8200_MAX_FORMANTS];
    /* the hold (pcf8200_tracker_hold): the window, 1 when off, and the formants' last window - 1
     * values as the frames stated them, oldest at hold_at */
    int hold_window, hold_at, hold_primed;
    double hold_fc[PCF8200_MAX_FORMANTS][PCF8200_HOLD_MAX - 1];
    double hold_bw[PCF8200_MAX_FORMANTS][PCF8200_HOLD_MAX - 1];
} pcf8200_tracker;

/* The largest frame: 17.6 ms at FD x5, in samples at 1:1 time scale. */
#define PCF8200_MAX_FRAME_SAMPLES 880

#ifdef __cplusplus
extern "C" {
#endif

PCF8200_API int pcf8200_core_size(void);
PCF8200_API int pcf8200_tracker_size(void);

PCF8200_API void pcf8200_tracker_init(pcf8200_tracker *t, const pcf8200_params *p, int female,
                                      int honour_fs, int flat_pitch, double time_scale,
                                      int pitch_byte);
/* The chip's start-pitch command, and the FS bits of a control write. */
PCF8200_API void pcf8200_tracker_pitch(pcf8200_tracker *t, int pitch_byte);
PCF8200_API void pcf8200_tracker_speed(pcf8200_tracker *t, int fs);
/* The hold: no formant's frequency or bandwidth moves faster than it would across a standard frame
 * of `samples` samples.  Off (0, as pcf8200_tracker_init leaves it) the tracker is the chip's own:
 * a frame's formants glide in a straight line across that frame, however short a time scale has
 * made it.  A time scale squeezes frames below anything the chip can do (its shortest is 8.8 ms),
 * and a formant that crosses 1500 Hz while its bandwidth falls from 3000 to 250 Hz inside 5 or 6 ms
 * makes the filters ring: a crack, at some rates and not at their neighbours (tests/test_hold.py
 * has the measurements).
 *
 * On, fc and bw are each the mean of their last W values as the frames stated them, W = samples
 * less the standard frame's length at the time scale and speed in force now, plus one: so a move
 * takes `samples` samples from first to last, and where the standard frame is that long or longer
 * W is one and nothing at all is done.  W is fixed here, for every frame until the next call,
 * whatever their own lengths (a window that changed with the frame would step the tracks where two
 * frames meet); call it after pcf8200_tracker_speed.  The amplitudes and the pitch are left as
 * they are.  samples: 0 to PCF8200_HOLD_MAX + the standard frame - 1; beyond it W is held to
 * PCF8200_HOLD_MAX. */
PCF8200_API void pcf8200_tracker_hold(pcf8200_tracker *t, int samples);
/* How many samples this frame will give. */
PCF8200_API int pcf8200_tracker_length(const pcf8200_tracker *t, const uint8_t *frame);
/* Write the frame's parameters and return their length.  voice_amp, noise_amp, pitch: one
 * value per sample.  fc, bw: nf rows, each `stride` values apart.  Each source has its own
 * amplitude, and the one the frame does not use fades to zero across it: see fade() in
 * pcf8200_core.py. */
PCF8200_API int pcf8200_tracker_frame(pcf8200_tracker *t, const uint8_t *frame,
                                      double *voice_amp, double *noise_amp, double *pitch,
                                      double *fc, double *bw, int stride);

/* Returns 0, or -1 if nf is out of range. */
PCF8200_API int pcf8200_init(pcf8200_core *c, int nf, const pcf8200_params *p);

/* Audio for the next n samples.  voice_amp, noise_amp, pitch (Hz): n values each; the
 * excitation is the voice at voice_amp plus the hiss at noise_amp.  fc, bw: nf rows of n
 * values, in hertz.  out: n values. */
PCF8200_API void pcf8200_run(pcf8200_core *c, const double *voice_amp, const double *noise_amp,
                             const double *pitch, const double *fc, const double *bw,
                             int n, double *out);

/* pcf8200_run, and beside it what each source gives alone: out_voiced is what `voiced` would give
 * from pcf8200_run with noise_amp all zero, out_hiss what `hiss` would give with voice_amp all
 * zero, to the last bit.  The three cores are made alike (pcf8200_init with one nf and one set of
 * parameters) and are only ever run together.  The sources and the formants' coefficients, which
 * are most of the work, are made once. */
PCF8200_API void pcf8200_run_split(pcf8200_core *c, pcf8200_core *voiced, pcf8200_core *hiss,
                                   const double *voice_amp, const double *noise_amp,
                                   const double *pitch, const double *fc, const double *bw, int n,
                                   double *out, double *out_voiced, double *out_hiss);

/* For the tests: the two states that must match the reference exactly. */
PCF8200_API double pcf8200_phase(const pcf8200_core *c);
PCF8200_API uint32_t pcf8200_noise_state(const pcf8200_core *c);

#ifdef __cplusplus
}
#endif

#endif
