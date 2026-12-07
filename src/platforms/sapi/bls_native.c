/* bls_native.c -- see bls_native.h.  MIT. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "bls_native.h"

int bls_load(bls_api *api, const wchar_t *dir, char *err, int errlen)
{
    wchar_t path[MAX_PATH + 32];
    HMODULE h;
    FARPROC p;
    memset(api, 0, sizeof *api);
    if (wcslen(dir) > MAX_PATH) { snprintf(err, errlen, "the folder's name is too long"); return 0; }
    wcscpy(path, dir);
    wcscat(path, L"\\talkhun.dll");
    /* by its full path, and its own folder first for anything it imports (it imports only the system's) */
    h = LoadLibraryExW(path, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    if (!h) { snprintf(err, errlen, "could not load talkhun.dll (error %lu)", GetLastError()); return 0; }
#define GET(field, name) \
    if (!(p = GetProcAddress(h, name))) { \
        snprintf(err, errlen, "talkhun.dll has no %s", name); FreeLibrary(h); memset(api, 0, sizeof *api); return 0; } \
    memcpy(&api->field, &p, sizeof p);
    GET(count, "blv_count")
    GET(info, "blv_voice_info")
    GET(find, "blv_find")
    GET(plain, "blv_plain")
    GET(takes_furcsa, "blv_takes_furcsa")
    GET(takes_bright, "blv_takes_bright")
    GET(takes_intonation, "blv_takes_intonation")
    GET(defaults, "blv_defaults")
    GET(open, "blv_open")
    GET(close, "blv_close")
    GET(available, "blv_available")
    GET(why, "blv_why")
    GET(sample_rate, "blv_sample_rate")
    GET(say, "blv_say")
    GET(say_marked, "blv_say_marked")
#undef GET
    api->dll = h;
    return 1;
}

int bls_ansi_path(const wchar_t *path, char *out, int cap)
{
    wchar_t s[MAX_PATH * 2];
    const wchar_t *use = path;
    BOOL lossy = FALSE;
    int n;
    DWORD k = GetShortPathNameW(path, s, (DWORD)(sizeof s / sizeof s[0]));
    if (k && k < sizeof s / sizeof s[0]) use = s;            /* 8.3 names: ANSI-safe wherever they exist */
    n = WideCharToMultiByte(CP_ACP, 0, use, -1, out, cap, NULL, &lossy);
    return n > 0 && !lossy;
}

/* a whole file, or NULL; at most 16 MB (TALKHUN0.COM is 45,301 bytes) */
static unsigned char *whole_file(const wchar_t *path, int *len)
{
    FILE *f = _wfopen(path, L"rb");
    unsigned char *data = NULL;
    long n;
    if (!f) return NULL;
    if (!fseek(f, 0, SEEK_END) && (n = ftell(f)) > 0 && n <= 16L * 1024 * 1024 && !fseek(f, 0, SEEK_SET)
            && (data = (unsigned char *)malloc((size_t)n)) != NULL) {
        if (fread(data, 1, (size_t)n, f) == (size_t)n) *len = (int)n;
        else { free(data); data = NULL; }
    }
    fclose(f);
    return data;
}

blv_bank *bls_open(const bls_api *api, const wchar_t *dll_dir, const wchar_t *data_dir, char *note, int notelen)
{
    wchar_t path[MAX_PATH * 2];
    char plugin[MAX_PATH * 4], dir[MAX_PATH * 2], data[MAX_PATH * 2];
    blv_source src;
    blv_bank *bank;
    unsigned char *talkhun;
    int len = 0;
    memset(&src, 0, sizeof src);
    if (notelen > 0) note[0] = 0;
    if (wcslen(dll_dir) > MAX_PATH || wcslen(data_dir) > MAX_PATH) {
        snprintf(note, notelen, "the folder's name is too long");
        return api->open(&src);
    }
    wcscpy(path, data_dir);
    wcscat(path, L"\\TALKHUN0.COM");
    talkhun = whole_file(path, &len);
    if (talkhun) { src.talkhun = talkhun; src.talkhun_len = len; }
    else snprintf(note, notelen, "TALKHUN0.COM could not be read from the data folder");
    if (bls_ansi_path(data_dir, data, (int)sizeof data))
        src.data_dir = data;                                 /* a compiled-in engine's files; the plug-in's second
                                                                place to look */
    wcscpy(path, dll_dir);
    wcscat(path, L"\\" BLS_PLUGIN_DLL);
    if (GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES) {
        if (!bls_ansi_path(dll_dir, dir, (int)sizeof dir))
            snprintf(note, notelen, "the plug-in's folder has no name in this system's code page");
        else if (WideCharToMultiByte(CP_UTF8, 0, path, -1, plugin, (int)sizeof plugin, NULL, NULL) > 0) {
            src.plugin = plugin;
            src.plugin_dir = dir;
            if (!src.data_dir) src.data_dir = dir;
        }
    }
    bank = api->open(&src);                                  /* it copies TALKHUN0's bytes and keeps no path */
    free(talkhun);
    return bank;
}

