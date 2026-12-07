# -*- coding: utf-8 -*-
"""The add-on as a package: its manifest, its one catalog, and what build.py lays out in each of its three forms.

The layout tests need TALKHUN0.COM and the built talkhun.dll (neither is made here), and skip without them; the
Brailab PC (TTS.dll) driver's files are not in the repository, and the tests that need them say so.
"""
import ast
import importlib.util
import os
import pkgutil
import re
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(os.path.dirname(HERE))              # nvda_driver/brailab
PO = os.path.join(ADDON, "locale", "hu", "LC_MESSAGES", "nvda.po")
DRIVERS = ("brailab", "brailabEmulated")

# the two add-ons this one was made of, as their manifests credited and described them
TTS_AUTHOR = "Erion, Ócsvári Áron; further development: Tyler Spivey, Tamás Géczy"
EMULATED_AUTHOR = "Tamás Géczy, Claude"
TTS_DESCRIPTION = ("The BraiLab PC speech system, based on the work of Arató András and the KFKI. A very portable "
                   "and lightweight synthesizer, though with a somewhat robotic voice.")
EMULATED_DESCRIPTION = (
    "Fully emulated BraiLab PC Hungarian speech synthesizer. The original 1991 TALKHUN engine runs on an emulated "
    "8086, feeding a from-scratch software model of the Philips PCF8200 formant chip -- matched by ear and by "
    "measurement to real PCF8200 silicon. No hardware and no vendor binary required. Adds the FURCSA (weird voice) "
    "effect that the TTS.dll build lost, and supports pitch including NVDA's capital pitch change percentage. Based "
    "on the work of Arató András and the KFKI.")
TTS_DESCRIPTION_HU = ("Ez a BraiLab PC beszédrendszer, amely Arató András és a KFKI munkáján alapul. Nagyon "
                      "hordozható és könnyű szintetizátor, bár kissé robotos hanggal.")
EMULATED_DESCRIPTION_HU = (
    "Teljesen emulált BraiLab PC magyar beszédszintetizátor. Az eredeti, 1991-es TALKHUN program egy emulált "
    "8086-os processzoron fut, és a Philips PCF8200 formánsszintetizátor-chip újonnan megírt szoftveres modelljét "
    "vezérli, amelyet fül és mérés alapján egy valódi PCF8200 chiphez igazítottunk. Sem hardver, sem gyártói "
    "program nem kell hozzá. Visszahozza a FURCSA hangot, amely a TTS.dll-es változatból kimaradt, és kezeli a "
    "hangmagasságot, az NVDA nagybetűknél használt hangmagasság-változtatását is. Arató András és a KFKI munkáján "
    "alapul.")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def build():
    return _load("brailab_addon_build", os.path.join(ADDON, "build.py"))


@pytest.fixture(scope="module")
def old_addons():
    return _load("brailab_old_addons_alone", os.path.join(ADDON, "globalPlugins", "brailabAddon", "oldAddons.py"))


def _stage(build, path, **how):
    """build.lay_out, or a skip where the engine is not built"""
    try:
        return build.lay_out(str(path), **how)
    except SystemExit as e:
        pytest.skip("cannot lay the add-on out here: %s" % e)


def _files(root):
    out = set()
    for dp, _dns, fns in os.walk(str(root)):
        for f in fns:
            out.add(os.path.relpath(os.path.join(dp, f), str(root)).replace(os.sep, "/"))
    return out


def _manifest(path):
    """A manifest's values: as NVDA reads them (configobj) when configobj is here, else its plain lines."""
    try:
        from configobj import ConfigObj
    except ImportError:
        with open(path, encoding="utf-8") as f:
            return dict((k, v.strip().strip('"')) for k, v in re.findall(r'(?m)^(\w+)\s*=\s*(.+)$', f.read()))
    with open(path, "rb") as f:
        return dict(ConfigObj(f, encoding="utf-8", default_encoding="utf-8"))


# ---- the manifest ---------------------------------------------------------------------------------------------------

