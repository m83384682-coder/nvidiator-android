# Nvidiator Android: wx top-level windows (Frame, Dialog), shown on the Android screen.
# ShowModal waits for the result: on the wx main thread it keeps running queued wx calls (so the
# dialog's own handlers still run), elsewhere it simply waits. It never runs on Android's UI thread.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx
from logHandler import log

from . import _ui
from ._base import runNestedUntil
from ._node import childNodes
from ._window import Window, _plainLabel, _str


class _StatusBar:
	def __init__(self, frame):
		self._frame = frame
		self._text = ""

	def SetStatusText(self, t, i=0):
		if i == 0:
			self._text = _str(t)
			self._frame._changed()

	def GetStatusText(self, i=0):
		return self._text

	SetFieldsCount = SetStatusWidths = SetStatusStyles = PushStatusText = lambda self, *a: None


class TopLevelWindow(Window):
	_kind = "dialog"
	_topLevel = True

	def __init__(self, parent=None, id=-1, title="", *a, **k):
		super().__init__(parent, id, k.pop("title", title), *a, **k)
		self._shown = False
		self._menuBar = None
		self._status = None
		self._focusUid = None
		self._retCode = 0

	def SetTitle(self, t):
		self.SetLabel(t)

	def GetTitle(self):
		return self._label

	Title = property(GetTitle, SetTitle)

	def Show(self, show=True):
		show = bool(show)
		changed = show != self._shown
		self._shown = show
		if show:
			_ui.display(self)
		else:
			_ui.undisplay(self)
		if changed:
			try:
				self._fire(wx.EVT_SHOW)
			except Exception:
				log.debugWarning("EVT_SHOW handler", exc_info=True)
		return changed

	def ShowWithoutActivating(self):
		self.Show()

	def IsActive(self):
		return _ui.isDisplayed(self)

	def IsIconized(self):
		return False

	IsMaximized = IsFullScreen = IsIconized

	def SetMenuBar(self, mb):
		self._menuBar = mb
		if mb is not None:
			mb._frame = self
		self._changed()

	def GetMenuBar(self):
		return self._menuBar

	MenuBar = property(GetMenuBar, SetMenuBar)

	def CreateStatusBar(self, *a, **k):
		self._status = _StatusBar(self)
		return self._status

	def GetStatusBar(self):
		return self._status

	def SetStatusText(self, t, i=0):
		if self._status is None:
			self.CreateStatusBar()
		self._status.SetStatusText(t, i)

	def CreateToolBar(self, *a, **k):
		return None

	def GetReturnCode(self):
		return self._retCode

	def SetReturnCode(self, c):
		self._retCode = c

	ReturnCode = property(GetReturnCode, SetReturnCode)

	def _json(self):
		n = {"type": self._kind, "uid": self._uid, "title": _plainLabel(self._label),
			"modal": bool(getattr(self, "_modal", False)), "children": childNodes(self)}
		if self._menuBar is not None:
			n["menus"] = [{"index": i, "label": _plainLabel(t)} for i, (m, t) in enumerate(self._menuBar._menus)]
		if self._status is not None and self._status._text:
			n["status"] = self._status._text
		if self._focusUid is not None:
			n["focus"] = self._focusUid
		return n

	def _node(self):
		return None  # a child top-level window is its own screen, not part of its parent

	def _closeDefault(self):
		self.Destroy()

	def _close(self, force=False):
		ev = wx.Event(wx.EVT_CLOSE.typeId, self._id, self)
		if self.ProcessEvent(ev) and not force:
			return not ev.GetVeto()
		if ev.GetVeto() and not force:
			return False
		self._closeDefault()
		return True

	def _menuOpen(self, index):
		from ._menus import showPopup

		if self._menuBar is None:
			return
		menu = self._menuBar._menus[int(index)][0]
		showPopup(self, menu, wait=False)

	def _uiEvent(self, kind, value):
		if kind in ("cancel", "close"):
			self._close()
		elif kind == "menu":
			self._menuOpen(value)
		elif kind == "closed":
			# Android closed the screen without Back (e.g. the user left it): treat as cancel.
			if _ui.isDisplayed(self):
				self._close()
		else:
			super()._uiEvent(kind, value)


class Frame(TopLevelWindow):
	_kind = "frame"


