# Nvidiator Android: wx's colour, font and find/replace dialogs as real dialogs, the picker controls
# (file, folder, colour, font), and drag and drop targets.
#
# Android has no drag and drop between an add-on's window and other apps' files, so a window with
# a file drop target gets a "Drop files" button: it opens Android's file picker and hands the chosen
# files to the add-on's OnDropFiles, as a drop would. A text drop target gets a "Drop text" button
# that drops what's on the clipboard.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import os

import wx
from logHandler import log

from . import _files
from ._base import _uids
from ._controls import Button, CheckBox, Control, RadioButton, StaticText
from ._lists import Choice, RadioBox
from ._node import baseNode
from ._text import SpinCtrl, TextCtrl
from ._toplevel import Dialog
from ._window import Window, _str

for _n in ("EVT_FIND EVT_FIND_NEXT EVT_FIND_REPLACE EVT_FIND_REPLACE_ALL EVT_FIND_CLOSE EVT_DROP_FILES "
		"EVT_FILEPICKER_CHANGED EVT_DIRPICKER_CHANGED EVT_COLOURPICKER_CHANGED EVT_FONTPICKER_CHANGED").split():
	if not isinstance(vars(wx).get(_n), wx.PyEventBinder):
		wx._binder(_n)

FR_DOWN = 1
FR_WHOLEWORD = 2
FR_MATCHCASE = 4
FR_REPLACEDIALOG = 1
FR_NOUPDOWN = 2
FR_NOMATCHCASE = 4
FR_NOWHOLEWORD = 8
CHOOSE_FULL = True


def _t(s):
	"""NVDA/wx wording through NVDA's own translations when it has them."""
	try:
		import builtins

		return builtins.__dict__.get("_", lambda x: x)(s)
	except Exception:
		return s


# --- colour ----------------------------------------------------------------------------------------
class ColourData:
	def __init__(self, *a):
		self._colour = wx.Colour(0, 0, 0)
		self._full = False
		self._custom = [wx.Colour(255, 255, 255) for _ in range(16)]

	def GetColour(self):
		return self._colour

	def SetColour(self, c):
		self._colour = wx.Colour(c)

	Colour = property(GetColour, SetColour)

	def GetChooseFull(self):
		return self._full

	def SetChooseFull(self, f):
		self._full = bool(f)

	def GetCustomColour(self, i):
		return self._custom[i]

	def SetCustomColour(self, i, c):
		self._custom[i] = wx.Colour(c)

	GetChooseAlpha = lambda self: False
	SetChooseAlpha = lambda self, f: None

	def ToString(self):
		return self._colour.GetAsString(wx.C2S_HTML_SYNTAX)

	def FromString(self, s):
		self._colour = wx.Colour(s)
		return self._colour.IsOk()


_NAMED = ["black", "white", "red", "green", "blue", "yellow", "cyan", "magenta", "orange", "purple", "pink",
	"brown", "grey", "light grey", "dark grey", "navy", "maroon", "olive", "teal", "gold", "silver", "violet",
	"turquoise"]


class ColourDialog(Dialog):
	"""Pick a colour by name or by its red, green and blue amounts (0 to 255)."""

	def __init__(self, parent=None, data=None, *a, **k):
		super().__init__(parent, -1, _t("Colour"))
		self._data = data if isinstance(data, ColourData) else ColourData()
		c = self._data.GetColour()
		StaticText(self, label=_t("Colour name"))
		self._names = Choice(self, choices=[_t("Custom")] + _NAMED)
		self._spins = []
		for label, v in ((_t("Red"), c.Red()), (_t("Green"), c.Green()), (_t("Blue"), c.Blue())):
			StaticText(self, label=label)
			self._spins.append(SpinCtrl(self, min=0, max=255, initial=v))
		self._shown_ = StaticText(self, label="")
		self.CreateButtonSizer(wx.OK | wx.CANCEL)
		for b in self._buttons():
			if b._id == wx.ID_OK:
				b.SetDefault()
		self._names.Bind(wx.EVT_CHOICE, self._onName)
		for s in self._spins:
			s.Bind(wx.EVT_SPINCTRL, self._onSpin)
			s.Bind(wx.EVT_TEXT, self._onSpin)
		self._sync()

	def _colour(self):
		return wx.Colour(*(s.GetValue() for s in self._spins))

	def _sync(self):
		c = self._colour()
		name = c.GetAsString(wx.C2S_NAME | wx.C2S_HTML_SYNTAX)
		idx = _NAMED.index(name) + 1 if name in _NAMED else 0
		if self._names.GetSelection() != idx:
			self._names.SetSelection(idx)
		self._shown_.SetLabel("%s: %s" % (_t("Colour"), name if idx else c.GetAsString(wx.C2S_HTML_SYNTAX)))

	def _onName(self, evt):
		i = self._names.GetSelection()
		if i > 0:
			rgb = wx._COLOUR_NAMES[_NAMED[i - 1]]
			for s, v in zip(self._spins, rgb):
				s.SetValue(v)
		self._sync()

	def _onSpin(self, evt):
		self._sync()

	def TransferDataFromWindow(self):
		self._data.SetColour(self._colour())
		return True

	def GetColourData(self):
		return self._data