def test_the_manifest_names_the_add_on_and_keeps_its_nvda_versions():
    m = _manifest(os.path.join(ADDON, "manifest.ini"))
    assert m["name"] == "brailab"
    assert m["minimumNVDAVersion"] == "2024.4" and m["lastTestedNVDAVersion"] == "2026.2"
    assert m["url"] == "https://github.com/tgeczy/pcf8200-speech"


def test_the_version_is_above_both_add_ons_it_replaces():
    version = tuple(int(x) for x in _manifest(os.path.join(ADDON, "manifest.ini"))["version"].split("."))
    assert version > (4, 0, 0) and version > (3, 1, 6)


def test_every_credit_of_both_add_ons_is_kept_as_it_was_written():
    author = _manifest(os.path.join(ADDON, "manifest.ini"))["author"]
    assert TTS_AUTHOR in author and EMULATED_AUTHOR in author
    # and nobody added: what is left when the two credits are taken out is the two synthesizers' names
    rest = author.replace(TTS_AUTHOR, "").replace(EMULATED_AUTHOR, "")
    assert rest == "Brailab PC: . Brailab PC (emulated, PCF8200): "


def test_both_descriptions_are_kept_in_both_languages():
    pytest.importorskip("configobj", reason="a description of several lines is read as NVDA reads it")
    english = _manifest(os.path.join(ADDON, "manifest.ini"))["description"]
    assert TTS_DESCRIPTION in english and EMULATED_DESCRIPTION in english
    hungarian = _manifest(os.path.join(ADDON, "locale", "hu", "manifest.ini"))
    assert sorted(hungarian) == ["description", "summary"], "NVDA takes nothing else from a translated manifest"
    assert TTS_DESCRIPTION_HU in hungarian["description"] and EMULATED_DESCRIPTION_HU in hungarian["description"]
    assert "beszédszintetizátorok" in hungarian["summary"]


# ---- the catalog ----------------------------------------------------------------------------------------------------

