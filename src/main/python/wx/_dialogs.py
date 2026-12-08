# Nvidiator Android: wx's ready-made dialogs (message boxes, text entry, choices, progress).
# File and folder pickers use Android's own file picker (see _files.py); colour, font and find dialogs are
# real dialogs (_pickers.py). Only printing answers Cancel.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import os

import wx
from logHandler import log

from ._controls import Button, CheckBox, Gauge, StaticText
from ._lists import CheckListBox, ListBox
from ._text import SpinCtrl, TextCtrl
from ._toplevel import Dialog, TopLevelWindow
from ._window import _str


class MessageDialog(Dialog):
	def __init__(self, parent=None, message="", caption="Message box", style=wx.OK | wx.CENTRE, pos=None, *a, **k):
		super().__init__(parent, -1, k.get("caption", caption))
		self._style = k.get("style", style)
		self._text = StaticText(self, label=k.get("message", message))
		self._ext = None
		self._btns = {}
		st = self._style
		order = [(wx.YES, wx.ID_YES), (wx.NO, wx.ID_NO)] if st & wx.YES_NO else [(wx.OK, wx.ID_OK)]
		if st & wx.CANCEL:
			order.append((wx.CANCEL, wx.ID_CANCEL))
		if st & wx.HELP:
			order.append((wx.HELP, wx.ID_HELP))
		for flag, bid in order:
			self._btns[bid] = Button(self, bid)
		if st & wx.YES_NO:
			self._affirmative = wx.ID_YES
			if not st & wx.CANCEL:
				self._escape = wx.ID_NO
		default = wx.ID_NO if st & wx.NO_DEFAULT else (wx.ID_CANCEL if st & wx.CANCEL_DEFAULT else None)
		if default in self._btns:
			self._btns[default].SetDefault()

	def _defaultButton(self, id):
		self._end(id)

	def _relabel(self, bid, label):
		b = self._btns.get(bid)
		if b is not None and label:
			b.SetLabel(_str(getattr(label, "_label", label)))
		return True

	def SetYesNoLabels(self, yes, no):
		return self._relabel(wx.ID_YES, yes) and self._relabel(wx.ID_NO, no)

	def SetYesNoCancelLabels(self, yes, no, cancel):
		return self.SetYesNoLabels(yes, no) and self._relabel(wx.ID_CANCEL, cancel)

	def SetOKLabel(self, ok):
		return self._relabel(wx.ID_OK, ok)

	def SetOKCancelLabels(self, ok, cancel):
		return self._relabel(wx.ID_OK, ok) and self._relabel(wx.ID_CANCEL, cancel)

	def SetHelpLabel(self, h):
		return self._relabel(wx.ID_HELP, h)

	def SetMessage(self, m):
		self._text.SetLabel(m)

	def GetMessage(self):
		return self._text._label

	def SetExtendedMessage(self, m):
		if self._ext is None:
			self._ext = StaticText(self, label="")
			# keep it right after the message, before the buttons
			self._children.remove(self._ext)
			self._children.insert(self._children.index(self._text) + 1, self._ext)
		self._ext.SetLabel(m)

	def GetExtendedMessage(self):
		return self._ext._label if self._ext else ""


GenericMessageDialog = MessageDialog


class RichMessageDialog(MessageDialog):
	def ShowCheckBox(self, label, checked=False):
		self._check = CheckBox(self, label=label)
		self._children.remove(self._check)
		self._children.insert(self._children.index(self._text) + 1, self._check)
		self._check.SetValue(checked)

	def IsCheckBoxChecked(self):
		c = getattr(self, "_check", None)
		return bool(c and c.GetValue())

	def GetCheckBoxText(self):
		c = getattr(self, "_check", None)
		return c._label if c else ""

	ShowDetailedText = MessageDialog.SetExtendedMessage


_RESULT = {wx.ID_OK: wx.OK, wx.ID_YES: wx.YES, wx.ID_NO: wx.NO, wx.ID_CANCEL: wx.CANCEL, wx.ID_HELP: wx.HELP}


def MessageBox(message, caption="Message", style=wx.OK | wx.CENTRE, parent=None, x=-1, y=-1):
	d = MessageDialog(parent, message, caption, style)
	try:
		return _RESULT.get(d.ShowModal(), wx.CANCEL)
	finally:
		d.Destroy()


