/*
 * test_android_native.c -- the voice table on a device, without the app: says a fixed set of texts with every
 * voice that can be made and prints one line per voice and case with the count and a hash of its samples.  The
 * same program built for the desktop prints the same lines: the arithmetic is one everywhere
 * (test_android_native.py compares them).
 *
 *   test_android_native <TALKHUN0.COM> [<plug-in library> <its data folder>]
 *
 * Built for a device by `sh build_android.sh --test <abi>` and pushed to /data/local/tmp.  MIT.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "brailab_voices.h"

static const char *TEXTS[] = {
    "J\xC3\xB3 napot k\xC3\xADv\xC3\xA1nok! Ez a BraiLab hangja.",
    "\xC3\x81rv\xC3\xADzt\xC5\xB1r\xC5\x91 t\xC3\xBCk\xC3\xB6rf\xC3\xBAr\xC3\xB3g\xC3\xA9p, 1991.",
    "Friss sz\xC3\xA9l f\xC3\xBAj, csendes este van; az igazs\xC3\xA1g \xC3\xA9s a technika?",
    "a",
    "The quick brown fox \xE2\x80\x94 12345.",
};

/* A statically linked arm64 program (the way this test runs on a Linux box that is not an Android device) must
 * have its thread-local segment aligned to 64, or Bionic stops it at start; this gives it one that is. */
#if defined(__ANDROID__) && defined(__aarch64__)
static __thread char tls_aligned[64] __attribute__((aligned(64))) = {1};
#define TOUCH_TLS() (tls_aligned[0]++)
#else
#define TOUCH_TLS() ((void)0)
#endif

struct sum {
    uint64_t hash;
    long n;
    long stop_after;                                 /* samples; 0: never */
};

static int take(void *user, const int16_t *pcm, int n)
{
    struct sum *s = (struct sum *)user;
    int i;
    for (i = 0; i < n; i++) {
        const uint16_t v = (uint16_t)pcm[i];
        s->hash = (s->hash ^ (v & 0xFF)) * 1099511628211ULL;
        s->hash = (s->hash ^ (v >> 8)) * 1099511628211ULL;
    }
    s->n += n;
    return s->stop_after && s->n >= s->stop_after;
}

static void say(blv_bank *k, int voice, const char *what, const blv_settings *s, long stop_after)
{
    struct sum sum;
    int t, ret = 0;
    sum.hash = 1469598103934665603ULL;
    sum.n = 0;
    sum.stop_after = stop_after;
    for (t = 0; t < (int)(sizeof TEXTS / sizeof TEXTS[0]); t++) {
        ret = blv_say(k, voice, s, TEXTS[t], take, &sum);
        if (ret != 0)
            break;
    }
    printf("%s\t%s\t%d\t%d\t%ld\t%016llx\n", blv_voice_info(voice)->id, what, blv_sample_rate(k, voice, s), ret, sum.n,
           (unsigned long long)sum.hash);
}

int main(int argc, char **argv)
{
    blv_source src;
    blv_bank *k;
    FILE *f;
    unsigned char *image;
    long len;
    int i;
    TOUCH_TLS();
    if (argc != 2 && argc != 4) {
        fprintf(stderr, "usage: %s <TALKHUN0.COM> [<plug-in library> <its data folder>]\n", argv[0]);
        return 2;
    }
    f = fopen(argv[1], "rb");
    if (!f) {
        fprintf(stderr, "cannot read %s\n", argv[1]);
        return 2;
    }
    fseek(f, 0, SEEK_END);
    len = ftell(f);
    fseek(f, 0, SEEK_SET);
    image = (unsigned char *)malloc((size_t)len);
    if (!image || fread(image, 1, (size_t)len, f) != (size_t)len)
        return 2;
    fclose(f);
    memset(&src, 0, sizeof src);
    src.talkhun = image;
    src.talkhun_len = (int)len;
    if (argc == 4) {
        src.plugin = argv[2];
        src.plugin_dir = argv[3];
        src.data_dir = argv[3];
    }
    k = blv_open(&src);
    free(image);
    if (!k)
        return 2;
    for (i = 0; i < blv_count(); i++) {
        blv_settings s;
        if (!blv_available(k, i)) {
            printf("%s\tnot available\t%s\n", blv_voice_info(i)->id, blv_why(k, i));
            continue;
        }
        blv_defaults(&s);
        say(k, i, "defaults", &s, 0);
        s.rate = 85;
        s.pitch = 30;
        s.volume = 60;
        say(k, i, "fast low quiet", &s, 0);
        blv_defaults(&s);
        s.intonation = 0;
        say(k, i, "flat", &s, 0);
        blv_defaults(&s);
        s.bright = 2;
        say(k, i, "mirror images", &s, 0);
        blv_defaults(&s);
        say(k, i, "stopped", &s, 3000);
        say(k, i, "after the stop", &s, 0);
    }
    blv_close(k);
    return 0;
}
