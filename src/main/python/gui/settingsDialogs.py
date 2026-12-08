# Nvidiator Android: NVDA's gui.settingsDialogs for add-ons: SettingsPanel, SettingsDialog and
# NVDASettingsDialog.categoryClasses. An add-on's panel class added to categoryClasses shows up as an
# extra category in Nvidiator's Settings screen and opens in an add-on window with OK and Cancel.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Based on NVDA's gui/settingsDialogs.py, Copyright (C) NV Access Limited. Not affiliated with NV Access.
# Covered by the GNU General Public License, version 2.

import wx
from logHandler import log

from . import guiHelper


def _t(s):
	tr = __builtins__.get("_") if isinstance(__builtins__, dict) else getattr(__builtins__, "_", None)
	try:
		return tr(s) if callable(tr) else s
	except Exception:
		return s


class SettingsPanel(wx.Panel):
	"""An add-on's settings page. Subclasses set title and override makeSettings and onSave."""
	title = ""
	helpId = ""
	panelDescription = ""

	def __init__(self, parent):
		super().__init__(parent)
		self._buildGui()
		self.onPanelActivated()

	def _buildGui(self):
		self.mainSizer = wx.BoxSizer(wx.VERTICAL)
		self.settingsSizer = wx.BoxSizer(wx.VERTICAL)
		if self.panelDescription:
			self.settingsSizer.Add(wx.StaticText(self, label=self.panelDescription))
		self.makeSettings(self.settingsSizer)
		self.mainSizer.Add(self.settingsSizer)
		self.SetSizer(self.mainSizer)

	def makeSettings(self, sizer):
		raise NotImplementedError

	def onPanelActivated(self):
		self.Show()

	def onPanelDeactivated(self):
		self.Hide()

	def onSave(self):
		raise NotImplementedError

	def postSave(self):
		pass

	def onDiscard(self):
		pass

	def isValid(self):
		return True

	def _validationErrorMessageBox(self, message, option, category=None):
		from .message import messageBox

		wx.CallAfter(messageBox, message, _t("Error"), wx.OK | wx.ICON_ERROR, self)

	_sendLayoutUpdatedEvent = lambda self, *a: None
	updateDriverSettings = lambda self, *a: None


class SettingsPanelAccessible:
	pass


class AutoSettingsMixin:
	pass


class SettingsDialog(wx.Dialog):
	"""NVDA's single settings dialog: makeSettings, then OK calls onOk, Cancel calls onCancel."""
	title = ""
	helpId = ""
	_instances = {}

	class MultiInstanceError(RuntimeError):
		pass

	class MultiInstanceErrorWithDialog(MultiInstanceError):
		def __init__(self, dialog, *a):
			super().__init__(*a)
			self.dialog = dialog

	class DialogState:
		CREATED = 0
		DESTROYED = 1

	def __init__(self, parent=None, resizeable=False, hasApplyButton=False, settingsSizerOrientation=wx.VERTICAL,
			multiInstanceAllowed=False, buttons=None):
		super().__init__(parent, title=self.title)
		self.hasApply = hasApplyButton
		self.mainSizer = wx.BoxSizer(wx.VERTICAL)
		self.settingsSizer = wx.BoxSizer(settingsSizerOrientation)
		self.makeSettings(self.settingsSizer)
		self.mainSizer.Add(self.settingsSizer)
		flags = wx.OK | wx.CANCEL | (wx.APPLY if hasApplyButton else 0)
		if buttons:
			flags = 0
			for b in buttons:
				flags |= {wx.ID_OK: wx.OK, wx.ID_CANCEL: wx.CANCEL, wx.ID_APPLY: wx.APPLY, wx.ID_CLOSE: wx.CLOSE}.get(b, 0)
		self.mainSizer.Add(self.CreateButtonSizer(flags))
		self.SetSizer(self.mainSizer)
		self.Bind(wx.EVT_BUTTON, self.onOk, id=wx.ID_OK)
		self.Bind(wx.EVT_BUTTON, self.onCancel, id=wx.ID_CANCEL)
		self.Bind(wx.EVT_BUTTON, self.onApply, id=wx.ID_APPLY)
		self.Bind(wx.EVT_BUTTON, self.onCancel, id=wx.ID_CLOSE)
		self.postInit()

	def makeSettings(self, sizer):
		raise NotImplementedError

	def postInit(self):
		pass

	def onOk(self, evt):
		self._end(wx.ID_OK)
		self.Destroy()

	def onCancel(self, evt):
		self._end(wx.ID_CANCEL)
		self.Destroy()

	def onApply(self, evt):
		pass


class MultiCategorySettingsDialog(SettingsDialog):
	categoryClasses = []

	def makeSettings(self, sizer):
		pass


class NVDASettingsDialog(MultiCategorySettingsDialog):
	"""Only categoryClasses is used: Nvidiator's own categories are Android screens, add-on panels are added here."""
	title = "NVDA Settings"
	categoryClasses = []


# NVDA's settings categories by name, with NVDA's own titles. Nvidiator's own settings for these are
# its Android screens; these classes exist for add-ons that subclass or refer to them.
def _panel(name, title):
	return type(name, (SettingsPanel,), {"title": title, "makeSettings": lambda self, sizer: None})


