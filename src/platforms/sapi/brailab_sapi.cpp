/* The BraiLab voices as a SAPI 5 engine, 32- and 64-bit: the BraiLab PC's own program on an emulated 8086 through a
 * model of its chip, the Philips PCF8200, and the software reconstruction where its plug-in is installed.  Two
 * voices, the table's plain ones: furcsa and the sound (original, bright) are settings of the first, kept by the
 * settings program and read here.
 *
 * A fork of ssi263-speech's sapi/ssi263_sapi.cpp (itself outspoken-nvda's, itself panthera-speech's), which is where
 * the lessons about SAPI's contract live: only Speak/SpellOut/Pronounce fragments are assembled -- JAWS sends each
 * word as its own fragment with a bookmark between every pair, and a bookmark's text is its name -- and a space is
 * restored at the seam when neither side brought one.
 *
 * The voices run here, in the caller's process, in C: talkhun.dll beside this DLL (the same bitness, in x86\ or
 * x64\) carries the voice table of src/voices/csrc/brailab_voices.h, which the Linux and Android front ends share.
 * TALKHUN0.COM sits in {app}\data and is handed to the table as bytes; the reconstruction's plug-in, when the
 * installation has it, sits beside this DLL (bls_native.c).  The table owns every decision about how speech sounds:
 * this file only decides what a voice is given and when.
 *
 * Unlike the sibling's, the table pushes: blv_say returns when the text is said, and hands its samples to a sink on
 * the way.  The sink here is the Write loop; it looks at SAPI's requests (stop, skip) between two slices of 40 ms.
 * One bank of voices per process, shared by every engine object, one utterance at a time (the voices are not
 * thread-safe, and the plug-in is one voice per process).
 *
 * What a request is turned into (test_sapi_requests.py holds each):
 *   - fragments that ask for the same rate, volume and pitch are one utterance; a <rate>, <volume> or <pitch>
 *     inside the text begins another, and the program's own rate and volume combine with the fragment's;
 *   - the volume is applied here (SAPI hands an engine's samples on as they are): a share of the voice's own
 *     loudness, plain and down to silence, so full volume is the table's samples untouched;
 *   - a <spell> is each of its characters as an utterance of its own; a <silence> is that much silence;
 *   - every block is written until SAPI has taken all of it (Windows 7 takes none while its buffer is full), and
 *     a site that never says how much it took (System.Speech's) is taken to have taken it;
 *   - a skip request moves by sentences, from an estimate of where the voice is, and speech goes on;
 *   - a bookmark's event is sent before the audio that follows it: one before the text and one at its end by this
 *     file, one inside the text by the table (blv_say_marked: ONE utterance, so the sentence keeps its intonation
 *     however many bookmarks stand in it).  None is sent after a stop;
 *   - each request ends with 50 ms of silence (a program that closes the device the moment Speak returns would cut
 *     the last sound).
 *
 * The settings (bls_native.h; test_sapi_settings.py holds each): furcsa and intonation are read when a request
 * begins, so a change in the settings program is heard in the next thing spoken.  The sound is not: it decides the
 * sample rate (10 kHz, or 48 kHz bright), and SAPI is told an engine object's format once and writes every request
 * of that object in it.  So the sound is read once, when SAPI gives the object its voice (SetObjectToken), and the
 * object keeps it -- the format it declares and the samples it writes -- whatever the files say later; a change
 * is heard when a program next chooses the voice.  A voice takes of the three what the table says it takes
 * (blv_takes_...): the reconstruction none.  The settings are in two files, this user's and the machine's
 * (bls_native.h): nothing of them is in the registry, and this file reads nothing from it.
 *
 * MIT.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <sapi.h>
#include <sapiddk.h>
#include <olectl.h>
#include <string>
#include <vector>
#include <cstdlib>
#include <cstdio>
#include <cstdarg>
#include "bls_native.h"

static HMODULE g_module;
static long g_objects;
#ifdef BRAILAB_SAPI_DEV
/* The development build (build.ps1 -Dev, for the tests): its own class and its own settings folder, so it never
 * touches an installed engine or its settings; and the tests' must-fail hooks (BRAILAB_SAPI_TEST_BREAK) and log
 * (BRAILAB_SAPI_TEST_LOG). */
static const CLSID CLSID_BraiLab = {0x03d5069c,0x7e7f,0x4c7a,{0x8b,0x8c,0xd1,0xe4,0x15,0x0e,0xfb,0xce}};
#define SETTINGS_FOLDER L"BraiLab SAPI (development)"
#else
static const CLSID CLSID_BraiLab = {0xeae261d2,0xe743,0x4b70,{0xa4,0xd8,0x8a,0xe5,0xa7,0xf5,0x14,0x19}};
#define SETTINGS_FOLDER L"BraiLab SAPI"
#endif
/* SPDFID_WaveFormatEx, by value: the ONE format GUID SAPI recognises as "the WAVEFORMATEX that follows describes
 * the audio".  A fresh GUID here registers fine and then speaks silence. */
static const GUID BraiLabWaveFormatEx = {0xc31adbae,0x527f,0x4ff5,{0xa2,0x30,0xf6,0x2b,0xb6,0x1f,0xf7,0x0c}};
/* A site that takes no byte of a block for this long has stopped listening: the request fails. */
static const DWORD WRITE_DEADLINE_MS = 120000;
/* The silence a request ends with, and the slice written between two looks at SAPI's requests.
 *
 * The slice is 40 ms for a reason that was measured (test\measure_sapi_format.py, 2026-12-07).  Where the program's
 * output is at another rate, SAPI's converter and System.Speech's do the conversion, and with slices of 30 ms
 * (300 samples at 10 kHz: 661.5 at 22,050 Hz) a sentence of 97,240 samples came out as 97,153, and no longer lined
 * up with a conversion of the same samples made in one piece; with 40 ms, a whole number of samples at every usual
 * rate from 10 kHz and from 48 kHz alike, it came out as 97,228 and lined up (40 dB below it).  The reading, not
 * itself observed: each Write is converted on its own and the fraction of a sample left at its end is dropped, a
 * small slip in time at every seam.  One such seam is left at every bookmark inside a text, where what is held is
 * written out short of a slice. */
static const DWORD PAD_MS = 50, SLICE_MS = 40;

/* The diagnostic log -- off unless somebody asks for it: `Diagnostics = 1` in a settings file, the settings
 * program's "Write a diagnostic log".  It writes measurements only, never a word of anybody's text, to
 * %TEMP%\brailab_sapi.log, and starts the file over at 4 MB. */
static const DWORD LOG_CAP = 4u * 1024u * 1024u;

/* Where the settings are (bls_native.h): this user's file under %APPDATA% and the machine's under %ProgramData%,
 * each in the folder "BraiLab SAPI", said to the reader once.  The development build takes the two files a test
 * names instead (BRAILAB_SAPI_SETTINGS_USER, BRAILAB_SAPI_SETTINGS_MACHINE: full paths; with either set, the one
 * that is not set is no file at all), so each test has its own and none reads anybody's settings. */