def GetColourFromUser(parent=None, colInit=None, caption="", data=None):
	d = ColourData() if data is None else data
	if colInit is not None:
		d.SetColour(colInit)
	dlg = ColourDialog(parent, d)
	if caption:
		dlg.SetTitle(caption)
	try:
		return d.GetColour() if dlg.ShowModal() == wx.ID_OK else wx.Colour(None)
	finally:
		dlg.Destroy()


# --- font ------------------------------------------------------------------------------------------
class FontData:
	def __init__(self, *a):
		self._initial = wx.Font()
		self._chosen = wx.Font()
		self._colour = wx.Colour(0, 0, 0)

	def GetInitialFont(self):
		return self._initial

	def SetInitialFont(self, f):
		self._initial = wx.Font(f)

	def GetChosenFont(self):
		return self._chosen

	def SetChosenFont(self, f):
		self._chosen = wx.Font(f)

	def GetColour(self):
		return self._colour

	def SetColour(self, c):
		self._colour = wx.Colour(c)

	EnableEffects = SetAllowSymbols = SetShowHelp = SetRange = lambda self, *a: None
	GetEnableEffects = GetAllowSymbols = GetShowHelp = lambda self: True


#: Font faces Android always has.
_FACES = ["sans-serif", "serif", "monospace", "sans-serif-condensed", "sans-serif-light", "cursive"]


class FontEnumerator:
	def __init__(self, *a):
		pass

	@staticmethod
	def GetFacenames(*a, **k):
		return list(_FACES)

	@staticmethod
	def IsValidFacename(name):
		return name in _FACES

	def EnumerateFacenames(self, *a, **k):
		for f in _FACES:
			if hasattr(self, "OnFacename") and self.OnFacename(f) is False:
				break
		return True

	EnumerateEncodings = lambda self, *a: True
	GetEncodings = staticmethod(lambda *a: [])


class FontDialog(Dialog):
	"""Pick a font face, size, bold and italic."""

	def __init__(self, parent=None, data=None, *a, **k):
		super().__init__(parent, -1, _t("Font"))
		self._data = data if isinstance(data, FontData) else FontData()
		f = self._data.GetInitialFont()
		faces = list(_FACES)
		if f.GetFaceName() and f.GetFaceName() not in faces:
			faces.insert(0, f.GetFaceName())
		self._faces = faces
		StaticText(self, label=_t("Font"))
		self._face = Choice(self, choices=faces)
		self._face.SetSelection(faces.index(f.GetFaceName()) if f.GetFaceName() in faces else 0)
		StaticText(self, label=_t("Size"))
		self._size = SpinCtrl(self, min=4, max=96, initial=f.GetPointSize())
		self._bold = CheckBox(self, label=_t("Bold"))
		self._bold.SetValue(f.GetWeight() == wx.FONTWEIGHT_BOLD)
		self._italic = CheckBox(self, label=_t("Italic"))
		self._italic.SetValue(f.GetStyle() == wx.FONTSTYLE_ITALIC)
		self._underline = CheckBox(self, label=_t("Underline"))
		self._underline.SetValue(f.GetUnderlined())
		self.CreateButtonSizer(wx.OK | wx.CANCEL)
		for b in self._buttons():
			if b._id == wx.ID_OK:
				b.SetDefault()

	def TransferDataFromWindow(self):
		f = wx.Font(self._size.GetValue(), wx.FONTFAMILY_DEFAULT,
			wx.FONTSTYLE_ITALIC if self._italic.GetValue() else wx.FONTSTYLE_NORMAL,
			wx.FONTWEIGHT_BOLD if self._bold.GetValue() else wx.FONTWEIGHT_NORMAL,
			self._underline.GetValue(), self._face.GetStringSelection())
		self._data.SetChosenFont(f)
		return True

	def GetFontData(self):
		return self._data


