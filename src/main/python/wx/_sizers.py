# Nvidiator Android: wx sizers. Only the order of items is kept (it sets the reading order on the
# Android screen); sizes, borders and proportions are left to Android's own layout.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._window import Window


class SizerItem:
	def __init__(self, obj=None, proportion=0, flag=0, border=0, userData=None):
		self._obj = obj
		self._proportion = proportion
		self._flag = flag
		self._border = border
		self._userData = userData

	def GetWindow(self):
		return self._obj if isinstance(self._obj, Window) else None

	def GetSizer(self):
		return self._obj if isinstance(self._obj, Sizer) else None

	Window = property(GetWindow)
	Sizer = property(GetSizer)

	def IsWindow(self):
		return self.GetWindow() is not None

	def IsSizer(self):
		return self.GetSizer() is not None

	def IsSpacer(self):
		return self._obj is None

	def GetProportion(self):
		return self._proportion

	def SetProportion(self, p):
		self._proportion = p

	def GetFlag(self):
		return self._flag

	def SetFlag(self, f):
		self._flag = f

	def GetBorder(self):
		return self._border

	def SetBorder(self, b):
		self._border = b

	def GetUserData(self):
		return self._userData

	def Show(self, show=True):
		if self._obj is not None:
			self._obj.Show(show)

	def IsShown(self):
		return self._obj.IsShown() if self._obj is not None else True

	def DeleteWindows(self):
		if self._obj is not None:
			self._obj.Destroy() if isinstance(self._obj, Window) else self._obj.DeleteWindows()

	def SetMinSize(self, *a):
		pass

	def GetMinSize(self):
		return wx.Size(0, 0)


class SizerFlags:
	def __init__(self, proportion=0):
		self._proportion = proportion
		self._flag = 0
		self._border = 0

	def _self(self, *a, **k):
		return self

	Expand = Border = Centre = Center = Left = Right = Top = Bottom = Align = DoubleBorder = _self
	TripleBorder = HorzBorder = DoubleHorzBorder = Shaped = FixedMinSize = ReserveSpaceEvenIfHidden = _self
	CenterVertical = CentreVertical = CenterHorizontal = CentreHorizontal = _self

	def Proportion(self, p):
		self._proportion = p
		return self

	@staticmethod
	def GetDefaultBorder():
		return 5


