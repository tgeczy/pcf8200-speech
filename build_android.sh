#!/bin/sh
# Build the Android app's native library, libbrailabspeech.so: TALKHUN0's host on MAME's 8086, the PCF8200 model,
# the voice that joins them, the voice table (src/voices/csrc) and the app's front end
# (src/platforms/android/app/src/main/cpp) -- the same sources and flags as build_linux.sh, cross-built with the
# NDK's clang and dropped where Gradle packages prebuilt libraries.  Then it stages what the APK carries besides
# code: TALKHUN0.COM (the BraiLab's authors' program: NOTICE.md) and the licences.
#
#   sh build_android.sh                          arm64-v8a, armeabi-v7a and x86_64
#   sh build_android.sh arm64-v8a                one ABI
#   sh build_android.sh --test x86_64            the test program for that ABI: one to run over adb, and one linked
#                                                statically, which also runs on a plain Linux box of that processor
#   sh build_android.sh [ABI...] --plugin DIR... with plug-in folders: EVERYTHING after --plugin is one (a folder
#                                                with a brailab-plugin.conf; tools/plugins.py says what it may
#                                                name).  A plain build is given none and carries none.
#
#   ANDROID_NDK_HOME   the NDK (default: the newest under $ANDROID_HOME/ndk or $ANDROID_SDK_ROOT/ndk)
#   PYTHON             the Python that runs tools/plugins.py (default: python3, else python)
#
# Output: src/platforms/android/app/src/main/jniLibs/<abi>/ (gitignored) and build/android/assets (gitignored),
# which Gradle packages.  Both are made afresh every time, so what an earlier build with plug-ins left is gone.
# Nothing here is committed.
set -e

# A Windows path on MSYS (pwd -W), because the NDK's clang is a Windows program and path conversion is switched off
# below, so a POSIX /c/... path would reach it unconverted.
ROOT="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
APP="$ROOT/src/platforms/android/app/src/main"
OUT="$ROOT/build/android"
API=26                                  # the app's minSdk

TEST=0
ABIS=""
NPLUGINS=0
while [ $# -gt 0 ]; do
    case "$1" in
        --test) TEST=1; shift ;;
        --plugin)
            shift
            # the rest are plug-in folders, kept as the positional parameters (a path may hold spaces)
            NPLUGINS=$#
            break ;;
        -*) echo "unknown option $1"; exit 1 ;;
        *) ABIS="$ABIS $1"; shift ;;
    esac
done
[ -n "$ABIS" ] || ABIS="arm64-v8a armeabi-v7a x86_64"

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
    if command -v python3 >/dev/null 2>&1 && python3 -c "import sys" >/dev/null 2>&1; then PY=python3; else PY=python; fi
fi

newest() { for p in "$@"; do [ -e "$p" ] && echo "$p"; done | sort -V | tail -1; }
NDK="${ANDROID_NDK_HOME:-}"
[ -n "$NDK" ] || NDK="$(newest "${ANDROID_HOME:-/nonexistent}"/ndk/* "${ANDROID_SDK_ROOT:-/nonexistent}"/ndk/* 2>/dev/null)"
[ -n "$NDK" ] && [ -d "$NDK" ] || { echo "no Android NDK found; set ANDROID_NDK_HOME"; exit 1; }
case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) HOST=windows-x86_64; EXE=.exe; NDK="$(cd "$NDK" && (pwd -W 2>/dev/null || pwd))" ;;
    Darwin) HOST=darwin-x86_64; EXE= ;;
    *) HOST=linux-x86_64; EXE= ;;
esac
BIN="$NDK/toolchains/llvm/prebuilt/$HOST/bin"
[ -x "$BIN/clang$EXE" ] || { echo "no clang under $BIN"; exit 1; }
echo "NDK: $NDK"

