# -*- coding: utf-8 -*-
"""The add-ons this one replaces, and removing them.

Before this add-on there were two: "BraiLab PC Beszédszintetizátor" (synthDrivers/brailab.py, the TTS.dll voice)
and "brailabEmulated" (synthDrivers/brailabEmulated.py).  This add-on carries both drivers under the same ids,
so NVDA's saved settings ([speech][brailab], [speech][brailabEmulated]) apply as they are: no setting is moved,
and nothing here reads or writes NVDA's configuration.

What has to go is the older add-on itself.  NVDA's manifest has no field that says one add-on replaces another,
so nothing stops both being installed, and each running add-on's synthDrivers folder is put at the front of the
package path in turn (addonHandler.Addon.addToPackagePath): one copy of brailab.py hides the other, by the order
the add-ons folder is listed in, and nothing says which one speaks.

So, as in panthera-speech (globalPlugins/pantheraData.py) and ssi263-speech (globalPlugins/ssi263Speech): the
older add-ons that are running are named and the user is asked; on a Yes each is marked with NVDA's own
Addon.requestRemove(), which removes it when NVDA next starts, and a restart is offered.  Nothing is removed
without the Yes: they are the user's add-ons.  A No leaves them, and the question comes again at every start
until it is settled (panthera-speech's rule: no "do not ask again", because the state it is about has not gone
away), and meanwhile NVDA's Tools menu has an item that asks it on purpose, for a question that was missed.  An
add-on already marked for removal is not asked about and not marked again.

Until the Yes and the restart both add-ons are installed, and NVDA speaks as before: whichever copy of a driver
is first on the package path is a whole one, with its own modules beside it, because this add-on's private
packages have names no earlier add-on used (tests/addon/test_both_installed.py).  NVDA loads its synthesizer
before any global plug-in (core.main), so the question is spoken by the voice the user already had.

An older add-on is offered only when THIS package carries, whole, the driver that replaces it.  A package built
without TTS.dll (build.py --without-tts) has no Brailab PC driver, and must leave the TTS.dll add-on alone.  That
is judged from this add-on's own files, never by importing synthDrivers.brailab: while the older add-on is
installed, that import may be the older copy.

Only add-ons that are running count (as in panthera-speech): a disabled one puts nothing on the package path.

No NVDA module is needed to import this file, so the tests drive it on stand-ins.
"""
import os
import unicodedata

try:
    import addonHandler
    addonHandler.initTranslation()
except Exception:                     # outside an installed add-on (the tests): the English text
    def _(text):
        return text

#: Shown as the title of each message box.  A name, so it is not translated.
TITLE = "BraiLab PC"

#: The manifest name of every add-on this one replaces -> the files of the driver that replaces it, from this
#: add-on's folder.  Both names are the only ones the two add-ons were ever released under (every package of
#: the releases v2.00 to v3.2.2).  The test build "brailabEmulatedC" is not here: it was never released, and
#: its driver and packages have names of their own, so it hides nothing.
REPLACED = {
    "BraiLab PC Beszédszintetizátor": (
        "synthDrivers/brailab.py",
        "synthDrivers/_brailab.py",
        "synthDrivers/_brailab_shared/brailab_feed.py",
        "synthDrivers/brailab_wrapper.dll",
        "synthDrivers/Brailab/TTS.dll",
        "synthDrivers/Brailab/BINADATA.BIN",
        "synthDrivers/Brailab/BINAHANK.BIN",
    ),
    "brailabEmulated": (
        "synthDrivers/brailabEmulated.py",
        "synthDrivers/_brailab_shared/brailab_feed.py",
        "synthDrivers/_brailab_native/brailab_voice.py",
        "synthDrivers/_brailab_native/_bin/x64/talkhun.dll",
        "synthDrivers/_brailab_native/_bin/x86/talkhun.dll",
        "archive/TALKHUN0.COM",
    ),
}


def _key(name):
    """An add-on's name as NVDA compares names: without regard to case (its state sets are case-insensitive, as
    the folders the add-ons live in are); and with the accented letters in one form, however a manifest spelt them."""
    return unicodedata.normalize("NFC", name or "").casefold()


_REPLACED = {_key(name): files for name, files in REPLACED.items()}


def addon_dir():
    """this add-on's own folder: <add-on>/globalPlugins/brailabAddon/oldAddons.py"""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def carries(old_name, base=None):
    """True when this add-on has, whole, the driver that replaces the add-on named old_name."""
    files = _REPLACED.get(_key(old_name))
    if not files:
        return False
    base = base or addon_dir()
    return all(os.path.isfile(os.path.join(base, *f.split("/"))) for f in files)


