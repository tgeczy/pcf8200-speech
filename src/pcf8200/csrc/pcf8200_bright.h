/* pcf8200_bright.h -- the bright stage: the chip's 10 kHz voice in, a 48 kHz voice out, with the
 * hiss carried on above 5 kHz.
 *
 * Below about 4.75 kHz what comes out is what went in, upsampled and otherwise untouched.
 * Above, noise is added for the hiss, scaled from the hiss at the top of the voice's own band
 * and following it in time.  The vowels get nothing: where the hiss source is silent the output
 * is the voice and only the voice.  ../bright.py is the reference and says what and why, and
 * what was tried and dropped; this is the same arithmetic a block at a time, and
 * tests/test_bright.py holds the two together.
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

/* The next n samples of an utterance, at 10 kHz: the voice, and the same samples from the same
 * core with only the hiss (pcf8200_run_split's out_hiss).  Writes what is ready to `out` (at most
 * PCF8200_BRIGHT_ROOM(n) samples, at 48 kHz) and returns how many: the stage looks 60 ms ahead,
 * so the first calls may return 0.
 *
 * voiced is NULL for the bright voice.  Given (pcf8200_run_split's out_voiced), the voiced part's
 * mirror images above 5 kHz are added too: the second mode, experimental, which brightens the
 * vowels and aliases.  An utterance is all one or all the other, as its first push has it. */
PCF8200_API int pcf8200_bright_push(pcf8200_bright *b, const double *y, const double *hiss,
                                    const double *voiced, int n, double *out);

/* The utterance is over: writes the rest (at most PCF8200_BRIGHT_FLUSH_ROOM samples) and resets.
 * An utterance of n samples gives (24 n + 4) / 5 in all. */
PCF8200_API int pcf8200_bright_flush(pcf8200_bright *b, double *out);

#ifdef __cplusplus
}
#endif

#endif