# As build_linux.sh.  -ffp-contract=off keeps one arithmetic everywhere (no fused multiply-adds, which arm64
# would otherwise use), so the PCM is the other platforms' sample for sample.
INC="-I$ROOT/src/talkhun_emu/csrc -I$ROOT/src/talkhun_emu/csrc/cpu -I$ROOT/src/pcf8200/csrc -I$ROOT/src/voices/csrc"
C99="-O2 -std=c99 -ffp-contract=off -fPIC -fvisibility=hidden -Wall -Wextra -D_GNU_SOURCE $INC"
CXX17="-O2 -std=c++17 -fno-exceptions -fno-rtti -ffp-contract=off -fPIC -fvisibility=hidden -Wall -Wno-sign-compare $INC"
SOURCES="src/talkhun_emu/csrc/talkhun_host.c src/talkhun_emu/csrc/brailab_voice.c src/pcf8200/csrc/pcf8200.c
         src/pcf8200/csrc/pcf8200_bright.c src/voices/csrc/brailab_text.c src/voices/csrc/brailab_plugin.c
         src/voices/csrc/brailab_voices.c"
CPP="$APP/cpp"

# ---- the plug-in folders ----------------------------------------------------------------------------------------
plugins() { MSYS2_ARG_CONV_EXCL="*" MSYS_NO_PATHCONV=1 "$PY" "$ROOT/tools/plugins.py" "$@"; }
REGISTRY="$ROOT/src/voices/csrc/brailab_plugins_none.c"
if [ "$NPLUGINS" -gt 0 ]; then
    plugins check "$@"
    REGISTRY="$OUT/brailab_plugins.c"
    mkdir -p "$OUT"
    plugins registry "$REGISTRY" "$@"
    echo "plug-ins: $(plugins list name "$@" | cut -f2 | tr '\n' ' ')"
fi

target() {
    case "$1" in
        arm64-v8a)   echo "aarch64-linux-android$API" ;;
        armeabi-v7a) echo "armv7a-linux-androideabi$API" ;;
        x86_64)      echo "x86_64-linux-android$API" ;;
        *) echo "unknown ABI $1" >&2; exit 1 ;;
    esac
}

# MSYS would rewrite --target's argument as a path; nothing here is one.
cc() { MSYS2_ARG_CONV_EXCL="*" MSYS_NO_PATHCONV=1 "$BIN/clang$EXE" "$@"; }
cxx() { MSYS2_ARG_CONV_EXCL="*" MSYS_NO_PATHCONV=1 "$BIN/clang++$EXE" "$@"; }

# objects ABI [plug-in folders]: everything but the app's front end, into a fresh folder (the library links every
# object in it, and one left by an older build must never come back in)
objects() {
    ABI="$1"; shift
    TARGET="$(target "$ABI")"; O="$OUT/$ABI/obj"
    rm -rf "$O"
    mkdir -p "$O"
    cxx --target="$TARGET" $CXX17 -c -o "$O/i86_mame.o" "$ROOT/src/talkhun_emu/csrc/cpu/i86_mame.cpp"
    for f in $SOURCES; do
        cc --target="$TARGET" $C99 -c -o "$O/$(basename "$f" .c).o" "$ROOT/$f"
    done
    cc --target="$TARGET" $C99 -c -o "$O/brailab_plugins.o" "$REGISTRY"
    if [ $# -gt 0 ]; then
        PINC="$(plugins list include "$@" | cut -f2 | sed 's/^/-I/' | tr '\n' ' ')"
        PFLAGS="$(plugins list cflags "$@" | cut -f2 | tr '\n' ' ')"
        plugins list sources "$@" | while IFS="$(printf '\t')" read -r name src; do
            src="$(printf '%s' "$src" | tr -d '\r')"
            obj="$O/plugin_${name}_$(basename "${src%.*}").o"
            case "$src" in
                *.c) cc --target="$TARGET" $C99 $PINC $PFLAGS -c -o "$obj" "$src" ;;
                *)   cxx --target="$TARGET" $CXX17 $PINC $PFLAGS -c -o "$obj" "$src" ;;
            esac
        done
    fi
}

