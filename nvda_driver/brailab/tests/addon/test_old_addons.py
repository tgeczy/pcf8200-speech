# -*- coding: utf-8 -*-
"""The add-ons this one replaces: what is asked, what is removed, and that nothing else is touched.

The plug-in (globalPlugins/brailabAddon) is loaded as NVDA loads it, as a member of the globalPlugins package,
with just enough of NVDA standing in: an addonHandler that lists add-ons, a message box that answers from a
script, a timer that does not wait.  No NVDA, no configuration folder and no add-on on this machine is touched.

The add-ons here are stand-ins that do what NVDA's Addon does (addonHandler/__init__.py, requestRemove: the name
goes into the pending-removal state; addonStore/models/status.py, isPendingRemove: reads it back).
"""
import ast
import gettext
import importlib
import importlib.util
import io
import os
import sys
import types
import unicodedata

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(os.path.dirname(HERE))              # nvda_driver/brailab
PLUGINS = os.path.join(ADDON, "globalPlugins")
PO = os.path.join(ADDON, "locale", "hu", "LC_MESSAGES", "nvda.po")
sys.path.insert(0, os.path.dirname(ADDON))                  # nvda_driver: po2mo
import po2mo  # noqa: E402

TTS_ADDON = "BraiLab PC Beszédszintetizátor"
EMULATED_ADDON = "brailabEmulated"
YES, NO = 2, 8                                              # wx.YES, wx.NO


class FakeAddon(object):
    """An installed add-on, as far as the plug-in can tell."""

    def __init__(self, name, summary=None, version="1.0", refuses=False):
        self.name = name
        self.version = version
        self.manifest = {"summary": summary or name}
        self.isPendingRemove = False
        self.requests = 0
        self._refuses = refuses

    def requestRemove(self):
        if self._refuses:
            raise RuntimeError("NVDA would not")
        self.requests += 1
        self.isPendingRemove = True


class Log(object):
    def __init__(self):
        self.lines = []

    def info(self, msg, *a, **k):
        self.lines.append(("info", msg))

    def warning(self, msg, *a, **k):
        self.lines.append(("warning", msg))

    def error(self, msg, *a, **k):
        self.lines.append(("error", msg))

    def debug(self, msg, *a, **k):
        self.lines.append(("debug", msg))

    debugWarning = debug

    def at(self, level):
        return [m for lv, m in self.lines if lv == level]


class Forbidden(types.ModuleType):
    """A module of NVDA's the plug-in has no business with: any use fails the test."""

    def __getattr__(self, name):
        if name.startswith("__"):               # what Python and pytest themselves look at
            raise AttributeError(name)
        raise AssertionError("the plug-in reached for %s.%s" % (self.__dict__["__name__"], name))


class Nvda(object):
    """The stand-ins, and what happened to them."""

    def __init__(self):
        self.addons = []            # what addonHandler.getRunningAddons() lists
        self.listed = 0             # how often it was asked
        self.answers = []           # the message boxes' answers, in order
        self.boxes = []             # (text, title, style) of each box shown
        self.restarts = 0
        self.timers = []            # (seconds, function) of each timer started
        self.cancelled = 0
        self.menu = []              # the items in NVDA's Tools menu that are this add-on's
        self.handlers = {}          # menu item -> what a click on it calls
        self.no_menu = False        # NVDA's interface is not there to put a menu item in
        self.log = Log()
        self.args = types.SimpleNamespace(secure=False, launcher=False)

    def fire(self):
        """the timer comes due"""
        for _seconds, function in self.timers:
            function()

    def click(self):
        """the user chooses the Tools menu item"""
        (item,) = self.menu
        self.handlers[item](None)


class MenuItem(object):
    def __init__(self, n, label, help_text):
        self.n, self.label, self.help, self.Id, self.destroyed = n, label, help_text, 1000 + len(n.menu), False

    def Destroy(self):
        self.destroyed = True


def _carried(tmp_path, *old_names):
    """A folder holding the files of the drivers that replace these add-ons: this add-on, as far as
    oldAddons.carries() looks."""
    from_plugin = _logic_alone()
    for name in old_names:
        for rel in from_plugin.REPLACED[name]:
            path = tmp_path.joinpath(*rel.split("/"))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x")
    return str(tmp_path)


