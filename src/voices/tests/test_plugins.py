"""Plug-in folders (tools/plugins.py): what a manifest may say, the registry a build with plug-ins links, and a
voice a folder compiles in showing up in the table.  The folder here is a stand-in that beeps (plugin_beep)."""
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CSRC = os.path.join(os.path.dirname(HERE), "csrc")
BEEP = os.path.join(HERE, "plugin_beep")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import plugins                                              # noqa: E402


def folder(tmp_path, text, files=("a.c",)):
    d = tmp_path / "plug"
    d.mkdir()
    for name in files:
        (d / name).write_text("/* nothing */\n")
    (d / plugins.MANIFEST).write_text(text, encoding="utf-8")
    return str(d)


def test_the_stand_in_reads_as_written():
    p = plugins.read(BEEP)
    assert p["name"] == "beep" and p["register"] == "beep_register" and p["cflags"] == ["-DBEEP_HZ=440"]
    assert p["sources"] == [os.path.join(BEEP, "beep.c")] and p["include"] == [BEEP]
    assert p["data"] == [os.path.join(BEEP, "beep.txt")] and p["notice"] == [os.path.join(BEEP, "NOTICE.txt")]


def test_a_library_per_platform_and_a_path_with_a_space(tmp_path):
    d = folder(tmp_path, 'name = x\nlib.android-arm64-v8a = "my libs/lib x.so"\ndata = "my libs/lib x.so" a.c\n')
    os.makedirs(os.path.join(d, "my libs"))
    open(os.path.join(d, "my libs", "lib x.so"), "w").close()
    p = plugins.read(d)
    assert p["lib.android-arm64-v8a"] == [os.path.join(d, "my libs", "lib x.so")]
    assert p["data"] == [os.path.join(d, "my libs", "lib x.so"), os.path.join(d, "a.c")]


@pytest.mark.parametrize("text, said", [
    ("name = x\nsources = a.c\n", "sources and register go together"),
    ("name = x\nregister = f\n", "sources and register go together"),
    ("name = x\nsources = gone.c\nregister = f\n", "is not there"),
    ("name = x y\n", "name must be"),
    ("sources = a.c\nregister = f\n", "name must be"),
    ("name = x\ncolour = red\n", "unknown key"),
    ("name = x\nname = y\n", "given twice"),
    ("name = x\njust words\n", "not `key = value`"),
    ("name = x\nsources = a.c\nregister = 1f\n", "C function name"),
])
def test_a_manifest_that_is_wrong_is_refused(tmp_path, text, said):
    with pytest.raises(SystemExit) as e:
        plugins.read(folder(tmp_path, text))
    assert said in str(e.value)


def test_a_folder_without_a_manifest_and_two_of_one_name(tmp_path):
    with pytest.raises(SystemExit) as e:
        plugins.read(str(tmp_path))
    assert "is not a plug-in folder" in str(e.value)
    with pytest.raises(SystemExit) as e:
        plugins.read_all([BEEP, BEEP])
    assert "two plug-in folders are named beep" in str(e.value)


def test_the_registry_calls_each_register(tmp_path):
    out = str(tmp_path / "gen" / "brailab_plugins.c")
    plugins.registry(out, [BEEP])
    text = open(out, encoding="utf-8").read()
    assert "void beep_register(void);" in text and "    beep_register();" in text
    assert "void blv_static_plugins(void)" in text


def compiler():
    for name in (os.environ.get("CC"), "cc", "gcc"):
        if name and shutil.which(name):
            return shutil.which(name)
    kit = os.environ.get("W64DEVKIT")
    if kit and os.path.exists(os.path.join(kit, "gcc.exe")):
        return os.path.join(kit, "gcc.exe")
    pytest.skip("no C compiler here")


def table(tmp_path, registry, more=()):
    """The voice table of a build without the BraiLab voices themselves (BLV_NO_BRAILAB: no 8086 core to
    compile), with that registry: its rows as table_host prints them."""
    cc = compiler()
    exe = str(tmp_path / ("table_host.exe" if os.name == "nt" else "table_host"))
    env = dict(os.environ, PATH=os.path.dirname(cc) + os.pathsep + os.environ["PATH"])
    subprocess.run([cc, "-O1", "-std=c99", "-Wall", "-Wextra", "-DBLV_NO_BRAILAB", "-I" + CSRC, "-o", exe,
                    os.path.join(HERE, "table_host.c"), os.path.join(CSRC, "brailab_voices.c"), registry]
                   + list(more) + ["-lm"], check=True, env=env)
    out = subprocess.run([exe], check=True, capture_output=True, env=env).stdout.decode("utf-8")
    return [line.split("\t") for line in out.replace("\r", "").splitlines()]


def test_a_plain_build_carries_no_plug_in(tmp_path):
    assert table(tmp_path, os.path.join(CSRC, "brailab_plugins_none.c")) == [["rows 0"]]


def test_a_folders_voice_is_in_the_table_and_speaks(tmp_path):
    p = plugins.read(BEEP)
    registry = str(tmp_path / "brailab_plugins.c")
    plugins.registry(registry, [BEEP])
    rows = table(tmp_path, registry, p["sources"] + ["-I" + i for i in p["include"]] + p["cflags"])
    assert rows[0] == ["rows 1"]
    # the first registered engine is 2; three letters are three cycles of 440 Hz at 8000: 3 * 18 samples
    assert rows[1][:8] == ["beep:beep", "Beep (test)", "en", "", "2", "8000", "0", "54"]
    # a registered engine's row is a plain voice (its own row, 0 in this build) and takes none of the three settings
    assert rows[1][8:] == ["0", "000"]