# 16 KB pages (Android 15's devices); libc++ inside the one library, its symbols kept in it
# --no-undefined: a name nothing defines stops the build here, not the library's loading on a device
LINK="-static-libstdc++ -Wl,--exclude-libs,ALL -Wl,-z,max-page-size=16384 -Wl,--build-id=none -Wl,--no-undefined -lm -ldl"

if [ "$TEST" = 1 ]; then
    for ABI in $ABIS; do
        objects "$ABI" "$@"
        cxx --target="$(target "$ABI")" -O2 -fPIE -pie -o "$OUT/$ABI/test_android_native" \
            -x c -std=c99 -ffp-contract=off $INC "$ROOT/src/platforms/android/test/test_android_native.c" \
            -x none "$O"/*.o $LINK
        echo "built $OUT/$ABI/test_android_native"
        # The same, linked statically: it needs no Android around it, so it runs on a plain Linux box of that
        # processor (x86_64, arm64) and shows what the Android build of the voices computes there.  Native
        # thread-local storage for the test's own aligned variable (test_android_native.c says why).
        cxx --target="$(target "$ABI")" -O2 -static -fno-emulated-tls -o "$OUT/$ABI/test_android_native_static" \
            -x c -std=gnu99 -ffp-contract=off $INC "$ROOT/src/platforms/android/test/test_android_native.c" \
            -x none "$O"/*.o -static-libstdc++ -Wl,-z,max-page-size=16384 -lm -ldl
        echo "built $OUT/$ABI/test_android_native_static"
    done
    exit 0
fi

for ABI in $ABIS; do
    objects "$ABI" "$@"
    cc --target="$TARGET" $C99 -I"$CPP" -c -o "$O/bla_map.o" "$CPP/bla_map.c"
    cc --target="$TARGET" $C99 -I"$CPP" -c -o "$O/bla_jni.o" "$CPP/bla_jni.c"
    LIBS="$APP/jniLibs/$ABI"
    rm -rf "$LIBS"
    mkdir -p "$LIBS"
    cxx --target="$TARGET" -shared -o "$LIBS/libbrailabspeech.so" "$O"/*.o -Wl,-soname,libbrailabspeech.so -s $LINK
    if [ $# -gt 0 ]; then                            # the libraries the plug-ins ship beside it, for this ABI
        plugins list "lib.android-$ABI" "$@" | while IFS="$(printf '\t')" read -r name lib; do
            lib="$(printf '%s' "$lib" | tr -d '\r')"
            cp "$lib" "$LIBS/"
            echo "   + $(basename "$lib") (plug-in $name)"
        done
    fi
    echo "built $LIBS/libbrailabspeech.so"
done

# ---- what the APK carries besides code ----------------------------------------------------------------------------
A="$OUT/assets"
rm -rf "$A"
mkdir -p "$A/brailab" "$A/licenses"
cp "$ROOT/third_party/brailab/TALKHUN0.COM" "$A/brailab/TALKHUN0.COM"
cp "$ROOT/src/platforms/android/licenses/DISTRIBUTION.txt" "$A/licenses/DISTRIBUTION.txt"
cp "$ROOT/LICENSE" "$A/licenses/brailab-MIT.txt"
cp "$ROOT/src/talkhun_emu/csrc/cpu/mame_i86/LICENSE-BSD-3-Clause.txt" "$A/licenses/MAME-8086-core-BSD-3-Clause.txt"
for f in "$ROOT/src/platforms/android/licenses"/Kotlin-*.txt; do
    [ -f "$f" ] && cp "$f" "$A/licenses/"
done
if [ $# -gt 0 ]; then
    plugins list data "$@" | while IFS="$(printf '\t')" read -r name file; do
        file="$(printf '%s' "$file" | tr -d '\r')"
        mkdir -p "$A/plugins/$name"
        cp "$file" "$A/plugins/$name/"
    done
    plugins list notice "$@" | while IFS="$(printf '\t')" read -r name file; do
        file="$(printf '%s' "$file" | tr -d '\r')"
        cp "$file" "$A/licenses/plugin-$name-$(basename "$file")"
    done
fi
echo "staged $A:"
(cd "$A" && find . -type f | sort | sed 's/^/   /')
