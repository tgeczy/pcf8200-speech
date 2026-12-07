"""What an APK carries, checked before it goes anywhere: the app's own library for every ABI, TALKHUN0.COM, the
licences -- and a plug-in only when the build was meant to have one.

    python src/platforms/android/test/check_apk.py <apk>                 a plain build: no plug-in in it
    python src/platforms/android/test/check_apk.py <apk> --plugin tts    a build with that plug-in, and no other

MIT.
"""
import sys
import zipfile

ABIS = ("arm64-v8a", "armeabi-v7a", "x86_64")
OWN = "libbrailabspeech.so"


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    wanted = set(argv[2:]) if len(argv) > 2 and argv[1] == "--plugin" else set()
    names = zipfile.ZipFile(argv[0]).namelist()
    bad = []
    for abi in ABIS:
        if "lib/%s/%s" % (abi, OWN) not in names:
            bad.append("lib/%s/%s is missing" % (abi, OWN))
    for need in ("assets/brailab/TALKHUN0.COM", "assets/licenses/DISTRIBUTION.txt", "assets/licenses/brailab-MIT.txt",
                 "assets/licenses/MAME-8086-core-BSD-3-Clause.txt"):
        if need not in names:
            bad.append(need + " is missing")
    others = sorted(n for n in names if n.startswith("lib/") and not n.endswith("/" + OWN))
    carried = sorted({n.split("/")[2] for n in names if n.startswith("assets/plugins/")})
    notices = sorted(n for n in names if n.startswith("assets/licenses/plugin-"))
    if not wanted:
        for n in others + notices + ["assets/plugins/" + c for c in carried]:
            bad.append("a plain build carries " + n)
    else:
        if set(carried) != wanted:
            bad.append("plug-in data of %s, wanted %s" % (carried or "none", sorted(wanted)))
        for name in wanted:
            if not any(n.startswith("assets/licenses/plugin-%s-" % name) for n in names):
                bad.append("plug-in %s has no notice among the licences" % name)
        for abi in ABIS:
            if not any(n.startswith("lib/%s/" % abi) for n in others):
                bad.append("no plug-in library for " + abi)
    for line in bad:
        print("WRONG: " + line)
    print("%s: %s" % (argv[0], "as it should be" if not bad else "%d things wrong" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
