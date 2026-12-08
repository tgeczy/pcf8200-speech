/* bls_native.c -- see bls_native.h.  MIT. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "bls_native.h"
#include <shlobj.h>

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

/* ---- the settings: two files (bls_native.h) ---------------------------------------------------------------------
 * The shape is panthera-speech's sapi/settings.cpp, in C and without its registry fallback: this engine never kept
 * a setting in the registry. */
static const GUID ROAMING_APP_DATA = {0x3EB685DB, 0x65F9, 0x4CF6, {0xA0, 0x3A, 0xE3, 0xEF, 0x65, 0x72, 0x9F, 0x3D}};
static const GUID PROGRAM_DATA = {0x62AB5D82, 0xFDC1, 0x4DC3, {0xA9, 0xDD, 0x07, 0x0D, 0x1D, 0x49, 0x5D, 0x97}};

int bls_settings_default(int which, const wchar_t *folder, wchar_t *out, int cap)
{
    wchar_t dir[MAX_PATH];
    PWSTR known = NULL;
    DWORD n;
    if (cap > 0) out[0] = 0;
    dir[0] = 0;
    /* asked without a look at the disk: the folder need not be there yet */
    if (SUCCEEDED(SHGetKnownFolderPath(which ? &PROGRAM_DATA : &ROAMING_APP_DATA, KF_FLAG_DONT_VERIFY, NULL, &known))
            && known) {
        if (wcslen(known) < MAX_PATH) wcscpy(dir, known);
        CoTaskMemFree(known);
    } else {
        n = GetEnvironmentVariableW(which ? L"ProgramData" : L"APPDATA", dir, MAX_PATH);
        if (!n || n >= MAX_PATH) dir[0] = 0;
    }
    if (!dir[0] || (int)(wcslen(dir) + wcslen(folder) + wcslen(BLS_SETTINGS_FILE) + 3) > cap)
        return 0;
    _snwprintf(out, cap, L"%ls\\%ls\\%ls", dir, folder, BLS_SETTINGS_FILE);
    return 1;
}

/* One line of a file that names a value.  kind: what stands after the "=" -- a number, a quoted word, or
 * something that is neither (kept only for the control that takes anything: to the reader it is no line). */
enum { NUMBER, QUOTED, UNREADABLE };
typedef struct {
    char name[24];
    int kind;
    long number;
    int has_any;                                     /* BLS_READ_ANY: a number was found somewhere in it ... */
    long any;                                        /* ... this one */
} entry;
#define MAX_ENTRIES 128
typedef struct {
    wchar_t path[MAX_PATH * 2];
    int exists;                                      /* the file was there and was read */
    FILETIME written;
    ULONGLONG size;
    entry e[MAX_ENTRIES];
    int n;
} source;

static source files[2];                              /* 0: this user's, 1: the machine's */
static int placed;
static CRITICAL_SECTION lock;
static INIT_ONCE once = INIT_ONCE_STATIC_INIT;

static BOOL CALLBACK make_lock(PINIT_ONCE o, PVOID p, PVOID *c)
{
    (void)o; (void)p; (void)c;
    InitializeCriticalSection(&lock);
    return TRUE;
}

static int blank(char c)
{
    return c == ' ' || c == '\t' || c == '\r';
}

static int name_char(char c)
{
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
}

/* [+-]digits, 1 to 10 of them, within a 32-bit signed number: 1 and the number, or 0 */
static int whole_number(const char *p, size_t n, long *out)
{
    size_t i = 0;
    int neg = 0;
    long long v = 0;
    if (n && (p[0] == '+' || p[0] == '-')) { neg = p[0] == '-'; i = 1; }
    if (i == n || n - i > 10) return 0;
    for (; i < n; i++) {
        if (p[i] < '0' || p[i] > '9') return 0;
        v = v * 10 + (p[i] - '0');
    }
    if (neg) v = -v;
    if (v < -2147483647LL - 1 || v > 2147483647LL) return 0;
    *out = (long)v;
    return 1;
}

