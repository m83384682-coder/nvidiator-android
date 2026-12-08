# Nvidiator Android: simple wx controls (text, buttons, check boxes, radio buttons, boxes, gauges, links).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._node import baseNode, childNodes
from ._window import Window, _str


def _truthy(v):
	return str(v).strip().lower() in ("1", "true", "yes", "on", "checked")


class Control(Window):
	def Command(self, ev):
		self._dispatch(ev)

	def GetValidator(self):
		return self._validator


class StaticText(Control):
	_kind = "text"

	def Wrap(self, width):
		pass

	def SetLabelMarkup(self, m):
		import re

		self.SetLabel(re.sub(r"<[^>]+>", "", _str(m)))

	def IsEllipsized(self):
		return False

	def _node(self):
		n = baseNode(self)
		n["label"] = self._label  # keep & as typed: it is text, not a mnemonic
		return n


GenStaticText = StaticText


class Button(Control):
	_kind = "button"

	def __init__(self, parent=None, id=-1, label="", *a, **k):
		super().__init__(parent, id, label, *a, **k)
		if not self._label:
			self._label = wx.GetStockLabel(self._id)
		self._isDefault = False

	def SetDefault(self):
		self._isDefault = True
		return None

	def SetBitmap(self, *a, **k):
		pass

	SetBitmapLabel = SetBitmapMargins = SetBitmapPosition = SetAuthNeeded = SetBitmapPressed = SetBitmap
	SetBitmapCurrent = SetBitmapFocus = SetBitmapDisabled = SetBitmap

	@staticmethod
	def GetDefaultSize(*a):
		return wx.Size(80, 30)

	def _node(self):
		n = baseNode(self)
		if self._isDefault:
			n["default"] = True
		# Stock buttons keep their stock label: Android shows its own translation of OK, Cancel, Yes, No.
		stock = {wx.ID_OK: "ok", wx.ID_CANCEL: "cancel", wx.ID_YES: "yes", wx.ID_NO: "no"}.get(self._id)
		if stock and self._label == wx.GetStockLabel(self._id):
			n["stock"] = stock
		return n

	def _press(self):
		if not self.IsEnabled():
			return
		if not self._fire(wx.EVT_BUTTON):
			top = self._top()
			if hasattr(top, "_defaultButton"):
				top._defaultButton(self._id)

	def _uiEvent(self, kind, value):
		if kind == "click":
			self._press()
		else:
			super()._uiEvent(kind, value)


BitmapButton = CommandLinkButton = GenButton = Button


class CheckBox(Control):
	_kind = "check"

	def __init__(self, *a, **k):
		super().__init__(*a, **k)
		self._value = False
		self._3 = wx.CHK_UNCHECKED

	def GetValue(self):
		return self._value

	IsChecked = GetValue

	def SetValue(self, v):
		self._value = bool(v)
		self._3 = wx.CHK_CHECKED if self._value else wx.CHK_UNCHECKED
		self._changed()

	Value = property(GetValue, SetValue)

	def Get3StateValue(self):
		return self._3

	def Set3StateValue(self, s):
		self._3 = s
		self._value = s == wx.CHK_CHECKED
		self._changed()

	def Is3State(self):
		return bool(self._style & wx.CHK_3STATE)

	Is3rdStateAllowedForUser = Is3State

	def _node(self):
		n = baseNode(self)
		n["checked"] = self._value
		return n

	def _uiEvent(self, kind, value):
		if kind in ("check", "click"):
			new = _truthy(value) if kind == "check" else not self._value
			self._value = new
			self._3 = wx.CHK_CHECKED if new else wx.CHK_UNCHECKED
			self._fire(self._binder(), checked=new, intValue=int(new))
		else:
			super()._uiEvent(kind, value)

	def _binder(self):
		return wx.EVT_CHECKBOX


class ToggleButton(CheckBox):
	def _node(self):
		n = super()._node()
		n["toggle"] = True
		return n

	def _binder(self):
		return wx.EVT_TOGGLEBUTTON


BitmapToggleButton = ToggleButton


class RadioButton(CheckBox):
	_kind = "radio"

	def __init__(self, *a, **k):
		super().__init__(*a, **k)
		if self._parent is not None and not (self._style & wx.RB_GROUP):
			if not any(isinstance(c, RadioButton) and c._value for c in self._group()):
				self._value = self._group()[0] is self
		else:
			self._value = True

	def _group(self):
		"""Radio buttons in the same group: from the last RB_GROUP button to the next one."""
		sibs = [c for c in (self._parent._children if self._parent else [self]) if isinstance(c, RadioButton)]
		groups, cur = [], []
		for c in sibs:
			if c._style & wx.RB_GROUP and cur:
				groups.append(cur)
				cur = []
			cur.append(c)
		groups.append(cur)
		for g in groups:
			if self in g:
				return g
		return [self]

	def SetValue(self, v):
		if v:
			for c in self._group():
				c._value = False
		self._value = bool(v)
		self._changed()

	Value = property(CheckBox.GetValue, SetValue)

	def _uiEvent(self, kind, value):
		if kind in ("check", "click"):
			self.SetValue(True)
			self._fire(wx.EVT_RADIOBUTTON, checked=True, intValue=1)
		else:
			Window._uiEvent(self, kind, value)


class StaticBox(Control):
	_kind = "box"

	def _node(self):
		n = baseNode(self)
		n["children"] = childNodes(self)
		return n


class StaticLine(Control):
	_kind = "line"

	def IsVertical(self):
		return bool(self._style & wx.LI_VERTICAL)


class StaticBitmap(Control):
	def _node(self):
		return None

	def SetBitmap(self, *a):
		pass


class Gauge(Control):
	_kind = "gauge"

	def __init__(self, parent=None, id=-1, range=100, *a, **k):
		super().__init__(parent, id, "", *a, **k)
		self._range = k.get("range", range) or 100
		self._value = 0

	def SetValue(self, v):
		self._value = max(0, min(int(v), self._range))
		self._changed()

	def GetValue(self):
		return self._value

	Value = property(GetValue, SetValue)

	def SetRange(self, r):
		self._range = max(1, int(r))
		self._changed()

	def GetRange(self):
		return self._range

	Range = property(GetRange, SetRange)

	def Pulse(self):
		pass

	def _node(self):
		n = baseNode(self)
		n.update(value=self._value, max=self._range)
		return n


class HyperlinkCtrl(Control):
	_kind = "link"

	def __init__(self, parent=None, id=-1, label="", url="", *a, **k):
		super().__init__(parent, id, label, *a, **k)
		self._url = _str(k.get("url", url))
		if not self._label:
			self._label = self._url

	def GetURL(self):
		return self._url

	def SetURL(self, u):
		self._url = _str(u)
		self._changed()

	URL = property(GetURL, SetURL)

	def SetVisited(self, v=True):
		pass

	def GetVisited(self):
		return False

	SetNormalColour = SetHoverColour = SetVisitedColour = lambda self, c: None

	def _node(self):
		n = baseNode(self)
		n["url"] = self._url
		return n

	def _uiEvent(self, kind, value):
		if kind == "click":
			if not self._fire(wx.EVT_HYPERLINK, string=self._url):
				wx.LaunchDefaultBrowser(self._url)
		else:
			super()._uiEvent(kind, value)


GenericHyperlinkCtrl = HyperlinkCtrl
