# -*- coding: utf-8 -*-
"""The session in between: this add-on installed, an older one not yet removed.

NVDA must speak in it as it did before.  Each running add-on's synthDrivers folder is put at the FRONT of the
package path, in the order the add-ons folder lists them (addonHandler: _getAvailableAddonsFromPath walks
os.listdir, Addon.addToPackagePath inserts at 0), so the add-on listed LAST has the first copy of a module, and
Python takes the first.  Which add-on that is depends on the file system (NTFS lists by name, and both older
add-ons' names come after "brailab"; others list in the order of creation), so both orders are held here.

What must hold in every order: the copy of a driver that wins finds every private module it imports in ITS OWN
add-on.  A driver with another add-on's _brailab.py or feed module beside it is two versions of one program,
and what that does is silence or worse.  It holds because every module name both add-ons have is imported by
both add-ons' drivers from the same place, and this add-on's own packages have names no earlier add-on used.

The older add-ons here are stand-ins with the files and the import lines of the real packages: the TTS.dll
add-on as released (2.65 to 3.1.5), the emulated one as released (3.0 to 3.2.2: its engine folder went on
sys.path, with no package-relative import), and the emulated 4.0.0, which was built but not released and has the
package name this add-on's engine has.  This add-on is its own source files.
"""
import importlib.machinery
import importlib.util
import itertools
import os
import re
import shutil

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(os.path.dirname(HERE))              # nvda_driver/brailab
DRIVERS = ("brailab", "brailabEmulated")

OLDER = {
    "the TTS.dll add-on, 2.65 to 3.1.5": ("BraiLab PC Beszédszintetizátor", {
        "brailab.py": "from . import _brailab\n",
        "_brailab.py": "",
        "brailab_wrapper.dll": "",
        "Brailab/TTS.dll": "",
    }),
    "the emulated add-on, 3.0 to 3.2.2": ("brailabEmulated", {
        "brailabEmulated.py": "import sys\n",
        "_brailab_engine/__init__.py": "",
        "_brailab_engine/talkhun.py": "",
    }),
    "the emulated add-on, 4.0.0": ("brailabEmulated", {
        "brailabEmulated.py": "from ._brailab_native import brailab_voice\nfrom ._brailab_native import brailab_feed\n",
        "_brailab_native/__init__.py": "",
        "_brailab_native/brailab_voice.py": "",
        "_brailab_native/brailab_feed.py": "",
    }),
}


