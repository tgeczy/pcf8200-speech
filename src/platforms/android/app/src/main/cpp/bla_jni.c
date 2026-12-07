/*
 * bla_jni.c -- the app's way into the BraiLab voice table (src/voices/csrc/brailab_voices.h): BrailabNative.kt's
 * other side.  One bank for the process; every call comes one at a time (BrailabEngine's lock).  MIT.
 */
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "bla_map.h"
#include "brailab_voices.h"

static blv_bank *bank;
static char error[500];

static void fail(const char *why)
{
    snprintf(error, sizeof error, "%s", why);
}

/* A Java string as UTF-8, malloc'd: real UTF-8 (GetStringUTFChars gives the JVM's own variant, which writes a
 * character outside the first 65536 as two three-byte halves).  A lone half becomes U+FFFD. */
static char *utf8_of(JNIEnv *env, jstring s)
{
    const jsize n = (*env)->GetStringLength(env, s);
    const jchar *u = (*env)->GetStringChars(env, s, NULL);
    char *out = (char *)malloc((size_t)n * 3 + 1), *w = out;
    jsize i;
    if (!u || !out) {
        if (u)
            (*env)->ReleaseStringChars(env, s, u);
        free(out);
        return NULL;
    }
    for (i = 0; i < n; i++) {
        unsigned cp = u[i];
        if (cp >= 0xD800 && cp < 0xDC00 && i + 1 < n && u[i + 1] >= 0xDC00 && u[i + 1] < 0xE000) {
            cp = 0x10000 + ((cp - 0xD800) << 10) + (u[i + 1] - 0xDC00);
            i++;
        } else if (cp >= 0xD800 && cp < 0xE000) {
            cp = 0xFFFD;
        }
        if (cp == 0)                                 /* the text ends at a NUL for C: said as a space instead */
            cp = ' ';
        if (cp < 0x80) {
            *w++ = (char)cp;
        } else if (cp < 0x800) {
            *w++ = (char)(0xC0 | (cp >> 6));
            *w++ = (char)(0x80 | (cp & 0x3F));
        } else if (cp < 0x10000) {
            *w++ = (char)(0xE0 | (cp >> 12));
            *w++ = (char)(0x80 | ((cp >> 6) & 0x3F));
            *w++ = (char)(0x80 | (cp & 0x3F));
        } else {
            *w++ = (char)(0xF0 | (cp >> 18));
            *w++ = (char)(0x80 | ((cp >> 12) & 0x3F));
            *w++ = (char)(0x80 | ((cp >> 6) & 0x3F));
            *w++ = (char)(0x80 | (cp & 0x3F));
        }
    }
    *w = 0;
    (*env)->ReleaseStringChars(env, s, u);
    return out;
}

JNIEXPORT jboolean JNICALL Java_com_brailab_tts_BrailabNative_nativeOpen(JNIEnv *env, jobject self, jbyteArray talkhun,
                                                                         jstring plugin, jstring data_dir)
{
    blv_source src;
    jbyte *image = NULL;
    char *lib = NULL, *dir = NULL;
    (void)self;
    if (bank)
        return JNI_TRUE;
    error[0] = 0;
    memset(&src, 0, sizeof src);
    if (talkhun) {
        image = (*env)->GetByteArrayElements(env, talkhun, NULL);
        src.talkhun = (const unsigned char *)image;
        src.talkhun_len = image ? (int)(*env)->GetArrayLength(env, talkhun) : 0;
    }
    if (plugin)
        lib = utf8_of(env, plugin);
    if (data_dir)
        dir = utf8_of(env, data_dir);
    src.plugin = lib;
    src.plugin_dir = dir;
    src.data_dir = dir;
    bank = blv_open(&src);                           /* the program's bytes are copied by the voice */
    if (image)
        (*env)->ReleaseByteArrayElements(env, talkhun, image, JNI_ABORT);
    free(lib);
    free(dir);
    if (!bank)
        fail("out of memory");
    return bank ? JNI_TRUE : JNI_FALSE;
}

JNIEXPORT jint JNICALL Java_com_brailab_tts_BrailabNative_nativeVoiceCount(JNIEnv *env, jobject self)
{
    (void)env;
    (void)self;
    return blv_count();
}