int bls_sapi_rate(long r)
{
    r = r < -10 ? -10 : r > 10 ? 10 : r;
    return (int)((r + 10) * 5);
}

int bls_sapi_pitch(long p)
{
    p = p < -10 ? -10 : p > 10 ? 10 : p;
    return (int)(50 + p * 5);
}

int bls_sapi_volume(int program, int fragment)
{
    program = program < 0 ? 0 : program > 100 ? 100 : program;
    fragment = fragment < 0 ? 0 : fragment > 100 ? 100 : fragment;
    return (program * fragment + 50) / 100;
}

void bls_scale(int16_t *pcm, int n, int percent)
{
    int i;
    if (percent >= 100) return;
    if (percent < 0) percent = 0;
    for (i = 0; i < n; i++) {
        const int v = pcm[i] * percent;
        pcm[i] = (int16_t)((v + (v < 0 ? -50 : 50)) / 100);  /* to the nearest, a half away from zero */
    }
}

void bls_options_defaults(bls_options *o)
{
    o->furcsa = 0;
    o->sound = 0;
    o->intonation = 1;
}

/* how: BLS_READ, or BLS_READ_ANY (a control: no look at the type or at the number) */
static int one_setting(HKEY root, const wchar_t *key, const wchar_t *name, DWORD max, int how, DWORD *out)
{
    BYTE raw[64];
    DWORD v = 0, size = sizeof v, type = 0;
    if (how == BLS_READ_ANY) {
        size = sizeof raw;
        memset(raw, 0, sizeof raw);
        if (RegGetValueW(root, key, name, RRF_RT_ANY, &type, raw, &size) != ERROR_SUCCESS)
            return 0;
        memcpy(&v, raw, sizeof v);
        *out = v > max ? max : v;
        return 1;
    }
    if (RegGetValueW(root, key, name, RRF_RT_REG_DWORD, &type, &v, &size) != ERROR_SUCCESS || v > max)
        return 0;
    *out = v;
    return 1;
}

static DWORD setting(const wchar_t *key, const wchar_t *name, DWORD max, DWORD def, int how)
{
    const HKEY roots[] = {HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE};
    DWORD v;
    int r;
    for (r = 0; r < 2; r++)
        if (one_setting(roots[r], key, name, max, how, &v))
            return v;
    return how == BLS_READ_ON ? 1 : def;
}

DWORD bls_setting(const wchar_t *key, const wchar_t *name, DWORD max, DWORD def)
{
    return setting(key, name, max, def, BLS_READ);
}

void bls_options_read(const wchar_t *key, bls_options *o, int how)
{
    bls_options_defaults(o);
    o->furcsa = (int)setting(key, BLS_FURCSA, 1, (DWORD)o->furcsa, how) != 0;
    o->sound = (int)setting(key, BLS_SOUND, 2, (DWORD)o->sound, how);
    o->intonation = (int)setting(key, BLS_INTONATION, 1, (DWORD)o->intonation, how) != 0;
}

void bls_settings(const bls_api *api, long sapi_rate, long middle_adj, const bls_takes *takes, const bls_options *o,
                  int sound, blv_settings *s)
{
    api->defaults(s);
    s->rate = bls_sapi_rate(sapi_rate);
    s->pitch = bls_sapi_pitch(middle_adj);
    if (takes->furcsa)
        s->furcsa = o->furcsa;
    if (takes->bright)
        s->bright = sound;
    if (takes->intonation)
        s->intonation = o->intonation;
}
