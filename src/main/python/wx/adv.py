# Nvidiator Android: the parts of wx.adv that NVDA add-ons import.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._controls import CommandLinkButton, HyperlinkCtrl  # noqa: F401
from ._text import TextCtrl

HL_CONTEXTMENU = 0x2
HL_ALIGN_LEFT = 0x4
HL_ALIGN_RIGHT = 0x8
HL_ALIGN_CENTRE = 0x10
HL_DEFAULT_STYLE = 0x12
EVT_HYPERLINK = wx.EVT_HYPERLINK
HyperlinkEvent = wx.Event
DP_DEFAULT = DP_SPIN = DP_DROPDOWN = DP_SHOWCENTURY = DP_ALLOWNONE = 0
TP_DEFAULT = 0
EVT_DATE_CHANGED = wx.EVT_DATE_CHANGED
EVT_TIME_CHANGED = wx.EVT_TIME_CHANGED
SOUND_ASYNC = 1
SOUND_SYNC = 0
SOUND_LOOP = 2


class DatePickerCtrl(TextCtrl):
	"""A date field drawn as an edit box holding the date as text."""

	def __init__(self, parent=None, id=-1, dt=None, *a, **k):
		super().__init__(parent, id, "")
		self._dt = dt

	def GetValue(self):
		return self._dt if self._dt is not None else wx.DateTime.Now()

	def SetValue(self, dt):
		self._dt = dt
		self.ChangeValue(str(dt))

	SetRange = lambda self, *a: None


TimePickerCtrl = DatePickerCtrl
CalendarCtrl = DatePickerCtrl


class Sound:
	def __init__(self, fileName="", *a):
		self._f = fileName

	def IsOk(self):
		return bool(self._f)

	def Play(self, flags=0):
		try:
			import nvwave

			nvwave.playWaveFile(self._f)
			return True
		except Exception:
			return False

	@staticmethod
	def PlaySound(f, flags=0):
		return Sound(f).Play(flags)

	@staticmethod
	def Stop():
		pass


class AboutDialogInfo:
	def __init__(self):
		self._d = {}

	def __getattr__(self, name):
		if name.startswith("Set") or name.startswith("Add"):
			return lambda *a: self._d.__setitem__(name[3:], " ".join(str(x) for x in a))
		if name.startswith("Get"):
			return lambda: self._d.get(name[3:], "")
		raise AttributeError(name)


def AboutBox(info, parent=None):
	d = info._d
	text = "\n".join(v for k, v in ((k, d.get(k)) for k in ("Name", "Version", "Description", "Copyright",
		"WebSite", "Developer")) if v)
	wx.MessageBox(text, d.get("Name", ""), wx.OK)


class TaskBarIcon(wx.EvtHandler):
	def __init__(self, *a, **k):
		self._evInit()

	SetIcon = RemoveIcon = Destroy = PopupMenu = lambda self, *a: True
	IsOk = IsIconInstalled = lambda self: True


class NotificationMessage:
	def __init__(self, title="", message="", parent=None, flags=0):
		self._t, self._m = title, message

	SetTitle = lambda self, t: setattr(self, "_t", t)
	SetMessage = lambda self, m: setattr(self, "_m", m)
	SetFlags = SetParent = lambda self, *a: None

	def Show(self, timeout=-1):
		try:
			import ui

			ui.message("%s. %s" % (self._t, self._m) if self._t else self._m)
		except Exception:
			pass
		return True

	Close = lambda self: True


def __getattr__(name):
	return getattr(wx, name)
