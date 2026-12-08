# src/platforms/sapi -- the BraiLab voices as a SAPI 5 engine

Windows SAPI 5 voices, 32- and 64-bit, for any screen reader or program that speaks through SAPI (JAWS, NVDA's SAPI 5
driver, Balabolka, .NET programs through System.Speech). The voices run inside the program that speaks, in native
code: no Python and no helper process. This is a first build. It has not been released and nobody has listened to it
through a screen reader yet.

It is a fork of the SSI-263 project's SAPI engine (`ssi263-speech`, `sapi/`), and carries that engine's fixes to the
SAPI contract; `brailab_sapi.cpp` lists them at its top and `test/test_sapi_requests.py` holds each.

## The voices

Two voices, the plain voices of the native voice table (`src/voices/csrc/brailab_voices.h`, in `talkhun.dll`). The
list comes from the table at run time, and this folder keeps no copy of the names. A token is registered for each
plain voice the installed files can make, and for no other.

| Voice id | Name | Rate | There when |
| --- | --- | --- | --- |
| `brailab:pc` | BraiLab PC (PCF8200 emulation) | 10,000 Hz, or 48,000 Hz with the bright sound | always |
| `brailab:tts` | BraiLab (software reconstruction) | the plug-in's (10,000 Hz) | the stage was built with its plug-in |

The table's furcsa and bright rows are not voices here. They are settings of the BraiLab PC voice (below), and a
voice with a setting speaks the samples of the row that carries it. Which row is a plain voice, and which settings
a voice takes, is asked of the table (`blv_plain`, `blv_takes_furcsa`, `blv_takes_bright`, `blv_takes_intonation`).

Every voice is Hungarian (language `40E`), Male, Adult; the vendor is "BraiLab". A
token's name is the English one, with the Hungarian one under `40E`, which SAPI shows on a Hungarian Windows.

The engine declares the voice's rate to SAPI as a plain `WAVEFORMATEX` and has no resampler. 10,000 Hz is not
one of SAPI's named formats; `test/measure_sapi_format.py` measures what Windows does with it (see below).

## The settings

The settings dialog (`settings.ps1`; a Start menu entry, "BraiLab SAPI settings") keeps what a SAPI request cannot
carry. All three belong to the BraiLab PC voice. The reconstruction takes none of them.

| Setting | Name in the files | Values | Default | A change is heard |
| --- | --- | --- | --- | --- |
| Furcsa (weird voice) | `Furcsa` | 0, 1 | 0 | in the next thing spoken |
| Sound | `Sound` | 0 original (10 kHz), 1 bright (48 kHz), 2 bright with mirror images (48 kHz, experimental) | 0 | when a program next chooses the voice |
| Intonation | `Intonation` | 0, 1 | 1 | in the next thing spoken |
| Write a diagnostic log | `Diagnostics` | 0, 1 | 0 | at once |

- They are kept in two files, flat TOML in UTF-8 (`Name = number` a line, `#` begins a comment), and nowhere else.
  Nothing of them is in the registry: the engine and the dialog neither read nor write it for settings.

  | File | Whose | Who speaks with it |
  | --- | --- | --- |
  | `%APPDATA%\BraiLab SAPI\settings.toml` | this user's | this user |
  | `%ProgramData%\BraiLab SAPI\settings.toml` | the machine's | any account that chose nothing, above all the Windows sign-in screen, which speaks as SYSTEM and has no user file |

- The engine looks each value up on its own: the user's file, then the machine's, then the default. In a file the
  last line that names the value counts.
- A value that is not there is its default. A quoted word where a number belongs, a number outside the list and a
  line that cannot be read are passed over, and the next source is asked. So a missing file, an empty one and a
  damaged one all speak as the table's defaults do, and one bad line takes no other setting with it.
- The dialog writes each changed value to both files, so the sign-in screen speaks as its owner last chose. It
  writes that one line and leaves every other line of a file as it is, byte for byte: comments, values it does
  not know, lines it cannot read. A value a user only inherits from the machine's file is shown, and is not
  written into the user's file.
- If one of the two files cannot be written, the other still is, and the dialog's status line says which and what
  that means. A message box says the same once for each file while the dialog is open, because a screen reader is
  not told when a status line changes. The installer makes the machine's folder and lets every user write to it; a stage registered by hand
  has no such folder until the dialog makes it.
