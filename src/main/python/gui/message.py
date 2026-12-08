# Nvidiator Android: NVDA's gui.message (messageBox and the "is a message box open" check).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.

import threading

import wx

_messageBoxCounter = 0
_lock = threading.Lock()


def isModalMessageBoxActive():
	return _messageBoxCounter > 0


def messageBox(message, caption=None, style=wx.OK | wx.CENTER, parent=None):
	"""Shows a message box and waits for the answer: wx.OK, wx.YES, wx.NO or wx.CANCEL.
	Use it from the wx main thread or any Python thread, never from Android's UI thread."""
	global _messageBoxCounter
	if caption is None:
		caption = _("Message") if callable(globals().get("_")) else "Message"
	with _lock:
		_messageBoxCounter += 1
	try:
		return wx.MessageBox(message, caption, style, parent)
	finally:
		with _lock:
			_messageBoxCounter -= 1


def displayDialogAsModal(dialog):
	global _messageBoxCounter
	with _lock:
		_messageBoxCounter += 1
	try:
		return dialog.ShowModal()
	finally:
		with _lock:
			_messageBoxCounter -= 1


class DisplayableError(Exception):
	def __init__(self, displayMessage, titleMessage=None):
		super().__init__(displayMessage)
		self.displayMessage = displayMessage
		self.titleMessage = titleMessage or "Error"

	def displayError(self, parentWindow=None):
		wx.CallAfter(messageBox, self.displayMessage, self.titleMessage, wx.OK | wx.ICON_ERROR, parentWindow)


import enum
from typing import NamedTuple, Any


class ReturnCode(enum.IntEnum):
	OK = wx.ID_OK
	CANCEL = wx.ID_CANCEL
	YES = wx.ID_YES
	NO = wx.ID_NO
	SAVE = wx.ID_SAVE if hasattr(wx, "ID_SAVE") else 5106
	APPLY = wx.ID_APPLY if hasattr(wx, "ID_APPLY") else 5102
	CLOSE = wx.ID_CLOSE if hasattr(wx, "ID_CLOSE") else 5000
	HELP = wx.ID_HELP if hasattr(wx, "ID_HELP") else 5009
	CUSTOM_1 = 1
	CUSTOM_2 = 2
	CUSTOM_3 = 3
	CUSTOM_4 = 4
	CUSTOM_5 = 5


class EscapeCode(enum.IntEnum):
	NO_FALLBACK = wx.ID_NONE if hasattr(wx, "ID_NONE") else -3
	CANCEL_OR_AFFIRMATIVE = wx.ID_ANY if hasattr(wx, "ID_ANY") else -1


class DialogType(enum.Enum):
	STANDARD = enum.auto()
	WARNING = enum.auto()
	ERROR = enum.auto()


class Button(NamedTuple):
	"""A button in NVDA's MessageDialog."""

	id: ReturnCode
	label: str
	callback: Any = None
	defaultFocus: bool = False
	fallbackAction: bool = False
	closesDialog: bool = True
	returnCode: Any = None


class DefaultButton(Button, enum.Enum):
	OK = Button(id=ReturnCode.OK, label=_("OK"), fallbackAction=True)
	YES = Button(id=ReturnCode.YES, label=_("&Yes"))
	NO = Button(id=ReturnCode.NO, label=_("&No"))
	CANCEL = Button(id=ReturnCode.CANCEL, label=_("Cancel"), fallbackAction=True)
	SAVE = Button(id=ReturnCode.SAVE, label=_("&Save"))
	APPLY = Button(id=ReturnCode.APPLY, label=_("&Apply"), closesDialog=False)
	CLOSE = Button(id=ReturnCode.CLOSE, label=_("Close"), fallbackAction=True)
	HELP = Button(id=ReturnCode.HELP, label=_("Help"), closesDialog=False)


class DefaultButtonSet(tuple, enum.Enum):
	OK_CANCEL = (DefaultButton.OK, DefaultButton.CANCEL)
	YES_NO = (DefaultButton.YES, DefaultButton.NO)
	YES_NO_CANCEL = (DefaultButton.YES, DefaultButton.NO, DefaultButton.CANCEL)
	SAVE_NO_CANCEL = (DefaultButton.SAVE, DefaultButton.NO, DefaultButton.CANCEL)


def _messageDialog():
	from .nvdaControls import MessageDialog

	return MessageDialog


def __getattr__(name):
	if name == "MessageDialog":
		return _messageDialog()
	raise AttributeError(name)