class Sizer:
	def __init__(self, *a, **k):
		self._items = []
		self._owner = None
		self._orient = a[0] if a and isinstance(a[0], int) else k.get("orient", wx.VERTICAL)
		self._containingWindow = None

	def _item(self, obj, proportion=0, flag=0, border=0, userData=None, *a, **k):
		if isinstance(proportion, SizerFlags):
			proportion, flag, border = proportion._proportion, proportion._flag, proportion._border
		if isinstance(obj, tuple) or isinstance(obj, int) or obj is None:
			obj = None  # spacer
		it = obj if isinstance(obj, SizerItem) else SizerItem(obj, proportion, flag, border, userData)
		if isinstance(obj, Window):
			obj._containingSizer = self
		return it

	def Add(self, obj, *a, **k):
		it = self._item(obj, *a, **k)
		self._items.append(it)
		self._touch()
		return it

	def Insert(self, index, obj, *a, **k):
		it = self._item(obj, *a, **k)
		self._items.insert(index, it)
		self._touch()
		return it

	def Prepend(self, obj, *a, **k):
		return self.Insert(0, obj, *a, **k)

	def AddMany(self, items):
		for i in items:
			if isinstance(i, (tuple, list)):
				self.Add(*i)
			else:
				self.Add(i)

	def AddSpacer(self, size=0):
		return self.Add(None)

	AddStretchSpacer = InsertSpacer = InsertStretchSpacer = PrependSpacer = PrependStretchSpacer = AddSpacer

	def _touch(self):
		w = self._owner
		if w is not None:
			w._changed()

	def _index(self, obj):
		if isinstance(obj, int):
			return obj if 0 <= obj < len(self._items) else -1
		for i, it in enumerate(self._items):
			if it._obj is obj or it is obj:
				return i
		return -1

	def Detach(self, obj):
		i = self._index(obj)
		if i < 0:
			return False
		del self._items[i]
		self._touch()
		return True

	def Remove(self, obj):
		return self.Detach(obj)

	def Replace(self, old, new, recursive=False):
		i = self._index(old)
		if i < 0:
			return False
		self._items[i]._obj = new
		self._touch()
		return True

	def Clear(self, delete_windows=False):
		if delete_windows:
			for it in self._items:
				it.DeleteWindows()
		self._items = []
		self._touch()

	def DeleteWindows(self):
		self.Clear(True)

	def GetChildren(self):
		return list(self._items)

	Children = property(GetChildren)

	def GetItem(self, obj, recursive=False):
		i = self._index(obj)
		return self._items[i] if i >= 0 else None

	def GetItemCount(self):
		return len(self._items)

	ItemCount = property(GetItemCount)

	def IsEmpty(self):
		return not self._items

	def Show(self, obj, show=True, recursive=False):
		if isinstance(obj, bool):
			for it in self._items:
				it.Show(obj)
			return True
		it = self.GetItem(obj)
		if it is not None:
			it.Show(show)
			return True
		return False

	def Hide(self, obj, recursive=False):
		return self.Show(obj, False)

	ShowItems = lambda self, show: self.Show(bool(show))

	def IsShown(self, obj):
		it = self.GetItem(obj)
		return it.IsShown() if it else False

	def GetOrientation(self):
		return self._orient

	Orientation = property(GetOrientation)

	def GetContainingWindow(self):
		return self._owner

	def SetContainingWindow(self, w):
		self._owner = w

	def _noop(self, *a, **k):
		return None

	Layout = Fit = FitInside = SetSizeHints = SetMinSize = SetDimension = RecalcSizes = SetItemMinSize = _noop
	SetVirtualSizeHints = SetCols = SetRows = SetVGap = SetHGap = AddGrowableCol = AddGrowableRow = _noop
	SetFlexibleDirection = SetNonFlexibleGrowMode = SetEmptyCellSize = RemoveGrowableCol = _noop

	def GetMinSize(self):
		return wx.Size(0, 0)

	GetSize = CalcMin = ComputeFittingClientSize = GetMinSize


class BoxSizer(Sizer):
	pass


class WrapSizer(BoxSizer):
	pass


class StaticBoxSizer(BoxSizer):
	"""A sizer drawn as a labelled group. Controls made with GetStaticBox() as parent are drawn inside it."""

	def __init__(self, box=None, orient=wx.VERTICAL, parent=None, label=""):
		super().__init__(orient)
		from ._controls import StaticBox

		if isinstance(box, int):
			box, orient = None, box
			self._orient = orient
		if box is None:
			box = StaticBox(parent, label=label)
		self._box = box
		box._sizer = self

	def GetStaticBox(self):
		return self._box

	StaticBox = property(GetStaticBox)


class GridSizer(Sizer):
	def __init__(self, rows=0, cols=0, vgap=0, hgap=0, *a, **k):
		super().__init__(wx.VERTICAL)

	def GetCols(self):
		return 2

	GetRows = GetCols


class FlexGridSizer(GridSizer):
	pass


class GridBagSizer(FlexGridSizer):
	def Add(self, obj, pos=None, span=None, flag=0, border=0, userData=None, *a, **k):
		return super().Add(obj, 0, flag, border, userData)


class StdDialogButtonSizer(BoxSizer):
	def __init__(self):
		super().__init__(wx.HORIZONTAL)

	def AddButton(self, b):
		return self.Add(b)

	SetAffirmativeButton = SetNegativeButton = SetCancelButton = AddButton

	def Realize(self):
		pass


GBPosition = GBSpan = wx.Size