def GetFontFromUser(parent=None, fontInit=None, caption=""):
	d = FontData()
	if fontInit is not None:
		d.SetInitialFont(fontInit)
	dlg = FontDialog(parent, d)
	if caption:
		dlg.SetTitle(caption)
	try:
		return d.GetChosenFont() if dlg.ShowModal() == wx.ID_OK else wx.Font()
	finally:
		dlg.Destroy()


# --- find and replace ------------------------------------------------------------------------------
class FindReplaceData:
	def __init__(self, flags=0):
		self._find = ""
		self._replace = ""
		self._flags = flags

	def GetFindString(self):
		return self._find

	def SetFindString(self, s):
		self._find = _str(s)

	def GetReplaceString(self):
		return self._replace

	def SetReplaceString(self, s):
		self._replace = _str(s)

	def GetFlags(self):
		return self._flags

	def SetFlags(self, f):
		self._flags = int(f)

	FindString = property(GetFindString, SetFindString)
	ReplaceString = property(GetReplaceString, SetReplaceString)
	Flags = property(GetFlags, SetFlags)


class FindDialogEvent(wx.Event):
	def __init__(self, eventType=None, id=0, dialog=None, data=None):
		super().__init__(eventType, id, dialog)
		self._dialog = dialog
		data = data or FindReplaceData()
		self._findS, self._replS, self._flagsV = data.GetFindString(), data.GetReplaceString(), data.GetFlags()

	def GetDialog(self):
		return self._dialog

	def GetFindString(self):
		return self._findS

	def GetReplaceString(self):
		return self._replS

	def GetFlags(self):
		return self._flagsV


class FindReplaceDialog(Dialog):
	"""wx's modeless find (and replace) dialog. Its events go to the dialog's parent, as in wx."""

	def __init__(self, parent=None, data=None, title="", style=0, *a, **k):
		super().__init__(parent, -1, title or _t("Find"))
		self._data = data if isinstance(data, FindReplaceData) else FindReplaceData(FR_DOWN)
		self._frstyle = style if isinstance(style, int) else 0
		StaticText(self, label=_t("Find what:"))
		self._findCtl = TextCtrl(self, value=self._data.GetFindString())
		self._replCtl = None
		if self._frstyle & FR_REPLACEDIALOG:
			StaticText(self, label=_t("Replace with:"))
			self._replCtl = TextCtrl(self, value=self._data.GetReplaceString())
		fl = self._data.GetFlags()
		self._case = self._word = self._down = None
		if not self._frstyle & FR_NOMATCHCASE:
			self._case = CheckBox(self, label=_t("Match case"))
			self._case.SetValue(bool(fl & FR_MATCHCASE))
		if not self._frstyle & FR_NOWHOLEWORD:
			self._word = CheckBox(self, label=_t("Whole word"))
			self._word.SetValue(bool(fl & FR_WHOLEWORD))
		if not self._frstyle & FR_NOUPDOWN:
			self._down = RadioBox(self, label=_t("Direction"), choices=[_t("Up"), _t("Down")])
			self._down.SetSelection(1 if fl & FR_DOWN else 0)
		self._findBtn = Button(self, wx.ID_FIND, _t("Find next"))
		self._findBtn.SetDefault()
		self._findBtn.Bind(wx.EVT_BUTTON, lambda e: self._send(wx.EVT_FIND_NEXT if self._searched else wx.EVT_FIND))
		self._searched = False
		if self._replCtl is not None:
			b = Button(self, -1, _t("Replace"))
			b.Bind(wx.EVT_BUTTON, lambda e: self._send(wx.EVT_FIND_REPLACE))
			b = Button(self, -1, _t("Replace all"))
			b.Bind(wx.EVT_BUTTON, lambda e: self._send(wx.EVT_FIND_REPLACE_ALL))
		cancel = Button(self, wx.ID_CANCEL)
		cancel.Bind(wx.EVT_BUTTON, lambda e: self._closeFind())

	def _collect(self):
		d = self._data
		d.SetFindString(self._findCtl.GetValue())
		if self._replCtl is not None:
			d.SetReplaceString(self._replCtl.GetValue())
		f = 0
		if self._case is not None and self._case.GetValue():
			f |= FR_MATCHCASE
		if self._word is not None and self._word.GetValue():
			f |= FR_WHOLEWORD
		if self._down is None or self._down.GetSelection() == 1:
			f |= FR_DOWN
		d.SetFlags(f)

	def _send(self, binder):
		self._collect()
		if binder is wx.EVT_FIND:
			self._searched = True
		ev = FindDialogEvent(binder.typeId, self._id, self, self._data)
		if not self.ProcessEvent(ev) and self._parent is not None:
			self._parent._dispatch(ev)

	def _closeFind(self):
		self._send(wx.EVT_FIND_CLOSE)
		self._end(wx.ID_CANCEL)

	def _closeDefault(self):
		self._closeFind()

	def GetData(self):
		return self._data

	def SetData(self, d):
		self._data = d


