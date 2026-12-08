# Nvidiator Android: NVDA's gui package for add-ons. gui.mainFrame, message boxes, the settings dialog
# with add-on categories, and the NVDA menu's Tools menu (items add-ons add are kept and can be run).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Based on NVDA's gui/__init__.py, Copyright (C) NV Access Limited. Not affiliated with NV Access.
# Covered by the GNU General Public License, version 2.

import wx
from logHandler import log

from . import guiHelper, message, nvdaControls, settingsDialogs  # noqa: F401
from .message import isModalMessageBoxActive, messageBox  # noqa: F401
from .settingsDialogs import NVDASettingsDialog, SettingsDialog, SettingsPanel  # noqa: F401

isInMessageBox = False


class _SysTrayIcon(wx.EvtHandler):
	"""NVDA's menu. Add-ons add items to toolsMenu or preferencesMenu and Bind EVT_MENU here."""

	def __init__(self):
		self._evInit()
		self.menu = wx.Menu()
		self.toolsMenu = wx.Menu()
		self.preferencesMenu = wx.Menu()
		self.helpMenu = wx.Menu()
		self.menu_tools_toggleSpeechViewer = None
		self.menu.AppendSubMenu(self.preferencesMenu, "&Preferences")
		self.menu.AppendSubMenu(self.toolsMenu, "Tools")
		self.menu.AppendSubMenu(self.helpMenu, "&Help")
		# NVDA's own Preferences items, in NVDA's order, so add-ons that reach them by position
		# (emoticons adds its dictionary to the Speech dictionaries submenu) find them.
		self._builtin = set()
		self._builtinSub = set()
		pm = self.preferencesMenu
		self._builtin.add(pm.Append(wx.ID_ANY, _("&Settings...")).GetId())
		self.dictsMenu = wx.Menu()
		for label in (_("&Default dictionary..."), _("&Voice dictionary..."), _("&Temporary dictionary...")):
			self._builtin.add(self.dictsMenu.Append(wx.ID_ANY, label).GetId())
		sub = pm.AppendSubMenu(self.dictsMenu, _("Speech &dictionaries"))
		self._builtin.add(sub.GetId())
		self._builtinSub.add(sub.GetId())
		self._builtin.add(pm.Append(wx.ID_ANY, _("&Punctuation/symbol pronunciation...")).GetId())
		self._builtin.add(pm.Append(wx.ID_ANY, _("I&nput gestures...")).GetId())

	def addonItems(self):
		"""The menu items add-ons added, for Nvidiator's NVDA menu (NVDA's own items left out)."""
		out = []

		def walk(m):
			for it in m.GetMenuItems():
				if it.IsSeparator():
					continue
				if it.GetId() in self._builtinSub:
					walk(it.GetSubMenu())
				elif it.GetId() not in self._builtin:
					out.append(it)

		for m in (self.toolsMenu, self.preferencesMenu, self.helpMenu):
			walk(m)
		return out

	def runItem(self, item):
		"""Runs an add-on menu item as if chosen in NVDA's menu."""
		if item.IsSubMenu():
			from wx._menus import showPopup

			showPopup(self, item.GetSubMenu(), wait=False)
			return
		ev = wx.Event(wx.EVT_MENU.typeId, item.GetId(), item.GetMenu())
		m = item.GetMenu()
		if m is not None and m.ProcessEvent(ev):
			return
		if self.ProcessEvent(ev):
			return
		mainFrame.ProcessEvent(ev)

	SetIcon = RemoveIcon = Destroy = lambda self, *a: True

	def onExitCommand(self, evt=None):
		pass


class MainFrame(wx.Frame):
	"""NVDA's hidden main window. Add-ons parent dialogs to it and call prePopup/postPopup around them."""

	def __init__(self):
		super().__init__(None, title="NVDA")
		self.sysTrayIcon = _SysTrayIcon()
		self.popupCount = 0

	def prePopup(self):
		self.popupCount += 1

	def postPopup(self):
		self.popupCount = max(0, self.popupCount - 1)

	def popupSettingsDialog(self, dialog, *args, **kwargs):
		"""Opens a settings dialog. NVDASettingsDialog with a panel class opens that add-on panel."""
		from wx import _ui

		try:
			if isinstance(dialog, type) and issubclass(dialog, settingsDialogs.MultiCategorySettingsDialog):
				panel = args[0] if args else None
				if isinstance(panel, type) and issubclass(panel, SettingsPanel):
					_ui.openPanelClass(panel)
				else:
					import ui

					ui.message("Open NVDA settings from the NVDA menu.")
				return
			if isinstance(dialog, type) and issubclass(dialog, SettingsPanel):
				_ui.openPanelClass(dialog)
				return
			d = _ui.onMain(lambda: dialog(self, *args, **kwargs), 5.0)
			d.Show()
		except Exception as e:
			log.error("popupSettingsDialog", exc_info=True)
			wx.CallAfter(messageBox, "This add-on's settings couldn't be opened: %s" % e, "Error", wx.OK)

	def onNVDASettingsCommand(self, evt=None):
		pass

	def showGui(self):
		pass

	onToggleSpeechViewerCommand = onAddonsManagerCommand = onSpeechSettingsCommand = onNVDASettingsCommand

	def Destroy(self):
		return True  # NVDA's main frame lives as long as Nvidiator

	def Show(self, show=True):
		return False  # hidden, as in NVDA


mainFrame = MainFrame()


def runScriptModalDialog(dialog, callback=None):
	"""Shows a dialog modally on the wx main thread and passes the result to callback."""

	def run():
		mainFrame.prePopup()
		try:
			res = dialog.ShowModal()
		finally:
			mainFrame.postPopup()
		if callback:
			callback(res)
		dialog.Destroy()

	wx.CallAfter(run)


def showGui():
	pass


def quit():
	pass


class ExecAndPump:
	def __init__(self, func, *args, **kwargs):
		self.threadExc = None
		try:
			func(*args, **kwargs)
		except Exception as e:
			self.threadExc = e


def _isDebug():
	return False


class _ContextHelpMixin:
	helpId = ""


# gui.contextHelp, gui.dpiScalingHelper and gui.blockAction as small modules
import sys as _sys  # noqa: E402
import types as _types  # noqa: E402

contextHelp = _types.ModuleType("gui.contextHelp")
contextHelp.ContextHelpMixin = _ContextHelpMixin
contextHelp.showHelp = lambda *a, **k: None
dpiScalingHelper = _types.ModuleType("gui.dpiScalingHelper")
dpiScalingHelper.scaleSize = lambda scaleFactor, size: size
dpiScalingHelper.DpiScalingHelperMixin = type("DpiScalingHelperMixin", (), {"scaleSize": lambda self, s: s})
dpiScalingHelper.DpiScalingHelperMixinWithoutInit = dpiScalingHelper.DpiScalingHelperMixin
blockAction = _types.ModuleType("gui.blockAction")
blockAction.when = lambda *ctx: (lambda f: f)
blockAction.Context = type("Context", (), {"MODAL_DIALOG_OPEN": 1, "SECURE_MODE": 2, "WINDOWS_LOCKED": 3})
for _m in (contextHelp, dpiScalingHelper, blockAction):
	_sys.modules[_m.__name__] = _m


from .nvdaControls import MessageDialog  # noqa: E402, F401
