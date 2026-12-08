# Nvidiator Android: wx edit boxes, number fields and sliders.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._controls import Control
from ._node import baseNode
from ._window import _str


class TextCtrl(Control):
	_kind = "edit"

	def __init__(self, parent=None, id=-1, value="", *a, **k):
		value = k.pop("value", value)
		super().__init__(parent, id, "", *a, **k)
		self._value = _str(value)
		self._ins = len(self._value)
		self._sel = (self._ins, self._ins)
		self._editable = not (self._style & wx.TE_READONLY)
		self._maxLen = 0
		self._modified = False

	def GetValue(self):
		return self._value

	def ChangeValue(self, v):
		self._value = _str(v)
		self._ins = len(self._value)
		self._sel = (self._ins, self._ins)
		self._modified = False
		self._changed()

	def SetValue(self, v):
		self.ChangeValue(v)

	Value = property(GetValue, SetValue)
	GetLabel = GetValue

	def GetLineText(self, n):
		lines = self._value.split("\n")
		return lines[n] if 0 <= n < len(lines) else ""

	def GetNumberOfLines(self):
		return self._value.count("\n") + 1

	def GetLineLength(self, n):
		return len(self.GetLineText(n))

	def AppendText(self, t):
		self.ChangeValue(self._value + _str(t))

	WriteText = AppendText

	def Clear(self):
		self.ChangeValue("")

	def GetInsertionPoint(self):
		return self._ins

	def SetInsertionPoint(self, p):
		self._ins = max(0, min(int(p), len(self._value)))

	def SetInsertionPointEnd(self):
		self._ins = len(self._value)

	def GetLastPosition(self):
		return len(self._value)

	def SetSelection(self, a, b):
		if a == -1 and b == -1:
			a, b = 0, len(self._value)
		self._sel = (a, b)

	SetSelection_ = SetSelection

	def GetSelection(self):
		return self._sel

	def SelectAll(self):
		self._sel = (0, len(self._value))

	def SelectNone(self):
		self._sel = (self._ins, self._ins)

	def GetStringSelection(self):
		a, b = self._sel
		return self._value[a:b]

	def GetRange(self, a, b):
		return self._value[a:b]

	def Replace(self, a, b, t):
		self.ChangeValue(self._value[:a] + _str(t) + self._value[b:])

	def Remove(self, a, b):
		self.Replace(a, b, "")

	def IsEditable(self):
		return self._editable

	def SetEditable(self, e):
		self._editable = bool(e)
		self._changed()

	def IsMultiLine(self):
		return bool(self._style & wx.TE_MULTILINE)

	def IsSingleLine(self):
		return not self.IsMultiLine()

	def IsModified(self):
		return self._modified

	def SetModified(self, m):
		self._modified = bool(m)

	DiscardEdits = lambda self: self.SetModified(False)
	MarkDirty = lambda self: self.SetModified(True)

	def SetMaxLength(self, n):
		self._maxLen = int(n)

	def SetHint(self, h):
		self._tip = self._tip or _str(h)
		return True

	def GetHint(self):
		return self._tip

	def ShowPosition(self, p):
		pass

	SetDefaultStyle = SetStyle = SetMargins = AutoComplete = AutoCompleteFileNames = lambda self, *a: True
	Copy = Cut = Paste = Undo = Redo = lambda self: None
	CanCopy = CanCut = CanPaste = CanUndo = CanRedo = lambda self: False

	def PositionToXY(self, pos):
		before = self._value[:pos]
		return (True, len(before) - (before.rfind("\n") + 1), before.count("\n"))

	def XYToPosition(self, x, y):
		lines = self._value.split("\n")
		return sum(len(l) + 1 for l in lines[:y]) + x

	def _node(self):
		n = baseNode(self)
		n.update(value=self._value, multiline=self.IsMultiLine(), password=bool(self._style & wx.TE_PASSWORD),
			readonly=not self._editable)
		if self._tip:
			n["hint"] = self._tip
		return n

	def _uiEvent(self, kind, value):
		if kind == "text":
			if not self._editable or value == self._value:
				return
			if self._maxLen:
				value = value[:self._maxLen]
			self._value = value
			self._ins = len(value)
			self._sel = (self._ins, self._ins)
			self._modified = True
			self._fire(wx.EVT_TEXT, string=value)
		elif kind == "enter":
			if not self._fire(wx.EVT_TEXT_ENTER, string=self._value):
				top = self._top()
				if hasattr(top, "_defaultButton") and not self.IsMultiLine():
					btn = top._findDefault() if hasattr(top, "_findDefault") else None
					if btn is not None:
						btn._press()
		else:
			super()._uiEvent(kind, value)


