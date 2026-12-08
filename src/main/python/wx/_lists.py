# Nvidiator Android: wx choice lists (Choice, ComboBox, ListBox, CheckListBox, RadioBox).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._controls import Control, _truthy
from ._node import baseNode
from ._window import _str


def _int(v, default=-1):
	try:
		return int(str(v).split(":")[0])
	except (TypeError, ValueError):
		return default


class ItemContainer(Control):
	_kind = "choice"
	_event = "EVT_CHOICE"

	def __init__(self, parent=None, id=-1, pos=None, size=None, choices=(), style=0, *a, **k):
		choices = k.pop("choices", choices) or ()
		if isinstance(pos, (list, tuple)) and pos and isinstance(pos[0], str):
			choices = pos  # some add-ons pass choices positionally in the wrong place
		super().__init__(parent, id, k.pop("label", ""), style=style if isinstance(style, int) else 0, **k)
		self._items = [_str(c) for c in choices]
		self._data = [None] * len(self._items)
		self._sel = -1

	# items
	def Append(self, item, clientData=None):
		if isinstance(item, (list, tuple)):
			for i in item:
				self.Append(i)
			return len(self._items) - 1
		self._items.append(_str(item))
		self._data.append(clientData)
		self._changed()
		return len(self._items) - 1

	def AppendItems(self, items):
		for i in items:
			self.Append(i)

	def Insert(self, item, pos, clientData=None):
		if isinstance(item, (list, tuple)):
			for off, i in enumerate(item):
				self.Insert(i, pos + off)
			return pos
		self._items.insert(pos, _str(item))
		self._data.insert(pos, clientData)
		if self._sel >= pos:
			self._sel += 1
		self._changed()
		return pos

	def Set(self, items):
		self._items = [_str(i) for i in items]
		self._data = [None] * len(self._items)
		self._sel = -1
		self._changed()

	SetItems = Set

	def Clear(self):
		self.Set([])

	def Delete(self, n):
		del self._items[n]
		del self._data[n]
		if self._sel == n:
			self._sel = -1
		elif self._sel > n:
			self._sel -= 1
		self._changed()

	def GetCount(self):
		return len(self._items)

	Count = property(GetCount)

	def IsEmpty(self):
		return not self._items

	def GetItems(self):
		return list(self._items)

	GetStrings = GetItems
	Items = property(GetItems, Set)

	def GetString(self, n):
		return self._items[n] if 0 <= n < len(self._items) else ""

	def SetString(self, n, s):
		self._items[n] = _str(s)
		self._changed()

	def FindString(self, s, caseSensitive=False):
		for i, it in enumerate(self._items):
			if it == s or (not caseSensitive and it.lower() == _str(s).lower()):
				return i
		return wx.NOT_FOUND

	def SetClientData(self, n, data=None):
		self._data[n] = data

	SetClientObject = SetClientData

	def GetClientData(self, n=None):
		return self._data[n] if n is not None and 0 <= n < len(self._data) else None

	GetClientObject = GetClientData

	def HasClientData(self):
		return any(d is not None for d in self._data)

	# selection
	def GetSelection(self):
		return self._sel

	GetCurrentSelection = GetSelection

	def SetSelection(self, n):
		self._sel = n if -1 <= n < len(self._items) else -1
		self._changed()

	Selection = property(GetSelection, SetSelection)
	Select = SetSelection

	def GetStringSelection(self):
		return self.GetString(self._sel)

	def SetStringSelection(self, s):
		i = self.FindString(s)
		if i == wx.NOT_FOUND:
			return False
		self.SetSelection(i)
		return True

	StringSelection = property(GetStringSelection, SetStringSelection)

	def _node(self):
		n = baseNode(self)
		n.update(items=list(self._items), selection=self._sel)
		return n

	def _select(self, i):
		if not (0 <= i < len(self._items)):
			return
		self._sel = i
		self._fire(getattr(wx, self._event), selection=i, intValue=i, string=self._items[i])

	def _uiEvent(self, kind, value):
		if kind == "select":
			self._select(_int(value))
		else:
			super()._uiEvent(kind, value)


class Choice(ItemContainer):
	pass


class ComboBox(ItemContainer):
	_kind = "combo"
	_event = "EVT_COMBOBOX"

	def __init__(self, parent=None, id=-1, value="", pos=None, size=None, choices=(), style=0, *a, **k):
		value = k.pop("value", value)
		super().__init__(parent, id, pos, size, choices, style, **k)
		self._value = _str(value)
		if self._value in self._items:
			self._sel = self._items.index(self._value)

	def GetValue(self):
		return self._value if not (self._style & wx.CB_READONLY) or self._sel < 0 else self._items[self._sel]

	def SetValue(self, v):
		self._value = _str(v)
		self._sel = self._items.index(self._value) if self._value in self._items else -1
		self._changed()

	ChangeValue = SetValue
	Value = property(GetValue, SetValue)

	def SetSelection(self, n, *to):
		if to:
			return
		super().SetSelection(n)
		if self._sel >= 0:
			self._value = self._items[self._sel]

	def _node(self):
		n = super()._node()
		n.update(value=self.GetValue(), editable=not (self._style & wx.CB_READONLY))
		return n

	def _select(self, i):
		if 0 <= i < len(self._items):
			self._value = self._items[i]
		super()._select(i)

	def _uiEvent(self, kind, value):
		if kind == "text":
			self._value = value
			self._sel = self._items.index(value) if value in self._items else -1
			self._fire(wx.EVT_TEXT, string=value)
		else:
			super()._uiEvent(kind, value)


