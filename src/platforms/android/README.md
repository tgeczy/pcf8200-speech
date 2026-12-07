# BraiLab for Android

A system text-to-speech engine for Android (package `com.brailab.tts`, Android 8.0 and later) that speaks with the
BraiLab voices of this repository. Once it is chosen as the preferred engine in the system's text-to-speech
settings, TalkBack and every other app speak through it.

## The voices

The list comes from the native voice table at run time (`src/voices/csrc/brailab_voices.h`); the app keeps no copy
of it.

- **BraiLab PC (PCF8200 emulation)**: always there. The BraiLab PC's own DOS program, `TALKHUN0.COM`, runs on an
  emulated 8086 and speaks through a model of its speech chip, the Philips PCF8200. The table also has this voice's
  furcsa, bright, and bright furcsa rows; the app does not list those as voices. They are two settings of this voice
  (below), and a voice name or id of one of those rows, stored by an earlier copy of the app, is taken as this voice.
- **BraiLab (software reconstruction)**: there only when the APK carries its plug-in (see below). A copy without it
  does not list this voice.

Every voice is Hungarian (`hu-HU`).

## What is and is not built from this repository

- The app, the voice table, the chip model and the host that runs the program are built from this repository.
- `TALKHUN0.COM` is not ours: it is the BraiLab authors' program, carried unmodified. `NOTICE.md` at the repository
  root says what its authors agreed to; `licenses/DISTRIBUTION.txt` is what the app shows under "About and
  licences".
- The reconstruction voice comes from an optional binary plug-in (`libbrailab_tts.so` and its two data files). It is
  not built from this repository and a plain build does not contain it.

## Building

The native library and the files the APK carries are prepared by a script at the repository root; Gradle builds no
native code and only packages what the script left.

```
sh build_android.sh                 # at the repository root: needs the Android NDK
cd src/platforms/android
gradlew assembleDebug               # ./gradlew on Linux and macOS
```

The script puts `libbrailabspeech.so` for `arm64-v8a`, `armeabi-v7a` and `x86_64` under
`app/src/main/jniLibs/` and stages `brailab/TALKHUN0.COM` and `licenses/` (and, for a build with the plug-in,
`plugins/tts/`) under `build/android/assets` at the repository root. Both places are ignored by Git. The comment at
the top of `build_android.sh` lists its options.

Before every build the Gradle task `verifyNativeBuild` checks that the three libraries, `TALKHUN0.COM` and
`licenses/DISTRIBUTION.txt` are there, and stops with "run `sh build_android.sh` first" when one is missing.

To compile the Kotlin and run the JVM unit tests without the native side, skip that check:

```
gradlew -PskipNativeCheck compileDebugKotlin testDebugUnitTest
```

`-PskipNativeCheck` is for that only. An APK assembled with it and without the native library installs but has no
voice.

### Release signing

A release build is signed when a `signing.properties` file sits beside `settings.gradle.kts`, naming
`STORE_FILE`, `STORE_PASSWORD`, `KEY_ALIAS` and `KEY_PASSWORD`. The file and the keystore are ignored by Git and
must never be committed. Without the file, `assembleRelease` still succeeds and the APK stays unsigned.

## The settings screen

The app's launcher is its settings screen, built for a screen reader and a notetaker's keyboard: one focus stop per
control, headings marked as headings, sliders that say their name and value and take the arrow keys, Home and End.
The interface is in English and Hungarian.

- **Voice**: the voices this copy can speak with.
- **Use this voice in every app** (on): the voice chosen here is used whatever voice an app names. Off, an app that
  names one of these voices gets it.
- **Speak text of every language** (on): see below.
- **Rate, pitch, volume**: 0 to 100; 50, 50 and 90 are the defaults, the same scales as the NVDA add-on. The rate
  and pitch an app asks for are applied on top.
- **Intonation** (on).
- **Furcsa (weird voice)** (off) and **Sound**: Original (10 kHz), Bright (48 kHz), or Bright with mirror images
  (48 kHz, experimental). Both belong to the BraiLab PC voice. With the reconstruction chosen they are shown switched
  off and cannot be changed, and what was set comes back with the BraiLab PC voice. They follow the voice that
  speaks: a request spoken by the reconstruction never gets them.
- **Speak a sample** and **Stop**: a Hungarian sentence through the engine itself, with the current settings.
- **Open text-to-speech settings**, and **About and licences**.

Settings are kept in device-protected storage and the service is declared direct-boot aware, so that the voice can
speak on the lock screen after a restart, before the device is first unlocked.

## Languages

The voices speak Hungarian only. Android's text-to-speech client asks an engine whether it has the language of the
device before it speaks, and gives up when the answer is no. On a device set to English, a Hungarian-only engine
would therefore be silent everywhere, including on the way to its own settings.

With **Speak text of every language** on, the engine answers "available" for every language and reads the text with
its Hungarian voice. The text is pronounced by Hungarian rules whatever its language. With the setting off, the
engine reports Hungarian only.

## Layout

```
app/src/main/kotlin/com/brailab/tts/
    BrailabNative.kt        the JNI binding to libbrailabspeech.so
    BrailabEngine.kt        opens the native side once, one lock around every native call
    BrailabVoices.kt        the voice table's rows, Android voice names, voice choice (pure Kotlin)
    BrailabLanguages.kt     what Android is told about languages (pure Kotlin)
    BrailabSettings.kt      the stored settings
    BrailabTtsService.kt    the TextToSpeechService
    SettingsActivity.kt     the settings screen; SettingsWidgets.kt its controls
    PreviewPlayer.kt        "Speak a sample"; PreviewRequests.kt its stops
    CheckVoiceDataActivity.kt, GetSampleTextActivity.kt    the framework's two questions
    TestHooks.kt, TtsSelfTest.kt    debug-build test hooks
app/src/main/cpp/           the native front end (built by build_android.sh, not by Gradle)
app/src/test/kotlin/        JVM unit tests for the pure logic
```

## Test hooks (debug builds only)

A debug build's settings screen takes these extras on a fresh start. A release build ignores them.

```
adb shell am start -n com.brailab.tts/.SettingsActivity --ez autospeak true [--es text "..."]
adb shell am start -n com.brailab.tts/.SettingsActivity --es setvoice brailab:tts
adb shell am start -n com.brailab.tts/.SettingsActivity --ez setfurcsa true --ei setsound 1
adb shell am start -n com.brailab.tts/.SettingsActivity --ez ttstest true [--es text "..."] [--es lang en-US] \
    [--ef rate 2.0] [--ef pitch 1.0] [--ez aloud true]
adb shell am start -n com.brailab.tts/.SettingsActivity --ez ttstest true --ei stop 1500
```

`autospeak` speaks the sample without navigating to its button. `setvoice` chooses a voice by its id; `setfurcsa` and `setsound` (0 original, 1 bright, 2 bright with mirror
images) set the two options. `ttstest`
drives the TTS service through Android's own client, writing `files/tts-test.wav`, or with `stop` speaks, stops
after that many milliseconds and speaks again; the results are in `logcat -s BrailabSelfTest BrailabTts`.
