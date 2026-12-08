# Nvidiator Android: gathers the wx window classes from their modules for "from ._windows import *".
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

from . import _ui  # noqa: F401
from ._base import (  # noqa: F401
	App, EvtHandler, GetActiveWindow, GetApp, GetTopLevelParent, GetTopLevelWindows, PyEvtHandler, PySimpleApp,
	PyTimer, Timer,
)
from ._window import Window  # noqa: F401
from . import _node  # noqa: F401  (adds drawing no-ops and the JSON node to Window)
from ._sizers import (  # noqa: F401
	BoxSizer, FlexGridSizer, GridBagSizer, GridSizer, Sizer, SizerFlags, SizerItem, StaticBoxSizer,
	StdDialogButtonSizer, WrapSizer,
)
from ._controls import (  # noqa: F401
	BitmapButton, BitmapToggleButton, Button, CheckBox, CommandLinkButton, Control, Gauge, GenericHyperlinkCtrl,
	HyperlinkCtrl, RadioButton, StaticBitmap, StaticBox, StaticLine, StaticText, ToggleButton,
)
from ._text import SearchCtrl, Slider, SpinButton, SpinCtrl, SpinCtrlDouble, TextCtrl  # noqa: F401
from ._lists import (  # noqa: F401
	BitmapComboBox, CheckListBox, Choice, ComboBox, ItemContainer, ListBox, OwnerDrawnComboBox, RadioBox,
	SimpleHtmlListBox, VListBox,
)
from ._listctrl import ListCtrl, ListItem, ListView  # noqa: F401
from ._toplevel import Dialog, Frame, MiniFrame, TopLevelWindow  # noqa: F401
from ._containers import (  # noqa: F401
	AuiNotebook, BookCtrlBase, Choicebook, CollapsiblePane, HScrolledWindow, HVScrolledWindow, Listbook,
	Notebook, Panel, PopupTransientWindow, PopupWindow, PyPanel, PyWindow, ScrolledCanvas, ScrolledPanel,
	ScrolledWindow, Simplebook, Toolbook, Treebook, VScrolledWindow,
)
from ._menus import Menu, MenuBar, MenuItem  # noqa: F401
from ._dialogs import (  # noqa: F401
	DirDialog, DirSelector, FileDialog, FileSelector,
	GenericMessageDialog, GetNumberFromUser, GetPasswordFromUser, GetSingleChoice, GetSingleChoiceIndex,
	GetTextFromUser, LoadFileSelector, MessageBox, MessageDialog, MultiChoiceDialog, NumberEntryDialog,
	PageSetupDialog, PasswordEntryDialog, PrintDialog, ProgressDialog, RichMessageDialog, SaveFileSelector,
	SingleChoiceDialog, TextEntryDialog,
)
from ._pickers import (  # noqa: F401
	CHOOSE_FULL, CLRP_DEFAULT_STYLE, CLRP_SHOW_LABEL, CLRP_USE_TEXTCTRL, DIRP_CHANGE_DIR, DIRP_DEFAULT_STYLE,
	DIRP_DIR_MUST_EXIST, DIRP_SMALL, DIRP_USE_TEXTCTRL, FLP_CHANGE_DIR, FLP_DEFAULT_STYLE, FLP_FILE_MUST_EXIST,
	FLP_OPEN, FLP_OVERWRITE_PROMPT, FLP_SAVE, FLP_SMALL, FLP_USE_TEXTCTRL, FNTP_DEFAULT_STYLE,
	FNTP_FONTDESC_AS_LABEL, FNTP_USE_TEXTCTRL, FNTP_USEFONT_FOR_LABEL, FR_DOWN, FR_MATCHCASE, FR_NOMATCHCASE,
	FR_NOUPDOWN, FR_NOWHOLEWORD, FR_REPLACEDIALOG, FR_WHOLEWORD, PB_USE_TEXTCTRL, ColourData, ColourDialog,
	ColourPickerCtrl, ColourPickerEvent, DataObjectComposite, DataObjectSimple, DirPickerCtrl, Drag_AllowMove,
	Drag_CopyOnly, Drag_DefaultMove, DragCancel, DragCopy, DragError, DragLink, DragMove, DragNone,
	DropFilesEvent, DropSource, DropTarget, FileDataObject, FileDirPickerEvent, FilePickerCtrl, FileDropTarget,
	FindDialogEvent, FindReplaceData, FindReplaceDialog, FontData, FontDialog, FontEnumerator, FontPickerCtrl,
	FontPickerEvent, GetColourFromUser, GetFontFromUser, TextDropTarget,
)


class ToolTip:
	def __init__(self, tip=""):
		self._tip = str(tip)

	def SetTip(self, t):
		self._tip = str(t)

	def GetTip(self):
		return self._tip

	@staticmethod
	def Enable(flag):
		pass

	SetDelay = SetAutoPop = SetReshow = Enable


class _Tree(Control):
	"""wx.TreeCtrl, kept minimal: items are remembered, drawn as a flat list of their labels."""
	_kind = "list"

	def __init__(self, parent=None, *a, **k):
		super().__init__(parent)
		self._items = {}
		self._order = []
		self._nextItem = 1

	def _add(self, parent, text, data=None):
		i = self._nextItem
		self._nextItem += 1
		self._items[i] = [str(text), data, parent]
		self._order.append(i)
		self._changed()
		return i

	def AddRoot(self, text, *a, **k):
		return self._add(None, text, k.get("data"))

	def AppendItem(self, parent, text, *a, **k):
		return self._add(parent, text, k.get("data"))

	def GetItemText(self, i):
		return self._items.get(i, [""])[0]

	def GetItemData(self, i):
		return self._items.get(i, ["", None])[1]

	GetItemPyData = GetItemData

	def SetItemData(self, i, d):
		self._items[i][1] = d

	def DeleteAllItems(self):
		self._items, self._order = {}, []
		self._changed()

	def GetSelection(self):
		return getattr(self, "_sel", None)

	SelectItem = lambda self, i, *a: setattr(self, "_sel", i)
	Expand = ExpandAll = Collapse = EnsureVisible = SetItemHasChildren = lambda self, *a: None

	def _node(self):
		from ._node import baseNode

		n = baseNode(self)
		sel = getattr(self, "_sel", None)
		n.update(items=[self._items[i][0] for i in self._order],
			selection=self._order.index(sel) if sel in self._order else -1)
		return n

	def _uiEvent(self, kind, value):
		import wx

		try:
			i = self._order[int(value)]
		except (ValueError, IndexError):
			return
		self._sel = i
		if kind == "select":
			self._fire(wx.EVT_TREE_SEL_CHANGED, selection=i)
		elif kind == "activate":
			self._fire(wx.EVT_TREE_ITEM_ACTIVATED, selection=i)


TreeCtrl = _Tree
TreeItemId = int