class SearchCtrl(TextCtrl):
	ShowSearchButton = ShowCancelButton = SetDescriptiveText = lambda self, *a: None


class _Number(Control):
	"""Shared by SpinCtrl, SpinCtrlDouble and Slider."""
	_kind = "number"
	_float = False

	def _conv(self, v):
		try:
			return float(v) if self._float else int(float(v))
		except (TypeError, ValueError):
			return self._min

	def GetValue(self):
		return self._value

	def SetValue(self, v):
		self._value = max(self._min, min(self._conv(v), self._max))
		self._changed()

	Value = property(GetValue, SetValue)

	def SetRange(self, lo, hi):
		self._min, self._max = self._conv(lo), self._conv(hi)
		self.SetValue(self._value)

	def GetMin(self):
		return self._min

	def GetMax(self):
		return self._max

	Min = property(GetMin)
	Max = property(GetMax)

	def SetMin(self, v):
		self.SetRange(v, self._max)

	def SetMax(self, v):
		self.SetRange(self._min, v)

	def GetRange(self):
		return (self._min, self._max)

	SetIncrement = SetDigits = SetBase = SetLineSize = SetPageSize = SetTickFreq = SetThumbLength = lambda self, *a: None
	SetSelection = lambda self, *a: None

	def GetIncrement(self):
		return 1

	GetLineSize = GetIncrement

	def GetPageSize(self):
		return 10

	def GetTextValue(self):
		return str(self._value)

	def _node(self):
		n = baseNode(self)
		n.update(value=self._value, min=self._min, max=self._max)
		if self._float:
			n["decimals"] = True
		return n

	def _events(self):
		return (wx.EVT_SPINCTRL, wx.EVT_TEXT)

	def _uiEvent(self, kind, value):
		if kind in ("value", "text", "number"):
			new = max(self._min, min(self._conv(value), self._max))
			if new == self._value:
				return
			self._value = new
			for b in self._events():
				self._fire(b, intValue=int(new), string=str(new))
		else:
			super()._uiEvent(kind, value)


class SpinCtrl(_Number):
	def __init__(self, parent=None, id=-1, value="", pos=None, size=None, style=0, min=0, max=100, initial=0,
			name="", *a, **k):
		super().__init__(parent, id, "", style=style, name=name)
		self._min = self._conv(k.get("min", min))
		self._max = self._conv(k.get("max", max))
		initial = k.get("initial", initial)
		if value not in ("", None) and initial in (0, None):
			initial = value
		import builtins

		self._value = builtins.max(self._min, builtins.min(self._conv(initial), self._max))


class SpinCtrlDouble(SpinCtrl):
	_float = True

	def _events(self):
		return (wx.EVT_SPINCTRLDOUBLE, wx.EVT_TEXT)

	def GetDigits(self):
		return 2


class SpinButton(SpinCtrl):
	def _events(self):
		return (wx.EVT_SPIN,)


class Slider(_Number):
	_kind = "slider"

	def __init__(self, parent=None, id=-1, value=0, minValue=0, maxValue=100, pos=None, size=None, style=0,
			name="", *a, **k):
		super().__init__(parent, id, "", style=style, name=name)
		self._min = int(k.get("minValue", minValue))
		self._max = int(k.get("maxValue", maxValue))
		self._value = max(self._min, min(int(k.get("value", value)), self._max))

	def _events(self):
		return (wx.EVT_SLIDER, wx.EVT_SCROLL, wx.EVT_SCROLL_CHANGED, wx.EVT_COMMAND_SCROLL)
