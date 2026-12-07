# -*- coding: utf-8 -*-
"""The brailab add-on's global plug-in: the one thing its two synthesizer drivers cannot do themselves.

When NVDA starts and an add-on this one replaces is still running beside it, the user is asked whether to
remove it (oldAddons.py has the reasons, the names and the rules).  That is all it does, and nothing on a
secure screen or in NVDA's installer.

As panthera-speech does it:
  the log       a warning at once, naming the older add-ons
  the question  a few seconds after the plug-in loads, from NVDA's main thread (global plug-ins load while
                NVDA's interface is still being put together), in NVDA's own message box, which takes the focus
                and is read by the synthesizer NVDA already speaks with
  every start   again, until a Yes; nothing records a No
  Tools menu    an item that asks the same question on purpose, there for as long as an older add-on is: a
                question that was missed, or answered No, does not have to wait for the next start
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
        self._menuItem = None
        self._asking = False
        # Not on a secure screen (a dialog by itself in front of a password box), and not in the installer's
        # own NVDA, where nothing may be written.
        if globalVars.appArgs.secure or getattr(globalVars.appArgs, "launcher", False):
            return
        old = oldAddons.running(log)
        if not old:
            return
        log.warning("BraiLab PC: the add-on(s) this one replaces are still running: %s. Either copy of a "
                    "synthesizer may be the one NVDA loaded." % ", ".join(a.name for a in old))
        self._addMenuItem()
        self._timer = threading.Timer(DELAY, self._due)
        self._timer.daemon = True               # NVDA's exit does not wait for it
        self._timer.start()

    def _addMenuItem(self):
        try:
            import gui
            import wx
            tray = gui.mainFrame.sysTrayIcon
            self._menuItem = tray.toolsMenu.Append(wx.ID_ANY, oldAddons.menu_label(), oldAddons.menu_help())
            tray.Bind(wx.EVT_MENU, self._onMenu, self._menuItem)
        except Exception:
            # never fatal: the question is still asked without a menu entry
            self._menuItem = None
            log.error("BraiLab PC: could not add the Tools menu item", exc_info=True)

    def _removeMenuItem(self):
        if self._menuItem is None:
            return
        item, self._menuItem = self._menuItem, None
        try:
            import gui
            gui.mainFrame.sysTrayIcon.toolsMenu.Remove(item.Id)
            item.Destroy()
        except Exception:
            log.error("BraiLab PC: could not remove the Tools menu item", exc_info=True)

    def _cancelTimer(self):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _onMenu(self, evt):
        self._cancelTimer()                     # asked on purpose now: not a second time in a moment
        self._ask()

    def _due(self):
        import wx
        wx.CallAfter(self._ask)

    def _ask(self):
        if self._asking:                        # the question is open already
            return
        self._asking = True
        try:
            # looked at again now: one may have been removed in the Add-on Store in the meantime
            oldAddons.offer(oldAddons.running(log), _message_box, _restart, log)
            if not oldAddons.running(log):
                self._removeMenuItem()          # settled: nothing is left to ask about
        except Exception:
            log.error("BraiLab PC: asking about the older add-ons failed", exc_info=True)
        finally:
            self._asking = False

    def terminate(self):
        self._cancelTimer()                     # plug-ins reloaded before it was due: the new one asks
        self._removeMenuItem()                  # or reloading would put a second item in the menu
        super().terminate()
