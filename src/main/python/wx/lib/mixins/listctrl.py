# Nvidiator Android: wx.lib.mixins.listctrl (layout mixins do nothing on Android).
# Covered by the GNU General Public License, version 2.


class ListCtrlAutoWidthMixin:
	def __init__(self, *a, **k):
		pass

	setResizeColumn = resizeLastColumn = lambda self, *a: None


class ColumnSorterMixin(ListCtrlAutoWidthMixin):
	GetListCtrl = lambda self: self
	SortListItems = lambda self, *a: None


class CheckListCtrlMixin(ListCtrlAutoWidthMixin):
	def IsChecked(self, i):
		return i in getattr(self, "_checkedRows", set())

	def CheckItem(self, i, check=True):
		s = self.__dict__.setdefault("_checkedRows", set())
		(s.add if check else s.discard)(i)

	ToggleItem = lambda self, i: self.CheckItem(i, not self.IsChecked(i))


TextEditMixin = ListRowHighlighter = ListCtrlSelectionManagerMix = ListCtrlAutoWidthMixin