GeneralSettingsPanel = _panel("GeneralSettingsPanel", _("General"))
SpeechSettingsPanel = _panel("SpeechSettingsPanel", _("Speech"))
VoiceSettingsPanel = _panel("VoiceSettingsPanel", _("Voice"))
AudioPanel = _panel("AudioPanel", _("Audio"))
BrailleSettingsPanel = _panel("BrailleSettingsPanel", _("Braille"))
VisionSettingsPanel = _panel("VisionSettingsPanel", _("Vision"))
KeyboardSettingsPanel = _panel("KeyboardSettingsPanel", _("Keyboard"))
MouseSettingsPanel = _panel("MouseSettingsPanel", _("Mouse"))
TouchInteractionPanel = _panel("TouchInteractionPanel", _("Touch Interaction"))
ReviewCursorPanel = _panel("ReviewCursorPanel", _("Review Cursor"))
InputCompositionPanel = _panel("InputCompositionPanel", _("Input Composition"))
ObjectPresentationPanel = _panel("ObjectPresentationPanel", _("Object Presentation"))
BrowseModePanel = _panel("BrowseModePanel", _("Browse Mode"))
DocumentFormattingPanel = _panel("DocumentFormattingPanel", _("Document Formatting"))
DocumentNavigationPanel = _panel("DocumentNavigationPanel", _("Document Navigation"))
MathSettingsPanel = _panel("MathSettingsPanel", _("Math"))
AddonStorePanel = _panel("AddonStorePanel", _("Add-on Store"))
UwpOcrPanel = _panel("UwpOcrPanel", _("Windows OCR"))
RemoteSettingsPanel = _panel("RemoteSettingsPanel", _("Remote Access"))
PrivacyAndSecuritySettingsPanel = _panel("PrivacyAndSecuritySettingsPanel", _("Privacy and Security"))
AdvancedPanel = _panel("AdvancedPanel", _("Advanced"))
AdvancedPanelControls = AdvancedPanel
LanguageSettingsPanel = GeneralSettingsPanel

#: NVDA's own categories, in NVDA's order, so add-ons that place their panel relative to one of them
#: (objLocTones puts its panel above AdvancedPanel) find it. Nvidiator shows these as its own Android
#: settings screens, so settingsCategories() leaves them out.
_BUILTIN_PANELS = (
	GeneralSettingsPanel, SpeechSettingsPanel, BrailleSettingsPanel, AudioPanel,
	PrivacyAndSecuritySettingsPanel, VisionSettingsPanel, KeyboardSettingsPanel, MouseSettingsPanel,
	ReviewCursorPanel, InputCompositionPanel, ObjectPresentationPanel, BrowseModePanel,
	DocumentFormattingPanel, DocumentNavigationPanel, RemoteSettingsPanel, MathSettingsPanel,
	AddonStorePanel, TouchInteractionPanel, AdvancedPanel,
)
NVDASettingsDialog.categoryClasses.extend(_BUILTIN_PANELS)


class SpeechSymbolsDialog(SettingsDialog):
	"""NVDA's Punctuation/symbol pronunciation dialog, for add-ons that open or subclass it.
	Nvidiator's own symbol pronunciation screen is in its Android settings."""

	title = _("Symbol Pronunciation")

	def __init__(self, parent=None, *args, **kwargs):
		super().__init__(parent)

	def makeSettings(self, sizer):
		pass


class DictionaryDialog(SettingsDialog):
	title = _("Default dictionary")

	def __init__(self, parent=None, title=None, speechDict=None, *args, **kwargs):
		if title:
			self.title = title
		self.speechDict = speechDict
		super().__init__(parent)

	def makeSettings(self, sizer):
		pass


class InputGesturesDialog(SettingsDialog):
	title = _("Input Gestures")

	def makeSettings(self, sizer):
		pass


class AddSymbolDialog(wx.Dialog):
	pass



class _PanelHost(wx.Dialog):
	"""Shows one add-on settings panel as its own screen, with OK and Cancel as NVDA's settings have."""

	def __init__(self, cls):
		title = str(getattr(cls, "title", "") or cls.__name__)
		super().__init__(None, title=title)
		self.panelClass = cls
		self.panel = cls(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(self.panel)
		sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL))
		self.SetSizer(sizer)
		self.Bind(wx.EVT_BUTTON, self._onOk, id=wx.ID_OK)
		self.Bind(wx.EVT_BUTTON, self._onCancel, id=wx.ID_CANCEL)
		self.Bind(wx.EVT_CLOSE, self._onClose)
		self._finished = False

	def _showHosted(self):
		self.Show()

	def _onOk(self, evt):
		if not self.panel.isValid():
			return  # the panel showed its own message; stay open
		self.panel.onSave()
		try:
			import config

			config.conf.save()
		except Exception:
			log.debugWarning("saving add-on settings", exc_info=True)
		self._finished = True
		self.panel.postSave()
		self._end(wx.ID_OK)
		self.Destroy()

	def _onCancel(self, evt):
		self._finished = True
		try:
			self.panel.onDiscard()
		finally:
			self._end(wx.ID_CANCEL)
			self.Destroy()

	def _onClose(self, evt):
		if not self._finished:
			self._finished = True
			try:
				self.panel.onDiscard()
			except Exception:
				log.debugWarning("onDiscard", exc_info=True)
		self.Destroy()