static void settings_placed() {
    if (bls_settings_placed()) return;
    wchar_t user[MAX_PATH * 2] = L"", machine[MAX_PATH * 2] = L"";
#ifdef BRAILAB_SAPI_DEV
    DWORD u = GetEnvironmentVariableW(L"BRAILAB_SAPI_SETTINGS_USER", user, MAX_PATH * 2);
    DWORD m = GetEnvironmentVariableW(L"BRAILAB_SAPI_SETTINGS_MACHINE", machine, MAX_PATH * 2);
    if (u >= MAX_PATH * 2) { user[0] = 0; u = 1; }
    if (m >= MAX_PATH * 2) { machine[0] = 0; m = 1; }
    if (u || m) { bls_settings_files(user, machine); return; }
#endif
    bls_settings_default(0, SETTINGS_FOLDER, user, MAX_PATH * 2);
    bls_settings_default(1, SETTINGS_FOLDER, machine, MAX_PATH * 2);
    bls_settings_files(user, machine);
}
/* `Diagnostics`, 0 or 1 as the settings program writes it, read as every setting is (bls_setting). */
static bool diagnostics_on() {
    settings_placed();
    return bls_setting(BLS_DIAGNOSTICS, 1, 0) != 0;
}

/* The tests' controls: BRAILAB_SAPI_TEST_BREAK names one fault put back (the development build only). */
static bool broken(const char *what) {
#ifdef BRAILAB_SAPI_DEV
    char brk[24]={0};
    DWORD n=GetEnvironmentVariableA("BRAILAB_SAPI_TEST_BREAK",brk,sizeof brk);
    return n&&n<sizeof brk&&!strcmp(brk,what);
#else
    (void)what; return false;
#endif
}

/* The settings as they are now (furcsa, the sound, intonation).  Controls: "settings-off", none is read (the engine
 * before it had any); "settings-any", read with no look at a value's kind or range; "settings-on", a value that is
 * nowhere read as 1; "settings-machine-first", the machine's file asked before the user's; "settings-user-only",
 * the machine's file never asked; "settings-key-stops", a value that is not one of the list ends the lookup;
 * "settings-no-wait", a file that is not there while a new one is swapped in is taken as not there. */
static void options_now(bls_options *o) {
    if(broken("settings-off")){bls_options_defaults(o);return;}
    settings_placed();
    bls_options_read(o,broken("settings-any")?BLS_READ_ANY:broken("settings-on")?BLS_READ_ON
                       :broken("settings-machine-first")?BLS_READ_MACHINE_FIRST
                       :broken("settings-user-only")?BLS_READ_USER_ONLY
                       :broken("settings-key-stops")?BLS_READ_KEY_STOPS
                       :broken("settings-no-wait")?BLS_READ_NO_WAIT:BLS_READ);
}

static void logline(const wchar_t *fmt, ...) {
    wchar_t path[MAX_PATH];
    DWORD n = 0;
#ifdef BRAILAB_SAPI_DEV
    n = GetEnvironmentVariableW(L"BRAILAB_SAPI_TEST_LOG", path, MAX_PATH);     /* a test's own file */
    if (n >= MAX_PATH) return;
#endif
    if (!n) {
        if (!diagnostics_on()) return;
        n = GetEnvironmentVariableW(L"TEMP", path, MAX_PATH);
        if (!n || n >= MAX_PATH - 24) return;
        lstrcatW(path, L"\\brailab_sapi.log");
    }
    HANDLE f = CreateFileW(path, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, OPEN_ALWAYS, 0, 0);
    if (f == INVALID_HANDLE_VALUE) return;
    {   /* Start over rather than grow without end. */
        LARGE_INTEGER sz;
        if (GetFileSizeEx(f, &sz) && sz.QuadPart > (LONGLONG)LOG_CAP) {
            CloseHandle(f);
            f = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, CREATE_ALWAYS, 0, 0);
            if (f == INVALID_HANDLE_VALUE) return;
        }
    }
    wchar_t line[512];
    va_list ap; va_start(ap, fmt);
    int len = _vsnwprintf_s(line, 512, _TRUNCATE, fmt, ap);
    va_end(ap);
    if (len < 0) len = 511;
    char out[1100]; int m = WideCharToMultiByte(CP_UTF8, 0, line, len, out, 1060, 0, 0);
    SYSTEMTIME st; GetLocalTime(&st);
    char stamp[32];
    int sn = sprintf_s(stamp, 32, "%02d:%02d:%02d.%03d ", st.wHour, st.wMinute, st.wSecond, st.wMilliseconds);
    DWORD w;
    WriteFile(f, stamp, sn, &w, 0);
    WriteFile(f, out, m, &w, 0);
    WriteFile(f, "\r\n", 2, &w, 0);
    CloseHandle(f);
}

/* This DLL's folder ({app}\x86 or {app}\x64, where talkhun.dll sits beside it), and the install folder above it
 * ({app}, which holds data\). */
static std::wstring dll_dir() {
    wchar_t p[MAX_PATH]; GetModuleFileNameW(g_module,p,MAX_PATH);
    wchar_t *s=wcsrchr(p,L'\\'); if(s)*s=0;
    return p;
}
static std::wstring install_dir() {
    std::wstring d=dll_dir(); size_t slash=d.rfind(L'\\');
    if(slash!=std::wstring::npos){
        std::wstring leaf=d.substr(slash+1);
        if(leaf==L"x86"||leaf==L"x64") d.resize(slash);
    }
    return d;
}
static std::string utf8(const std::wstring &s) {
    int n=WideCharToMultiByte(CP_UTF8,0,s.data(),(int)s.size(),0,0,0,0);
    std::string r(n,0); if(n) WideCharToMultiByte(CP_UTF8,0,s.data(),(int)s.size(),&r[0],n,0,0); return r;
}
static std::wstring token_string(ISpObjectToken *t, const wchar_t *name) {
    wchar_t *v=0; std::wstring r;
    if(t && SUCCEEDED(t->GetStringValue(name,&v)) && v) { r=v; CoTaskMemFree(v); }
    return r;
}

/* The voices: the library and one bank per process, shared by every Engine (SAPI makes one per voice in use).
 * Two locks: g_open guards loading the library and opening the bank, which happens once, on the first voice
 * chosen, and after which the bank and the table are only read; g_speak is held for the length of an utterance,
 * because the voices take one caller at a time.  So choosing a voice or asking its format never waits for another
 * engine object's speech.  Loaded once and kept for the life of the process (DllCanUnloadNow). */