JNIEXPORT jstring JNICALL Java_com_brailab_tts_BrailabNative_nativeVoice(JNIEnv *env, jobject self, jint i)
{
    const blv_info *v = blv_voice_info(i);
    char row[1200];
    (void)self;
    if (!v)
        return (*env)->NewStringUTF(env, "");
    /* the names are plain UTF-8 of the first 65536 characters, which the JVM's variant reads the same way */
    snprintf(row, sizeof row, "%s\t%s\t%s\t%s\t%d\t%d\t%d\t%s", v->id, v->name, v->name_hu, v->lang,
             bank ? blv_available(bank, i) : 0, v->furcsa, v->bright, bank ? blv_why(bank, i) : "not opened");
    return (*env)->NewStringUTF(env, row);
}

JNIEXPORT jint JNICALL Java_com_brailab_tts_BrailabNative_nativeSampleRate(JNIEnv *env, jobject self, jint voice,
                                                                           jint bright)
{
    blv_settings s;
    (void)env;
    (void)self;
    blv_defaults(&s);
    s.bright = bright;
    return bank ? blv_sample_rate(bank, voice, &s) : 0;
}

struct out {
    JNIEnv *env;
    jobject sink;
    jmethodID audio;
    jbyteArray bytes;
    int max;                                         /* samples a call may carry */
};

static int to_sink(void *user, const int16_t *pcm, int n)
{
    struct out *o = (struct out *)user;
    JNIEnv *env = o->env;
    while (n > 0) {
        const int m = n > o->max ? o->max : n;
        jboolean more;
        /* 16-bit samples as bytes, low byte first: every Android ABI is little-endian */
        (*env)->SetByteArrayRegion(env, o->bytes, 0, m * 2, (const jbyte *)pcm);
        more = (*env)->CallBooleanMethod(env, o->sink, o->audio, o->bytes, (jint)(m * 2));
        if ((*env)->ExceptionCheck(env) || !more)
            return 1;                                /* an exception is left for the caller to see */
        pcm += m;
        n -= m;
    }
    return 0;
}

JNIEXPORT jint JNICALL Java_com_brailab_tts_BrailabNative_nativeSay(JNIEnv *env, jobject self, jint voice,
                                                                    jstring text, jint rate, jint pitch, jint volume,
                                                                    jboolean intonation, jboolean furcsa, jint bright,
                                                                    jint request_rate, jint request_pitch,
                                                                    jint max_bytes, jobject sink)
{
    blv_settings s;
    struct out o;
    jclass cls;
    char *utf8;
    int ret;
    (void)self;
    error[0] = 0;
    if (!bank) {
        fail("the voices are not open");
        return -1;
    }
    if (!blv_available(bank, voice)) {
        fail(blv_why(bank, voice));
        return -1;
    }
    if (!text || !sink) {
        fail("no text or no sink");
        return -1;
    }
    blv_defaults(&s);
    s.rate = bla_rate(rate, request_rate);
    s.pitch = bla_pitch(pitch, request_pitch);
    s.volume = volume;
    s.intonation = intonation ? 1 : 0;
    s.furcsa = furcsa ? 1 : 0;
    s.bright = bright;
    if (max_bytes < 512)
        max_bytes = 512;
    o.env = env;
    o.sink = sink;
    o.max = max_bytes / 2;
    cls = (*env)->GetObjectClass(env, sink);
    o.audio = (*env)->GetMethodID(env, cls, "audio", "([BI)Z");
    o.bytes = o.audio ? (*env)->NewByteArray(env, o.max * 2) : NULL;
    if (!o.audio || !o.bytes) {
        fail("the sink has no audio(ByteArray, Int): Boolean");
        return -1;
    }
    utf8 = utf8_of(env, text);
    if (!utf8) {
        fail("out of memory");
        return -1;
    }
    ret = blv_say(bank, voice, &s, utf8, to_sink, &o);
    free(utf8);
    (*env)->DeleteLocalRef(env, o.bytes);
    if (ret < 0)
        fail("the voice did not take the text");
    return ret;
}

JNIEXPORT jstring JNICALL Java_com_brailab_tts_BrailabNative_nativeError(JNIEnv *env, jobject self)
{
    (void)self;
    return (*env)->NewStringUTF(env, error);
}