- The files are looked at on every lookup (size and time of writing) and read again only when one has changed.
- The dialog writes a new file beside the old one (`settings.toml.tmp`) and swaps it in. For a moment of that swap
  there is no `settings.toml` (measured: about a tenth of a millisecond, whichever way Windows PowerShell is asked
  to swap). The engine takes a missing file beside a fresh `.tmp` for a swap under way and looks again, so a
  request or a new engine object that falls in that moment does not speak the defaults.
- Uninstalling keeps both files.
- The sound decides the sample rate, and SAPI is told an engine object's format once. So the engine reads the sound
  once per engine object, when SAPI gives the object its voice, and that object declares and speaks that sound for
  as long as it lives. A change in the dialog between `GetOutputFormat` and `Speak`, or between two requests, cannot
  put audio at a rate SAPI was not told of. The dialog says that a change of sound needs the voice chosen again.
- Furcsa and intonation are read when each request begins.
- The dialog is in English and in Hungarian (`settings.hu.txt`), by the language Windows shows its own texts in;
  `-Language en` or `-Language hu` chooses one. Each control has a name, a description and an access key.
- An account that has set nothing speaks with the machine's file, and with the defaults where that has nothing.

## What a request becomes

- SAPI's rate (-10..10, the program's plus a `<rate>`) and pitch (a `<pitch>`'s middle, -10..10) go onto the
  table's 0-100 sliders in `bls_native.c`: rate 0 is 50 and pitch 0 is 50, the table's own defaults.
- SAPI's volume (the program's times a `<volume>`'s share) is a plain share of the voice's own loudness, applied to
  the samples the table made: 100 leaves them untouched, 50 is half, 0 is silence.
- Fragments that ask for the same rate, pitch and volume are one utterance; a change begins another.
- `<spell>` is each character as an utterance of its own; `<silence>` is that much silence.
- A skip moves by sentences and speech goes on from there. The place is an estimate.
- A bookmark's event is sent before the audio that follows it. Bookmarks inside a text go to the table as marks
  (`blv_say_marked`), so the text stays one utterance; with marks inside, the table makes the whole utterance before
  its first sample, which delays the first audio (about 0.1 s for a 5 s sentence on the emulated voices). A request
  that only ends in a bookmark, as NVDA's do, is not delayed.
- Audio is written in slices of 40 ms, each until SAPI has taken all of it. A request ends with 50 ms of silence.

## Files

| File | What it is |
| --- | --- |
| `brailab_sapi.cpp`, `.def` | The engine DLL (x86, x64; MSVC `/MT`): the COM class, SAPI's fragments and bookmarks, the voices in-process. |
| `bls_native.c`, `.h` | Loads `talkhun.dll`, opens the one bank of voices from an installation's files, maps SAPI's rate, pitch and volume onto the voice table, and reads the two settings files. Shared by the DLL and the harness. |
| `sapi_harness.cpp` | A test and build tool, never installed: lists the voices a stage can make (the build writes `voices.txt` from it), calls `blv_say` directly (the tests' reference), and drives the development DLL through `ISpTTSEngine` with nothing registered. |
| `build.ps1` | Builds the stage. |
| `register.ps1` | The COM class and one token per voice in `voices.txt`, in both registry views (run elevated). Unregistering takes off every token with the engine's prefix. |
| `settings.ps1`, `settings.hu.txt` | The settings dialog and its Hungarian texts. |
| `settings_launcher.c` | Opens the dialog without a console window (`brailab_settings.exe`). |
| `installer.iss` | The Inno Setup script. |
| `licenses/DISTRIBUTION.txt` | What the package says about the program it carries. |
| `test/` | The tests and checks below. |

## Building

The native voices first, then the stage (MSVC Build Tools and the Windows SDK; Python for the repository's tools):

```
python src\talkhun_emu\csrc\build_native.py
powershell -ExecutionPolicy Bypass -File src\platforms\sapi\build.ps1
python src\platforms\sapi\test\check_stage.py build\sapi
```

The stage is `build\sapi` (ignored by Git): `x86\` and `x64\` with `brailab_sapi.dll` and `talkhun.dll`,
`data\TALKHUN0.COM`, `licenses\`, `voices.txt`, `register.ps1`, and the settings dialog (`settings.ps1`,
`settings.hu.txt`, `settings.cmd`, `brailab_settings.exe`, `brailab_settings_x86.exe`). `sapi_harness.exe` goes to
`build\sapi-tools\<arch>`.
The build stops when a DLL imports anything but the system's own libraries, when `talkhun.dll` is older than its
sources, and when `TALKHUN0.COM` is not the file `NOTICE.md` describes.

`TALKHUN0.COM` is not ours: it is the BraiLab authors' program, carried unmodified. `NOTICE.md` at the repository
root says what its authors agreed to.

### With a plug-in

The reconstruction voice comes from an optional binary plug-in. It is not built from this repository and a plain
build does not contain it. A build is given plug-in folders the way `build_android.sh` is (`tools\plugins.py` says
what a folder may name):

```
powershell -ExecutionPolicy Bypass -File src\platforms\sapi\build.ps1 -Plugin <folder> [<folder>...]
python src\platforms\sapi\test\check_stage.py build\sapi --plugin tts
```

Each plug-in's Windows library goes beside the engine DLL of its width with its data files, and its notice among the
licences. `check_stage.py` without `--plugin` fails on a stage that carries any of that.

Only a library shipped beside the engine is handled. A plug-in with sources of its own (voices compiled into the
table) would need `talkhun.dll` built with them, and `build.ps1` stops on one.

### The installer

```
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" src\platforms\sapi\installer.iss
```

It writes `build\sapi\out\brailab-sapi-<version>-setup.exe` (`/DAppVer=x.y.z` names the version). It refuses the
development stage.

## Registering for development

`build.ps1 -Dev` builds the development engine into `build\sapi-dev`: its own COM class, its own token names
("... (development)") and its own settings folder ("BraiLab SAPI (development)"), and the tests' hooks. The tests need no registration at all:

```
powershell -ExecutionPolicy Bypass -File src\platforms\sapi\build.ps1 -Dev
python -m pytest src\platforms\sapi\test
powershell -ExecutionPolicy Bypass -File src\platforms\sapi\test\test_unregister.ps1
powershell -ExecutionPolicy Bypass -File src\platforms\sapi\test\test_settings_save.ps1
```

No test reads or writes anybody's settings. The development engine and the development stage's dialog take
their two settings files from `BRAILAB_SAPI_SETTINGS_USER` and `BRAILAB_SAPI_SETTINGS_MACHINE` (full paths); every
test run names two of its own in a temporary folder. The dialog's window is never shown by a test:
`settings.ps1 -Check` builds the controls, prints what they show and exits.

To put a stage's voices into SAPI by hand, from an elevated PowerShell:

```
powershell -ExecutionPolicy Bypass -File build\sapi\register.ps1 -Register
powershell -ExecutionPolicy Bypass -File build\sapi\register.ps1 -Unregister
```

The development stage takes `-Dev` with both, and is registered only by `test\measure_sapi_format.py`, which takes
the registration away again and shows that the registry is as it was.

## The tests

| File | What it holds |
| --- | --- |
| `test/test_sapi_engine.py` | Plain text through the engine is the voice table's samples byte for byte, on every voice the stage offers and both widths; SAPI's scales are the table's; a stop; a voice that is not there. Two controls. |
| `test/test_sapi_settings.py` | The settings through the engine, both widths: no file, empty files, files that are no text and damaged values are the defaults; furcsa, bright, both, the mirror images and intonation off are the table's samples for them; the user's file before the machine's, the machine's alone, a bad value falling through; a request and a new engine object in the moment a file is swapped; the sound stays the engine object's when it is changed between `GetOutputFormat` and `Speak`. Eight controls. |
| `test/test_sapi_plugin.py` | A voice that takes no setting: the settings do not reach it or change the rate it declares. With the real plug-in where the stage has it; otherwise with a stand-in (`test/tts_stand_in.c`, tones) beside a copy of the engine. One control. |
| `test/test_check_stage.py` | `check_stage.py` on copies of the stage: a form listed as a voice, or a missing file of the dialog, is wrong. |
| `test/test_settings_app.py` | The dialog without its window: what it shows, in both languages; every Tab stop named; what it saves, the engine speaks; a save changes its own line in both files and no other byte; the dialog shows what the engine speaks for the same two files; a file that cannot be written; where the files are. |
| `test/test_no_registry.py` | The settings are nowhere in the registry: nothing under `Software\BraiLab SAPI` appears or changes when the dialog saves and the engine speaks, and neither source reads it. |
| `test/test_settings_texts.py` | The dialog's texts: each access key its own in each language, the same keys and placeholders in both. |
| `test/test_settings_save.ps1` | The dialog's own reading and writing of the two files, on files of its own. Six controls. |
| `test/test_scripts.py` | Runs the two PowerShell tests and their controls from pytest. |
| `test/test_sapi_requests.py` | What SAPI asks beyond plain text: partial and refused writes, a site that never reports what it took, rate, pitch and volume markup, `<spell>`, `<silence>`, skip, and when bookmarks arrive. Twelve controls, each of which must fail its checks. |
| `test/test_unregister.ps1` | Unregistering takes off every DLL that was registered, on 64- and 32-bit Windows, and every token with the engine's prefix. Two controls. |
| `test/check_stage.py` | What a stage carries, that it lists no furcsa or bright form as a voice, and that a plain one carries no plug-in. |
| `test/test_sapi.ps1` | Through SAPI itself and through System.Speech, into wave files, for registered voices. |
| `test/measure_sapi_format.py` | Registers the development build, runs `test_sapi.ps1` from 64- and 32-bit PowerShell, unregisters, and reads the files (elevated; needs numpy and scipy). |

## What was measured (2026-12-07, Windows 11)

- SAPI (`sapi.dll`) and System.Speech both accept the 10,000 Hz and 48,000 Hz formats, 64- and 32-bit. A wave file
  asked for at the engine's own rate holds the engine's samples byte for byte.
- Into a 22,050 Hz file each layer converts. For a 10 kHz voice, SAPI's file has -48 dB of its energy above 5 kHz,
  where a band-limited conversion of the same samples has -54 dB and straight-line interpolation -42 dB; above
  6 kHz SAPI's images are at -62 dB and lower. System.Speech's converter is a little worse (-47 dB; -56 dB above
  6 kHz).
- With slices of 30 ms (661.5 samples at 22,050 Hz) a sentence of 97,240 samples came out of both converters as
  97,153 and did not line up with a conversion made in one piece. With 40 ms, a whole number of samples at every
  usual rate, it came out as 97,228 and lined up. The likely reason, not itself observed: each `Write` is converted
  on its own and the fraction of a sample at its end is dropped. That is why the slices are 40 ms.
- A registered token read back through SAPI gives the Hungarian name when asked by LCID `40E`, the English one for
  `409`.
- SAPI's default audio output object takes a 10,000 Hz format when it is set (nothing was played, so what a device
  then does is not measured).
- System.Speech's engine site takes a block and never reports how much it took. The engine allows for that
  (`write_all` in `brailab_sapi.cpp`).

## What is not there yet

- Nobody has listened: no run through JAWS, NVDA or Balabolka, and none on Windows 7.
- The settings dialog's window has never been shown: its controls were built and read by the tests, not seen or
  heard through a screen reader. The launcher was built and not run.
- The bright sound through SAPI itself. `test/measure_sapi_format.py` speaks each listed voice with no settings,
  so it measures the 10,000 Hz format only; 48,000 Hz was measured when bright was a voice of its own.
- The sign-in screen itself: that the machine's file is what SYSTEM speaks with is held by the tests on files of
  their own, not on a Windows sign-in screen, and the installer's grant on the machine's folder was compiled, not
  run.
- The dialog on Windows 7 (PowerShell 2.0), which its dialect is written for. It was run under Windows
  PowerShell 5.1 only, 64- and 32-bit.
- The installer in Hungarian.
- The message box for a file that could not be written: the tests hold what it would say and when, with nothing
  shown; the box itself was never shown.
- A change of rate or volume in the middle of a request (`SPVES_RATE`, `SPVES_VOLUME`) is not looked at; both are
  read when the request begins.
- A plug-in with sources of its own (see above).
- Bookmark events through `sapi.dll`'s own object were not observed from the program's side (PowerShell cannot
  receive them); through System.Speech they were.
- An update check, and a version number that follows the repository's releases (`installer.iss` says 0.1.0).