# --- picker controls -------------------------------------------------------------------------------
class FileDirPickerEvent(wx.Event):
	def __init__(self, eventType=None, generator=None, id=0, path=""):
		super().__init__(eventType, id, generator, string=path)
		self._path = path

	def GetPath(self):
		return self._path

	def SetPath(self, p):
		self._path = p

	Path = property(GetPath, SetPath)


ColourPickerEvent = FontPickerEvent = FileDirPickerEvent
PB_USE_TEXTCTRL = 0x2
FLP_OPEN = 0x400
FLP_SAVE = 0x800
FLP_OVERWRITE_PROMPT = 0x1000
FLP_FILE_MUST_EXIST = 0x2000
FLP_CHANGE_DIR = 0x4000
FLP_SMALL = 0x8000
FLP_USE_TEXTCTRL = PB_USE_TEXTCTRL
FLP_DEFAULT_STYLE = FLP_OPEN | FLP_FILE_MUST_EXIST | PB_USE_TEXTCTRL
DIRP_DIR_MUST_EXIST = 0x8
DIRP_CHANGE_DIR = 0x10
DIRP_SMALL = FLP_SMALL
DIRP_USE_TEXTCTRL = PB_USE_TEXTCTRL
DIRP_DEFAULT_STYLE = DIRP_DIR_MUST_EXIST | PB_USE_TEXTCTRL
CLRP_DEFAULT_STYLE = 0
CLRP_USE_TEXTCTRL = PB_USE_TEXTCTRL
CLRP_SHOW_LABEL = 0x8
FNTP_DEFAULT_STYLE = 0
FNTP_USE_TEXTCTRL = PB_USE_TEXTCTRL
FNTP_FONTDESC_AS_LABEL = 0x8
FNTP_USEFONT_FOR_LABEL = 0x10


class _PickerCtrl(Control):
	"""A picker drawn as one button that says what's chosen; tapping it opens the picker."""

	_kind = "button"
	_binderName = "EVT_FILEPICKER_CHANGED"

	def _value(self):
		return ""

	def _eventValue(self):
		return getattr(self, "_path", "") or self._value()

	def _node(self):
		n = baseNode(self, "button")
		v = self._value() or _t("None")
		label = self._label or self._message
		n["label"] = ("%s: %s" % (label, v)) if label else v
		return n

	def _uiEvent(self, kind, value):
		if kind == "click" and self.IsEnabled():
			if self._choose():
				self._changed()
				ev = FileDirPickerEvent(getattr(wx, self._binderName).typeId, self, self._id, self._eventValue())
				self._dispatch(ev)
		else:
			super()._uiEvent(kind, value)

	def GetTextCtrl(self):
		return None

	HasTextCtrl = lambda self: False
	GetPickerCtrl = lambda self: self
	SetInternalMargin = SetPickerCtrlProportion = SetTextCtrlProportion = SetPickerCtrlGrowable = (
		lambda self, *a: None)
	SetTextCtrlGrowable = SetInitialDirectory = lambda self, *a: None
	IsPickerCtrlGrowable = IsTextCtrlGrowable = lambda self: True


