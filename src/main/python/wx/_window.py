# Nvidiator Android: wx.Window, the base of every control, panel and dialog.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx
from logHandler import log

from . import _ui
from ._base import EvtHandler, _localTypes, _uids


def _str(s):
	return "" if s is None else str(s)


def _plainLabel(s):
	"""A wx label without the & mnemonic marker or a tab and accelerator."""
	s = _str(s).split("\t")[0]
	return s.replace("&&", "\0").replace("&", "").replace("\0", "&")


class Window(EvtHandler):
	#: The node type the Android screen draws.
	_kind = "panel"
	_topLevel = False

	def __init__(self, parent=None, id=-1, label="", pos=None, size=None, style=0, name="", *args, **kw):
		self._evInit()
		if "_uid" in self.__dict__:
			return  # __init__ called twice by a subclass chain
		if not isinstance(label, str):
			label = kw.get("label", kw.get("title", "")) if not isinstance(label, str) else label
		label = kw.get("label", kw.get("title", label))
		style = kw.get("style", style)
		if not isinstance(style, int):
			style = 0
		self._uid = next(_uids)
		self._parent = parent if isinstance(parent, Window) else None
		self._children = []
		id = kw.get("id", id)
		self._id = id if isinstance(id, int) and id not in (-1, None) else wx.NewIdRef()
		self._label = _str(label)
		self._name = _str(kw.get("name", name))
		self._style = style
		self._shown = True
		self._enabled = True
		self._sizer = None
		self._containingSizer = None
		self._help = ""
		self._tip = ""
		self._destroyed = False
		self._clientData = None
		self._validator = kw.get("validator")
		if self._parent is not None:
			self._parent._children.append(self)

	# --- tree --------------------------------------------------------------------------------
	def GetParent(self):
		return self._parent

	Parent = property(GetParent)
	GetGrandParent = lambda self: self._parent._parent if self._parent else None

	def GetChildren(self):
		return list(self._children)

	Children = property(GetChildren)

	def _top(self):
		w = self
		while w._parent is not None and not w._topLevel:
			w = w._parent
		return w

	GetTopLevelParent = _top

	def Reparent(self, newParent):
		if self._parent is not None and self in self._parent._children:
			self._parent._children.remove(self)
		self._parent = newParent
		if newParent is not None:
			newParent._children.append(self)
		self._changed()
		return True

	def FindWindowById(self, id):
		for w in self._walk():
			if w._id == id:
				return w
		return None

	FindWindow = FindWindowById

	def FindWindowByName(self, name):
		for w in self._walk():
			if w._name == name:
				return w
		return None

	def FindWindowByLabel(self, label):
		for w in self._walk():
			if w._label == label:
				return w
		return None

	def _walk(self):
		yield self
		for c in list(self._children):
			yield from c._walk()

	def _uiChildren(self):
		return list(self._children)

	# --- simple properties ---------------------------------------------------------------------
	def GetId(self):
		return self._id

	def SetId(self, i):
		self._id = i

	Id = property(GetId, SetId)

	def GetLabel(self):
		return self._label

	def SetLabel(self, label):
		self._label = _str(label)
		self._changed()

	Label = property(GetLabel, SetLabel)
	GetLabelText = lambda self: _plainLabel(self._label)
	SetLabelText = SetLabel

	def GetName(self):
		return self._name

	def SetName(self, n):
		self._name = _str(n)

	Name = property(GetName, SetName)

	def GetWindowStyleFlag(self):
		return self._style

	GetWindowStyle = GetWindowStyleFlag

	def SetWindowStyleFlag(self, s):
		self._style = s

	SetWindowStyle = SetWindowStyleFlag

	def HasFlag(self, f):
		return bool(self._style & f)

	def SetHelpText(self, t):
		self._help = _str(t)

	def GetHelpText(self):
		return self._help

	def SetToolTip(self, t):
		self._tip = _str(getattr(t, "_tip", t))

	SetToolTipString = SetToolTip

	def GetToolTip(self):
		return None

	def GetToolTipText(self):
		return self._tip

	def SetClientData(self, d):
		self._clientData = d

	def GetClientData(self):
		return self._clientData

	def SetValidator(self, v):
		self._validator = v

	def GetValidator(self):
		return self._validator

	# --- showing, enabling, focus ----------------------------------------------------------------
	def Show(self, show=True):
		show = bool(show)
		changed = show != self._shown
		self._shown = show
		if changed:
			self._changed()
		return changed

	def Hide(self):
		return self.Show(False)

	def IsShown(self):
		return self._shown and not self._destroyed

	Shown = property(IsShown)

	def IsShownOnScreen(self):
		w = self
		while w is not None:
			if not w.IsShown():
				return False
			if w._topLevel:
				return _ui.isDisplayed(w)
			w = w._parent
		return False

	def Enable(self, enable=True):
		enable = bool(enable)
		changed = enable != self._enabled
		self._enabled = enable
		if changed:
			self._changed()
		return changed

	def Disable(self):
		return self.Enable(False)

	def IsEnabled(self):
		return self._enabled and (self._parent is None or self._topLevel or self._parent.IsEnabled())

	IsThisEnabled = lambda self: self._enabled
	Enabled = property(IsEnabled)

	def SetFocus(self):
		top = self._top()
		top._focusUid = self._uid
		self._changed()

	SetFocusFromKbd = SetFocus

	def HasFocus(self):
		return getattr(self._top(), "_focusUid", None) == self._uid

	def Destroy(self):
		if self._destroyed:
			return True
		try:
			self._fire(wx.EVT_WINDOW_DESTROY)
		except Exception:
			log.debugWarning("destroy handler", exc_info=True)
		self._destroyed = True
		for c in list(self._children):
			c.Destroy()
		if self._topLevel:
			_ui.undisplay(self)
		if self._parent is not None and self in self._parent._children:
			self._parent._children.remove(self)
			self._parent._changed()
		return True

	DestroyLater = Destroy

	def DestroyChildren(self):
		for c in list(self._children):
			c.Destroy()
		return True

	def IsBeingDeleted(self):
		return self._destroyed

	def __bool__(self):
		return not self._destroyed

	def _changed(self):
		try:
			_ui.changed(self)
		except Exception:
			pass

	# --- events ----------------------------------------------------------------------------------
	def _fire(self, binder, **kw):
		"""Sends an event from this window: its own handlers first, then (for command events) up
		through the parents until one handles it. Returns True when handled."""
		ev = wx.Event(binder.typeId, self._id, self, **kw)
		return self._dispatch(ev)

	def _dispatch(self, ev):
		w = self
		local = ev.GetEventType() in _localTypes()
		while w is not None:
			if w.ProcessEvent(ev):
				return True
			if local or w._topLevel:
				break
			w = w._parent
		return False

	def _uiEvent(self, kind, value):
		"""A press or change from the Android screen. Controls override this."""
		if kind == "focus":
			self._top()._focusUid = self._uid

	# --- sizers and layout (kept for order, layout itself is Android's) ------------------------
	def SetSizer(self, sizer, deleteOld=True):
		self._sizer = sizer
		if sizer is not None:
			sizer._owner = self
		self._changed()

	def SetSizerAndFit(self, sizer, deleteOld=True):
		self.SetSizer(sizer)

	def GetSizer(self):
		return self._sizer

	Sizer = property(GetSizer, SetSizer)

	def GetContainingSizer(self):
		return self._containingSizer

	def SetContainingSizer(self, s):
		self._containingSizer = s

	def Validate(self):
		for c in self._children:
			v = c._validator
			if v is not None and hasattr(v, "Validate"):
				try:
					if v.Validate(self) is False:
						return False
				except Exception:
					pass
		return True

	def TransferDataFromWindow(self):
		return True

	TransferDataToWindow = InitDialog = TransferDataFromWindow
	Close = lambda self, force=False: self._close(force)

	def _close(self, force=False):
		ev = wx.Event(wx.EVT_CLOSE.typeId, self._id, self)
		if self.ProcessEvent(ev):
			return not ev.GetVeto()
		self.Destroy()
		return True