static CRITICAL_SECTION g_open, g_speak;
static bool g_locksReady;
static bls_api g_api;
static blv_bank *g_bank;
static bool g_failed;              /* the library would not load: said once in the log, never retried per keystroke */
/* What choosing a voice needs of each row of the table, read once when the bank is opened -- no utterance can be
 * running then -- so that afterwards nothing but an utterance, under g_speak, calls into the table. */
struct Row {
    std::string id, why; bool available; int engine, furcsa, bright;
    bls_takes takes;               /* which settings the row takes: the table's answer (blv_takes_...) */
    int rate[3];                   /* the rate it speaks at for each sound, 0 1 2 (the same three where it takes none) */
};
static std::vector<Row> g_rows;

/* Scoped, so an exception unwinding out releases the lock instead of abandoning it -- an abandoned critical
 * section turns the next utterance into a deadlock, heard as speech dying for good. */
struct CsLock {
    CRITICAL_SECTION *cs;
    CsLock(CRITICAL_SECTION *c):cs(c){EnterCriticalSection(cs);}
    ~CsLock(){LeaveCriticalSection(cs);}
};

static bool voices_ready() {
    CsLock lock(&g_open);
    if (g_bank) return true;
    if (g_failed) return false;
    char err[256];
    if (!bls_load(&g_api, dll_dir().c_str(), err, sizeof err)) {
        g_failed = true;
        logline(L"the voices could not load: %hs", err);
        return false;
    }
    std::wstring data = install_dir() + L"\\data";
    blv_bank *bank = bls_open(&g_api, dll_dir().c_str(), data.c_str(), err, sizeof err);
    if (err[0]) logline(L"the voices: %hs", err);
    if (!bank) {
        g_failed = true;
        FreeLibrary(g_api.dll);
        memset(&g_api, 0, sizeof g_api);
        return false;
    }
    const int n = g_api.count();   /* the table is put together here, under the lock */
    g_rows.clear();
    for (int i = 0; i < n; i++) {
        const blv_info *v = g_api.info(i);
        Row r;
        r.id = v->id; r.engine = v->engine; r.furcsa = v->furcsa; r.bright = v->bright;
        r.available = g_api.available(bank, i) != 0;
        r.why = g_api.why(bank, i);
        r.takes.furcsa = g_api.takes_furcsa(i); r.takes.bright = g_api.takes_bright(i);
        r.takes.intonation = g_api.takes_intonation(i);
        /* the rate it speaks at for each sound, asked of the table (10 kHz; 48 kHz bright; the plug-in's own,
         * whatever the sound): declared to SAPI as it is.  This engine has no resampler, and no rate of its own. */
        for (int b = 0; b < 3; b++) {
            blv_settings s; g_api.defaults(&s);
            if (r.takes.bright) s.bright = b;
            r.rate[b] = r.available ? g_api.sample_rate(bank, i, &s) : 0;
        }
        g_rows.push_back(r);
    }
    g_bank = bank;
    return true;
}

/* A block handed to SAPI, all of it.  Write may take a part, and on Windows 7 it takes nothing while its buffer is
 * full: the rest is offered again, after a short wait when nothing was taken, until SAPI has it or asks for the stop
 * (looked for in the wait, so a purge is not kept waiting on a full buffer).  `total` counts what SAPI took.
 *
 * And a site may take the block and never say how much: System.Speech's own engine site (every .NET program that
 * speaks through System.Speech.Synthesis) leaves the count as it found it.  Measured here, 2026-12-07: with the
 * count started at 0 the first 30 ms were offered again and again, and a five-word sentence became a wave file
 * that grew until the program gave up.  So the count starts at a value no Write can report; found unchanged, the
 * site has not spoken, and the block is taken as taken.
 *
 * `how`: the controls -- WRITE_ONCE, the single Write an engine must not make; WRITE_COUNT_FROM_0, the count
 * started at 0. */
enum { WROTE, WRITE_ABORTED, WRITE_FAILED };
static long g_writesShown;         /* the development build's log shows a request's first two Writes */
static DWORD write_deadline() {
#ifdef BRAILAB_SAPI_DEV
    char v[16]; DWORD n=GetEnvironmentVariableA("BRAILAB_SAPI_TEST_DEADLINE_MS",v,sizeof v);      /* a test's own */
    if(n&&n<sizeof v)return (DWORD)atol(v);
#endif
    return WRITE_DEADLINE_MS;
}
enum { WRITE_WHOLE, WRITE_ONCE, WRITE_COUNT_FROM_0 };
static int write_all(ISpTTSEngineSite *site,const void *data,ULONG bytes,unsigned long long &total,int how) {
    const BYTE *p=(const BYTE*)data;
    const ULONG UNSAID=0xFFFFFFFFu;
    DWORD waited=GetTickCount();
    while(bytes){
        ULONG took=how==WRITE_COUNT_FROM_0?0:UNSAID;
        HRESULT whr=site->Write(p,bytes,&took);
#ifdef BRAILAB_SAPI_DEV
        {if(InterlockedIncrement(&g_writesShown)<=2)logline(L"write: %lu bytes, hr=%08lx, count=%lu",(unsigned long)bytes,(unsigned long)whr,(unsigned long)took);}
#endif
        if(FAILED(whr))return WRITE_FAILED;
        if(took==UNSAID)took=bytes;
        if(took>bytes)return WRITE_FAILED;
        if(how==WRITE_ONCE){total+=bytes;return WROTE;}
        total+=took; p+=took; bytes-=took;
        if(took){waited=GetTickCount();continue;}
        if(site->GetActions()&SPVES_ABORT)return WRITE_ABORTED;
        if(GetTickCount()-waited>write_deadline())return WRITE_FAILED;      /* a site that takes nothing, ever */
        Sleep(5);
    }
    return WROTE;
}

/* One TTS_BOOKMARK event, the pacing contract: its name as SAPI gave it, its number where NVDA looks for it (wParam),
 * and the place in the audio it belongs to, in bytes. */
static void bookmark(ISpTTSEngineSite *site,const std::wstring &name,unsigned long long offset) {
    SPEVENT ev;memset(&ev,0,sizeof ev);
    ev.eEventId=SPEI_TTS_BOOKMARK;
    ev.elParamType=SPET_LPARAM_IS_STRING;
    ev.ullAudioStreamOffset=offset;
    ev.wParam=(WPARAM)_wtol(name.c_str());
    ev.lParam=(LPARAM)name.c_str();
    site->AddEvents(&ev,1);
}

/* Where a text's sentences begin: its first word, and the first word after a full stop, a question mark or an
 * exclamation mark (with any closing quote or bracket) that white space follows.  "3.50" is no boundary. */