def _build():
    spec = importlib.util.spec_from_file_location("brailab_addon_build", os.path.join(ADDON, "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _this_add_on(addons_dir):
    """This add-on's synthDrivers as the package has it: the source files, and the engine package build.py adds."""
    build = _build()
    dest = addons_dir / "brailab" / "synthDrivers"
    dest.mkdir(parents=True)
    src = os.path.join(ADDON, "synthDrivers")
    for name in os.listdir(src):
        if name.endswith(".py"):
            shutil.copy2(os.path.join(src, name), str(dest))
    shutil.copytree(os.path.join(src, build.SHARED), str(dest / build.SHARED),
                    ignore=shutil.ignore_patterns("__pycache__"))
    (dest / build.ENGINE).mkdir()
    (dest / build.ENGINE / "__init__.py").write_text("")
    (dest / build.ENGINE / "brailab_voice.py").write_text("")
    return "brailab"


def _older(addons_dir, which):
    name, files = OLDER[which]
    for rel, text in files.items():
        path = addons_dir.joinpath(name, "synthDrivers", *rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return name


def _package_path(addons_dir, listed):
    """synthDrivers.__path__ after NVDA has met the add-ons in this order"""
    path = []
    for name in listed:
        path.insert(0, str(addons_dir / name / "synthDrivers"))
    return path


def _owner(spec):
    """the add-on a module was found in"""
    origin = spec.origin
    folder = os.path.dirname(origin)
    while os.path.basename(folder) != "synthDrivers":
        folder = os.path.dirname(folder)
    return os.path.basename(os.path.dirname(folder))


def _private_imports(path_to_py):
    """the modules of its own package a file imports: `from . import _x`, `from ._x import y`"""
    with open(path_to_py, encoding="utf-8") as f:
        text = f.read()
    names = set(re.findall(r"(?m)^\s*from \.(_\w+) import ", text))
    names |= set(re.findall(r"(?m)^\s*from \. import (_\w+)", text))
    return names


def _loaded(path, driver):
    """{module: the add-on it comes from} for a driver and everything of its package it imports, as Python
    would resolve each through this package path"""
    out, todo = {}, [driver]
    while todo:
        module = todo.pop()
        spec = importlib.machinery.PathFinder.find_spec(module, path)
        assert spec is not None and spec.origin, "synthDrivers.%s is on no add-on's path" % module
        out[module] = _owner(spec)
        if spec.origin.endswith(".py") and os.path.basename(spec.origin) != "__init__.py":
            todo += [m for m in _private_imports(spec.origin) if m not in out]
    return out


def _cases():
    for n in (1, 2):
        for older in itertools.combinations(sorted(OLDER), n):
            if len({OLDER[o][0] for o in older}) == len(older):          # one add-on of a name at a time
                yield older


@pytest.mark.parametrize("older", list(_cases()), ids=lambda older: " + ".join(older))
def test_whichever_copy_wins_is_whole(tmp_path, older):
    new = _this_add_on(tmp_path)
    names = [_older(tmp_path, which) for which in older]
    for listed in itertools.permutations([new] + names):
        path = _package_path(tmp_path, listed)
        for driver in DRIVERS:
            loaded = _loaded(path, driver)
            assert len(set(loaded.values())) == 1, (
                "listed %s: %s is in pieces: %s" % (list(listed), driver, loaded))
            # and the last add-on listed that has the driver is the one that speaks
            have = [n for n in listed if os.path.isfile(str(tmp_path / n / "synthDrivers" / (driver + ".py")))]
            assert loaded[driver] == have[-1]


def test_listed_by_name_the_older_copies_speak_until_they_are_removed(tmp_path):
    """NTFS, where NVDA's add-ons folder almost always is: the older add-ons' names sort after "brailab", so
    the session in between speaks with exactly the code the user had the day before."""
    new = _this_add_on(tmp_path)
    tts = _older(tmp_path, "the TTS.dll add-on, 2.65 to 3.1.5")
    emulated = _older(tmp_path, "the emulated add-on, 3.0 to 3.2.2")
    listed = sorted([new, tts, emulated], key=str.upper)
    assert listed == [new, tts, emulated]
    path = _package_path(tmp_path, listed)
    assert _loaded(path, "brailab") == {"brailab": tts, "_brailab": tts}
    assert _loaded(path, "brailabEmulated") == {"brailabEmulated": emulated}


def test_the_stand_ins_test_something(tmp_path):
    """The same check on a layout that IS wrong: had this add-on kept its feed module in the engine package,
    its TTS.dll driver would have taken the emulated 4.0.0 add-on's copy of it."""
    new = _this_add_on(tmp_path)
    old = _older(tmp_path, "the emulated add-on, 4.0.0")
    binding = tmp_path / new / "synthDrivers" / "_brailab.py"
    text = binding.read_text(encoding="utf-8")
    assert "from ._brailab_shared import brailab_feed" in text
    binding.write_text(text.replace("from ._brailab_shared import brailab_feed",
                                    "from ._brailab_native import brailab_feed"), encoding="utf-8")
    loaded = _loaded(_package_path(tmp_path, [new, old]), "brailab")
    assert loaded["brailab"] == new and loaded["_brailab_native"] == old


def test_this_add_on_puts_nothing_on_sys_path():
    """The released emulated add-ons put their engine folder on sys.path and imported talkhun, chip_synth and
    numpy by bare name.  All add-ons are one Python process: a bare name is whoever imported it first.  This
    add-on's files import their own code package-relative only."""
    for root in (os.path.join(ADDON, "synthDrivers"), os.path.join(ADDON, "globalPlugins")):
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d != "__pycache__"]
            for f in fns:
                if f.endswith(".py"):
                    with open(os.path.join(dp, f), encoding="utf-8") as fh:
                        text = fh.read()
                    assert not re.search(r"sys\.path\.(insert|append)", text), os.path.join(dp, f)