static void parse_line(const char *p, size_t n, source *s)
{
    size_t a = 0, eq, k, v, i;
    entry *e;
    while (n && blank(p[n - 1])) n--;
    while (a < n && blank(p[a])) a++;
    if (a == n || p[a] == '#') return;
    for (eq = a; eq < n && p[eq] != '='; eq++) {}
    if (eq == n) return;
    k = eq;
    while (k > a && blank(p[k - 1])) k--;
    if (k == a || k - a >= sizeof e->name) return;
    for (i = a; i < k; i++)
        if (!name_char(p[i])) return;
    v = eq + 1;
    while (v < n && blank(p[v])) v++;
    if (v == n || s->n == MAX_ENTRIES) return;
    e = &s->e[s->n++];
    memset(e, 0, sizeof *e);
    memcpy(e->name, p + a, k - a);
    /* for the control: the first run of digits anywhere in the value, a minus right before it counted */
    for (i = v; i < n && !(p[i] >= '0' && p[i] <= '9'); i++) {}
    if (i < n) {
        size_t j = i;
        long long x = 0;
        while (j < n && p[j] >= '0' && p[j] <= '9' && j - i < 9) x = x * 10 + (p[j++] - '0');
        e->has_any = 1;
        e->any = (long)(i > v && p[i - 1] == '-' ? -x : x);
    }
    if (p[v] == '"') {
        /* a quoted word: closed, a backslash taking the next character with it */
        e->kind = UNREADABLE;
        for (i = v + 1; i < n; i++) {
            if (p[i] == '\\' && i + 1 < n) { i++; continue; }
            if (p[i] == '"') { e->kind = QUOTED; break; }
        }
        return;
    }
    for (i = v; i < n && p[i] != '#'; i++) {}        /* a comment after the value */
    n = i;
    while (n > v && blank(p[n - 1])) n--;
    if (n - v == 4 && !memcmp(p + v, "true", 4)) { e->kind = NUMBER; e->number = 1; }
    else if (n - v == 5 && !memcmp(p + v, "false", 5)) { e->kind = NUMBER; e->number = 0; }
    else e->kind = whole_number(p + v, n - v, &e->number) ? NUMBER : UNREADABLE;
}

static void parse(const char *p, size_t len, source *s)
{
    size_t at = 0;
    s->n = 0;
    if (len >= 3 && !memcmp(p, "\xEF\xBB\xBF", 3)) at = 3;           /* a byte order mark */
    while (at < len) {
        size_t end = at;
        while (end < len && p[end] != '\n') end++;
        parse_line(p + at, end - at, s);
        at = end + 1;
    }
}

/* a whole file of at most 1 MiB (a settings file is a few lines): its bytes, or NULL */
static char *whole_settings(const wchar_t *path, size_t *len)
{
    HANDLE h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
                           OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    LARGE_INTEGER size;
    char *data = NULL;
    DWORD got = 0;
    if (h == INVALID_HANDLE_VALUE) return NULL;
    if (GetFileSizeEx(h, &size) && size.QuadPart <= (1 << 20) && (data = (char *)malloc((size_t)size.QuadPart + 1)) != NULL) {
        if (size.QuadPart == 0 || (ReadFile(h, data, (DWORD)size.QuadPart, &got, NULL) && got == (DWORD)size.QuadPart))
            *len = (size_t)size.QuadPart;
        else { free(data); data = NULL; }
    }
    CloseHandle(h);
    return data;
}

/* The settings program is swapping a new file in right now: its settings.toml.tmp is there, and fresh (one left
 * behind by a program that died is not waited for). */
static int being_swapped(const source *s)
{
    wchar_t tmp[MAX_PATH * 2 + 8];
    WIN32_FILE_ATTRIBUTE_DATA a;
    FILETIME now;
    ULONGLONG at, is;
    _snwprintf(tmp, sizeof tmp / sizeof tmp[0], L"%ls.tmp", s->path);
    tmp[sizeof tmp / sizeof tmp[0] - 1] = 0;
    if (!GetFileAttributesExW(tmp, GetFileExInfoStandard, &a)) return 0;
    GetSystemTimeAsFileTime(&now);
    at = ((ULONGLONG)a.ftLastWriteTime.dwHighDateTime << 32) | a.ftLastWriteTime.dwLowDateTime;
    is = ((ULONGLONG)now.dwHighDateTime << 32) | now.dwLowDateTime;
    /* written in the last five seconds (in tenths of a microsecond).  A file just written can be stamped a little
     * ahead of this clock, which moves in ticks: two seconds ahead still counts, a stamp further in the future does
     * not -- it would be "fresh" for ever, and every look would wait */
    return is >= at ? is - at < 50000000ULL : at - is < 20000000ULL;
}

/* Under the lock: the file as it is now.  Looked at every time, read only when its size or time of writing moved.
 * wait: 0 for the control that does not look again during a swap. */