class _EntryDialog(Dialog):
	def _finishButtons(self, style):
		self.CreateButtonSizer(style & (wx.OK | wx.CANCEL) or (wx.OK | wx.CANCEL))
		for b in self._buttons():
			if b._id == wx.ID_OK:
				b.SetDefault()


class TextEntryDialog(_EntryDialog):
	def __init__(self, parent=None, message="", caption="Please enter text", value="", style=wx.OK | wx.CANCEL,
			pos=None, *a, **k):
		super().__init__(parent, -1, k.get("caption", caption))
		self._msg = StaticText(self, label=k.get("message", message))
		self._edit = TextCtrl(self, value=k.get("value", value), style=self._editStyle(style))
		self._finishButtons(style)

	def _editStyle(self, style):
		return style & (wx.TE_MULTILINE | wx.TE_PASSWORD)

	def GetValue(self):
		return self._edit.GetValue()

	def SetValue(self, v):
		self._edit.SetValue(v)

	Value = property(GetValue, SetValue)

	def SetMaxLength(self, n):
		self._edit.SetMaxLength(n)

	ForceUpper = SetTextValidator = lambda self, *a: None

	def GetTextCtrl(self):
		return self._edit


class PasswordEntryDialog(TextEntryDialog):
	def _editStyle(self, style):
		return wx.TE_PASSWORD


class NumberEntryDialog(_EntryDialog):
	def __init__(self, parent=None, message="", prompt="", caption="", value=0, min=0, max=100, *a, **k):
		super().__init__(parent, -1, caption)
		StaticText(self, label=message)
		StaticText(self, label=prompt)
		self._spin = SpinCtrl(self, min=min, max=max, initial=value)
		self._finishButtons(wx.OK | wx.CANCEL)

	def GetValue(self):
		return self._spin.GetValue()


class SingleChoiceDialog(_EntryDialog):
	def __init__(self, parent=None, message="", caption="", choices=(), style=wx.OK | wx.CANCEL, pos=None, *a, **k):
		super().__init__(parent, -1, k.get("caption", caption))
		StaticText(self, label=k.get("message", message))
		self._list = self._makeList(k.get("choices", choices) or (), wx.LB_SINGLE)
		if self._list.GetCount():
			self._list.SetSelection(0)
		self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self._defaultButton(wx.ID_OK))
		self._finishButtons(style if isinstance(style, int) else wx.OK | wx.CANCEL)

	def _makeList(self, choices, style):
		return ListBox(self, choices=list(choices), style=style)

	def GetSelection(self):
		return self._list.GetSelection()

	def SetSelection(self, i):
		self._list.SetSelection(i)

	def GetStringSelection(self):
		return self._list.GetStringSelection()


class MultiChoiceDialog(SingleChoiceDialog):
	def _makeList(self, choices, style):
		return CheckListBox(self, choices=list(choices))

	def GetSelections(self):
		return list(self._list.GetCheckedItems())

	def SetSelections(self, sel):
		self._list.SetCheckedItems(sel)


class _Unavailable(Dialog):
	"""Printing dialogs: Android prints through its own print service, which add-ons can't drive, so
	these answer Cancel, as wx does when the user closes them."""

	def __init__(self, parent=None, *a, **k):
		super().__init__(parent, -1, k.get("message", ""))

	def ShowModal(self):
		log.info("%s is not available in Nvidiator: returning Cancel" % type(self).__name__)
		return wx.ID_CANCEL

	def GetPrintDialogData(self):
		return None

	GetPageSetupData = GetPrintData = GetPrintDC = GetPrintDialogData


