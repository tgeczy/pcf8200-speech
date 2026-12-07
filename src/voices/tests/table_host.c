/* table_host.c -- prints the voice table of the build it is linked into, what each voice that can be made says
 * for "abc", which plain voice each row is a form of, and whether it takes furcsa, bright and intonation: for
 * test_plugins.py.  MIT. */
#include <stdio.h>
#include <string.h>

#include "brailab_voices.h"

static int count(void *user, const int16_t *pcm, int n)
{
    (void)pcm;
    *(long *)user += n;
    return 0;
}

int main(void)
{
    blv_source src;
    blv_bank *k;
    int i;
    memset(&src, 0, sizeof src);
    k = blv_open(&src);
    printf("rows %d\n", blv_count());
    for (i = 0; i < blv_count(); i++) {
        const blv_info *v = blv_voice_info(i);
        long n = 0;
        int ret = blv_available(k, i) ? blv_say(k, i, NULL, "abc", count, &n) : -2;
        printf("%s\t%s\t%s\t%s\t%d\t%d\t%d\t%ld\t%d\t%d%d%d\n", v->id, v->name, v->lang, blv_why(k, i), v->engine,
               blv_sample_rate(k, i, NULL), ret, n, blv_plain(i), blv_takes_furcsa(i), blv_takes_bright(i),
               blv_takes_intonation(i));
    }
    blv_close(k);
    return 0;
}