def replaced(addons, base=None, log=None):
    """Of these add-ons, the ones to ask about: an add-on this one replaces, not yet marked for removal, whose
    driver this package carries.  Every other add-on is passed over untouched."""
    out = []
    for addon in addons:
        name = getattr(addon, "name", None)
        if _key(name) not in _REPLACED or getattr(addon, "isPendingRemove", False):
            continue
        if not carries(name, base):
            if log is not None:
                log.info("BraiLab PC: the older add-on %s is left alone: this package does not carry the "
                         "synthesizer that replaces it" % name)
            continue
        out.append(addon)
    return out


def running(log=None, base=None):
    """The replaced add-ons that NVDA is running now (replaced(), over addonHandler.getRunningAddons())."""
    try:
        import addonHandler
        return replaced(list(addonHandler.getRunningAddons()), base, log)
    except Exception:
        # Not worth breaking NVDA's start for: the user is not asked, which is where they were without this.
        if log is not None:
            log.error("BraiLab PC: could not look for the older add-ons", exc_info=True)
        return []


def label(addon):
    """An add-on as the Add-on Store lists it: its summary, and its version."""
    name = getattr(addon, "name", "")
    try:
        summary = addon.manifest.get("summary") or name
    except Exception:
        summary = name
    version = getattr(addon, "version", None)
    return "%s %s" % (summary, version) if version else summary


def _lines(addons):
    return "\n".join(label(a) for a in addons)


def question(addons):
    """The question for these add-ons; the empty string when there is none to ask about."""
    if not addons:
        return ""
    if len(addons) == 1:
        # Translators: asked when NVDA starts and an older BraiLab add-on is still installed. {names} is that
        # add-on's name and version, on a line of its own.
        text = _("This older add-on is still installed:\n{names}\n\n"
                 "This add-on now carries its synthesizer under the same name, so your voice settings stay as "
                 "they are. While both are installed, NVDA may go on loading the older copy.\n\n"
                 "Remove the older add-on now? It is removed when NVDA restarts.")
    else:
        # Translators: asked when NVDA starts and both older BraiLab add-ons are still installed. {names} is
        # their names and versions, one on each line.
        text = _("These older add-ons are still installed:\n{names}\n\n"
                 "This add-on now carries their synthesizers under the same names, so your voice settings stay "
                 "as they are. While they are installed, NVDA may go on loading the older copies.\n\n"
                 "Remove the older add-ons now? They are removed when NVDA restarts.")
    return text.format(names=_lines(addons))


def not_removed(addons):
    # Translators: shown when NVDA refused to mark an older add-on for removal. {names} is one add-on's name and
    # version on each line.
    return _("NVDA could not mark for removal:\n{names}\n\n"
             "To remove by hand, open the Add-on Store from the Tools menu and look under Installed add-ons."
             ).format(names=_lines(addons))


def menu_label():
    # Translators: an item in NVDA's Tools menu, there while an older BraiLab add-on is still installed.
    return _("Remove the older BraiLab add-ons...")


def menu_help():
    # Translators: the help text of the Tools menu item that offers to remove the older BraiLab add-ons.
    return _("Asks whether to remove the older BraiLab add-ons that this add-on replaces.")


def restart_question(addons):
    # Translators: asked after the older add-ons were marked for removal. {names} is one add-on's name and
    # version on each line.
    return _("Marked for removal:\n{names}\n\nRestart NVDA now?").format(names=_lines(addons))


def request_removal(addons, log=None):
    """NVDA's Addon.requestRemove() on each: it is removed when NVDA next starts.  -> (marked, refused)"""
    marked, refused = [], []
    for addon in addons:
        try:
            addon.requestRemove()
            marked.append(addon)
        except Exception:
            if log is not None:
                log.error("BraiLab PC: could not mark %s for removal" % getattr(addon, "name", addon),
                          exc_info=True)
            refused.append(addon)
    return marked, refused


def offer(addons, message_box, restart, log=None):
    """Ask about these add-ons and act on the answer.  -> the add-ons marked for removal.

    message_box(text, yes_no): True for a Yes to a question (yes_no), nothing to answer otherwise.
    restart(): restarts NVDA.  Both are NVDA's, handed in by the plug-in.
    """
    if not addons:
        return []
    if not message_box(question(addons), True):
        if log is not None:
            log.info("BraiLab PC: the older add-on(s) stay, as answered: %s"
                     % ", ".join(getattr(a, "name", "?") for a in addons))
        return []
    marked, refused = request_removal(addons, log)
    if refused:
        message_box(not_removed(refused), False)
    if marked:
        if log is not None:
            log.info("BraiLab PC: marked for removal: %s" % ", ".join(getattr(a, "name", "?") for a in marked))
        if message_box(restart_question(marked), True):
            restart()
    return marked