class FileDialog(Dialog):
	"""wx.FileDialog on Android's own file picker. Open: the chosen files are copied into Nvidiator's
	storage and their paths returned. Save: the returned path is copied to the place the user chose
	each time the add-on writes it."""

	def __init__(self, parent=None, message="Choose a file", defaultDir="", defaultFile="", wildcard="*.*",
			style=wx.FD_DEFAULT_STYLE, pos=None, size=None,
			name="filedlg", *a, **k):
		super().__init__(parent, -1, k.get("message", message))
		self._message = _str(k.get("message", message))
		self._dir = _str(k.get("defaultDir", defaultDir))
		self._file = _str(k.get("defaultFile", defaultFile))
		self._wildcard = _str(k.get("wildcard", wildcard))
		st = k.get("style", style)
		self._fstyle = st if isinstance(st, int) else wx.FD_OPEN
		self._filter = 0
		self._paths = []

	def _mode(self):
		return "save" if self._fstyle & wx.FD_SAVE else "open"

	def ShowModal(self):
		from . import _files

		mode = self._mode()
		paths = _files.pick(
			mode=mode, multiple=bool(self._fstyle & wx.FD_MULTIPLE) and mode == "open",
			extensions=_files.extensionsFor(self._wildcard, self._filter), title=self._message, name=self._file)
		if not paths:
			return wx.ID_CANCEL
		self._paths = paths
		self._dir = os.path.dirname(paths[0])
		self._file = os.path.basename(paths[0])
		self._filter = _files.filterIndexFor(self._wildcard, paths[0])
		return wx.ID_OK

	def Show(self, show=True):
		return False  # the picker is always modal

	def GetPath(self):
		return self._paths[0] if self._paths else (os.path.join(self._dir, self._file) if self._file else "")

	def GetPaths(self):
		return list(self._paths)

	def GetFilename(self):
		return self._file

	def GetFilenames(self):
		return [os.path.basename(p) for p in self._paths]

	def GetDirectory(self):
		return self._dir

	def GetWildcard(self):
		return self._wildcard

	def GetFilterIndex(self):
		return self._filter

	def GetMessage(self):
		return self._message

	def GetCurrentlySelectedFilename(self):
		return self.GetPath()

	def GetCurrentlySelectedFilterIndex(self):
		return self._filter

	def SetPath(self, p):
		p = _str(p)
		self._dir, self._file = os.path.dirname(p), os.path.basename(p)

	def SetFilename(self, f):
		self._file = os.path.basename(_str(f))

	def SetDirectory(self, d):
		self._dir = _str(d)

	def SetWildcard(self, w):
		self._wildcard = _str(w)

	def SetFilterIndex(self, i):
		self._filter = int(i)

	def SetMessage(self, m):
		self._message = _str(m)

	SetExtraControlCreator = SetCustomizeHook = lambda self, *a: None

	Path = property(GetPath, SetPath)
	Filename = property(GetFilename, SetFilename)
	Directory = property(GetDirectory, SetDirectory)
	Wildcard = property(GetWildcard, SetWildcard)
	FilterIndex = property(GetFilterIndex, SetFilterIndex)
	Message = property(GetMessage, SetMessage)


class DirDialog(Dialog):
	"""wx.DirDialog on Android's folder picker. The folder is copied into Nvidiator's storage; files the
	add-on adds or changes there are copied back to the folder the user chose."""

	def __init__(self, parent=None, message="Choose a directory", defaultPath="", style=0, pos=None, size=None,
			name="dirdlg", *a, **k):
		super().__init__(parent, -1, k.get("message", message))
		self._message = _str(k.get("message", message))
		self._path = _str(k.get("defaultPath", defaultPath))
		st = k.get("style", style)
		self._dstyle = st if isinstance(st, int) else 0
		self._paths = []

	def ShowModal(self):
		from . import _files

		paths = _files.pick(mode="dir", title=self._message,
			multiple=bool(self._dstyle & wx.DD_MULTIPLE))
		if not paths:
			return wx.ID_CANCEL
		self._paths = paths
		self._path = paths[0]
		return wx.ID_OK

	def Show(self, show=True):
		return False

	def GetPath(self):
		return self._path

	def GetPaths(self):
		return list(self._paths) or ([self._path] if self._path else [])

	def SetPath(self, p):
		self._path = _str(p)

	def GetMessage(self):
		return self._message

	def SetMessage(self, m):
		self._message = _str(m)

	Path = property(GetPath, SetPath)
	Message = property(GetMessage, SetMessage)


PrintDialog = PageSetupDialog = _Unavailable