class FilePickerCtrl(_PickerCtrl):
	def __init__(self, parent=None, id=-1, path="", message="Select a file", wildcard="*.*", pos=None, size=None,
			style=FLP_DEFAULT_STYLE, validator=None, name="filepicker", *a, **k):
		super().__init__(parent, id, "", style=k.get("style", style), name=name)
		self._path = _str(k.get("path", path))
		self._message = _str(k.get("message", message))
		self._wildcard = _str(k.get("wildcard", wildcard))

	def _value(self):
		return os.path.basename(self._path)

	def _choose(self):
		st = self._style if isinstance(self._style, int) else 0
		paths = _files.pick(mode="save" if st & FLP_SAVE else "open", extensions=_files.extensionsFor(self._wildcard),
			title=self._message, name=os.path.basename(self._path))
		if paths:
			self._path = paths[0]
			return True
		return False

	def GetPath(self):
		return self._path

	def SetPath(self, p):
		self._path = _str(p)
		self._changed()

	Path = property(GetPath, SetPath)
	GetTextCtrlValue = GetPath


class DirPickerCtrl(FilePickerCtrl):
	_binderName = "EVT_DIRPICKER_CHANGED"

	def __init__(self, parent=None, id=-1, path="", message="Select a folder", pos=None, size=None,
			style=DIRP_DEFAULT_STYLE, validator=None, name="dirpicker", *a, **k):
		FilePickerCtrl.__init__(self, parent, id, k.get("path", path), k.get("message", message), "*",
			style=k.get("style", style), name=name)

	def _value(self):
		return os.path.basename(self._path.rstrip("/")) if self._path else ""

	def _choose(self):
		paths = _files.pick(mode="dir", title=self._message)
		if paths:
			self._path = paths[0]
			return True
		return False


class ColourPickerCtrl(_PickerCtrl):
	_binderName = "EVT_COLOURPICKER_CHANGED"

	def __init__(self, parent=None, id=-1, colour=None, pos=None, size=None, style=0, validator=None,
			name="colourpicker", *a, **k):
		super().__init__(parent, id, "", style=style, name=name)
		c = k.get("colour", colour)
		self._colour = wx.Colour(c) if c is not None else wx.Colour(0, 0, 0)
		self._message = _t("Colour")

	def _value(self):
		return self._colour.GetAsString(wx.C2S_NAME | wx.C2S_HTML_SYNTAX)

	def _choose(self):
		d = ColourData()
		d.SetColour(self._colour)
		dlg = ColourDialog(self._top() if self._parent else None, d)
		try:
			if dlg.ShowModal() == wx.ID_OK:
				self._colour = d.GetColour()
				return True
			return False
		finally:
			dlg.Destroy()

	def GetColour(self):
		return self._colour

	def SetColour(self, c):
		self._colour = wx.Colour(c)
		self._changed()

	Colour = property(GetColour, SetColour)


class FontPickerCtrl(_PickerCtrl):
	_binderName = "EVT_FONTPICKER_CHANGED"

	def __init__(self, parent=None, id=-1, font=None, pos=None, size=None, style=0, validator=None,
			name="fontpicker", *a, **k):
		super().__init__(parent, id, "", style=style, name=name)
		f = k.get("font", font)
		self._font = wx.Font(f) if isinstance(f, wx.Font) else wx.Font()
		self._message = _t("Font")

	def _value(self):
		f = self._font
		return "%s %d" % (f.GetFaceName() or "sans-serif", f.GetPointSize())

	def _choose(self):
		d = FontData()
		d.SetInitialFont(self._font)
		dlg = FontDialog(self._top() if self._parent else None, d)
		try:
			if dlg.ShowModal() == wx.ID_OK:
				self._font = d.GetChosenFont()
				return True
			return False
		finally:
			dlg.Destroy()

	def GetSelectedFont(self):
		return self._font

	def SetSelectedFont(self, f):
		self._font = wx.Font(f)
		self._changed()

	GetFont = GetSelectedFont
	SetMaxPointSize = SetMinPointSize = lambda self, *a: None


