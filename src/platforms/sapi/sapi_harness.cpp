/* sapi_harness.cpp -- the SAPI engine DLL driven the way SAPI drives it, with no registration at all; and the voice
 * table asked directly, for the build (which voices can this stage make?) and as the tests' reference.
 * A fork of ssi263-speech's sapi/sapi_harness.cpp.  Built by build.ps1 into build\sapi-tools\<arch>; never
 * installed.
 *
 *   sapi_harness.exe list <arch folder> <data folder>
 *       The voices an installation offers, by the engine's own loading code (bls_native.c): the table's PLAIN
 *       voices that can be made (blv_plain; a furcsa or bright form is a setting of its plain voice, never a voice
 *       of its own here), one line each, UTF-8: "id<TAB>English name<TAB>language<TAB>Hungarian name<TAB>sample
 *       rate<TAB>takes furcsa<TAB>takes bright<TAB>takes intonation" -- the rate with no settings, the last three
 *       0 or 1 as the table answers (blv_takes_...), for the settings program.  A voice that cannot be made goes to
 *       stderr with the reason.  build.ps1 writes voices.txt from this.
 *
 *   sapi_harness.exe say <arch folder> <data folder> <job file> <output folder>
 *       The reference: blv_say itself, on any row of the table.  One line a text, tab-separated: voice id, then
 *       the table's rate, pitch and volume (0-100; a "-" for the rate: no settings at all, the table's defaults),
 *       its intonation, furcsa and bright, then the text.  The samples go to <folder>\ref_<k>.pcm and a line to
 *       stdout: "ref <k> ret=<blv_say's> rate=<Hz> bytes=<n>".
 *
 *   sapi_harness.exe where <folder name>
 *       Where the two settings files are for an engine whose settings folder has that name (bls_settings_default,
 *       as the engine asks it): two lines, "user<TAB>path" and "machine<TAB>path".  Nothing is read or made.
 *
 *   sapi_harness.exe speak <brailab_sapi.dll> <job file> <output folder>
 *       The development DLL loaded from its path, its class factory taken from DllGetClassObject, the engine given a
 *       token (a stand-in holding only the VoiceId, which is all the engine reads), GetOutputFormat asked, and Speak
 *       called with SAPI's fragments and an engine site of our own, which answers GetRate and GetVolume, collects
 *       every Write and every event, can take part of a Write or none, and can ask for a stop or a skip.
 *
 *       Why not SAPI itself: SAPI refuses a voice token kept under HKCU, so a development build reaches SAPI only
 *       through machine-wide tokens (measure_sapi_format.py does that, and takes them away again).
 *
 *       The job: one request per line, UTF-8, tab-separated --
 *           voice id, SAPI rate (-10..10), SAPI volume (0..100), BRAILAB_SAPI_TEST_BREAK for this request ("-" for
 *           none), how the site takes writes, its actions, the settings, then one field per fragment.
 *         settings:  - or "<before>;<between>": what is written to the settings files before the engine object is
 *                    made, and between GetOutputFormat and Speak (the settings program changing something while a
 *                    program speaks).  Each a comma list of items, for the user's file, or with "m:" before it for
 *                    the machine's:
 *                      Name=text   the line "Name = text" -- in place of the first line that names it (any other
 *                                  such line dropped), else at the end; the text as it comes, so 1, "1", 7, bright
 *                      -Name       no line names it any more
 *                      +line       that line added at the end, whatever it is (a repeat, a comment, nonsense)
 *                      bom         the file begins with a UTF-8 byte order mark
 *                      empty       the file is there, with nothing in it
 *                      junk        the file is no text at all: binary, and settings in UTF-16 after it
 *                      clear       the file is not there
 *                      swap=MS:Name=text   that line, written as the settings program writes a file: the new file
 *                                  beside the old one (.tmp), the old one moved away (.old) -- and the new one
 *                                  moved into its place only MS milliseconds later, from another thread, so that
 *                                  what the engine does next falls in the moment with no file
 *                    and, before only, "keep": the engine object of the line before is kept -- no new object, no
 *                    SetObjectToken -- and asked its format again.  The files are the ones the development engine
 *                    reads, named by BRAILAB_SAPI_SETTINGS_USER and BRAILAB_SAPI_SETTINGS_MACHINE (full paths);
 *                    with one not named, an item for it fails the run.  Every write leaves the file with a later
 *                    time of writing than any write before it (the engine reads a file again when its size or that
 *                    time has moved, and two writes can fall in one tick of the file system's clock).
 *         writes:    all | max=N (at most N bytes of each Write are taken) | zero=K (each block is refused K times
 *                    first: a Write that takes nothing, Windows 7's full buffer) | unsaid (every block is taken and
 *                    the count is left as the engine set it: System.Speech's site)
 *         actions:   - or a comma list of abort@W (SPVES_ABORT once W writes were taken) and skip@W:N[:x]
 *                    (SPVES_SKIP once W writes were taken, N sentences; :x asks for a kind that is not sentences)
 *         fragments: S:rate:volume:middle:text (spoken), L:rate:volume:middle:text (SPVA_SpellOut, a <spell>),
 *                    B:name (a bookmark), P:ms (SPVA_Silence, a <silence msec=ms/>: no text); rate is the
 *                    fragment's RateAdj, volume its Volume (100 when SAPI saw no <volume>), middle its
 *                    PitchAdj.MiddleAdj
 *       For each request the audio goes to <folder>\case_<k>.pcm and a line to stdout:
 *           case <k> hr=<hex> rate=<declared Hz> bytes=<written> writes=<taken> calls=<every Write, taken or not>
 *           first=<microseconds from Speak to the first Write, or -1> ms=<the whole Speak>
 *           events=<each bookmark as name@bytes written when it came/its offset, or -> skips=<each CompleteSkip's
 *           count, or ->
 *
 * MIT.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <sapi.h>
#include <sapiddk.h>
#include <sperror.h>
#include <string>
#include <vector>
#include <thread>
#include <cstdio>
#include <cstdlib>
#include "bls_native.h"

static std::wstring wide(const std::string &s) {
    int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), 0, 0);
    std::wstring w(n, 0);
    if (n) MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), &w[0], n);
    return w;
}

static std::vector<std::string> split(const std::string &s, char c) {
    std::vector<std::string> out; size_t a = 0, b;
    while ((b = s.find(c, a)) != std::string::npos) { out.push_back(s.substr(a, b - a)); a = b + 1; }
    out.push_back(s.substr(a));
    return out;
}

/* a job file's lines, without their line ends */
static bool job_lines(const wchar_t *path, std::vector<std::string> &lines) {
    FILE *job = _wfopen(path, L"rb");
    if (!job) { fputs("no job file\n", stderr); return false; }
    std::string all; char buf[4096]; size_t got;
    while ((got = fread(buf, 1, sizeof buf, job)) > 0) all.append(buf, got);
    fclose(job);
    for (const std::string &line0 : split(all, '\n')) {
        std::string line = line0;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (!line.empty()) lines.push_back(line);
    }
    return true;
}