static void refresh(source *s, int wait)
{
    WIN32_FILE_ATTRIBUTE_DATA a;
    ULONGLONG size;
    char *data;
    size_t len = 0;
    int once_more = 1;
    const DWORD began = GetTickCount();
    for (;;) {
        const int there = s->path[0] && GetFileAttributesExW(s->path, GetFileExInfoStandard, &a)
                          && !(a.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
        if (there) {
            size = ((ULONGLONG)a.nFileSizeHigh << 32) | a.nFileSizeLow;
            if (s->exists && size == s->size && !CompareFileTime(&a.ftLastWriteTime, &s->written))
                return;
            data = whole_settings(s->path, &len);
            if (data) {
                parse(data, len, s);
                free(data);
                s->exists = 1; s->size = size; s->written = a.ftLastWriteTime;
                return;
            }
        }
        /* not there, or gone between the look and the read: for as long as a swap is under way (a fifth of a
         * second at the very most), look again */
        if (s->path[0] && wait && GetTickCount() - began < 200) {
            if (being_swapped(s)) { Sleep(1); continue; }
            /* no swap now -- but one may have ended between the look at the file and the look for the swap, and
             * then the file is there: one more look before "not there" is believed */
            if (!there && once_more) { once_more = 0; continue; }
        }
        if (!there) {
            s->exists = 0; s->n = 0; s->size = 0;
            s->written.dwLowDateTime = s->written.dwHighDateTime = 0;
        }
        return;                                      /* there and unreadable: what was read before stays */
    }
}

void bls_settings_files(const wchar_t *user, const wchar_t *machine)
{
    const wchar_t *given[2];
    int i;
    given[0] = user; given[1] = machine;
    InitOnceExecuteOnce(&once, make_lock, NULL, NULL);
    EnterCriticalSection(&lock);
    if (!placed) {
        for (i = 0; i < 2; i++)
            if (given[i] && wcslen(given[i]) < sizeof files[i].path / sizeof files[i].path[0])
                wcscpy(files[i].path, given[i]);
        placed = 1;
    }
    LeaveCriticalSection(&lock);
}

int bls_settings_placed(void)
{
    return placed;
}

/* The value in one file: 1 and the number; 0, not there (or not one of the list: the next source); -1, the
 * control BLS_READ_KEY_STOPS: there, and not one of the list. */
static int from(const source *s, const char *name, long max, int how, long *out)
{
    int i;
    for (i = s->n - 1; i >= 0; i--) {                /* the last line that names it */
        const entry *e = &s->e[i];
        if (_stricmp(e->name, name)) continue;
        if (how == BLS_READ_ANY) {
            if (!e->has_any) continue;
            *out = e->any < 0 ? 0 : e->any > max ? max : e->any;
            return 1;
        }
        if (e->kind == UNREADABLE) continue;         /* no line at all */
        if (e->kind == NUMBER && e->number >= 0 && e->number <= max) { *out = e->number; return 1; }
        return how == BLS_READ_KEY_STOPS ? -1 : 0;
    }
    return 0;
}

/* Both files as they are now (the lock is taken here and held until settings_looked_up). */
static void look(int how)
{
    InitOnceExecuteOnce(&once, make_lock, NULL, NULL);
    EnterCriticalSection(&lock);
    refresh(&files[0], how != BLS_READ_NO_WAIT);
    if (how != BLS_READ_USER_ONLY) refresh(&files[1], how != BLS_READ_NO_WAIT);
}

static void looked(void)
{
    LeaveCriticalSection(&lock);
}

/* between look and looked: one value, from the files as they were looked at */
static long setting(const char *name, long max, long def, int how)
{
    long v = def;
    int k, got = 0;
    for (k = 0; k < 2 && !got; k++) {
        const source *s = &files[how == BLS_READ_MACHINE_FIRST ? 1 - k : k];
        if (how == BLS_READ_USER_ONLY && s == &files[1]) continue;
        if (s->exists) got = from(s, name, max, how, &v);
    }
    if (got == 1) return v;
    return how == BLS_READ_ON && !got ? 1 : def;
}

long bls_setting(const char *name, long max, long def)
{
    long v;
    look(BLS_READ);
    v = setting(name, max, def, BLS_READ);
    looked();
    return v;
}

/* the three from one look at the two files: one state of them, and a third of the looking */
void bls_options_read(bls_options *o, int how)
{
    bls_options_defaults(o);
    look(how);
    o->furcsa = setting(BLS_FURCSA, 1, o->furcsa, how) != 0;
    o->sound = (int)setting(BLS_SOUND, 2, o->sound, how);
    o->intonation = setting(BLS_INTONATION, 1, o->intonation, how) != 0;
    looked();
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
