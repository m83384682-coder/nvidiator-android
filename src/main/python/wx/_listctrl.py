# Nvidiator Android: wx.ListCtrl basics (report lists), drawn as a list whose rows read their columns.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._controls import Control
from ._lists import _int
from ._node import baseNode
from ._window import _str


class ListItem:
	def __init__(self, index=-1, text="", col=0):
		self.Id = index
		self.Text = text
		self.Column = col
		self.Data = 0

	def GetId(self):
		return self.Id

	def SetId(self, i):
		self.Id = i

	def GetText(self):
		return self.Text

	def SetText(self, t):
		self.Text = _str(t)

	def GetColumn(self):
		return self.Column

	def SetColumn(self, c):
		self.Column = c

	def GetData(self):
		return self.Data

	def SetData(self, d):
		self.Data = d

	SetMask = SetState = SetStateMask = SetWidth = SetAlign = SetImage = lambda self, *a: None


class ListCtrl(Control):
	_kind = "table"

	def __init__(self, parent=None, id=-1, pos=None, size=None, style=wx.LC_ICON, *a, **k):
		super().__init__(parent, id, "", style=k.pop("style", style), **{x: y for x, y in k.items() if x == "name"})
		self._cols = []
		self._rows = []
		self._data = []
		self._sel = set()
		self._focus = -1
		self._checkBoxes = False
		self._checked = set()

	# check boxes (wx 4.1): shown as Nvidiator's check list
	def EnableCheckBoxes(self, enable=True):
		self._checkBoxes = bool(enable)
		self._changed()
		return True

	def HasCheckBoxes(self):
		return self._checkBoxes

	def IsItemChecked(self, item):
		return item in self._checked

	def CheckItem(self, item, check=True):
		(self._checked.add if check else self._checked.discard)(item)
		self._changed()

	# columns
	def InsertColumn(self, col, heading="", format=0, width=-1):
		if isinstance(heading, ListItem):
			heading = heading.Text
		col = min(int(col), len(self._cols))
		self._cols.insert(col, _str(heading))
		for r in self._rows:
			r.insert(col, "")
		self._changed()
		return col

	def AppendColumn(self, heading, format=0, width=-1):
		return self.InsertColumn(len(self._cols), heading)

	def GetColumnCount(self):
		return len(self._cols)

	ColumnCount = property(GetColumnCount)

	def DeleteColumn(self, col):
		del self._cols[col]
		for r in self._rows:
			if col < len(r):
				del r[col]
		self._changed()

	def DeleteAllColumns(self):
		self._cols = []
		self._changed()

	def GetColumn(self, col):
		return ListItem(-1, self._cols[col], col)

	SetColumnWidth = SetColumnsOrder = SetItemImage = SetItemTextColour = SetItemBackgroundColour = lambda self, *a: None
	SetItemFont = SetImageList = AssignImageList = SetItemColumnImage = SetColumn = SetItemCount = lambda self, *a: None
	GetColumnWidth = lambda self, c: 100

	# rows
	def _width(self):
		return max(1, len(self._cols))

	def InsertItem(self, index, label="", imageIndex=-1):
		if isinstance(index, ListItem):
			label, index = index.Text, index.Id
		index = len(self._rows) if index is None or index < 0 or index > len(self._rows) else int(index)
		row = [""] * self._width()
		row[0] = _str(label)
		self._rows.insert(index, row)
		self._data.insert(index, 0)
		self._sel = set(i if i < index else i + 1 for i in self._sel)
		self._checked = set(i if i < index else i + 1 for i in self._checked)
		self._changed()
		return index

	InsertStringItem = InsertItem

	def SetItem(self, index, col=0, label="", imageId=-1):
		if isinstance(index, ListItem):
			index, col, label = index.Id, index.Column, index.Text
		row = self._rows[index]
		while len(row) <= col:
			row.append("")
		row[col] = _str(label)
		self._changed()
		return True

	SetStringItem = SetItem

	def SetItemText(self, index, label):
		self.SetItem(index, 0, label)

	def Append(self, entry):
		i = self.InsertItem(len(self._rows), entry[0] if entry else "")
		for c, v in enumerate(entry[1:], 1):
			self.SetItem(i, c, v)
		return i

	def DeleteItem(self, index):
		del self._rows[index]
		del self._data[index]
		self._sel = set(i if i < index else i - 1 for i in self._sel if i != index)
		self._checked = set(i if i < index else i - 1 for i in self._checked if i != index)
		if self._focus >= len(self._rows):
			self._focus = len(self._rows) - 1
		self._changed()
		return True

	def DeleteAllItems(self):
		self._rows, self._data, self._sel, self._focus = [], [], set(), -1
		self._checked = set()
		self._changed()
		return True

	ClearAll = DeleteAllItems

	def GetItemCount(self):
		return len(self._rows)

	ItemCount = property(GetItemCount)

	def GetItemText(self, index, col=0):
		try:
			return self._rows[index][col]
		except IndexError:
			return ""

	def GetItem(self, index, col=0):
		it = ListItem(index, self.GetItemText(index, col), col)
		it.Data = self._data[index] if 0 <= index < len(self._data) else 0
		return it

	def SetItemData(self, index, data):
		self._data[index] = data
		return True

	SetItemPyData = SetItemData

	def GetItemData(self, index):
		return self._data[index]

	GetItemPyData = GetItemData

	def FindItem(self, start, s, partial=False):
		for i in range(max(0, start), len(self._rows)):
			t = self._rows[i][0]
			if t == s or (partial and t.lower().startswith(_str(s).lower())):
				return i
		return -1

	# selection
	def Select(self, index, on=1):
		if self._style & wx.LC_SINGLE_SEL and on:
			self._sel = set()
		(self._sel.add if on else self._sel.discard)(index)
		self._changed()

	def Focus(self, index):
		self._focus = index
		self._changed()

	def GetFocusedItem(self):
		return self._focus

	def GetFirstSelected(self, *a):
		return min(self._sel) if self._sel else -1

	def GetNextSelected(self, item):
		later = [i for i in self._sel if i > item]
		return min(later) if later else -1

	def GetSelectedItemCount(self):
		return len(self._sel)

	def IsSelected(self, index):
		return index in self._sel

	def GetNextItem(self, item, geometry=0, state=0):
		if state & wx.LIST_STATE_SELECTED:
			return self.GetNextSelected(item)
		if state & wx.LIST_STATE_FOCUSED:
			return self._focus if self._focus > item else -1
		return item + 1 if item + 1 < len(self._rows) else -1

	def SetItemState(self, index, state, mask):
		if mask & wx.LIST_STATE_SELECTED:
			self.Select(index, bool(state & wx.LIST_STATE_SELECTED))
		if mask & wx.LIST_STATE_FOCUSED and state & wx.LIST_STATE_FOCUSED:
			self._focus = index
		return True

	def GetItemState(self, index, mask):
		s = 0
		if index in self._sel:
			s |= wx.LIST_STATE_SELECTED
		if index == self._focus:
			s |= wx.LIST_STATE_FOCUSED
		return s & mask

	def EnsureVisible(self, i):
		return True

	def SortItems(self, fn):
		import functools

		order = sorted(range(len(self._rows)), key=functools.cmp_to_key(lambda a, b: fn(self._data[a], self._data[b])))
		self._rows = [self._rows[i] for i in order]
		self._data = [self._data[i] for i in order]
		self._changed()
		return True

	def _rowText(self, r):
		parts = [r[0]]
		for c in range(1, len(r)):
			if r[c]:
				h = self._cols[c] if c < len(self._cols) else ""
				parts.append("%s: %s" % (h, r[c]) if h else r[c])
		return ", ".join(parts)

	def _node(self):
		n = baseNode(self)
		sel = self.GetFirstSelected()
		n.update(items=[self._rowText(r) for r in self._rows], selection=sel if sel >= 0 else self._focus,
			columns=list(self._cols))
		if not self._style & wx.LC_SINGLE_SEL and len(self._sel) > 1:
			n.update(multiple=True, selected=sorted(self._sel))
		if self._checkBoxes:
			n["type"] = "checklist"
			n["checked"] = [i in self._checked for i in range(len(self._rows))]
		return n

	def _uiEvent(self, kind, value):
		if kind == "checkitem":
			parts = str(value).split(":")
			i = _int(parts[0])
			if not 0 <= i < len(self._rows):
				return
			new = (parts[1].lower() in ("1", "true", "yes")) if len(parts) > 1 else i not in self._checked
			self.CheckItem(i, new)
			self._fire(wx.EVT_LIST_ITEM_CHECKED if new else wx.EVT_LIST_ITEM_UNCHECKED, selection=i, string=self.GetItemText(i))
			return
		i = _int(value)
		if kind == "select" and 0 <= i < len(self._rows):
			old = set(self._sel)
			self._sel = {i}
			self._focus = i
			for d in old - {i}:
				self._fire(wx.EVT_LIST_ITEM_DESELECTED, selection=d, string=self.GetItemText(d))
			self._fire(wx.EVT_LIST_ITEM_FOCUSED, selection=i, string=self.GetItemText(i))
			self._fire(wx.EVT_LIST_ITEM_SELECTED, selection=i, string=self.GetItemText(i))
		elif kind == "activate" and 0 <= i < len(self._rows):
			self._sel = {i}
			self._focus = i
			self._fire(wx.EVT_LIST_ITEM_ACTIVATED, selection=i, string=self.GetItemText(i))
		else:
			super()._uiEvent(kind, value)


ListView = ListCtrl
