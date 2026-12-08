# Nvidiator Android: wx menus. A popup menu (PopupMenu) or a frame's menu bar menu is shown on the
# Android screen as a list of items; choosing one runs the add-on's EVT_MENU handler.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from . import _ui
from ._base import EvtHandler, _uids, runNestedUntil
from ._toplevel import TopLevelWindow
from ._window import Window, _plainLabel, _str


class MenuItem(EvtHandler):
	def __init__(self, parentMenu=None, id=wx.ID_SEPARATOR, text="", helpString="", kind=wx.ITEM_NORMAL,
			subMenu=None):
		self._evInit()
		self._uid = next(_uids)
		self._menu = parentMenu
		self._id = wx.NewIdRef() if id in (wx.ID_ANY, None) else id
		self._text = _str(text) or wx.GetStockLabel(self._id)
		self._help = _str(helpString)
		self._kind = wx.ITEM_SEPARATOR if id == wx.ID_SEPARATOR else kind
		self._sub = subMenu
		self._checked = False
		self._enabled = True

	def GetId(self):
		return self._id

	Id = property(GetId)

	def GetItemLabel(self):
		return self._text

	GetText = GetLabel = GetItemLabel

	def GetItemLabelText(self):
		return _plainLabel(self._text)

	GetLabelText = GetItemLabelText

	def SetItemLabel(self, t):
		self._text = _str(t)

	SetText = SetLabel = SetItemLabel
	ItemLabel = property(GetItemLabel, SetItemLabel)
	ItemLabelText = property(GetItemLabelText)

	def GetHelp(self):
		return self._help

	def SetHelp(self, h):
		self._help = _str(h)

	def GetKind(self):
		return self._kind

	Kind = property(GetKind)

	def IsSeparator(self):
		return self._kind == wx.ITEM_SEPARATOR

	def IsCheckable(self):
		return self._kind in (wx.ITEM_CHECK, wx.ITEM_RADIO)

	def IsSubMenu(self):
		return self._sub is not None

	def GetSubMenu(self):
		return self._sub

	SubMenu = property(GetSubMenu)

	def SetSubMenu(self, m):
		self._sub = m

	def GetMenu(self):
		return self._menu

	def Check(self, check=True):
		if self._kind == wx.ITEM_RADIO and check and self._menu is not None:
			for it in self._menu._radioGroup(self):
				it._checked = False
		self._checked = bool(check)

	def IsChecked(self):
		return self._checked

	def Enable(self, enable=True):
		self._enabled = bool(enable)

	def IsEnabled(self):
		return self._enabled

	SetBitmap = SetBitmaps = SetFont = SetTextColour = SetBackgroundColour = SetAccel = lambda self, *a: None

	def _uiChildren(self):
		return []

	def _node(self):
		if self.IsSeparator():
			return None
		n = {"type": "menuitem", "uid": self._uid, "label": _plainLabel(self._text)}
		if self.IsCheckable():
			n["checked"] = self._checked
		if self._sub is not None:
			n["submenu"] = True
		if not self._enabled:
			n["enabled"] = False
		if self._help:
			n["help"] = self._help
		return n


class Menu(EvtHandler):
	def __init__(self, title="", style=0):
		self._evInit()
		self._title = _str(title)
		self._items = []
		self._invoker = None

	def _make(self, id, item="", helpString="", kind=wx.ITEM_NORMAL, subMenu=None):
		if isinstance(id, MenuItem):
			id._menu = self
			return id
		return MenuItem(self, id, item, helpString, kind, subMenu)

	def Append(self, id, item="", helpString="", kind=wx.ITEM_NORMAL, **k):
		if isinstance(item, Menu):  # old style Append(id, text, submenu)
			it = self._make(id, helpString, "", wx.ITEM_NORMAL, item)
		else:
			it = self._make(id, k.get("text", item), k.get("help", helpString), k.get("kind", kind))
		self._items.append(it)
		return it

	AppendItem = Append

	def AppendCheckItem(self, id, item="", help=""):
		return self.Append(id, item, help, wx.ITEM_CHECK)

	def AppendRadioItem(self, id, item="", help=""):
		it = self.Append(id, item, help, wx.ITEM_RADIO)
		if len(self._radioGroup(it)) == 1:
			it._checked = True
		return it

	def AppendSeparator(self):
		return self.Append(wx.ID_SEPARATOR)

	def AppendSubMenu(self, submenu, text, help=""):
		it = MenuItem(self, wx.ID_ANY, text, help, wx.ITEM_NORMAL, submenu)
		self._items.append(it)
		return it

	def AppendMenu(self, id, text, submenu, help=""):
		it = MenuItem(self, id, text, help, wx.ITEM_NORMAL, submenu)
		self._items.append(it)
		return it

	def Insert(self, pos, id, item="", helpString="", kind=wx.ITEM_NORMAL, subMenu=None):
		it = self._make(id, item, helpString, kind, subMenu)
		self._items.insert(pos, it)
		return it

	InsertItem = Insert

	def InsertSeparator(self, pos):
		return self.Insert(pos, wx.ID_SEPARATOR)

	def Prepend(self, id, item="", helpString="", kind=wx.ITEM_NORMAL):
		return self.Insert(0, id, item, helpString, kind)

	PrependItem = Prepend

	def PrependSeparator(self):
		return self.Insert(0, wx.ID_SEPARATOR)

	def _find(self, idOrItem):
		for it in self._items:
			if it is idOrItem or it._id == idOrItem:
				return it
		return None

	def Remove(self, idOrItem):
		it = self._find(idOrItem)
		if it is not None:
			self._items.remove(it)
		return it

	Delete = DestroyItem = Remove

	def FindItemById(self, id):
		for it in self._items:
			if it._id == id:
				return it
			if it._sub is not None:
				f = it._sub.FindItemById(id)
				if f is not None:
					return f
		return None

	def FindItem(self, idOrText):
		if isinstance(idOrText, str):
			for it in self._items:
				if it.GetItemLabelText() == _plainLabel(idOrText):
					return it._id
			return wx.NOT_FOUND
		return self.FindItemById(idOrText)

	def FindItemByPosition(self, pos):
		return self._items[pos]

	def GetMenuItems(self):
		return list(self._items)

	MenuItems = property(GetMenuItems)

	def GetMenuItemCount(self):
		return len(self._items)

	MenuItemCount = property(GetMenuItemCount)

	def _radioGroup(self, item):
		group = []
		for it in self._items:
			if it._kind == wx.ITEM_RADIO:
				group.append(it)
			elif item in group:
				break
			else:
				group = []
		return group

	def Check(self, id, check=True):
		it = self.FindItemById(id)
		if it:
			it.Check(check)

	def IsChecked(self, id):
		it = self.FindItemById(id)
		return bool(it and it._checked)

	def Enable(self, id, enable=True):
		it = self.FindItemById(id)
		if it:
			it.Enable(enable)

	def IsEnabled(self, id):
		it = self.FindItemById(id)
		return bool(it and it._enabled)

	def SetLabel(self, id, label):
		it = self.FindItemById(id)
		if it:
			it.SetItemLabel(label)

	def GetLabel(self, id):
		it = self.FindItemById(id)
		return it._text if it else ""

	def GetLabelText(self, id):
		it = self.FindItemById(id)
		return it.GetItemLabelText() if it else ""

	def SetTitle(self, t):
		self._title = _str(t)

	def GetTitle(self):
		return self._title

	Title = property(GetTitle, SetTitle)

	def Destroy(self):
		return True

	UpdateUI = Break = SetInvokingWindow = lambda self, *a: None

	def GetInvokingWindow(self):
		return self._invoker

	GetWindow = GetInvokingWindow


