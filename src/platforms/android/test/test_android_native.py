"""What the Android build of the voices computes, against the desktop's: test_android_native.c prints one line per
voice and case with the count and a hash of its samples, and the lines must be the same everywhere.

    python src/platforms/android/test/test_android_native.py <reference lines> <a device's lines>
    python src/platforms/android/test/test_android_native.py --adb <reference lines> [abi]

The reference is the same program built for the desktop (any C compiler; -ffp-contract=off) and run on
third_party/brailab/TALKHUN0.COM.  A device's lines come from `sh build_android.sh --test <abi>`: the program
pushed to /data/local/tmp and run over adb (--adb does that), or its static twin run on a Linux box of that
processor.  Lines of a voice that is not available on one side are left out of the comparison and listed.  MIT.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


def lines(text):
    rows = [ln.split("\t") for ln in text.replace("\r", "").splitlines() if ln.strip()]
    return {(r[0], r[1]): r[2:] for r in rows if r[1] != "not available"}, [r[0] for r in rows if r[1] == "not available"]


def over_adb(abi):
    tmp = "/data/local/tmp/brailab-test"
    exe = os.path.join(ROOT, "build", "android", abi, "test_android_native")
    subprocess.run(["adb", "shell", "mkdir", "-p", tmp], check=True)
    subprocess.run(["adb", "push", exe, os.path.join(ROOT, "third_party", "brailab", "TALKHUN0.COM"), tmp + "/"],
                   check=True, capture_output=True)
    subprocess.run(["adb", "shell", "chmod", "755", tmp + "/test_android_native"], check=True)
    return subprocess.run(["adb", "shell", "cd %s && ./test_android_native TALKHUN0.COM" % tmp], check=True,
                          capture_output=True).stdout.decode("utf-8")


def main(argv):
    if argv and argv[0] == "--adb":
        want_text = open(argv[1], encoding="utf-8").read()
        got_text = over_adb(argv[2] if len(argv) > 2 else "arm64-v8a")
    elif len(argv) == 2:
        want_text, got_text = (open(a, encoding="utf-8").read() for a in argv)
    else:
        raise SystemExit(__doc__)
    want, want_missing = lines(want_text)
    got, got_missing = lines(got_text)
    bad = 0
    for key in sorted(set(want) | set(got)):
        if key[0] in want_missing or key[0] in got_missing:
            continue
        if want.get(key) != got.get(key):
            bad += 1
            print("DIFFERS %s / %s: %s against %s" % (key[0], key[1], want.get(key), got.get(key)))
    same = len([k for k in want if k in got and want[k] == got[k]])
    for voice in sorted(set(want_missing) | set(got_missing)):
        print("not compared: %s (not available on one side)" % voice)
    print("%d lines the same, %d differ" % (same, bad))
    return 1 if bad or not same else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