/* ---- the voice table, asked directly ------------------------------------------------------------------------ */
static int collect(void *user, const int16_t *pcm, int n) {
    std::vector<int16_t> *out = (std::vector<int16_t> *)user;
    if (n > 0) out->insert(out->end(), pcm, pcm + n);
    return 0;
}

static int table(int argc, wchar_t **argv, bool say) {
    bls_api api; char err[256];
    if (!bls_load(&api, argv[2], err, sizeof err)) { fprintf(stderr, "%s\n", err); return 1; }
    blv_bank *bank = bls_open(&api, argv[2], argv[3], err, sizeof err);
    if (err[0]) fprintf(stderr, "%s\n", err);
    if (!bank) return 1;
    if (!say) {
        int listed = 0;
        for (int i = 0; i < api.count(); i++) {
            const blv_info *v = api.info(i);
            if (!api.available(bank, i)) { fprintf(stderr, "not here: %s: %s\n", v->id, api.why(bank, i)); continue; }
            if (api.plain(i) != i) continue;         /* a form: a setting of its plain voice */
            printf("%s\t%s\t%s\t%s\t%d\t%d\t%d\t%d\n", v->id, v->name, v->lang, v->name_hu,
                   api.sample_rate(bank, i, 0), api.takes_furcsa(i), api.takes_bright(i), api.takes_intonation(i));
            listed++;
        }
        return listed ? 0 : 1;
    }
    if (argc < 6) return 2;
    std::vector<std::string> lines;
    if (!job_lines(argv[4], lines)) return 1;
    int k = 0;
    for (const std::string &line : lines) {
        std::vector<std::string> f = split(line, '\t');
        if (f.size() < 8) continue;
        const int i = api.find(f[0].c_str());
        blv_settings s; api.defaults(&s);
        const bool plain = f[1] == "-";
        if (!plain) {
            s.rate = atoi(f[1].c_str()); s.pitch = atoi(f[2].c_str()); s.volume = atoi(f[3].c_str());
            s.intonation = atoi(f[4].c_str()); s.furcsa = atoi(f[5].c_str()); s.bright = atoi(f[6].c_str());
        }
        std::vector<int16_t> pcm;
        const int ret = api.say(bank, i, plain ? 0 : &s, f[7].c_str(), collect, &pcm);
        wchar_t out[MAX_PATH];
        _snwprintf(out, MAX_PATH, L"%ls\\ref_%d.pcm", argv[5], k);
        FILE *o = _wfopen(out, L"wb");
        if (o) { if (!pcm.empty()) fwrite(pcm.data(), 2, pcm.size(), o); fclose(o); }
        printf("ref %d ret=%d rate=%d bytes=%lu\n", k, ret, api.sample_rate(bank, i, plain ? 0 : &s),
               (unsigned long)pcm.size() * 2);
        fflush(stdout);
        k++;
    }
    return 0;
}

