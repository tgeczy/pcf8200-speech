/*
 * brailab_plugin.c -- the optional voice plug-in (brailab_tts_plugin.h): loading it and speaking through it.
 * The plug-in is a binary that is not built from this repository; when there is none, none of this runs.  MIT.
 */
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <dlfcn.h>
#endif

#include "brailab_plugin.h"

static struct {
    void *lib;
    int (*open)(const char *);
    void (*close)(void);
    int (*set)(int, int, int);
    int (*say)(const char *, brailab_tts_sink, void *);
    int rate;
    char why[400];                                   /* a plug-in was there and was not taken: the reason */
} tts;

#ifdef _WIN32
static void *lib_open(const char *name)
{
    wchar_t wide[1200];
    HMODULE h;
    if (!MultiByteToWideChar(CP_UTF8, 0, name, -1, wide, (int)(sizeof wide / sizeof wide[0])))
        return NULL;
    h = LoadLibraryW(wide);
    if (!h)
        snprintf(tts.why, sizeof tts.why, "%.300s did not load (error %lu)", name, (unsigned long)GetLastError());
    return (void *)h;
}

static void *lib_sym(void *lib, const char *name)
{
    return (void *)(size_t)GetProcAddress((HMODULE)lib, name);
}

static void lib_close(void *lib)
{
    FreeLibrary((HMODULE)lib);
}
#else
static void *lib_open(const char *name)
{
    void *h = dlopen(name, RTLD_NOW | RTLD_LOCAL);
    if (!h)
        snprintf(tts.why, sizeof tts.why, "%.390s", dlerror());
    return h;
}

static void *lib_sym(void *lib, const char *name)
{
    return dlsym(lib, name);
}

static void lib_close(void *lib)
{
    dlclose(lib);
}
#endif

int brailab_plugin_open(const char *library, const char *dir1, const char *dir2)
{
    int (*version)(void), (*rate)(void), ret;
    if (tts.lib)
        return 1;
    tts.why[0] = 0;
    tts.lib = lib_open(library);
    if (!tts.lib)
        return 0;
    version = (int (*)(void))lib_sym(tts.lib, "brailab_tts_api_version");
    rate = (int (*)(void))lib_sym(tts.lib, "brailab_tts_sample_rate");
    tts.open = (int (*)(const char *))lib_sym(tts.lib, "brailab_tts_open");
    tts.close = (void (*)(void))lib_sym(tts.lib, "brailab_tts_close");
    tts.set = (int (*)(int, int, int))lib_sym(tts.lib, "brailab_tts_set");
    tts.say = (int (*)(const char *, brailab_tts_sink, void *))lib_sym(tts.lib, "brailab_tts_say");
    if (!version || !rate || !tts.open || !tts.close || !tts.set || !tts.say)
        snprintf(tts.why, sizeof tts.why, "%.300s is not a BraiLab TTS plug-in", library);
    else if (version() != BRAILAB_TTS_API)
        snprintf(tts.why, sizeof tts.why, "%.250s speaks version %d of the interface, this module version %d",
                 library, version(), BRAILAB_TTS_API);
    else if ((ret = tts.open(dir1)) != 0 && (!dir2 || !strcmp(dir1, dir2) || (ret = tts.open(dir2)) != 0))
        snprintf(tts.why, sizeof tts.why, "the plug-in did not open on its own folder or the data folder %.300s (%d)",
                 dir2 ? dir2 : dir1, ret);
    else if ((tts.rate = rate()) < 4000 || tts.rate > 96000)
        snprintf(tts.why, sizeof tts.why, "the plug-in's sample rate is %d", tts.rate);
    else
        return 1;
    lib_close(tts.lib);
    tts.lib = NULL;
    return 0;
}

int brailab_plugin_loaded(void)
{
    return tts.lib != NULL;
}

const char *brailab_plugin_why(void)
{
    return tts.why;
}

int brailab_plugin_rate(void)
{
    return tts.rate;
}

int brailab_plugin_say(const char *utf8, int tempo, int pitch, brailab_tts_sink sink, void *user)
{
    if (!tts.lib)
        return -1;
    tts.set(tempo, pitch, 0);
    return tts.say(utf8, sink, user);
}

void brailab_plugin_close(void)
{
    if (tts.lib)
        tts.close();
}