class MenuBar(EvtHandler):
	def __init__(self, style=0):
		self._evInit()
		self._menus = []
		self._frame = None

	def Append(self, menu, title):
		self._menus.append((menu, _str(title)))
		return True

	def Insert(self, pos, menu, title):
		self._menus.insert(pos, (menu, _str(title)))
		return True

	def GetMenu(self, i):
		return self._menus[i][0]

	def GetMenuCount(self):
		return len(self._menus)

	MenuCount = property(GetMenuCount)

	def GetMenus(self):
		return [(m, t) for m, t in self._menus]

	def FindMenu(self, title):
		for i, (m, t) in enumerate(self._menus):
			if _plainLabel(t) == _plainLabel(title):
				return i
		return wx.NOT_FOUND

	def FindItemById(self, id):
		for m, t in self._menus:
			it = m.FindItemById(id)
			if it is not None:
				return it
		return None

	FindItem = FindItemById

	def Check(self, id, c=True):
		it = self.FindItemById(id)
		if it:
			it.Check(c)

	def Enable(self, id, e=True):
		it = self.FindItemById(id)
		if it:
			it.Enable(e)

	def IsChecked(self, id):
		it = self.FindItemById(id)
		return bool(it and it._checked)

	EnableTop = SetMenuLabel = lambda self, *a: None


class _Popup(TopLevelWindow):
	"""A menu on screen: its items are buttons; a submenu replaces the list until Back."""
	_kind = "menu"

	def __init__(self, invoker, menu):
		super().__init__(None, -1, menu._title)
		self._invoker = invoker
		self._stack = [menu]
		self._done = False

	def _uiChildren(self):
		return list(self._stack[-1]._items)

	def _json(self):
		menu = self._stack[-1]
		kids = [n for n in (it._node() for it in menu._items) if n is not None]
		return {"type": "menu", "uid": self._uid, "title": _plainLabel(menu._title), "modal": True,
			"children": kids}

	def _finish(self):
		self._done = True
		TopLevelWindow.Show(self, False)

	def _choose(self, item):
		if not item._enabled:
			return
		if item._sub is not None:
			self._stack.append(item._sub)
			self._changed()
			return
		if item._kind == wx.ITEM_CHECK:
			item._checked = not item._checked
		elif item._kind == wx.ITEM_RADIO:
			item.Check(True)
		menu = self._stack[-1]
		self._finish()
		ev = wx.Event(wx.EVT_MENU.typeId, item._id, menu, checked=item._checked, intValue=int(item._checked))
		for m in reversed(self._stack):
			if m.ProcessEvent(ev):
				return
		inv = self._invoker
		if isinstance(inv, Window):
			inv._dispatch(ev)
		elif inv is not None and hasattr(inv, "ProcessEvent"):
			inv.ProcessEvent(ev)

	def _uiEvent(self, kind, value):
		if kind in ("cancel", "close", "closed"):
			if len(self._stack) > 1 and kind == "cancel":
				self._stack.pop()
				self._changed()
			else:
				self._finish()


def _itemEvent(self, kind, value):
	if kind == "click":
		for p in list(_ui._displayed.values()):
			if isinstance(p, _Popup) and self in p._stack[-1]._items:
				p._choose(self)
				return


MenuItem._uiEvent = _itemEvent


def showPopup(invoker, menu, wait=True):
	p = _Popup(invoker, menu)
	menu._invoker = invoker
	p.Show()
	if wait and not _ui.onAndroidUiThread():
		runNestedUntil(lambda: p._done)
	return True


def _popupMenu(self, menu, pos=None, *a):
	return showPopup(self, menu)


Window.PopupMenu = _popupMenu
Window.PopupMenuXY = _popupMenu