def _translatable(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    return {node.args[0].value for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
            and node.args and isinstance(node.args[0], ast.Constant)}


def test_the_one_catalog_holds_every_string_of_every_file_and_nothing_else(build):
    used = {"Brailab PC (emulated, C test)"}            # build.py --test puts it in the driver
    for rel in ("synthDrivers/brailab.py", "synthDrivers/brailabEmulated.py",
                "globalPlugins/brailabAddon/__init__.py", "globalPlugins/brailabAddon/oldAddons.py"):
        used |= _translatable(os.path.join(ADDON, *rel.split("/")))
    pairs = [p for p in build.parse_po(PO) if p[0]]
    assert len(pairs) == len(dict(pairs)), "a msgid twice: gettext would keep only one"
    assert set(dict(pairs)) == used, "update the .po with the code"
    assert all(hungarian for _english, hungarian in pairs), "an entry without a translation"


# ---- what build.py lays out ----------------------------------------------------------------------------------------

def test_nvda_would_list_the_two_synthesizers_and_nothing_else(build, tmp_path):
    """NVDA imports every module in synthDrivers whose name does not begin with an underscore, to list the
    synthesizers (synthDriverHandler.getSynthList), and logs an error for one that is not a driver.  The
    TTS.dll add-on's build script, as it last stood, put brailab_feed.py there; no package made that way was
    released."""
    drivers = _stage(build, tmp_path / "s")
    listed = sorted(name for _l, name, _p in pkgutil.iter_modules([str(tmp_path / "s" / "synthDrivers")])
                    if not name.startswith("_"))
    assert listed == sorted(drivers)
    assert set(drivers) <= set(DRIVERS) and "brailabEmulated" in drivers
    plugins = [name for _l, name, _p in pkgutil.iter_modules([str(tmp_path / "s" / "globalPlugins")])]
    assert plugins == ["brailabAddon"]


def test_the_shared_module_is_in_the_package_once(build, tmp_path):
    _stage(build, tmp_path / "s")
    copies = [f for f in _files(tmp_path / "s") if f.endswith("/brailab_feed.py")]
    assert copies == ["synthDrivers/_brailab_shared/brailab_feed.py"]
    for driver in ("brailabEmulated.py", "_brailab.py"):
        path = tmp_path / "s" / "synthDrivers" / driver
        if path.exists():
            assert "from ._brailab_shared import brailab_feed" in path.read_text(encoding="utf-8")


def test_in_the_package_the_tts_binding_gets_the_shared_module_as_a_package_member(build, tmp_path, monkeypatch):
    """_brailab.py as NVDA (and NVDA's 32-bit host) imports it: synthDrivers._brailab, whose feed module is then
    synthDrivers._brailab_shared.brailab_feed and not a second copy loaded by its path."""
    if build.tts_missing():
        pytest.skip("TTS.dll and its data files are not in the repository")
    _stage(build, tmp_path / "s", tts=True)
    for name in [k for k in sys.modules if k == "synthDrivers" or k.startswith("synthDrivers.")]:
        monkeypatch.delitem(sys.modules, name)
    package = type(sys)("synthDrivers")
    package.__path__ = [str(tmp_path / "s" / "synthDrivers")]
    monkeypatch.setitem(sys.modules, "synthDrivers", package)
    try:
        binding = importlib.import_module("synthDrivers._brailab")
        assert binding._first is sys.modules["synthDrivers._brailab_shared.brailab_feed"]
        assert binding._first.FirstFeed and binding.check() is True
    finally:
        for name in [k for k in sys.modules if k.startswith("synthDrivers.")]:
            del sys.modules[name]


def test_the_drivers_keep_their_ids(build, tmp_path):
    """NVDA files a synthesizer's settings under its id: [speech][brailab], [speech][brailabEmulated]."""
    for driver in DRIVERS:
        with open(os.path.join(ADDON, "synthDrivers", driver + ".py"), encoding="utf-8") as f:
            names = set(re.findall(r'(?m)^\s+name = "(\w+)"', f.read()))
        assert names == {driver}


def test_without_the_tts_files_the_plain_build_stops_and_says_which(build, tmp_path, monkeypatch):
    monkeypatch.setattr(build, "tts_missing", lambda: ["Brailab/TTS.dll", "Brailab/BINADATA.BIN"])
    with pytest.raises(SystemExit) as stopped:
        build.lay_out(str(tmp_path / "s"), tts=True)
    assert "Brailab/TTS.dll, Brailab/BINADATA.BIN" in str(stopped.value) and "--without-tts" in str(stopped.value)
    assert not (tmp_path / "s").exists(), "nothing is laid out for a build that stops"


def test_without_tts_the_driver_is_left_out_whole_and_its_old_add_on_is_left_alone(build, old_addons, tmp_path):
    """build.py --without-tts.  The plug-in then offers to remove the emulated add-on only: this package cannot
    replace the TTS.dll one."""
    assert _stage(build, tmp_path / "s", tts=False) == ["brailabEmulated"]
    files = _files(tmp_path / "s")
    for f in build.TTS_FILES:
        assert "synthDrivers/" + f not in files
    assert not any(f.lower().endswith(("tts.dll", ".bin")) for f in files)
    assert not old_addons.carries("BraiLab PC Beszédszintetizátor", str(tmp_path / "s"))
    assert old_addons.carries("brailabEmulated", str(tmp_path / "s"))


def test_with_the_tts_files_the_package_replaces_both_older_add_ons(build, old_addons, tmp_path):
    if build.tts_missing():
        pytest.skip("TTS.dll and its data files are not in the repository")
    assert _stage(build, tmp_path / "s", tts=True) == ["brailab", "brailabEmulated"]
    assert old_addons.carries("BraiLab PC Beszédszintetizátor", str(tmp_path / "s"))
    assert old_addons.carries("brailabEmulated", str(tmp_path / "s"))


def test_what_the_plug_in_looks_for_is_what_the_build_lays_out(build, old_addons, tmp_path):
    """Two lists of the same files, in build.py and in oldAddons.py: a file renamed in one and not the other
    would quietly stop the removal being offered."""
    _stage(build, tmp_path / "s", tts=False)
    files = _files(tmp_path / "s")
    assert set(old_addons.REPLACED["brailabEmulated"]) <= files
    wanted = set(old_addons.REPLACED["BraiLab PC Beszédszintetizátor"])
    assert {"synthDrivers/" + f for f in build.TTS_FILES} <= wanted
    assert wanted - {"synthDrivers/" + f for f in build.TTS_FILES} <= files


def test_the_test_build_shares_no_module_name_with_the_release(build, tmp_path):
    """build.py --test installs beside the released add-on: all add-ons are one Python process, and a module
    name both had would be whichever loaded first."""
    assert _stage(build, tmp_path / "release", tts=False) == ["brailabEmulated"]
    assert _stage(build, tmp_path / "test", test=True) == ["brailabEmulatedC"]

    def modules(stage):
        out = set()
        for package in ("synthDrivers", "globalPlugins"):
            folder = stage / package
            if folder.is_dir():
                out |= {package + "." + name for _l, name, _p in pkgutil.iter_modules([str(folder)])}
        return out
    assert modules(tmp_path / "test") == {"synthDrivers.brailabEmulatedC", "synthDrivers._brailab_native_test",
                                          "synthDrivers._brailab_shared_test"}
    assert not modules(tmp_path / "test") & modules(tmp_path / "release")
    assert not (tmp_path / "test" / "globalPlugins").exists(), "a test build removes nobody's add-on"
    assert _manifest(str(tmp_path / "test" / "manifest.ini"))["name"] == "brailabEmulatedC"
    driver = (tmp_path / "test" / "synthDrivers" / "brailabEmulatedC.py").read_text(encoding="utf-8")
    assert "from ._brailab_native_test import brailab_voice" in driver
    assert "from ._brailab_shared_test import brailab_feed" in driver


@pytest.mark.parametrize("flag, name", [
    ("--without-tts", "brailab-%s-without-tts.nvda-addon"),
    ("--test", "brailabEmulatedC-%s.nvda-addon"),
    (None, "brailab-%s.nvda-addon"),
])
def test_the_package_file(build, tmp_path, monkeypatch, capsys, flag, name):
    """build.py as it is run: the file's name says what it is, and it holds no cache and no stage."""
    if flag is None and build.tts_missing():
        pytest.skip("TTS.dll and its data files are not in the repository")
    monkeypatch.setattr(build, "OUT_DIR", str(tmp_path))
    monkeypatch.setattr(build, "compile_locales", lambda folder: {})     # leave the repository's nvda.mo alone
    monkeypatch.setattr(sys, "argv", ["build.py"] + ([flag] if flag else []))
    try:
        build.main()
    except SystemExit as e:
        pytest.skip("cannot build the add-on here: %s" % e)
    assert os.listdir(str(tmp_path)) == [name % build.version()]
    with zipfile.ZipFile(str(tmp_path / (name % build.version()))) as z:
        names = set(z.namelist())
    assert "manifest.ini" in names and "archive/TALKHUN0.COM" in names
    assert "locale/hu/LC_MESSAGES/nvda.mo" in names and "locale/hu/manifest.ini" in names
    assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
    assert ("synthDrivers/brailab.py" in names) == (flag is None)
    assert ("synthDrivers/Brailab/TTS.dll" in names) == (flag is None)
    assert ("globalPlugins/brailabAddon/oldAddons.py" in names) == (flag != "--test")
    said = capsys.readouterr().out
    assert ("WITHOUT the Brailab PC (TTS.dll) driver" in said) == (flag == "--without-tts")


def test_an_unknown_argument_builds_nothing(build, tmp_path, monkeypatch):
    monkeypatch.setattr(build, "OUT_DIR", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["build.py", "--no-tts"])
    with pytest.raises(SystemExit):
        build.main()
    assert os.listdir(str(tmp_path)) == []
