"""Plug-in folders: what a build is given beside the repository's own sources.

A build script takes `--plugin DIR...`: everything after it is a plug-in folder, and each one adds to the build
what its manifest names.  A plain build is given none and carries none.  The folders live wherever their owner
keeps them; nothing here knows of any.

The manifest is `brailab-plugin.conf` in the folder: `key = value` lines, `#` comments, paths relative to the
folder, lists separated by spaces (a path with a space in it goes in double quotes).

    name = tts                    its folder name in the staged data (assets/plugins/<name>); letters, digits, - _
    # voices compiled into the library (brailab_voices.h's blv_engine):
    sources = a.c b.cpp           C (C99) and C++ (C++17) sources
    include = . inc               their include folders
    cflags = -DX=1                more compiler flags for them
    register = name_register      a `void name_register(void)` among them, which calls blv_register
    # a library shipped beside the build's own, loaded at run time (brailab_tts_plugin.h):
    lib.<platform> = path         one per platform: android-arm64-v8a, android-armeabi-v7a, android-x86_64,
                                  linux-x86_64, linux-aarch64, windows-x64, windows-x86
    data = a.bin b.bin            files staged beside it
    notice = NOTICE.txt           a text shipped with the licences

Used from a shell script:

    python tools/plugins.py check DIR...                    stops with the reason when a folder is not a plug-in
    python tools/plugins.py registry OUT.c DIR...           writes blv_static_plugins() calling every `register`
    python tools/plugins.py list KEY DIR...                 one line per value: "<name>\\t<absolute path or value>"

MIT.
"""
import os
import re
import shlex
import sys

MANIFEST = "brailab-plugin.conf"
PATH_KEYS = {"sources", "include", "data", "notice"}
KEYS = PATH_KEYS | {"name", "cflags", "register"}


def read(folder):
    """The manifest of `folder` as a dict: lists for the list keys, absolute paths for the path keys."""
    folder = os.path.abspath(folder)
    path = os.path.join(folder, MANIFEST)
    if not os.path.isfile(path):
        raise SystemExit("%s is not a plug-in folder: no %s in it" % (folder, MANIFEST))
    out = {"folder": folder}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise SystemExit("%s line %d: not `key = value`" % (path, n))
            key, value = (part.strip() for part in line.split("=", 1))
            if key not in KEYS and not key.startswith("lib."):
                raise SystemExit("%s line %d: unknown key %s" % (path, n, key))
            if key in out:
                raise SystemExit("%s line %d: %s is given twice" % (path, n, key))
            if key in ("name", "register"):
                out[key] = value
            elif key == "cflags":
                out[key] = shlex.split(value)
            else:
                items = shlex.split(value, posix=True) if key in PATH_KEYS else [value.strip('"')]
                paths = [os.path.normpath(os.path.join(folder, item)) for item in items]
                for p in paths:
                    if not os.path.exists(p):
                        raise SystemExit("%s line %d: %s is not there" % (path, n, p))
                out[key] = paths
    if not re.fullmatch(r"[A-Za-z0-9_-]+", out.get("name", "")):
        raise SystemExit("%s: name must be letters, digits, - or _" % path)
    if ("sources" in out) != ("register" in out):
        raise SystemExit("%s: sources and register go together" % path)
    if "register" in out and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", out["register"]):
        raise SystemExit("%s: register must be a C function name" % path)
    return out


def read_all(folders):
    plugins = [read(folder) for folder in folders]
    names = [p["name"] for p in plugins]
    for name in names:
        if names.count(name) > 1:
            raise SystemExit("two plug-in folders are named %s" % name)
    return plugins


def registry(out_path, folders):
    """The file a build with plug-ins links in place of brailab_plugins_none.c."""
    registers = [p["register"] for p in read_all(folders) if "register" in p]
    lines = ["/* Written by tools/plugins.py for this build: the engines its plug-in folders compile in. */",
             '#include "brailab_voices.h"', ""]
    lines += ["void %s(void);" % r for r in registers]
    lines += ["", "void blv_static_plugins(void)", "{"] + ["    %s();" % r for r in registers] + ["}", ""]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def listing(key, folders):
    for p in read_all(folders):
        value = p.get(key, [])
        for item in value if isinstance(value, list) else [value]:
            print("%s\t%s" % (p["name"], item.replace("\\", "/") if key != "cflags" else item))


def main(argv):
    if len(argv) >= 2 and argv[0] == "check":
        read_all(argv[1:])
    elif len(argv) >= 3 and argv[0] == "registry":
        registry(argv[1], argv[2:])
    elif len(argv) >= 3 and argv[0] == "list":
        listing(argv[1], argv[2:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