static void sentence_starts(const std::wstring &t,std::vector<size_t> &out) {
    size_t i=0; const size_t n=t.size(); bool start=true;
    while(i<n){
        if(start){
            while(i<n&&iswspace(t[i]))i++;
            if(i>=n)break;
            out.push_back(i); start=false;
        }
        wchar_t c=t[i++];
        if(c==L'.'||c==L'?'||c==L'!'){
            size_t j=i;
            while(j<n&&(t[j]==L'.'||t[j]==L'?'||t[j]==L'!'||t[j]==L'"'||t[j]==L'\''||t[j]==L')'||t[j]==L']'
                        ||t[j]==0x201D||t[j]==0x2019))j++;
            if(j>=n||iswspace(t[j])){i=j;start=true;}
        }
    }
}

/* A spelled text's characters, each to be given to the voice as a text of its own: white space left out, a surrogate
 * pair kept whole, a combining mark or variation selector kept with the character before it. */
static void spell_units(const std::wstring &t,std::vector<std::wstring> &out) {
    for(size_t i=0;i<t.size();){
        if(iswspace(t[i])){i++;continue;}
        size_t end=i+1;
        if(t[i]>=0xD800&&t[i]<=0xDBFF&&end<t.size()&&t[end]>=0xDC00&&t[end]<=0xDFFF)end++;
        while(end<t.size()&&(t[end]==0xFE0E||t[end]==0xFE0F||(t[end]>=0x0300&&t[end]<=0x036F)))end++;
        out.push_back(t.substr(i,end-i));
        i=end;
    }
}

/* A bookmark as SAPI gave it: its name, and how many characters of its segment's text stand before it. */
struct Mark { std::wstring name; size_t chars; };

/* One utterance on its way from the voice to SAPI: what the sink and `reached` below work on while blv_say runs.
 * Both are called from C (talkhun.dll, another compiler's code): no exception may leave them, and neither calls
 * the table -- they set what happened here, and Speak acts on it once the say has returned.
 *
 * The audio goes to SAPI in slices of SLICE_MS, whatever blocks the voice makes (0.4 s from the emulated voice,
 * 8 ms from the plug-in): what is short of a slice is held until the next block completes it, and written out at
 * a bookmark and at the utterance's end.  Between two slices SAPI's requests are looked at. */
struct Say {
    ISpTTSEngineSite *site;
    unsigned long long *total;     /* bytes SAPI has taken in this request */
    unsigned long long heard;      /* of this utterance: bytes SAPI took */
    unsigned long long whole;      /* of this utterance: bytes the voice made, heard or not */
    std::vector<int16_t> *held;    /* made and not yet written: less than a slice */
    DWORD slice;                   /* samples in SLICE_MS */
    int volume;                    /* SAPI's, a percentage of the voice's own loudness (bls_scale) */
    bool aborted, failed;
    bool skip;                     /* a skip was asked for: the rest is made unheard, to learn the utterance's length */
    bool skipKnown;                /* ... and it is one this engine can do (by sentences) */
    long skipWanted;
    bool noSkip; int how;          /* controls (write_all's `how`) */
    LARGE_INTEGER *first;          /* when the request's first audio was written */
    /* the bookmarks inside this utterance: the table's mark k is the segment's marks[ids[k]] */
    const std::vector<Mark> *marks; const std::vector<int> *ids; std::vector<char> *sent;
    bool marksLate;                /* a control */
};

/* SAPI's requests, looked at between two slices.  True: go on writing.  False: a stop (aborted), or a skip -- from
 * then on the utterance is made unheard. */
static bool say_goes_on(Say *y) {
    DWORD acts=y->site->GetActions();
    if(acts&SPVES_ABORT){y->aborted=true;return false;}
    if(y->skip)return false;
    if((acts&SPVES_SKIP)&&!y->noSkip){
        /* A skip (ISpVoice::Skip, a reading program's "next sentence").  The voice says a text whole and does not
         * say where in it it is, so the place is an estimate: the utterance is finished unheard (a fortieth of
         * its length in time) and the share of its samples SAPI has taken is taken as the share of its text.  A
         * kind of skip that is not sentences ends the utterance here. */
        SPVSKIPTYPE type=SPVST_SENTENCE; long wanted=0;
        y->skip=true;
        y->skipKnown=SUCCEEDED(y->site->GetSkipInfo(&type,&wanted))&&type==SPVST_SENTENCE;
        y->skipWanted=wanted;
        return false;
    }
    return true;
}

/* What is held, written: whole slices, and with `all` the rest too.  False once the utterance is not to be written
 * any more (a stop, a skip, a Write that failed). */
static bool say_write(Say *y,bool all) {
    std::vector<int16_t> &h=*y->held;
    size_t at=0;
    bool on=true;
    while(on&&at<h.size()&&(all||h.size()-at>=y->slice)){
        if(!say_goes_on(y)){on=false;break;}
        const size_t m=h.size()-at>y->slice?y->slice:h.size()-at;
        if(y->first&&!y->first->QuadPart)QueryPerformanceCounter(y->first);
        int w=write_all(y->site,&h[at],(ULONG)m*2,*y->total,y->how);
        if(w==WRITE_ABORTED){y->aborted=true;on=false;break;}
        if(w!=WROTE){y->failed=true;on=false;break;}
        y->heard+=(unsigned long long)m*2;
        at+=m;
    }
    if(on)h.erase(h.begin(),h.begin()+at); else h.clear();
    return on;
}

static int say_sink(void *user,const int16_t *pcm,int n) {
    Say *y=(Say*)user;
    try{
        if(n>0)y->whole+=(unsigned long long)n*2;
        if(y->aborted||y->failed)return 1;
        if(y->skip)return (y->site->GetActions()&SPVES_ABORT)?(y->aborted=true,1):(y->skipKnown?0:1);
        if(n<=0){                                /* no samples: only "go on?" */
            if(say_goes_on(y))return 0;
            return y->aborted||!y->skipKnown?1:0;
        }
        y->held->insert(y->held->end(),pcm,pcm+n);
        bls_scale(&(*y->held)[y->held->size()-(size_t)n],n,y->volume);
        if(say_write(y,false))return 0;
        return y->aborted||y->failed||!y->skipKnown?1:0;
    }catch(...){y->failed=true;return 1;}
}

static void say_reached(void *user,int mark) {
    Say *y=(Say*)user;
    try{
        if(y->skip||y->aborted||y->failed||y->marksLate||!y->ids||mark<0||(size_t)mark>=y->ids->size())return;
        const int id=(*y->ids)[mark];
        if((*y->sent)[id])return;
        if(!say_write(y,true))return;            /* the audio before the bookmark, all of it, then its event */
        bookmark(y->site,(*y->marks)[id].name,*y->total);
        (*y->sent)[id]=1;
    }catch(...){}
}

/* What a row takes, and its rate for a sound.  "settings-all": a control -- the settings given to every voice as
 * though each were the BraiLab PC's, the rate taken from that voice's too, instead of asking the table. */