BitmapComboBox = OwnerDrawnComboBox = ComboBox


class ListBox(ItemContainer):
	_kind = "list"
	_event = "EVT_LISTBOX"

	def __init__(self, *a, **k):
		super().__init__(*a, **k)
		self._multi = set()

	def _isMulti(self):
		return bool(self._style & (wx.LB_MULTIPLE | wx.LB_EXTENDED))

	def GetSelections(self):
		if self._isMulti():
			return sorted(self._multi)
		return [self._sel] if self._sel >= 0 else []

	def SetSelection(self, n, select=True):
		if self._isMulti():
			(self._multi.add if select else self._multi.discard)(n)
		super().SetSelection(n if select else -1)

	Select = SetSelection

	def Deselect(self, n):
		self.SetSelection(n, False)

	def IsSelected(self, n):
		return n in self._multi if self._isMulti() else n == self._sel

	def DeselectAll(self, *a):
		self._multi.clear()
		super().SetSelection(-1)

	def SetFirstItem(self, n):
		pass

	EnsureVisible = SetFirstItem

	def Set(self, items):
		self._multi = set()
		super().Set(items)

	def _node(self):
		n = super()._node()
		if self._isMulti():
			n.update(multiple=True, selected=sorted(self._multi))
		return n

	def _uiEvent(self, kind, value):
		if kind == "select" and self._isMulti():
			i = _int(value)
			if i in self._multi:
				self._multi.discard(i)
			else:
				self._multi.add(i)
			self._select(i)
		elif kind == "activate":
			i = _int(value)
			if 0 <= i < len(self._items):
				self._sel = i
				self._fire(wx.EVT_LISTBOX_DCLICK, selection=i, intValue=i, string=self._items[i])
		else:
			super()._uiEvent(kind, value)


SimpleHtmlListBox = VListBox = ListBox


class CheckListBox(ListBox):
	_kind = "checklist"

	def __init__(self, *a, **k):
		super().__init__(*a, **k)
		self._checked = set()

	def IsChecked(self, n):
		return n in self._checked

	def Check(self, n, check=True):
		(self._checked.add if check else self._checked.discard)(n)
		self._changed()

	def GetCheckedItems(self):
		return tuple(sorted(i for i in self._checked if i < len(self._items)))

	def SetCheckedItems(self, items):
		self._checked = set(items)
		self._changed()

	def GetCheckedStrings(self):
		return tuple(self._items[i] for i in self.GetCheckedItems())

	def SetCheckedStrings(self, strings):
		self.SetCheckedItems([i for i, s in enumerate(self._items) if s in strings])

	CheckedItems = property(GetCheckedItems, SetCheckedItems)
	CheckedStrings = property(GetCheckedStrings, SetCheckedStrings)

	def Set(self, items):
		self._checked = set()
		super().Set(items)

	def Delete(self, n):
		self._checked = set(i if i < n else i - 1 for i in self._checked if i != n)
		super().Delete(n)

	def _node(self):
		n = super()._node()
		n["checked"] = [i in self._checked for i in range(len(self._items))]
		return n

	def _uiEvent(self, kind, value):
		if kind == "checkitem":
			parts = str(value).split(":")
			i = _int(parts[0])
			if not 0 <= i < len(self._items):
				return
			new = _truthy(parts[1]) if len(parts) > 1 else i not in self._checked
			self.Check(i, new)
			self._sel = i
			self._fire(wx.EVT_CHECKLISTBOX, selection=i, intValue=i, string=self._items[i])
		else:
			super()._uiEvent(kind, value)


class RadioBox(ItemContainer):
	_kind = "radiogroup"
	_event = "EVT_RADIOBOX"

	def __init__(self, parent=None, id=-1, label="", pos=None, size=None, choices=(), majorDimension=0,
			style=0, *a, **k):
		k.pop("majorDimension", None)
		super().__init__(parent, id, pos, size, k.pop("choices", choices), style, label=k.pop("label", label), **k)
		self._sel = 0 if self._items else -1
		self._hidden = set()

	def EnableItem(self, n, enable=True):
		pass

	def ShowItem(self, n, show=True):
		(self._hidden.discard if show else self._hidden.add)(n)
		self._changed()

	def IsItemShown(self, n):
		return n not in self._hidden

	IsItemEnabled = lambda self, n: True
	GetItemLabel = ItemContainer.GetString
	SetItemLabel = ItemContainer.SetString

	def GetColumnCount(self):
		return 1

	GetRowCount = GetColumnCount

	def _node(self):
		n = super()._node()
		if self._hidden:
			n["hidden"] = sorted(self._hidden)
		return n