MiniFrame = Frame


class Dialog(TopLevelWindow):
	_kind = "dialog"

	def __init__(self, *a, **k):
		super().__init__(*a, **k)
		self._modal = False
		self._modalDone = True
		self._affirmative = wx.ID_OK
		self._escape = wx.ID_ANY

	def ShowModal(self):
		if _ui.onAndroidUiThread():
			# Waiting here would freeze the phone. Show it like a normal window instead.
			log.warning("ShowModal on Android's UI thread: shown without waiting")
			self.Show()
			return wx.ID_CANCEL
		self._modal = True
		self._modalDone = False
		self._retCode = wx.ID_CANCEL
		self.Show()
		runNestedUntil(lambda: self._modalDone or self._destroyed or not _ui.isDisplayed(self))
		self._modal = False
		if _ui.isDisplayed(self):
			TopLevelWindow.Show(self, False)
		return self._retCode

	def __enter__(self):
		return self

	def __exit__(self, *exc):
		self.Destroy()
		return False

	def ShowWindowModal(self):
		wx.CallAfter(self.ShowModal)

	def EndModal(self, code):
		self._retCode = code
		self._modalDone = True
		TopLevelWindow.Show(self, False)

	def IsModal(self):
		return self._modal

	def SetAffirmativeId(self, i):
		self._affirmative = i

	def GetAffirmativeId(self):
		return self._affirmative

	def SetEscapeId(self, i):
		self._escape = i

	def GetEscapeId(self):
		return self._escape

	def _end(self, code):
		if self._modal:
			self.EndModal(code)
		else:
			self._retCode = code
			TopLevelWindow.Show(self, False)

	def _defaultButton(self, id):
		"""What wx does when nobody handled a button: OK validates, saves and closes, Cancel closes."""
		if id == self._affirmative or id == wx.ID_OK:
			if self.Validate() and self.TransferDataFromWindow():
				self._end(id)
		elif id == wx.ID_APPLY:
			if self.Validate():
				self.TransferDataFromWindow()
		elif id in (wx.ID_CANCEL, self._escape) or id in (wx.ID_YES, wx.ID_NO, wx.ID_CLOSE):
			self._end(id)

	def _buttons(self):
		from ._controls import Button

		return [w for w in self._walk() if isinstance(w, Button) and w.IsShown()]

	def _findDefault(self):
		bs = self._buttons()
		for b in bs:
			if b._isDefault:
				return b
		for b in bs:
			if b._id == self._affirmative:
				return b
		return None

	def _closeDefault(self):
		self._end(wx.ID_CANCEL)

	def _uiEvent(self, kind, value):
		if kind == "cancel":
			# Back: press the Cancel button (its handlers run), as Escape does in wx.
			esc = self._escape if self._escape not in (wx.ID_ANY, wx.ID_NONE) else wx.ID_CANCEL
			for b in self._buttons():
				if b._id == esc and b.IsEnabled():
					b._press()
					if _ui.isDisplayed(self) and not self._destroyed and b._id == wx.ID_CANCEL:
						pass
					return
			self._close()
		else:
			super()._uiEvent(kind, value)

	def CreateButtonSizer(self, flags):
		from ._controls import Button
		from ._sizers import StdDialogButtonSizer

		s = StdDialogButtonSizer()
		for flag, bid in ((wx.OK, wx.ID_OK), (wx.YES, wx.ID_YES), (wx.NO, wx.ID_NO), (wx.APPLY, wx.ID_APPLY),
				(wx.CANCEL, wx.ID_CANCEL), (wx.CLOSE, wx.ID_CLOSE), (wx.HELP, wx.ID_HELP)):
			if flags & flag:
				s.AddButton(Button(self, bid))
		if flags & wx.CLOSE and not flags & wx.CANCEL:
			self._escape = wx.ID_CLOSE
		return s

	CreateStdDialogButtonSizer = CreateSeparatedButtonSizer = CreateButtonSizer

	def CreateTextSizer(self, message, *a):
		from ._controls import StaticText
		from ._sizers import BoxSizer

		s = BoxSizer(wx.VERTICAL)
		s.Add(StaticText(self, label=message))
		return s

	GetContentWindow = lambda self: None
	EnableLayoutAdaptation = SetLayoutAdaptationMode = lambda *a: None