static bls_takes takes(const Row &r) {
    if(broken("settings-all")){bls_takes all={1,1,1};return all;}
    return r.takes;
}
static int rate_of(int row,int sound) {
    if(broken("settings-all"))
        for(size_t k=0;k<g_rows.size();k++)
            if(g_rows[k].takes.bright&&g_rows[k].available)return g_rows[k].rate[sound];
    return g_rows[row].rate[sound];
}

class Engine : public ISpTTSEngine, public ISpObjectWithToken {
    LONG refs; ISpObjectToken *token;
    int voice;                     /* the token's row of the table */
    int sound; DWORD voiceRate;    /* the sound this object speaks with, read once, and the rate that sound is at */
public:
    Engine():refs(1),token(0),voice(-1),sound(0),voiceRate(0){InterlockedIncrement(&g_objects);}
    ~Engine(){if(token)token->Release();InterlockedDecrement(&g_objects);}
    STDMETHODIMP QueryInterface(REFIID i,void **p){
        if(!p)return E_POINTER; *p=0;
        if(i==IID_IUnknown||i==IID_ISpTTSEngine)*p=(ISpTTSEngine*)this;
        else if(i==IID_ISpObjectWithToken)*p=(ISpObjectWithToken*)this;
        else return E_NOINTERFACE; AddRef(); return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef(){return InterlockedIncrement(&refs);}
    STDMETHODIMP_(ULONG) Release(){ULONG n=InterlockedDecrement(&refs);if(!n)delete this;return n;}
    STDMETHODIMP SetObjectToken(ISpObjectToken *t){
        if(!t)return E_INVALIDARG;if(token)return E_UNEXPECTED;
        try{
            /* The token's voice must be one this installation can make: a token whose voice is not there (the
             * reconstruction's, left behind where its plug-in was taken away) is refused with the reason in the
             * log, rather than taken and then silent.  What the calling program does about a refusal is its own
             * affair. */
            std::string id=utf8(token_string(t,L"VoiceId"));
            if(!voices_ready())return HRESULT_FROM_WIN32(ERROR_MOD_NOT_FOUND);
            int i=-1;
            for(size_t k=0;k<g_rows.size();k++)if(g_rows[k].id==id){i=(int)k;break;}
            if(i<0||!g_rows[i].available||g_rows[i].rate[0]<=0){
                logline(L"%hs: %hs",id.c_str(),i<0?"no such voice in this build":g_rows[i].why.c_str());
                return HRESULT_FROM_WIN32(ERROR_FILE_NOT_FOUND);
            }
            /* The sound, here and nowhere else: this object declares its rate and speaks at it for as long as it
             * lives, so a change in the settings program between GetOutputFormat and Speak, or between two
             * requests, can put no audio at a rate SAPI was not told of.  It is heard when a program next
             * chooses the voice (a new object). */
            bls_options o; options_now(&o);
            int snd=takes(g_rows[i]).bright?o.sound:0;
            if(rate_of(i,snd)<=0)snd=0;
            voice=i; sound=snd; voiceRate=(DWORD)rate_of(i,snd);
            logline(L"voice chosen: %hs sound=%d rate=%lu",id.c_str(),sound,(unsigned long)voiceRate);
        }catch(...){return E_FAIL;}
        token=t;t->AddRef();return S_OK;}
    STDMETHODIMP GetObjectToken(ISpObjectToken **t){if(!t)return E_POINTER;*t=token;if(token)token->AddRef();return token?S_OK:S_FALSE;}
    STDMETHODIMP GetOutputFormat(const GUID*,const WAVEFORMATEX *want,GUID *id,WAVEFORMATEX **wf){
        if(!id||!wf)return E_POINTER;
        if(!token)return E_UNEXPECTED;
        *id=BraiLabWaveFormatEx;
        WAVEFORMATEX f={WAVE_FORMAT_PCM,1,voiceRate,voiceRate*2,2,16,0};
#ifdef BRAILAB_SAPI_DEV
        logline(L"format: asked for %lu Hz, declared %lu Hz",want?(unsigned long)want->nSamplesPerSec:0ul,
                (unsigned long)voiceRate);
#else
        (void)want;
#endif
        *wf=(WAVEFORMATEX*)CoTaskMemAlloc(sizeof f);if(!*wf)return E_OUTOFMEMORY;**wf=f;return S_OK;
    }
    STDMETHODIMP Speak(DWORD,REFGUID,const WAVEFORMATEX *wfx,const SPVTEXTFRAG *frags,ISpTTSEngineSite *site){
        /* A COM method must never let an exception out: SAPI has no handler for one and the client application
         * dies of it. */
        try {
            if(!token||!site)return E_UNEXPECTED;
            int snd=sound; DWORD rate=voiceRate;         /* this object's, from SetObjectToken */
            if(broken("sound-live")){                    /* a control: the sound as the files have it now */
                bls_options o; options_now(&o);
                snd=takes(g_rows[voice]).bright?o.sound:0; rate=(DWORD)rate_of(voice,snd);
            }
            /* SAPI hands back the format GetOutputFormat declared.  Anything else is refused: the object has one
             * rate, and audio written at a rate SAPI was not told of would play at the wrong speed. */
            if(wfx&&(wfx->wFormatTag!=WAVE_FORMAT_PCM||wfx->nSamplesPerSec!=rate||wfx->nChannels!=1
                     ||wfx->wBitsPerSample!=16)){
                logline(L"speak: SAPI asked for %lu Hz, %u channels, %u bits; this voice speaks %lu Hz mono 16-bit",
                        (unsigned long)wfx->nSamplesPerSec,(unsigned)wfx->nChannels,(unsigned)wfx->wBitsPerSample,
                        (unsigned long)rate);
                return E_INVALIDARG;
            }
            return speakInner(frags,site,rate,snd);
        } catch(...) {
            return E_FAIL;
        }
    }
    HRESULT speakInner(const SPVTEXTFRAG *frags,ISpTTSEngineSite *site,DWORD outRate,int snd){
        /* Timing for the diagnostic log: SAPI's call to our first audio, and to the end -- what the engine adds,
         * apart from the playback buffering of the program that asked. */
        LARGE_INTEGER qpf,qt0,qfirst; QueryPerformanceFrequency(&qpf); QueryPerformanceCounter(&qt0); qfirst.QuadPart=0;
        g_writesShown=0;
#ifdef BRAILAB_SAPI_DEV
        char brk[24]={0}; GetEnvironmentVariableA("BRAILAB_SAPI_TEST_BREAK",brk,sizeof brk);
#else
        const char brk[1]={0};
#endif
        /* Bookmarks are the pacing contract, not decoration: NVDA's SAPI driver interleaves <Bookmark Mark="N"/>
         * with the text and waits for the TTS_BOOKMARK events to advance -- an engine that stays silent about
         * them is an engine whose indexes never arrive.
         *
         * A segment: what one utterance says.  SAPI's fragments are joined (JAWS's word after word) for as long
         * as they ask for the same rate, volume and pitch -- the voice then makes the sentence's intonation, as it
         * does for any text.  Where a fragment asks for another (a <rate>, <volume> or <pitch> inside the text;
         * the pitch NVDA raises for a capital) a new utterance begins, the only way a voice changes them.  A
         * <spell> fragment is a segment of its own, read a character at a time.  A <silence msec=N/>
         * (SPVA_Silence) is one too, with no text: N ms of silence written where it stands. */
        struct Seg { std::wstring text; bool spell; long rateAdj; int vol; long middle; std::vector<Mark> marks;
                     DWORD silence; };
        std::vector<Seg> segs;
        const bool flat=!strcmp(brk,"markup");      /* a control: no fragment's rate, volume or pitch is looked at,
                                                       nor the program's volume */
        {
            Seg cur; cur.spell=false; cur.rateAdj=0; cur.vol=100; cur.middle=frags?frags->State.PitchAdj.MiddleAdj:0;
            cur.silence=0;
            const long first=cur.middle;
            for(const SPVTEXTFRAG *f=frags;f;f=f->pNext){
                if(f->State.eAction==SPVA_Bookmark){
                    if(f->pTextStart&&f->ulTextLen){
                        Mark m; m.name.assign(f->pTextStart,f->ulTextLen);
                        m.chars=cur.text.size(); cur.marks.push_back(m);
                    }
                    continue;
                }
                if(f->State.eAction==SPVA_Silence&&strcmp(brk,"silence")){   /* "silence": a control, dropped */
                    if(!cur.text.empty()||!cur.marks.empty()){segs.push_back(cur);cur.text.clear();cur.marks.clear();}
                    Seg q=cur; q.silence=f->State.SilenceMSecs;
                    if(q.silence)segs.push_back(q);
                    continue;
                }
                switch(f->State.eAction){
                case SPVA_Speak: case SPVA_SpellOut: case SPVA_Pronounce: break;
                default: continue;
                }
                if(!f->pTextStart||!f->ulTextLen)continue;
                long r=f->State.RateAdj; r=r<-10?-10:r>10?10:r;
                int vol=f->State.Volume>100?100:(int)f->State.Volume;
                long mid=f->State.PitchAdj.MiddleAdj;
                if(flat){r=0;vol=100;mid=first;}
                const bool spell=f->State.eAction==SPVA_SpellOut&&strcmp(brk,"spell");   /* "spell": a control */
                if(!cur.text.empty()&&(spell||cur.spell||r!=cur.rateAdj||vol!=cur.vol||mid!=cur.middle)){
                    segs.push_back(cur);
                    cur.text.clear(); cur.marks.clear();
                }
                if(cur.text.empty()){cur.spell=spell;cur.rateAdj=r;cur.vol=vol;cur.middle=mid;}
                else if(!iswspace(cur.text.back())&&!iswspace(f->pTextStart[0]))
                    cur.text.push_back(L' ');
                cur.text.append(f->pTextStart,f->ulTextLen);
            }
            if(!cur.text.empty()||!cur.marks.empty())segs.push_back(cur);
        }
        size_t nchars=0,nmarks=0;
        for(size_t i=0;i<segs.size();i++){nchars+=segs[i].text.size();nmarks+=segs[i].marks.size();}
        if(segs.empty())return S_OK;
        /* The program's own rate and volume (ISpVoice::SetRate, SetVolume) come from the site, and a fragment's
         * markup combines with them: the rate adds, the volume is a share of the program's.  Volume is the
         * engine's to apply -- SAPI hands the samples on as they are (measured on the sibling: SetVolume 30 left
         * its samples as they were, where Microsoft's own voice came out at an eighth). */
        long sapiRate=0; if(FAILED(site->GetRate(&sapiRate)))sapiRate=0;
        USHORT sapiVolume=100; if(FAILED(site->GetVolume(&sapiVolume))||sapiVolume>100)sapiVolume=100;
        if(flat)sapiVolume=100;
        /* Furcsa and intonation as they are now: read once a request, so every utterance of it has the same. */
        bls_options opts; options_now(&opts);
        int idx=voice;
#ifdef BRAILAB_SAPI_DEV
        if(!strcmp(brk,"voice")){                    /* a control: the plain row and its furcsa row swapped */
            const Row &v=g_rows[idx];
            for(int k=0;k<(int)g_rows.size();k++){
                const Row &o=g_rows[k];
                if(k!=idx&&o.engine==v.engine&&o.bright==v.bright&&o.furcsa!=v.furcsa&&o.available){idx=k;break;}
            }
        }
#endif
        /* ... and of them what this voice takes: the rest stay the table's defaults, in the voice and in the log */
        const bls_takes tk=takes(g_rows[idx]);
        if(!tk.furcsa)opts.furcsa=0;
        if(!tk.intonation)opts.intonation=1;
        /* One utterance at a time, whichever engine object asks.  A request that is told to stop while it waits
         * its turn ends there. */
        struct Turn {
            bool mine;
            Turn(ISpTTSEngineSite *s):mine(false){
                while(!TryEnterCriticalSection(&g_speak)){
                    if(s->GetActions()&SPVES_ABORT)return;
                    Sleep(2);
                }
                mine=true;
            }
            ~Turn(){if(mine)LeaveCriticalSection(&g_speak);}
        } turn(site);
        if(!turn.mine)return S_OK;
        bool ok=true, aborted=false, ended=false;
        unsigned long long total=0;
        /* Where sentences begin, for a skip request: at each segment's first word and after a full stop, a question
         * mark or an exclamation mark that white space (or the end) follows; a spelled segment is one. */
        struct Pos { size_t seg, chr; };
        std::vector<Pos> sentences;
        for(size_t i=0;i<segs.size();i++){
            const std::wstring &t=segs[i].text;
            if(t.empty())continue;
            if(segs[i].spell){Pos p={i,0};sentences.push_back(p);continue;}
            std::vector<size_t> at; sentence_starts(t,at);
            for(size_t k=0;k<at.size();k++){Pos p={i,at[k]};sentences.push_back(p);}
        }
        const bool marksLast=!strcmp(brk,"marks-end");   /* a control: every bookmark after all the audio */
        const int how=!strcmp(brk,"partial-write")?WRITE_ONCE:!strcmp(brk,"write-count")?WRITE_COUNT_FROM_0:WRITE_WHOLE;
        size_t si=0,startChr=0;
        while(ok&&!aborted&&!ended&&si<segs.size()){
            Seg &g=segs[si];
            const size_t from=startChr; startChr=0;
            std::vector<char> sent(g.marks.size(),0);
            /* A bookmark's event goes to SAPI before the audio that follows it: here, at a segment's start (the
             * bytes written so far), inside it where the table says speech has reached it, and at its end below.
             * A program that takes a bookmark when its event comes (NVDA from 2025.1) is then told of it when the
             * audio before it has been written, not after the whole request. */
            if(!marksLast)
                for(size_t i=0;i<g.marks.size();i++)
                    if(g.marks[i].chars==from){bookmark(site,g.marks[i].name,total);sent[i]=1;}
            if(g.silence){
                /* a <silence>: zeros at the output rate, a slice a Write so a stop ends it between two */
                unsigned long long left=(unsigned long long)outRate*g.silence/1000*2;
                std::vector<BYTE> zero((size_t)(outRate*SLICE_MS/1000)*2,0);
                while(left&&!aborted&&ok){
                    if((site->GetActions()&SPVES_ABORT)&&strcmp(brk,"silence-noabort")){aborted=true;break;}
                    ULONG n=(ULONG)(left<zero.size()?left:zero.size());   /* "silence-noabort": a control */
                    if(!qfirst.QuadPart)QueryPerformanceCounter(&qfirst);
                    int w=write_all(site,zero.data(),n,total,how);
                    if(w!=WROTE){if(w==WRITE_ABORTED)aborted=true;else ok=false;break;}
                    left-=n;
                }
                si++;continue;
            }
            if(g.text.empty()){si++;continue;}
            /* SAPI's scales onto the table's (bls_native.c): SAPI's zero rate and pitch are the voices' own
             * defaults, and its volume is a share of what the voice then makes. */
            blv_settings s;
            long r=sapiRate+g.rateAdj;
            bls_settings(&g_api,r,g.middle,&tk,&opts,snd,&s);
            const int volume=bls_sapi_volume((int)sapiVolume,g.vol);
#ifdef BRAILAB_SAPI_DEV
            if(!strcmp(brk,"map"))s.rate=s.rate<=50?s.rate+5:s.rate-5;       /* a control: the rate a step off */
#endif
            /* What the voice is given, piece by piece: the segment's text (from the sentence a skip landed on) as
             * ONE piece, the bookmarks inside it handed to the table as marks; or for a spelled segment each
             * character as a piece of its own -- a lone character, as NVDA's character navigation sends one, so
             * the voice names it its own way.  "marks-split": a control, a piece per bookmark, which chops the
             * sentence's intonation at every word JAWS marks. */
            struct Piece { size_t at; std::wstring text; };
            std::vector<Piece> pieces;
            const bool split=!strcmp(brk,"marks-split");
            if(g.spell){
                std::vector<std::wstring> units; spell_units(g.text,units);
                for(size_t i=0;i<units.size();i++){Piece p; p.at=from; p.text=units[i]; pieces.push_back(p);}
            }else if(split){
                size_t a=from;
                for(size_t i=0;i<g.marks.size();i++)
                    if(g.marks[i].chars>a&&g.marks[i].chars<g.text.size()){
                        Piece p; p.at=a; p.text=g.text.substr(a,g.marks[i].chars-a); pieces.push_back(p); a=g.marks[i].chars;
                    }
                Piece p; p.at=a; p.text=g.text.substr(a); pieces.push_back(p);
            }else{
                Piece p; p.at=from; p.text=g.text.substr(from); pieces.push_back(p);
            }
            /* "marks-late": a control, a bookmark inside a segment after the segment's audio.  A spelled segment
             * is several texts: its bookmarks follow its audio. */
            const bool placed=!g.spell&&!marksLast&&!split&&strcmp(brk,"marks-late");
            bool skipped=false;
            for(size_t pi=0;pi<pieces.size()&&ok&&!aborted&&!ended&&!skipped;pi++){
                const Piece &p=pieces[pi];
                std::string u=utf8(p.text);
                /* the bookmarks inside this piece: byte offsets into its UTF-8, in rising order (SAPI's order).  One
                 * at the piece's very end is not the table's but ours, after the say: with no mark inside, the
                 * table hands its samples on as they are made (with one it makes the whole utterance first, to
                 * know its length), and a request that only ends in a bookmark -- NVDA's -- keeps that. */
                std::vector<int> um, ids;
                /* ... and white space says nothing: a bookmark with only white space before it in the piece is one
                 * before its audio (sent here), one with only white space after it is one at its end */
                size_t lead=0; while(lead<p.text.size()&&iswspace(p.text[lead]))lead++;
                size_t trail=p.text.size(); while(trail>lead&&iswspace(p.text[trail-1]))trail--;
                const size_t inside=strcmp(brk,"marks-all")?p.at+trail:(size_t)-1;   /* "marks-all": a control, the
                                                                 ones at the end handed to the table as well */
                if(placed)
                    for(size_t i=0;i<g.marks.size();i++){
                        if(!sent[i]&&g.marks[i].chars>p.at&&g.marks[i].chars<=p.at+lead){
                            bookmark(site,g.marks[i].name,total);sent[i]=1;
                        }
                        if(!sent[i]&&g.marks[i].chars>p.at+lead&&g.marks[i].chars<inside){
                            um.push_back((int)utf8(p.text.substr(0,g.marks[i].chars-p.at)).size());
                            ids.push_back((int)i);
                        }
                    }
                Say y; memset(&y,0,sizeof y);
                y.site=site; y.total=&total; y.slice=outRate*SLICE_MS/1000; y.first=&qfirst;
                y.volume=volume;
                y.noSkip=!strcmp(brk,"skip");               /* "skip": a control, the request never looked at */
                y.how=how;
                y.marks=&g.marks; y.ids=&ids; y.sent=&sent;
                std::vector<int16_t> held; y.held=&held;
                int said=um.empty()?g_api.say(g_bank,idx,&s,u.c_str(),say_sink,&y)
                                   :g_api.say_marked(g_bank,idx,&s,u.c_str(),um.data(),(int)um.size(),say_sink,say_reached,&y);
                if(!y.aborted&&!y.failed&&!y.skip)say_write(&y,true);    /* the last, short of a slice */
                if(y.aborted){aborted=true;break;}
                if(y.failed){ok=false;break;}
                if(y.skip){
                    /* As many sentences are skipped as the text has; if that is what was asked, speech goes on
                     * from there, else the request ends (SAPI 5.4, TTS Engine Vendor Porting Guide). */
                    long did=0; size_t cur=0;
                    const bool known=y.skipKnown&&!sentences.empty();
                    if(known){
                        size_t chr=p.at;
                        if(!g.spell&&y.whole)chr+=(size_t)((double)y.heard/(double)y.whole*(double)p.text.size());
                        for(size_t k=0;k<sentences.size();k++)
                            if(sentences[k].seg<si||(sentences[k].seg==si&&sentences[k].chr<=chr))cur=k;
                        const long back=(long)cur,ahead=(long)(sentences.size()-1-cur);
                        did=y.skipWanted<-back?-back:y.skipWanted>ahead?ahead:y.skipWanted;
                    }
                    site->CompleteSkip(did);
                    if(!known||did!=y.skipWanted)ended=true;
                    else{si=sentences[cur+did].seg;startChr=sentences[cur+did].chr;skipped=true;}
                    break;
                }
                if(said<0)                       /* the voice said nothing of it: the request goes on without */
                    logline(L"a text of %u bytes was not said (%d)",(unsigned)u.size(),said);
                if(split&&!marksLast)            /* the control's bookmark between two pieces */
                    for(size_t i=0;i<g.marks.size();i++)
                        if(!sent[i]&&g.marks[i].chars==p.at+p.text.size()&&pi+1<pieces.size()){bookmark(site,g.marks[i].name,total);sent[i]=1;}
            }
            if(!ok||aborted||ended)break;
            if(skipped)continue;
            if(!marksLast)
                /* what is left: the bookmarks at the segment's end, a spelled segment's, and any the table did not
                 * report (a text with nothing to say reports them all itself) -- after the segment's audio, in
                 * SAPI's order */
                for(size_t i=0;i<g.marks.size();i++)
                    if(g.marks[i].chars>from&&!sent[i]){bookmark(site,g.marks[i].name,total);sent[i]=1;}
            si++;
        }
#ifdef BRAILAB_SAPI_DEV
        if(aborted&&!strcmp(brk,"marks-abort"))      /* a control: the bookmarks of what was never said, sent anyway */
            for(size_t i=0;i<segs.size();i++)
                for(size_t k=0;k<segs[i].marks.size();k++)bookmark(site,segs[i].marks[k].name,total);
#endif
        if(ok&&!aborted&&!ended){
            if(marksLast)
                for(size_t i=0;i<segs.size();i++)
                    for(size_t k=0;k<segs[i].marks.size();k++)bookmark(site,segs[i].marks[k].name,total);
            /* And the tail: the voices end with the last sound, and a program that stops the device the moment
             * Speak returns (Balabolka) cuts it; SAPI's own playback path eats the tail of a stream that ends
             * flush with its data.  50 ms of silence makes what is lost silent. */
            if(total){
                std::vector<BYTE> pad((size_t)(outRate*PAD_MS/1000)*2,0);
                unsigned long long padded=total;
                write_all(site,pad.data(),(ULONG)pad.size(),padded,how);
            }
        }
        LARGE_INTEGER qend; QueryPerformanceCounter(&qend);
        unsigned firstMs=qfirst.QuadPart?(unsigned)((qfirst.QuadPart-qt0.QuadPart)*1000/qpf.QuadPart):0;
        unsigned endMs=(unsigned)((qend.QuadPart-qt0.QuadPart)*1000/qpf.QuadPart);
        logline(L"speak done: voice=%hs rate=%lu furcsa=%d sound=%d intonation=%d chars=%u marks=%u bytes-written=%u ok=%d aborted=%d first-audio=%ums end=%ums",
                g_rows[idx].id.c_str(),(unsigned long)outRate,opts.furcsa,snd,opts.intonation,
                (unsigned)nchars,(unsigned)nmarks,(unsigned)total,ok?1:0,aborted?1:0,firstMs,endMs);
        return aborted||ended||ok?S_OK:E_FAIL;
    }
};
class Factory:public IClassFactory{LONG refs;public:Factory():refs(1){InterlockedIncrement(&g_objects);} ~Factory(){InterlockedDecrement(&g_objects);} STDMETHODIMP QueryInterface(REFIID i,void**p){if(!p)return E_POINTER;*p=0;if(i==IID_IUnknown||i==IID_IClassFactory)*p=this;else return E_NOINTERFACE;AddRef();return S_OK;} STDMETHODIMP_(ULONG)AddRef(){return InterlockedIncrement(&refs);} STDMETHODIMP_(ULONG)Release(){ULONG n=InterlockedDecrement(&refs);if(!n)delete this;return n;} STDMETHODIMP CreateInstance(IUnknown*o,REFIID i,void**p){if(o)return CLASS_E_NOAGGREGATION;Engine*e=new Engine;HRESULT h=e->QueryInterface(i,p);e->Release();return h;} STDMETHODIMP LockServer(BOOL x){InterlockedExchangeAdd(&g_objects,x?1:-1);return S_OK;}};

/* The voices stay for the life of the process: a client that lets go of its last engine object and makes a new one
 * (System.Speech's SelectVoice does) must not pay for opening them again.  So nothing is torn down here, and so this
 * DLL never unloads while its voices are loaded (it holds the library; FreeLibrary is not for DllMain either). */
STDAPI DllCanUnloadNow(){
    if(g_objects)return S_FALSE;
    if(g_locksReady){CsLock lock(&g_open);if(g_bank||g_api.dll)return S_FALSE;}
    return S_OK;
}
STDAPI DllGetClassObject(REFCLSID c,REFIID i,void **p){if(c!=CLSID_BraiLab)return CLASS_E_CLASSNOTAVAILABLE;Factory*f=new Factory;HRESULT h=f->QueryInterface(i,p);f->Release();return h;}
static HRESULT reg(bool add){
    wchar_t cls[64];StringFromGUID2(CLSID_BraiLab,cls,64);std::wstring key=L"Software\\Classes\\CLSID\\"+std::wstring(cls);
    if(!add){RegDeleteTreeW(HKEY_LOCAL_MACHINE,key.c_str());return S_OK;}
    HKEY h,k; if(RegCreateKeyExW(HKEY_LOCAL_MACHINE,key.c_str(),0,0,0,KEY_WRITE,0,&h,0))return SELFREG_E_CLASS;
#ifdef BRAILAB_SAPI_DEV
    const wchar_t name[]=L"BraiLab SAPI speech engine (development)";
#else
    const wchar_t name[]=L"BraiLab SAPI speech engine";
#endif
    RegSetValueExW(h,0,0,REG_SZ,(BYTE*)name,sizeof(name));
    wchar_t self[MAX_PATH];GetModuleFileNameW(g_module,self,MAX_PATH);
    std::wstring sub=key+L"\\InprocServer32",path=self;RegCloseKey(h);
    if(RegCreateKeyExW(HKEY_LOCAL_MACHINE,sub.c_str(),0,0,0,KEY_WRITE,0,&k,0))return SELFREG_E_CLASS;
    RegSetValueExW(k,0,0,REG_SZ,(BYTE*)path.c_str(),(DWORD)((path.size()+1)*2));const wchar_t both[]=L"Both";RegSetValueExW(k,L"ThreadingModel",0,REG_SZ,(BYTE*)both,sizeof(both));RegCloseKey(k);return S_OK;
}
STDAPI DllRegisterServer(){return reg(true);} STDAPI DllUnregisterServer(){return reg(false);}
BOOL WINAPI DllMain(HINSTANCE h,DWORD why,LPVOID){
    if(why==DLL_PROCESS_ATTACH){g_module=h;DisableThreadLibraryCalls(h);
        if(!g_locksReady){InitializeCriticalSection(&g_open);InitializeCriticalSection(&g_speak);g_locksReady=true;}}
    return TRUE;
}