# --- drag and drop ---------------------------------------------------------------------------------
DragNone, DragCopy, DragMove, DragLink, DragCancel, DragError = 0, 1, 2, 3, 4, 5
Drag_CopyOnly, Drag_AllowMove, Drag_DefaultMove = 0, 1, 3


class DataObjectSimple:
	def __init__(self, *a, **k):
		pass

	def GetFormat(self):
		return None

	def GetDataSize(self, *a):
		return 0

	def GetAllFormats(self, *a):
		return []

	IsSupported = lambda self, *a, **k: True


class FileDataObject(DataObjectSimple):
	def __init__(self, *a):
		self._files = []

	def AddFile(self, f):
		self._files.append(_str(f))

	def GetFilenames(self):
		return list(self._files)

	Filenames = property(GetFilenames)


class DataObjectComposite(DataObjectSimple):
	def __init__(self, *a):
		self._objs = []
		self._received = None

	def Add(self, obj, preferred=False):
		self._objs.append(obj)

	def GetReceivedFormat(self):
		return self._received

	def GetObject(self, fmt=None, *a):
		for o in self._objs:
			if fmt is None or type(o).__name__ == fmt:
				return o
		return None


class DropTarget:
	"""wx.DropTarget. On Android the window shows a button that does the drop: for files it opens the
	file picker, for text it drops what's on the clipboard."""

	def __init__(self, dataObject=None, *a):
		self._data = dataObject
		self._window = None
		self._defaultAction = DragCopy

	def SetDataObject(self, d):
		self._data = d

	def GetDataObject(self):
		return self._data

	DataObject = property(GetDataObject, SetDataObject)

	def GetData(self):
		return True

	def SetDefaultAction(self, a):
		self._defaultAction = a

	def GetDefaultAction(self):
		return self._defaultAction

	def OnEnter(self, x, y, defResult):
		return defResult

	def OnDragOver(self, x, y, defResult):
		return defResult

	OnLeave = lambda self: None

	def OnDrop(self, x, y):
		return True

	def OnData(self, x, y, defResult):
		return defResult

	# what the Android button does
	def _wants(self):
		d = self._data
		if isinstance(d, FileDataObject):
			return "files"
		if isinstance(d, DataObjectComposite):
			if any(isinstance(o, FileDataObject) for o in d._objs):
				return "files"
			return "text"
		if isinstance(d, wx.TextDataObject):
			return "text"
		return "files"

	def _deliver(self, files=None, text=None):
		"""Runs the drop as wx does: OnEnter, OnDragOver, OnDrop, then OnData with the data filled in."""
		x = y = 0
		res = self.OnEnter(x, y, self._defaultAction)
		res = self.OnDragOver(x, y, res)
		if res in (DragNone, DragCancel, DragError) or not self.OnDrop(x, y):
			self.OnLeave()
			return False
		d = self._data
		target = d
		if isinstance(d, DataObjectComposite):
			for o in d._objs:
				if (files is not None and isinstance(o, FileDataObject)) or (
						text is not None and isinstance(o, wx.TextDataObject)):
					target = o
					d._received = type(o).__name__
					break
		if files is not None and isinstance(target, FileDataObject):
			target._files = list(files)
		elif text is not None and isinstance(target, wx.TextDataObject):
			target.SetText(text)
		self.OnData(x, y, res)
		return True


class FileDropTarget(DropTarget):
	def __init__(self, *a):
		super().__init__(FileDataObject())

	def OnDropFiles(self, x, y, filenames):
		return False

	def _wants(self):
		return "files"

	def _deliver(self, files=None, text=None):
		res = self.OnEnter(0, 0, self._defaultAction)
		res = self.OnDragOver(0, 0, res)
		if res in (DragNone, DragCancel, DragError):
			self.OnLeave()
			return False
		self._data._files = list(files or [])
		return bool(self.OnDropFiles(0, 0, list(files or [])))


