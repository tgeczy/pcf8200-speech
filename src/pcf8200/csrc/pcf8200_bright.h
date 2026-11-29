/* pcf8200_bright.h -- the bright stage: the chip's 10 kHz voice in, a 48 kHz voice out, with a
 * new band above 5 kHz.
 *
 * Below about 4.75 kHz what comes out is what went in, upsampled and otherwise untouched.
 * Above, harmonics, breath and hiss are added, each scaled from the top of the voice's own
 * band and following it in time.  ../bright.py is the reference and says what and why; this
 * is the same arithmetic a block at a time, and tests/test_bright.py holds the two together.
 * MIT, see ../LICENSE.
 */
#ifndef PCF8200_BRIGHT_H
#define PCF8200_BRIGHT_H

#include "pcf8200.h"

#define PCF8200_BRIGHT_RATE 48000

/* The most pcf8200_bright_push writes for n samples in, and the most pcf8200_bright_flush writes. */
#define PCF8200_BRIGHT_ROOM(n) ((((n) + 49) / 50) * 240)
#define PCF8200_BRIGHT_FLUSH_ROOM (13 * 240)

typedef struct pcf8200_bright pcf8200_bright;

#ifdef __cplusplus
extern "C" {
#endif

/* NULL when there is no memory.  The stage is ready for an utterance. */
PCF8200_API pcf8200_bright *pcf8200_bright_create(void);
PCF8200_API void pcf8200_bright_destroy(pcf8200_bright *b);

/* Forget everything: the next sample pushed starts an utterance. */
PCF8200_API void pcf8200_bright_reset(pcf8200_bright *b);

/* The next n samples of an utterance, at 10 kHz: the voice, the same samples from the same core
 * with only the voiced source and with only the hiss, the pitch in hertz, and where the voiced
 * source stands in its cycle (0 up to 1: pcf8200_run_split's out_cycle).  Writes what is ready to
 * `out` (at most PCF8200_BRIGHT_ROOM(n) samples, at 48 kHz) and returns how many: the stage looks
 * 60 ms ahead, so the first calls may return 0.
 *
 * The cycle is what keeps the new band's pulses on the voice's own.  It may jump (a new clause
 * from a fresh core) and the new band jumps with it.  With cycle NULL the stage counts the cycle
 * itself from the pitch, which is right only while one source runs unbroken from the utterance's
 * first sample; an utterance is all one or all the other, as its first push has it. */
PCF8200_API int pcf8200_bright_push(pcf8200_bright *b, const double *y, const double *voiced,
                                    const double *hiss, const double *pitch, const double *cycle,
                                    int n, double *out);

/* The utterance is over: writes the rest (at most PCF8200_BRIGHT_FLUSH_ROOM samples) and resets.
 * An utterance of n samples gives (24 n + 4) / 5 in all. */
PCF8200_API int pcf8200_bright_flush(pcf8200_bright *b, double *out);

#ifdef __cplusplus
}
#endif

#endif