/* ---- the engine, as SAPI drives it -------------------------------------------------------------------------- */
/* A token that holds a VoiceId. */
class Token : public ISpObjectToken {
    LONG refs; std::wstring id;
public:
    Token(const std::wstring &v) : refs(1), id(v) {}
    STDMETHODIMP QueryInterface(REFIID i, void **p) {
        if (!p) return E_POINTER;
        *p = 0;
        if (i == IID_IUnknown || i == IID_ISpDataKey || i == IID_ISpObjectToken) *p = (ISpObjectToken *)this;
        else return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef() { return InterlockedIncrement(&refs); }
    STDMETHODIMP_(ULONG) Release() { ULONG n = InterlockedDecrement(&refs); if (!n) delete this; return n; }
    STDMETHODIMP GetStringValue(LPCWSTR name, LPWSTR *v) {
        if (!v) return E_POINTER;
        if (!name || wcscmp(name, L"VoiceId")) return SPERR_NOT_FOUND;
        size_t n = (id.size() + 1) * sizeof(wchar_t);
        *v = (LPWSTR)CoTaskMemAlloc(n);
        if (!*v) return E_OUTOFMEMORY;
        memcpy(*v, id.c_str(), n);
        return S_OK;
    }
    STDMETHODIMP SetData(LPCWSTR, ULONG, const BYTE *) { return E_NOTIMPL; }
    STDMETHODIMP GetData(LPCWSTR, ULONG *, BYTE *) { return SPERR_NOT_FOUND; }
    STDMETHODIMP SetStringValue(LPCWSTR, LPCWSTR) { return E_NOTIMPL; }
    STDMETHODIMP SetDWORD(LPCWSTR, DWORD) { return E_NOTIMPL; }
    STDMETHODIMP GetDWORD(LPCWSTR, DWORD *) { return SPERR_NOT_FOUND; }
    STDMETHODIMP OpenKey(LPCWSTR, ISpDataKey **) { return SPERR_NOT_FOUND; }
    STDMETHODIMP CreateKey(LPCWSTR, ISpDataKey **) { return E_NOTIMPL; }
    STDMETHODIMP DeleteKey(LPCWSTR) { return E_NOTIMPL; }
    STDMETHODIMP DeleteValue(LPCWSTR) { return E_NOTIMPL; }
    STDMETHODIMP EnumKeys(ULONG, LPWSTR *) { return SPERR_NO_MORE_ITEMS; }
    STDMETHODIMP EnumValues(ULONG, LPWSTR *) { return SPERR_NO_MORE_ITEMS; }
    STDMETHODIMP SetId(LPCWSTR, LPCWSTR, BOOL) { return E_NOTIMPL; }
    STDMETHODIMP GetId(LPWSTR *) { return E_NOTIMPL; }
    STDMETHODIMP GetCategory(ISpObjectTokenCategory **) { return E_NOTIMPL; }
    STDMETHODIMP CreateInstance(IUnknown *, DWORD, REFIID, void **) { return E_NOTIMPL; }
    STDMETHODIMP GetStorageFileName(REFCLSID, LPCWSTR, LPCWSTR, ULONG, LPWSTR *) { return E_NOTIMPL; }
    STDMETHODIMP RemoveStorageFileName(REFCLSID, LPCWSTR, BOOL) { return E_NOTIMPL; }
    STDMETHODIMP Remove(const CLSID *) { return E_NOTIMPL; }
    STDMETHODIMP IsUISupported(LPCWSTR, void *, ULONG, IUnknown *, BOOL *) { return E_NOTIMPL; }
    STDMETHODIMP DisplayUI(HWND, LPCWSTR, LPCWSTR, void *, ULONG, IUnknown *) { return E_NOTIMPL; }
    STDMETHODIMP MatchesAttributes(LPCWSTR, BOOL *) { return E_NOTIMPL; }
};

/* SAPI's side of a Speak: the rate and the volume, the writes, the events, a stop or a skip after so many writes. */
class Site : public ISpTTSEngineSite {
    LONG refs;
public:
    long rate; USHORT volume;
    int abort_after, writes, calls, max_take, refuse, refused; bool unsaid;
    int skip_after; long skip_count; bool skip_other, skip_done;
    std::vector<BYTE> audio; std::vector<std::string> events; std::vector<long> skips;
    LARGE_INTEGER began, first;
    Site() : refs(1), rate(0), volume(100), abort_after(0), writes(0), calls(0), max_take(0), refuse(0), refused(0),
             unsaid(false), skip_after(0), skip_count(0), skip_other(false), skip_done(false) { began.QuadPart = first.QuadPart = 0; }
    STDMETHODIMP QueryInterface(REFIID i, void **p) {
        if (!p) return E_POINTER;
        *p = 0;
        if (i == IID_IUnknown || i == IID_ISpEventSink || i == IID_ISpTTSEngineSite) *p = (ISpTTSEngineSite *)this;
        else return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef() { return InterlockedIncrement(&refs); }
    STDMETHODIMP_(ULONG) Release() { return InterlockedDecrement(&refs); }       /* on the stack */
    STDMETHODIMP AddEvents(const SPEVENT *ev, ULONG n) {
        for (ULONG k = 0; k < n; k++)
            if (ev[k].eEventId == SPEI_TTS_BOOKMARK && ev[k].elParamType == SPET_LPARAM_IS_STRING && ev[k].lParam) {
                char name[64], line[160];
                WideCharToMultiByte(CP_UTF8, 0, (const wchar_t *)ev[k].lParam, -1, name, 64, 0, 0);
                _snprintf(line, sizeof line, "%s@%lu/%llu", name, (unsigned long)audio.size(), ev[k].ullAudioStreamOffset);
                events.push_back(line);
            }
        return S_OK;
    }
    STDMETHODIMP GetEventInterest(ULONGLONG *p) { if (p) *p = ~0ull; return S_OK; }
    STDMETHODIMP_(DWORD) GetActions() {
        DWORD a = abort_after && writes >= abort_after ? SPVES_ABORT : 0;
        if (skip_after && !skip_done && writes >= skip_after) a |= SPVES_SKIP;
        return a;
    }
    STDMETHODIMP Write(const void *p, ULONG n, ULONG *done) {
        ULONG take = n;
        calls++;
        if (!first.QuadPart) QueryPerformanceCounter(&first);
        if (refuse && refused < refuse) { refused++; take = 0; }     /* the buffer is full: nothing is taken */
        else {
            refused = 0;
            if (max_take && take > (ULONG)max_take) take = (ULONG)max_take;
        }
        audio.insert(audio.end(), (const BYTE *)p, (const BYTE *)p + take);
        if (take) writes++;
        if (done && !unsaid) *done = take;
        return S_OK;
    }
    STDMETHODIMP GetRate(long *r) { if (r) *r = rate; return S_OK; }
    STDMETHODIMP GetVolume(USHORT *v) { if (v) *v = volume; return S_OK; }
    STDMETHODIMP GetSkipInfo(SPVSKIPTYPE *t, long *n) {
        if (t) *t = skip_other ? (SPVSKIPTYPE)(SPVST_SENTENCE + 7) : SPVST_SENTENCE;
        if (n) *n = skip_count;
        return S_OK;
    }
    STDMETHODIMP CompleteSkip(long n) { skips.push_back(n); skip_done = true; return S_OK; }
};

/* ---- the settings files of a test --------------------------------------------------------------------------- */
static bool file_bytes(const std::wstring &path, std::string &out) {
    out.clear();
    FILE *f = _wfopen(path.c_str(), L"rb");
    if (!f) return false;
    char buf[4096]; size_t got;
    while ((got = fread(buf, 1, sizeof buf, f)) > 0) out.append(buf, got);
    fclose(f);
    return true;
}

static ULONGLONG written_at(const std::wstring &path) {
    WIN32_FILE_ATTRIBUTE_DATA a;
    if (!GetFileAttributesExW(path.c_str(), GetFileExInfoStandard, &a)) return 0;
    return ((ULONGLONG)a.ftLastWriteTime.dwHighDateTime << 32) | a.ftLastWriteTime.dwLowDateTime;
}

/* The file with these bytes, its folder made, and its time of writing later than that of any write before. */
static ULONGLONG g_lastWrite;
static bool put_file(const std::wstring &path, const std::string &bytes) {
    for (size_t slash = path.find_first_of(L"\\/", 3); slash != std::wstring::npos; slash = path.find_first_of(L"\\/", slash + 1))
        CreateDirectoryW(path.substr(0, slash).c_str(), 0);          /* every folder above it; one that is there stays */
    FILE *f = _wfopen(path.c_str(), L"wb");
    if (!f) return false;
    if (!bytes.empty()) fwrite(bytes.data(), 1, bytes.size(), f);
    fclose(f);
    for (int tries = 0; written_at(path) <= g_lastWrite && tries < 500; tries++) {
        Sleep(1);
        HANDLE h = CreateFileW(path.c_str(), FILE_WRITE_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, OPEN_EXISTING, 0, 0);
        if (h == INVALID_HANDLE_VALUE) return false;
        FILETIME now; GetSystemTimeAsFileTime(&now);
        SetFileTime(h, 0, 0, &now);
        CloseHandle(h);
    }
    g_lastWrite = written_at(path);
    return true;
}

/* the name a line gives a value to ("" when it gives none): what stands before its "=", trimmed */
static std::string line_name(const std::string &line) {
    size_t a = line.find_first_not_of(" \t\r");
    if (a == std::string::npos || line[a] == '#') return "";
    size_t eq = line.find('=', a);
    if (eq == std::string::npos || eq == a) return "";
    size_t b = line.find_last_not_of(" \t", eq - 1);
    return line.substr(a, b - a + 1);
}

/* A file's lines with one item applied to them: "Name=text", "-Name" or "+line" (sapi_harness.cpp's head). */
static bool edited(const std::string &all, const std::string &a, std::string &out) {
    std::vector<std::string> lines;
    if (!all.empty()) {
        lines = split(all, '\n');
        if (lines.back().empty()) lines.pop_back();
        for (std::string &l : lines) if (!l.empty() && l.back() == '\r') l.pop_back();
    }
    if (a[0] == '+') lines.push_back(a.substr(1));
    else {
        const size_t eq = a.find('=');
        const std::string name = a[0] == '-' ? a.substr(1) : a.substr(0, eq);
        if (a[0] != '-' && eq == std::string::npos) return false;
        std::vector<std::string> kept;
        bool placed = a[0] == '-';
        for (const std::string &l : lines) {
            if (_stricmp(line_name(l).c_str(), name.c_str())) { kept.push_back(l); continue; }
            if (!placed) { kept.push_back(name + " = " + a.substr(eq + 1)); placed = true; }
        }
        if (!placed) kept.push_back(name + " = " + a.substr(eq + 1));
        lines.swap(kept);
    }
    out.clear();
    for (const std::string &l : lines) out += l + "\r\n";
    return true;
}

/* the swaps still under way ("swap=MS:..."): each ends on its own; all are waited for before the next write */
static std::vector<std::thread> g_swaps;
static void swaps_done() {
    for (std::thread &t : g_swaps) t.join();
    g_swaps.clear();
}

/* One part of a line's settings field, written to the test's own files.  False when something was to be written and
 * the file is not named, or could not be written. */
static bool write_settings(const std::string &part) {
    swaps_done();
    for (const std::string &item : split(part, ',')) {
        if (item.empty() || item == "keep") continue;
        const bool machine = !item.compare(0, 2, "m:");
        const std::string a = machine ? item.substr(2) : item;
        wchar_t named[MAX_PATH * 2];
        DWORD n = GetEnvironmentVariableW(machine ? L"BRAILAB_SAPI_SETTINGS_MACHINE" : L"BRAILAB_SAPI_SETTINGS_USER",
                                          named, MAX_PATH * 2);
        if (!n || n >= MAX_PATH * 2) return false;
        const std::wstring path = named;
        if (a == "clear") { DeleteFileW(path.c_str()); continue; }
        if (a == "empty") { if (!put_file(path, "")) return false; continue; }
        if (a == "junk") {
            std::string junk("\x00\x01\xfe\xff\x80\x81\n", 7);
            const wchar_t *text = L"Furcsa = 1\r\nSound = 1\r\nIntonation = 0\r\n";
            junk.append("\xff\xfe", 2);
            junk.append((const char *)text, wcslen(text) * sizeof(wchar_t));
            if (!put_file(path, junk)) return false;
            continue;
        }
        std::string all, out;
        file_bytes(path, all);
        if (a == "bom") { if (!put_file(path, "\xEF\xBB\xBF" + all)) return false; continue; }
        if (!a.compare(0, 5, "swap=")) {
            const size_t colon = a.find(':');
            if (colon == std::string::npos || !edited(all, a.substr(colon + 1), out)) return false;
            const DWORD ms = (DWORD)atoi(a.c_str() + 5);
            const std::wstring tmp = path + L".tmp", old = path + L".old";
            if (!put_file(tmp, out) || !MoveFileExW(path.c_str(), old.c_str(), MOVEFILE_REPLACE_EXISTING)) return false;
            g_swaps.push_back(std::thread([=] {
                Sleep(ms);
                MoveFileExW(tmp.c_str(), path.c_str(), 0);
                DeleteFileW(old.c_str());
            }));
            continue;
        }
        if (!edited(all, a, out) || !put_file(path, out)) return false;
    }
    return true;
}

/* where the settings files of an engine are by default: nothing is read */
static int where(wchar_t **argv) {
    wchar_t path[MAX_PATH * 2];
    for (int which = 0; which < 2; which++) {
        if (!bls_settings_default(which, argv[2], path, MAX_PATH * 2)) path[0] = 0;
        char u[MAX_PATH * 8];
        WideCharToMultiByte(CP_UTF8, 0, path, -1, u, sizeof u, 0, 0);
        printf("%s\t%s\n", which ? "machine" : "user", u);
    }
    return 0;
}

static int speak(wchar_t **argv) {
    CoInitializeEx(0, COINIT_MULTITHREADED);
    HMODULE dll = LoadLibraryExW(argv[2], 0, LOAD_WITH_ALTERED_SEARCH_PATH);
    if (!dll) { fprintf(stderr, "cannot load %ls (%lu)\n", argv[2], GetLastError()); return 1; }
    typedef HRESULT (STDAPICALLTYPE *GetClassObject)(REFCLSID, REFIID, void **);
    GetClassObject get = (GetClassObject)GetProcAddress(dll, "DllGetClassObject");
    static const CLSID dev = {0x03d5069c,0x7e7f,0x4c7a,{0x8b,0x8c,0xd1,0xe4,0x15,0x0e,0xfb,0xce}};
    IClassFactory *factory = 0;
    if (!get || FAILED(get(dev, IID_IClassFactory, (void **)&factory))) {
        fputs("not the development engine (build.ps1 -Dev)\n", stderr);
        return 1;
    }
    std::vector<std::string> lines;
    if (!job_lines(argv[3], lines)) return 1;
    LARGE_INTEGER qpf; QueryPerformanceFrequency(&qpf);
    int k = 0;
    /* the engine object: a new one for each line, as a program that chooses the voice anew gets one, unless the
     * line keeps the one before (a program that goes on speaking with the voice it has) */
    ISpTTSEngine *engine = 0;
    ISpObjectWithToken *with = 0;
    Token *tok = 0;
    HRESULT made = E_FAIL;
    for (const std::string &line : lines) {
        std::vector<std::string> f = split(line, '\t');
        if (f.size() < 7) continue;
        SetEnvironmentVariableA("BRAILAB_SAPI_TEST_BREAK", f[3] == "-" ? 0 : f[3].c_str());
        std::vector<std::string> set = split(f[6] == "-" ? "" : f[6], ';');
        set.resize(2);
        bool keep = false;
        for (const std::string &a : split(set[0], ',')) if (a == "keep") keep = true;
        if (!write_settings(set[0])) { fputs("the settings files could not be written (BRAILAB_SAPI_SETTINGS_USER, _MACHINE?)\n", stderr); return 1; }
        if (!keep || !engine) {
            if (with) with->Release();
            if (engine) engine->Release();
            if (tok) tok->Release();
            engine = 0; with = 0;
            made = factory->CreateInstance(0, IID_ISpTTSEngine, (void **)&engine);
            tok = new Token(wide(f[0]));
            if (SUCCEEDED(made)) made = engine->QueryInterface(IID_ISpObjectWithToken, (void **)&with);
            if (SUCCEEDED(made)) made = with->SetObjectToken(tok);
        }
        HRESULT hr = made;
        GUID fmt; WAVEFORMATEX *wfx = 0;
        if (SUCCEEDED(hr)) hr = engine->GetOutputFormat(0, 0, &fmt, &wfx);
        if (!write_settings(set[1])) { fputs("the settings files could not be written (BRAILAB_SAPI_SETTINGS_USER, _MACHINE?)\n", stderr); return 1; }
        Site site;
        site.rate = atol(f[1].c_str());
        site.volume = (USHORT)atoi(f[2].c_str());
        if (!f[4].compare(0, 4, "max=")) site.max_take = atoi(f[4].c_str() + 4);
        if (!f[4].compare(0, 5, "zero=")) site.refuse = atoi(f[4].c_str() + 5);
        site.unsaid = f[4] == "unsaid";
        for (const std::string &a : split(f[5], ',')) {
            if (!a.compare(0, 6, "abort@")) site.abort_after = atoi(a.c_str() + 6);
            if (!a.compare(0, 5, "skip@")) {
                std::vector<std::string> p = split(a.substr(5), ':');
                site.skip_after = atoi(p[0].c_str());
                site.skip_count = p.size() > 1 ? atol(p[1].c_str()) : 0;
                site.skip_other = p.size() > 2 && p[2] == "x";
            }
        }
        /* the fragments as given */
        std::vector<SPVTEXTFRAG> many(f.size() - 7);
        std::vector<std::wstring> texts(many.size());
        if (!many.empty()) memset(&many[0], 0, many.size() * sizeof many[0]);
        ULONG src = 0;
        for (size_t i = 0; i < many.size(); i++) {
            const std::string &g = f[7 + i];
            SPVTEXTFRAG &x = many[i];
            x.State.Volume = 100;                    /* what SAPI puts in a fragment no <volume> reached */
            if (g[0] == 'B') {
                x.State.eAction = SPVA_Bookmark;
                texts[i] = wide(g.substr(2));
            } else if (g[0] == 'P') {                /* as SAPI hands a <silence>: the length, no text */
                x.State.eAction = SPVA_Silence;
                x.State.SilenceMSecs = (ULONG)atol(g.substr(2).c_str());
            } else {                                 /* S or L, then rate:volume:middle:text (the text may hold colons) */
                size_t a = 2, b = g.find(':', a), c = g.find(':', b + 1), d = g.find(':', c + 1);
                x.State.eAction = g[0] == 'L' ? SPVA_SpellOut : SPVA_Speak;
                x.State.RateAdj = atol(g.substr(a, b - a).c_str());
                x.State.Volume = (USHORT)atoi(g.substr(b + 1, c - b - 1).c_str());
                x.State.PitchAdj.MiddleAdj = atol(g.substr(c + 1, d - c - 1).c_str());
                texts[i] = wide(g.substr(d + 1));
            }
        }
        for (size_t i = 0; i < many.size(); i++) {   /* the strings no longer move */
            many[i].pTextStart = texts[i].c_str();
            many[i].ulTextLen = (ULONG)texts[i].size();
            many[i].ulTextSrcOffset = src;
            src += many[i].ulTextLen + 1;
            many[i].pNext = i + 1 < many.size() ? &many[i + 1] : 0;
        }
        DWORD t0 = GetTickCount();
        QueryPerformanceCounter(&site.began);
        if (SUCCEEDED(hr)) hr = engine->Speak(SPF_DEFAULT, fmt, wfx, many.empty() ? 0 : &many[0], &site);
        DWORD ms = GetTickCount() - t0;
        wchar_t out[MAX_PATH];
        _snwprintf(out, MAX_PATH, L"%ls\\case_%d.pcm", argv[4], k);
        FILE *o = _wfopen(out, L"wb");
        if (o) { if (!site.audio.empty()) fwrite(site.audio.data(), 1, site.audio.size(), o); fclose(o); }
        std::string events, skips;
        for (size_t i = 0; i < site.events.size(); i++) events += (i ? "," : "") + site.events[i];
        for (size_t i = 0; i < site.skips.size(); i++) { char n[24]; _snprintf(n, 24, "%ld", site.skips[i]); skips += (i ? "," : "") + std::string(n); }
        long long first = site.first.QuadPart ? (site.first.QuadPart - site.began.QuadPart) * 1000000 / qpf.QuadPart : -1;
        printf("case %d hr=%08lx rate=%lu bytes=%lu writes=%d calls=%d first=%lld ms=%lu events=%s skips=%s\n", k,
               (unsigned long)hr, wfx ? (unsigned long)wfx->nSamplesPerSec : 0ul, (unsigned long)site.audio.size(),
               site.writes, site.calls, first, (unsigned long)ms,
               events.empty() ? "-" : events.c_str(), skips.empty() ? "-" : skips.c_str());
        fflush(stdout);
        if (wfx) CoTaskMemFree(wfx);
        swaps_done();
        k++;
    }
    if (with) with->Release();
    if (engine) engine->Release();
    if (tok) tok->Release();
    factory->Release();
    return 0;
}

int wmain(int argc, wchar_t **argv) {
    if (argc >= 4 && !wcscmp(argv[1], L"list")) return table(argc, argv, false);
    if (argc >= 6 && !wcscmp(argv[1], L"say")) return table(argc, argv, true);
    if (argc >= 5 && !wcscmp(argv[1], L"speak")) return speak(argv);
    if (argc >= 3 && !wcscmp(argv[1], L"where")) return where(argv);
    fputs("sapi_harness.exe list <arch folder> <data folder>\n"
          "sapi_harness.exe say <arch folder> <data folder> <job> <folder>\n"
          "sapi_harness.exe speak <brailab_sapi.dll> <job> <folder>\n"
          "sapi_harness.exe where <folder name>\n", stderr);
    return 2;
}