def _logic_alone():
    """oldAddons.py by its path, with no NVDA at all (it needs none)"""
    spec = importlib.util.spec_from_file_location(
        "brailab_old_addons_alone", os.path.join(PLUGINS, "brailabAddon", "oldAddons.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def nvda(monkeypatch, tmp_path):
    """The plug-in package under stand-ins; this add-on carries both drivers unless a test says otherwise.
    -> (the Nvda record, the globalPlugins.brailabAddon module)"""
    n = Nvda()

    def mod(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, m)
        return m

    def forget():
        for name in [k for k in sys.modules if k == "globalPlugins" or k.startswith("globalPlugins.")]:
            del sys.modules[name]
    forget()
    pkg = mod("globalPlugins")
    pkg.__path__ = [PLUGINS]
    mod("globalPluginHandler", GlobalPlugin=type("GlobalPlugin", (object,), {
        "__init__": lambda self: None, "terminate": lambda self: None}))
    mod("globalVars", appArgs=n.args)
    mod("logHandler", log=n.log)

    def getRunningAddons():
        n.listed += 1
        return iter(list(n.addons))
    mod("addonHandler", getRunningAddons=getRunningAddons)       # no initTranslation: the English text

    def messageBox(text, title=None, style=0, parent=None):
        n.boxes.append((text, title, style))
        return n.answers.pop(0) if n.answers else NO

    class ToolsMenu(object):
        def Append(self, item_id, label, help_text=""):
            item = MenuItem(n, label, help_text)
            n.menu.append(item)
            return item

        def Remove(self, item_id):
            (item,) = [i for i in n.menu if i.Id == item_id]
            n.menu.remove(item)

    class Tray(object):
        toolsMenu = ToolsMenu()

        def Bind(self, event, handler, item):
            n.handlers[item] = handler

    class Frame(object):
        @property
        def sysTrayIcon(self):
            if n.no_menu:
                raise AttributeError("sysTrayIcon")
            return Tray()
    mod("gui", messageBox=messageBox, mainFrame=Frame())
    mod("wx", YES=YES, NO=NO, YES_NO=YES | NO, OK=4, ICON_WARNING=256, ID_ANY=-1, EVT_MENU=object(),
        CallAfter=lambda f, *a, **k: f(*a, **k))

    def restart():
        n.restarts += 1
    mod("core", restart=restart)
    # nothing of the user's settings or of the synthesizers is the plug-in's to touch
    for name in ("config", "synthDriverHandler", "speech", "synthDrivers"):
        monkeypatch.setitem(sys.modules, name, Forbidden(name))

    plugin = importlib.import_module("globalPlugins.brailabAddon")

    class Timer(object):
        def __init__(self, seconds, function):
            n.timers.append((seconds, function))

        def start(self):
            pass

        def cancel(self):
            n.cancelled += 1
    monkeypatch.setattr(plugin, "threading", types.SimpleNamespace(Timer=Timer))
    base = _carried(tmp_path, TTS_ADDON, EMULATED_ADDON)
    monkeypatch.setattr(plugin.oldAddons, "addon_dir", lambda: base)
    yield n, plugin
    forget()


def _installed():
    """NVDA with both older add-ons, this add-on, the test build, and two that have nothing to do with it."""
    return [FakeAddon("brailab", "BraiLab PC Hungarian speech synthesizers for NVDA", "5.0.0"),
            FakeAddon(TTS_ADDON, "BraiLab PC Hungarian speech synthesizer for NVDA", "3.1.5"),
            FakeAddon(EMULATED_ADDON, "BraiLab PC (emulated, PCF8200)", "3.2.2"),
            FakeAddon("brailabEmulatedC", "BraiLab PC (emulated, C test)", "4.0.0"),
            FakeAddon("tgSpeechBox"),
            FakeAddon("Brailab Extras")]


def _names(addons):
    return [a.name for a in addons]


# ---- which add-ons ------------------------------------------------------------------------------------------------

def test_the_two_released_names_and_no_other():
    old = _logic_alone()
    assert set(old.REPLACED) == {TTS_ADDON, EMULATED_ADDON}


def test_this_add_on_does_not_replace_itself():
    with open(os.path.join(ADDON, "manifest.ini"), encoding="utf-8") as f:
        own = [ln.split("=", 1)[1].strip() for ln in f if ln.startswith("name =")]
    assert own == ["brailab"]
    old = _logic_alone()
    assert old._key(own[0]) not in old._REPLACED


def test_only_the_replaced_add_ons_are_found(nvda):
    n, plugin = nvda
    n.addons = _installed()
    found = plugin.oldAddons.running(n.log)
    assert _names(found) == [TTS_ADDON, EMULATED_ADDON]
    assert all(a.requests == 0 and not a.isPendingRemove for a in n.addons), "looking must change nothing"


def test_the_accented_name_matches_however_it_is_spelt(nvda, tmp_path):
    """NVDA holds add-on names without regard to case (CaseInsensitiveSet); and a manifest may spell é and á
    as a letter and a combining accent."""
    n, plugin = nvda
    decomposed = unicodedata.normalize("NFD", TTS_ADDON)
    assert decomposed != TTS_ADDON
    n.addons = [FakeAddon(decomposed), FakeAddon(TTS_ADDON.upper()), FakeAddon("BRAILABEMULATED")]
    assert len(plugin.oldAddons.running(n.log)) == 3


def test_an_add_on_already_marked_for_removal_is_not_found(nvda):
    n, plugin = nvda
    n.addons = _installed()
    n.addons[1].isPendingRemove = True
    assert _names(plugin.oldAddons.running(n.log)) == [EMULATED_ADDON]


@pytest.mark.parametrize("carried, offered", [
    ((EMULATED_ADDON,), [EMULATED_ADDON]),          # build.py --without-tts: no Brailab PC driver in the package
    ((TTS_ADDON,), [TTS_ADDON]),
    ((), []),
])
def test_an_add_on_is_left_alone_unless_this_package_carries_its_driver(nvda, tmp_path, monkeypatch,
                                                                         carried, offered):
    """A package without the TTS.dll driver must not take away the add-on that has it."""
    n, plugin = nvda
    base = _carried(tmp_path / "partial", *carried)
    monkeypatch.setattr(plugin.oldAddons, "addon_dir", lambda: base)
    n.addons = _installed()
    assert _names(plugin.oldAddons.running(n.log)) == offered
    left = {TTS_ADDON, EMULATED_ADDON} - set(offered)
    assert len([m for m in n.log.at("info") if "left alone" in m]) == len(left)


def test_one_missing_file_is_not_carrying_the_driver(nvda, tmp_path):
    n, plugin = nvda
    base = _carried(tmp_path / "whole", TTS_ADDON, EMULATED_ADDON)
    assert plugin.oldAddons.carries(TTS_ADDON, base) and plugin.oldAddons.carries(EMULATED_ADDON, base)
    os.remove(os.path.join(base, "synthDrivers", "Brailab", "BINAHANK.BIN"))
    assert not plugin.oldAddons.carries(TTS_ADDON, base)
    assert plugin.oldAddons.carries(EMULATED_ADDON, base)
    assert not plugin.oldAddons.carries("tgSpeechBox", base)


def test_a_failure_to_list_the_add_ons_is_logged_and_nothing_more(nvda, monkeypatch):
    n, plugin = nvda

    def broken():
        raise RuntimeError("no add-ons today")
    monkeypatch.setattr(sys.modules["addonHandler"], "getRunningAddons", broken)
    assert plugin.oldAddons.running(n.log) == []
    assert len(n.log.at("error")) == 1
    assert plugin.GlobalPlugin()._timer is None and n.timers == []


# ---- the plug-in at NVDA's start --------------------------------------------------------------------------------

def test_without_an_older_add_on_nothing_happens(nvda):
    n, plugin = nvda
    n.addons = [a for a in _installed() if a.name not in (TTS_ADDON, EMULATED_ADDON)]
    p = plugin.GlobalPlugin()
    assert p._timer is None and n.timers == [] and n.boxes == [] and n.log.at("warning") == []
    assert n.menu == [], "a menu item with nothing to ask about"
    p._ask()                                    # even if it were asked to
    assert n.boxes == [] and n.restarts == 0
    assert all(a.requests == 0 for a in n.addons)
    p.terminate()


def test_the_question_waits_and_is_then_asked_once(nvda):
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()
    assert [s for s, _f in n.timers] == [plugin.DELAY] and n.boxes == [], "asked before NVDA's interface is up"
    assert len(n.log.at("warning")) == 1 and TTS_ADDON in n.log.at("warning")[0]
    n.answers = [NO]
    n.fire()
    assert len(n.boxes) == 1
    text, title, style = n.boxes[0]
    assert title == "BraiLab PC" and style & (YES | NO) == (YES | NO)
    assert "3.1.5" in text and "3.2.2" in text and "{" not in text
    p.terminate()


def test_a_no_removes_nothing_and_is_asked_again_at_the_next_start(nvda):
    n, plugin = nvda
    n.addons = _installed()
    plugin.GlobalPlugin()
    n.answers = [NO]
    n.fire()
    assert all(a.requests == 0 and not a.isPendingRemove for a in n.addons)
    assert n.restarts == 0 and len(n.boxes) == 1
    del n.timers[:]
    plugin.GlobalPlugin()                       # NVDA's next start
    assert len(n.timers) == 1


def test_a_yes_marks_exactly_the_two_and_offers_the_restart(nvda):
    n, plugin = nvda
    n.addons = _installed()
    plugin.GlobalPlugin()
    n.answers = [YES, NO]                       # remove them; do not restart now
    n.fire()
    assert {a.name: a.requests for a in n.addons} == {
        "brailab": 0, TTS_ADDON: 1, EMULATED_ADDON: 1, "brailabEmulatedC": 0, "tgSpeechBox": 0,
        "Brailab Extras": 0}
    assert len(n.boxes) == 2 and "Restart NVDA now?" in n.boxes[1][0] and "{" not in n.boxes[1][0]
    assert n.restarts == 0


def test_a_yes_to_the_restart_restarts_nvda_once(nvda):
    n, plugin = nvda
    n.addons = _installed()
    plugin.GlobalPlugin()
    n.answers = [YES, YES]
    n.fire()
    assert n.restarts == 1


def test_it_runs_once(nvda):
    """Marked for removal is settled: no second question, no second request, in this session (plug-ins
    reloaded) or from a timer that comes due twice."""
    n, plugin = nvda
    n.addons = _installed()
    plugin.GlobalPlugin()
    n.answers = [YES, NO]
    n.fire()
    assert len(n.boxes) == 2
    n.fire()                                    # the same timer again
    del n.timers[:]
    p = plugin.GlobalPlugin()                   # plug-ins reloaded without a restart
    assert p._timer is None and n.timers == []
    p._ask()
    assert len(n.boxes) == 2, "asked again about a decision already made"
    assert [a.requests for a in n.addons if a.name in (TTS_ADDON, EMULATED_ADDON)] == [1, 1]


def test_one_older_add_on_alone_is_asked_about_alone(nvda):
    n, plugin = nvda
    n.addons = [a for a in _installed() if a.name != TTS_ADDON]
    plugin.GlobalPlugin()
    n.answers = [YES, NO]
    n.fire()
    assert n.boxes[0][0].startswith("This older add-on is still installed:\nBraiLab PC (emulated, PCF8200) 3.2.2\n")
    assert {a.name: a.requests for a in n.addons}[EMULATED_ADDON] == 1
    assert sum(a.requests for a in n.addons) == 1


def test_an_add_on_nvda_will_not_mark_is_named_and_the_other_still_goes(nvda):
    n, plugin = nvda
    n.addons = [FakeAddon(TTS_ADDON, "the TTS.dll one", "3.1.5", refuses=True),
                FakeAddon(EMULATED_ADDON, "the emulated one", "3.2.2")]
    plugin.GlobalPlugin()
    n.answers = [YES, NO, NO]
    n.fire()
    assert len(n.boxes) == 3
    refused, restart = n.boxes[1], n.boxes[2]
    assert "could not mark" in refused[0] and "the TTS.dll one 3.1.5" in refused[0]
    assert "the emulated one" not in refused[0] and not refused[2] & NO, "that box is not a question"
    assert "the emulated one 3.2.2" in restart[0] and "the TTS.dll one" not in restart[0]
    assert n.addons[1].requests == 1 and len(n.log.at("error")) == 1


def test_when_nvda_marks_none_no_restart_is_offered(nvda):
    n, plugin = nvda
    n.addons = [FakeAddon(EMULATED_ADDON, refuses=True)]
    plugin.GlobalPlugin()
    n.answers = [YES, YES]
    n.fire()
    assert len(n.boxes) == 2 and "could not mark" in n.boxes[1][0]
    assert n.restarts == 0


@pytest.mark.parametrize("where", ["secure", "launcher"])
def test_nothing_on_a_secure_screen_or_in_the_installer(nvda, where):
    n, plugin = nvda
    n.addons = _installed()
    setattr(n.args, where, True)
    p = plugin.GlobalPlugin()
    assert p._timer is None and n.timers == [] and n.listed == 0 and n.boxes == [] and n.menu == []
    p.terminate()


def test_terminate_cancels_a_question_not_yet_asked(nvda):
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()
    p.terminate()
    assert n.cancelled == 1 and p._timer is None
    p.terminate()                               # NVDA may terminate twice
    assert n.cancelled == 1


def test_an_error_while_asking_is_logged_not_raised(nvda, monkeypatch):
    """It runs inside a wx handler, where an exception would only be a line in the log nobody reads; and the
    add-ons must be as they were."""
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()

    def broken(*a, **k):
        raise RuntimeError("no window")
    monkeypatch.setattr(sys.modules["gui"], "messageBox", broken)
    p._ask()
    assert len(n.log.at("error")) == 1
    assert all(a.requests == 0 for a in n.addons)


# ---- a question that was missed, or answered No: the Tools menu ---------------------------------------------------

def test_while_an_older_add_on_is_there_the_tools_menu_can_ask(nvda):
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()
    assert [i.label for i in n.menu] == ["Remove the older BraiLab add-ons..."] and n.menu[0].help
    n.answers = [NO]
    n.fire()                                    # the question at start-up: No
    assert len(n.menu) == 1, "after a No the question must still be within reach"
    n.answers = [YES, NO]
    n.click()
    assert len(n.boxes) == 3 and n.boxes[1][0] == n.boxes[0][0], "the menu asks the same question"
    assert [a.requests for a in n.addons if a.name in (TTS_ADDON, EMULATED_ADDON)] == [1, 1]
    assert n.menu == [], "settled: the item goes"
    p.terminate()


def test_asked_from_the_menu_first_the_timer_does_not_ask_again(nvda):
    n, plugin = nvda
    n.addons = _installed()
    plugin.GlobalPlugin()
    n.answers = [NO]
    n.click()
    assert n.cancelled == 1 and len(n.boxes) == 1


def test_a_second_question_is_not_opened_over_the_first(nvda):
    """The message box is modal but NVDA's main loop goes on under it: the timer coming due, or the menu
    chosen again, while it is open."""
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()
    inner = []

    def box(text, title=None, style=0, parent=None):
        n.boxes.append((text, title, style))
        if len(n.boxes) == 1:
            p._ask()                            # comes due while the first is open
            inner.append(len(n.boxes))
        return NO
    sys.modules["gui"].messageBox = box
    p._ask()
    assert inner == [1] and len(n.boxes) == 1


def test_terminate_takes_the_menu_item_away(nvda):
    """or reloading the plug-ins would leave two"""
    n, plugin = nvda
    n.addons = _installed()
    p = plugin.GlobalPlugin()
    item = n.menu[0]
    p.terminate()
    assert n.menu == [] and item.destroyed
    plugin.GlobalPlugin()
    assert len(n.menu) == 1


def test_without_a_menu_the_question_is_still_asked(nvda):
    n, plugin = nvda
    n.addons = _installed()
    n.no_menu = True
    p = plugin.GlobalPlugin()
    assert n.menu == [] and len(n.log.at("error")) == 1 and len(n.timers) == 1
    n.answers = [YES, NO]
    n.fire()
    assert [a.requests for a in n.addons if a.name in (TTS_ADDON, EMULATED_ADDON)] == [1, 1]
    p.terminate()


# ---- the words ------------------------------------------------------------------------------------------------------

def _translatable(path):
    """every string a file hands to _(), as Python reads it (adjacent literals joined)"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    return [node.args[0].value for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
            and node.args and isinstance(node.args[0], ast.Constant)]


def _hungarian():
    return gettext.GNUTranslations(io.BytesIO(po2mo.mo_bytes(po2mo.parse_po(PO))))


def test_every_question_has_a_hungarian_translation_with_its_placeholders():
    strings = _translatable(os.path.join(PLUGINS, "brailabAddon", "oldAddons.py"))
    assert len(strings) == 6
    catalog = _hungarian()
    for english in strings:
        hungarian = catalog.gettext(english)
        assert hungarian != english, "not translated: %r" % english[:50]
        # the four messages name the add-ons; the Tools menu item's label and help do not
        assert english.count("{names}") == hungarian.count("{names}") == (0 if "\n" not in english else 1)
        assert english.endswith("...") == hungarian.endswith("...")
        assert english.count("\n") == hungarian.count("\n"), "the lines differ: %r" % english[:50]


def test_the_plug_in_itself_has_no_text_to_translate():
    assert _translatable(os.path.join(PLUGINS, "brailabAddon", "__init__.py")) == []


def test_a_hungarian_nvda_is_asked_in_hungarian(monkeypatch):
    """addonHandler.initTranslation() as NVDA's does it: the catalog's gettext as `_` in the calling module."""
    catalog = _hungarian()
    fake = types.ModuleType("addonHandler")

    def initTranslation():
        sys._getframe(1).f_globals["_"] = catalog.gettext
    fake.initTranslation = initTranslation
    monkeypatch.setitem(sys.modules, "addonHandler", fake)
    old = _logic_alone()
    one = [FakeAddon(EMULATED_ADDON, "BraiLab PC (emulált, PCF8200)", "3.2.2")]
    two = one + [FakeAddon(TTS_ADDON, "BraiLab PC magyar beszédszintetizátor az NVDA-hoz", "3.1.5")]
    assert old.question(one).startswith("Ez a régebbi bővítmény még telepítve van:\nBraiLab PC (emulált, PCF8200) 3.2.2\n")
    assert old.question(two).startswith("Ezek a régebbi bővítmények még telepítve vannak:\n")
    assert old.restart_question(two).endswith("Szeretné most újraindítani az NVDA-t?")
    for text in (old.question(one), old.question(two), old.not_removed(two), old.restart_question(one)):
        assert "{" not in text and "}" not in text


def test_in_english_every_message_formats(nvda):
    n, plugin = nvda
    old = plugin.oldAddons
    one = [FakeAddon(EMULATED_ADDON, "BraiLab PC (emulated, PCF8200)", "3.2.2")]
    two = one + [FakeAddon(TTS_ADDON, "BraiLab PC Hungarian speech synthesizer for NVDA", "3.1.5")]
    assert old.question([]) == ""
    assert "Remove the older add-on now?" in old.question(one)
    assert "Remove the older add-ons now?" in old.question(two)
    assert old.question(two).count("\n") == old.question(one).count("\n") + 1, "one add-on to a line"
    for text in (old.question(one), old.question(two), old.not_removed(two), old.restart_question(one)):
        assert "{" not in text and "}" not in text


def test_an_add_on_without_a_summary_is_called_by_its_name():
    old = _logic_alone()
    bare = types.SimpleNamespace(name=EMULATED_ADDON)
    assert old.label(bare) == EMULATED_ADDON
    assert old.label(FakeAddon(EMULATED_ADDON, "", "3.2.2")) == EMULATED_ADDON + " 3.2.2"