class ProgressDialog(Dialog):
	def __init__(self, title="", message="", maximum=100, parent=None, style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE):
		super().__init__(parent, -1, title)
		self._msg = StaticText(self, label=message)
		self._gauge = Gauge(self, range=maximum)
		self._aborted = False
		self._pstyle = style
		if style & wx.PD_CAN_ABORT:
			b = Button(self, wx.ID_CANCEL)
			b.Bind(wx.EVT_BUTTON, self._abort)
		self.Show()

	def _abort(self, evt):
		self._aborted = True

	def _uiEvent(self, kind, value):
		if kind in ("cancel", "close"):
			if self._pstyle & wx.PD_CAN_ABORT:
				self._aborted = True
		else:
			super()._uiEvent(kind, value)

	def Update(self, value, newmsg=""):
		self._gauge.SetValue(value)
		if newmsg:
			self._msg.SetLabel(newmsg)
		if value >= self._gauge.GetRange() and self._pstyle & wx.PD_AUTO_HIDE:
			TopLevelWindow.Show(self, False)
		return (not self._aborted, False)

	def Pulse(self, newmsg=""):
		if newmsg:
			self._msg.SetLabel(newmsg)
		return (not self._aborted, False)

	def WasCancelled(self):
		return self._aborted

	WasSkipped = lambda self: False
	Resume = lambda self: None

	def GetValue(self):
		return self._gauge.GetValue()

	def GetRange(self):
		return self._gauge.GetRange()

	def SetRange(self, r):
		self._gauge.SetRange(r)


def GetTextFromUser(message, caption="Input text", default_value="", parent=None, *a):
	d = TextEntryDialog(parent, message, caption, default_value)
	try:
		return d.GetValue() if d.ShowModal() == wx.ID_OK else ""
	finally:
		d.Destroy()


def GetPasswordFromUser(message, caption="Input text", default_value="", parent=None, *a):
	d = PasswordEntryDialog(parent, message, caption, default_value)
	try:
		return d.GetValue() if d.ShowModal() == wx.ID_OK else ""
	finally:
		d.Destroy()


def GetNumberFromUser(message, prompt, caption, value, min=0, max=100, parent=None, *a):
	d = NumberEntryDialog(parent, message, prompt, caption, value, min, max)
	try:
		return d.GetValue() if d.ShowModal() == wx.ID_OK else -1
	finally:
		d.Destroy()


def GetSingleChoiceIndex(message, caption, choices, parent=None, *a, **k):
	d = SingleChoiceDialog(parent, message, caption, choices)
	try:
		return d.GetSelection() if d.ShowModal() == wx.ID_OK else -1
	finally:
		d.Destroy()


def GetSingleChoice(message, caption, choices, parent=None, *a, **k):
	i = GetSingleChoiceIndex(message, caption, choices, parent)
	return choices[i] if i >= 0 else ""


def FileSelector(message="Choose a file", default_path="", default_filename="", default_extension="",
		wildcard="*.*", flags=0, parent=None, x=-1, y=-1):
	"""Android's file picker; returns the chosen file's path, or "" when cancelled."""
	if default_extension and default_filename and "." not in default_filename:
		default_filename += "." + default_extension.lstrip(".")
	if wildcard in ("", "*.*", "*") and default_extension:
		wildcard = "*." + default_extension.lstrip(".")
	d = FileDialog(parent, message, default_path, default_filename, wildcard, flags or wx.FD_OPEN)
	try:
		return d.GetPath() if d.ShowModal() == wx.ID_OK else ""
	finally:
		d.Destroy()


def DirSelector(message="Select a directory", default_path="", style=0, pos=None, parent=None):
	d = DirDialog(parent, message, default_path, style)
	try:
		return d.GetPath() if d.ShowModal() == wx.ID_OK else ""
	finally:
		d.Destroy()


def LoadFileSelector(what, extension, default_name="", parent=None):
	ext = extension.lstrip(".")
	return FileSelector("Load %s file" % what, "", default_name, ext, "*." + ext if ext else "*.*", wx.FD_OPEN, parent)


def SaveFileSelector(what, extension, default_name="", parent=None):
	ext = extension.lstrip(".")
	return FileSelector("Save %s file" % what, "", default_name, ext, "*." + ext if ext else "*.*", wx.FD_SAVE, parent)
