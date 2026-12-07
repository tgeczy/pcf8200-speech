# -*- coding: utf-8 -*-
"""The brailab add-on's global plug-in: the one thing its two synthesizer drivers cannot do themselves.

When NVDA starts and an add-on this one replaces is still running beside it, the user is asked whether to
remove it (oldAddons.py has the reasons, the names and the rules).  That is all: no settings page, no menu item,
and nothing on a secure screen or in NVDA's installer.

The question waits a few seconds after the plug-in loads and is shown from NVDA's main thread, as
panthera-speech does it: global plug-ins load while NVDA's interface is still being put together.
"""
import threading

import globalPluginHandler
import globalVars
from logHandler import log

from . import oldAddons

#: seconds from the plug-in loading to the question
DELAY = 6.0


def _message_box(text, yes_no):
    """NVDA's message box; for a question, True on a Yes"""
    import gui
    import wx
    if yes_no:
        return gui.messageBox(text, oldAddons.TITLE, wx.YES_NO | wx.ICON_WARNING) == wx.YES
    gui.messageBox(text, oldAddons.TITLE, wx.OK | wx.ICON_WARNING)
    return None


def _restart():
    import core
    core.restart()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):

    def __init__(self):
        super().__init__()
        self._timer = None
        # Not on a secure screen (a dialog by itself in front of a password box), and not in the installer's
        # own NVDA, where nothing may be written.
        if globalVars.appArgs.secure or getattr(globalVars.appArgs, "launcher", False):
            return
        old = oldAddons.running(log)
        if not old:
            return
        log.warning("BraiLab PC: the add-on(s) this one replaces are still running: %s. Either copy of a "
                    "synthesizer may be the one NVDA loaded." % ", ".join(a.name for a in old))
        self._timer = threading.Timer(DELAY, self._due)
        self._timer.daemon = True               # NVDA's exit does not wait for it
        self._timer.start()

    def _due(self):
        import wx
        wx.CallAfter(self._ask)

    def _ask(self):
        try:
            # looked at again now: one may have been removed in the Add-on Store in the meantime
            oldAddons.offer(oldAddons.running(log), _message_box, _restart, log)
        except Exception:
            log.error("BraiLab PC: asking about the older add-ons failed", exc_info=True)

    def terminate(self):
        if self._timer is not None:
            self._timer.cancel()                # plug-ins reloaded before it was due: the new one asks
            self._timer = None
        super().terminate()
