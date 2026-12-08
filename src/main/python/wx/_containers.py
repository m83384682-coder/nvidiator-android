# Nvidiator Android: wx panels and notebooks (Panel, ScrolledPanel, Notebook and the other books).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._lists import _int
from ._node import baseNode
from ._window import Window, _plainLabel, _str


class Panel(Window):
	_kind = "panel"

	def __init__(self, parent=None, id=-1, pos=None, size=None, style=0, name="", *a, **k):
		if isinstance(id, str):
			id = -1
		k.pop("label", None)
		super().__init__(parent, id, "", style=style if isinstance(style, int) else 0,
			name=name if isinstance(name, str) else "", **k)

	def SetFocusIgnoringChildren(self):
		pass


class ScrolledWindow(Panel):
	def SetScrollbars(self, *a, **k):
		pass

	def GetScrollPixelsPerUnit(self):
		return (1, 1)


ScrolledPanel = ScrolledCanvas = Window_ = PyPanel = PyWindow = ScrolledWindow
VScrolledWindow = HScrolledWindow = HVScrolledWindow = ScrolledWindow
PopupWindow = PopupTransientWindow = Control_ = ScrolledWindow


class CollapsiblePane(Panel):
	def __init__(self, parent=None, id=-1, label="", *a, **k):
		super().__init__(parent, id)
		self._label = _str(k.get("label", label))
		self._pane = Panel(self)

	def GetPane(self):
		return self._pane

	def Collapse(self, c=True):
		pass

	Expand = Collapse
	IsCollapsed = lambda self: False
	IsExpanded = lambda self: True

	def _node(self):
		return self._pane._node() if self._pane._shown else None


class BookCtrlBase(Window):
	_kind = "notebook"

	def __init__(self, parent=None, id=-1, pos=None, size=None, style=0, name="", *a, **k):
		super().__init__(parent, id if isinstance(id, int) else -1, "", style=style if isinstance(style, int) else 0)
		self._pages = []  # [page, text]
		self._sel = -1

	def AddPage(self, page, text="", select=False, imageId=-1):
		return self.InsertPage(len(self._pages), page, text, select)

	def InsertPage(self, index, page, text="", select=False, imageId=-1):
		if page._parent is not self:
			page.Reparent(self)
		self._pages.insert(index, [page, _str(text)])
		if select or self._sel < 0:
			self._sel = index
		elif index <= self._sel:
			self._sel += 1
		self._changed()
		return True

	def GetPageCount(self):
		return len(self._pages)

	PageCount = property(GetPageCount)

	def GetPage(self, i):
		return self._pages[i][0] if 0 <= i < len(self._pages) else None

	def GetPageText(self, i):
		return self._pages[i][1] if 0 <= i < len(self._pages) else ""

	def SetPageText(self, i, t):
		self._pages[i][1] = _str(t)
		self._changed()
		return True

	def FindPage(self, page):
		for i, (p, t) in enumerate(self._pages):
			if p is page:
				return i
		return wx.NOT_FOUND

	def GetSelection(self):
		return self._sel

	Selection = property(GetSelection)

	def GetCurrentPage(self):
		return self.GetPage(self._sel)

	CurrentPage = property(GetCurrentPage)

	def ChangeSelection(self, i):
		old = self._sel
		if 0 <= i < len(self._pages):
			self._sel = i
			self._changed()
		return old

	SetSelection = ChangeSelection

	def RemovePage(self, i):
		if not 0 <= i < len(self._pages):
			return False
		del self._pages[i]
		if self._sel >= len(self._pages):
			self._sel = len(self._pages) - 1
		self._changed()
		return True

	def DeletePage(self, i):
		p = self.GetPage(i)
		ok = self.RemovePage(i)
		if ok and p is not None:
			p.Destroy()
		return ok

	def DeleteAllPages(self):
		while self._pages:
			self.DeletePage(0)
		return True

	AdvanceSelection = SetImageList = AssignImageList = SetPageImage = SetPadding = lambda self, *a: None

	def GetListView(self):
		return None

	GetChoiceCtrl = GetTreeCtrl = GetListView

	def _node(self):
		n = baseNode(self)
		n.update(items=[_plainLabel(t) for p, t in self._pages], selection=self._sel)
		page = self.GetCurrentPage()
		n["children"] = [page._node()] if page is not None and page._shown else []
		return n

	def _uiEvent(self, kind, value):
		if kind in ("page", "select"):
			i = _int(value)
			if 0 <= i < len(self._pages) and i != self._sel:
				old = self._sel
				changing = wx.Event(wx.NewEventType(), self._id, self, selection=i)
				self._sel = i
				for b in (wx.EVT_NOTEBOOK_PAGE_CHANGED, wx.EVT_BOOKCTRL_PAGE_CHANGED):
					self._fire(b, selection=i, intValue=old)
				del changing
		else:
			super()._uiEvent(kind, value)


Notebook = Listbook = Choicebook = Treebook = Toolbook = Simplebook = AuiNotebook = BookCtrlBase