class TextDropTarget(DropTarget):
	def __init__(self, *a):
		super().__init__(wx.TextDataObject())

	def OnDropText(self, x, y, text):
		return False

	def _wants(self):
		return "text"

	def _deliver(self, files=None, text=None):
		res = self.OnEnter(0, 0, self._defaultAction)
		res = self.OnDragOver(0, 0, res)
		if res in (DragNone, DragCancel, DragError):
			self.OnLeave()
			return False
		self._data.SetText(text or "")
		return bool(self.OnDropText(0, 0, text or ""))


class DropSource:
	"""Dragging out of an add-on window: Android can't, so the drag ends at once as cancelled."""

	def __init__(self, win=None, *a, **k):
		self._data = None

	def SetData(self, d):
		self._data = d

	def GetDataObject(self):
		return self._data

	def DoDragDrop(self, flags=0):
		return DragCancel

	SetCursor = SetIcon = GiveFeedback = lambda self, *a: False


class DropFilesEvent(wx.Event):
	def __init__(self, eventType=None, files=(), id=0, obj=None):
		super().__init__(eventType, id, obj)
		self._files = list(files)

	def GetFiles(self):
		return list(self._files)

	def GetNumberOfFiles(self):
		return len(self._files)

	def GetPosition(self):
		return wx.Point(0, 0)


class _DropButton:
	"""The button a window with a drop target (or DragAcceptFiles) gets on Android. It isn't one of
	the window's children, so the add-on's own window tree stays as it made it."""

	def __init__(self, window):
		self._window = window
		self._uid = next(_uids)

	def _uiChildren(self):
		return []

	def _wants(self):
		t = self._window.__dict__.get("_dropTarget")
		if t is not None:
			return t._wants()
		return "files"

	def _node(self):
		label = _t("Drop files: choose files") if self._wants() == "files" else _t("Drop text: paste from clipboard")
		n = {"type": "button", "uid": self._uid, "label": label}
		if not self._window.IsEnabled():
			n["enabled"] = False
		return n

	def _uiEvent(self, kind, value):
		if kind != "click":
			return
		w = self._window
		wants = self._wants()
		target = w.__dict__.get("_dropTarget")
		if wants == "files":
			files = _files.pick(mode="open", multiple=True, title=w._label)
			if not files:
				return
			if target is not None:
				target._deliver(files=files)
			if w.__dict__.get("_acceptFiles"):
				w._dispatch(DropFilesEvent(wx.EVT_DROP_FILES.typeId, files, w._id, w))
		else:
			text = _files.pickText()
			if not text:
				try:
					import ui

					ui.message(_t("There is no text on the clipboard"))
				except Exception:
					pass
				return
			if target is not None:
				target._deliver(text=text)
		w._changed()


def _dropButton(win):
	b = win.__dict__.get("_dropButton")
	if b is None:
		b = _DropButton(win)
		win.__dict__["_dropButton"] = b
	return b


def _setDropTarget(self, target):
	self.__dict__["_dropTarget"] = target
	if target is not None:
		target._window = self
		_dropButton(self)
	self._changed()


def _getDropTarget(self):
	return self.__dict__.get("_dropTarget")


def _dragAcceptFiles(self, accept=True):
	self.__dict__["_acceptFiles"] = bool(accept)
	if accept:
		_dropButton(self)
	self._changed()


def _hasDrop(win):
	return win.__dict__.get("_dropTarget") is not None or win.__dict__.get("_acceptFiles")


Window.SetDropTarget = _setDropTarget
Window.GetDropTarget = _getDropTarget
Window.DropTarget = property(_getDropTarget, _setDropTarget)
Window.DragAcceptFiles = _dragAcceptFiles

_origUiChildren = Window._uiChildren


def _uiChildren(self):
	kids = _origUiChildren(self)
	if _hasDrop(self):
		kids = kids + [_dropButton(self)]
	return kids


Window._uiChildren = _uiChildren
