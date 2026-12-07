"""What a SAPI stage carries, checked before it goes anywhere: the engine DLL and the voices for both widths,
TALKHUN0.COM, the licences, the settings dialog, the voice list -- the plain voices only, never a furcsa or bright
form, which are settings -- and a plug-in only when the build was meant to have one.

    python src/platforms/sapi/test/check_stage.py <stage>                 a plain build: no plug-in in it
    python src/platforms/sapi/test/check_stage.py <stage> --plugin tts    a build with that plug-in, and no other

The stage is build.ps1's (build\\sapi), or the development one (build\\sapi-dev).  Model:
src/platforms/android/test/check_apk.py.  MIT.
"""
import hashlib
import os
import sys

ARCHES = ("x86", "x64")
OWN = ("brailab_sapi.dll", "talkhun.dll")          # what every stage has beside each other, per width
PLUGIN_DLL = "brailab_tts.dll"                     # what the engine looks for beside itself (bls_native.h)
PLUGIN_VOICE = "brailab:tts"
EMULATED = ("brailab:pc",)                         # the plain voice every stage offers
# its forms are settings of it (the settings dialog's Furcsa and Sound): a stage that lists one would register it
FORMS = ("brailab:pc-furcsa", "brailab:pc-bright", "brailab:pc-bright-furcsa")
SETTINGS = ("settings.ps1", "settings.hu.txt", "settings.cmd", "brailab_settings.exe", "brailab_settings_x86.exe")
TALKHUN0 = "f31442ad78d795c8d691775d53d8716375256dabda8bc26094290a80b9bb6fe1"       # NOTICE.md
LICENSES = ("DISTRIBUTION.txt", "LICENSE-MIT.txt", "MAME-8086-core-BSD-3-Clause.txt", "MAME-8086-core-provenance.txt",
            "NOTICE.md")
TOP = {"x86", "x64", "data", "licenses", "voices.txt", "register.ps1", "DEVELOPMENT.txt", "out"} | set(SETTINGS)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    stage = argv[0]
    wanted = set(argv[2:]) if len(argv) > 2 and argv[1] == "--plugin" else set()
    bad = []

    def there(*parts):
        return os.path.isfile(os.path.join(stage, *parts))

    for arch in ARCHES:
        for name in OWN:
            if not there(arch, name):
                bad.append("%s\\%s is missing" % (arch, name))
    if not there("data", "TALKHUN0.COM"):
        bad.append("data\\TALKHUN0.COM is missing")
    else:
        with open(os.path.join(stage, "data", "TALKHUN0.COM"), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != TALKHUN0:
                bad.append("data\\TALKHUN0.COM is not the file NOTICE.md describes")
    for name in LICENSES:
        if not there("licenses", name):
            bad.append("licenses\\%s is missing" % name)
    for name in ("voices.txt", "register.ps1") + SETTINGS:
        if not there(name):
            bad.append("%s is missing" % name)
    for name in sorted(set(os.listdir(stage)) - TOP):
        bad.append("%s is not part of a stage" % name)
    voices = []
    if there("voices.txt"):
        with open(os.path.join(stage, "voices.txt"), encoding="utf-8") as f:
            voices = [line.split("\t")[0] for line in f.read().splitlines() if "\t" in line]
    for v in EMULATED:
        if v not in voices:
            bad.append("voices.txt does not list %s" % v)
    for v in voices:
        if v in FORMS:
            bad.append("voices.txt lists %s: a form is a setting of its plain voice, not a voice of its own" % v)
    # everything beside the engine that is not the stage's own is a plug-in's: its library, its data files
    others = sorted("%s\\%s" % (arch, n) for arch in ARCHES if os.path.isdir(os.path.join(stage, arch))
                    for n in os.listdir(os.path.join(stage, arch)) if n not in OWN)
    extra_data = sorted("data\\" + n for n in os.listdir(os.path.join(stage, "data")) if n != "TALKHUN0.COM") \
        if os.path.isdir(os.path.join(stage, "data")) else []
    notices = sorted(n for n in os.listdir(os.path.join(stage, "licenses")) if n.startswith("plugin-")) \
        if os.path.isdir(os.path.join(stage, "licenses")) else []
    carried = sorted({n.split("-")[1] for n in notices if n.count("-") >= 2})
    if not wanted:
        for n in others + extra_data + ["licenses\\" + n for n in notices]:
            bad.append("a plain build carries " + n)
        for v in voices:
            if v not in EMULATED and v not in FORMS:
                bad.append("a plain build lists the voice " + v)
    else:
        if set(carried) != wanted:
            bad.append("plug-in notices of %s, wanted %s" % (carried or "none", sorted(wanted)))
        for arch in ARCHES:
            if not any(n.startswith(arch + "\\") and n.lower().endswith(".dll") for n in others):
                bad.append("no plug-in library for " + arch)
        if "tts" in wanted:
            for arch in ARCHES:
                if not there(arch, PLUGIN_DLL):
                    bad.append("%s\\%s is missing" % (arch, PLUGIN_DLL))
            if PLUGIN_VOICE not in voices:
                bad.append("voices.txt does not list %s: the plug-in is there and its voice cannot be made" % PLUGIN_VOICE)
    for line in bad:
        print("WRONG: " + line)
    print("%s: %s (%s; voices: %s)" % (stage, "as it should be" if not bad else "%d things wrong" % len(bad),
                                        "with " + ", ".join(sorted(wanted)) if wanted else "a plain build",
                                        ", ".join(voices) or "none"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
