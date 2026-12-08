# Nvidiator Android: NVDA's gui.guiHelper, the layout helpers add-on settings panels use.
# Same names and arguments as NVDA's module; layout values are ignored, Android lays out the screen.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Based on NVDA's gui/guiHelper.py, Copyright (C) NV Access Limited. Not affiliated with NV Access.
# Covered by the GNU General Public License, version 2.

import wx

BORDER_FOR_DIALOGS = 10
SPACE_BETWEEN_ASSOCIATED_CONTROL_HORIZONTAL = 10
SPACE_BETWEEN_ASSOCIATED_CONTROL_VERTICAL = 3
SPACE_BETWEEN_BUTTONS_HORIZONTAL = 7
SPACE_BETWEEN_BUTTONS_VERTICAL = 5
SPACE_BETWEEN_VERTICAL_DIALOG_ITEMS = 10


def associateElements(firstElement, secondElement):
	"""Returns a sizer holding a label and its control, in that order."""
	if isinstance(firstElement, ButtonHelper) or isinstance(secondElement, ButtonHelper):
		raise NotImplementedError("AssociateElements as no implementation for buttonHelper elements")
	sizer = wx.BoxSizer(wx.HORIZONTAL)
	for e in (firstElement, secondElement):
		sizer.Add(e.sizer if isinstance(e, (ButtonHelper, BoxSizerHelper)) else e)
	return sizer


class LabeledControlHelper:
	"""A static text followed by the control it labels."""

	def __init__(self, parent, labelText, wxCtrlClass, **kwargs):
		self._label = wx.StaticText(parent, label=labelText)
		self._ctrl = wxCtrlClass(parent, **kwargs)
		self._sizer = associateElements(self._label, self._ctrl)

	@property
	def control(self):
		return self._ctrl

	@property
	def sizer(self):
		return self._sizer


class PathSelectionHelper:
	"""A path edit box and a Browse button. Browsing isn't available to add-ons on Android."""

	def __init__(self, parent, buttonText, browseForDirectoryTitle):
		self._textCtrl = wx.TextCtrl(parent)
		self._browseButton = wx.Button(parent, label=buttonText)
		self._browseButton.Disable()
		self._sizer = associateElements(self._textCtrl, self._browseButton)

	@property
	def pathControl(self):
		return self._textCtrl

	@property
	def sizer(self):
		return self._sizer


class ButtonHelper:
	def __init__(self, orientation):
		self._sizer = wx.BoxSizer(orientation)
		self._firstButton = True

	@property
	def sizer(self):
		return self._sizer

	def addButton(self, *args, **kwargs):
		wxButton = wx.Button(*args, **kwargs)
		self._sizer.Add(wxButton)
		self._firstButton = False
		return wxButton


class BoxSizerHelper:
	def __init__(self, parent, orientation=None, sizer=None):
		self._parent = parent
		self.hasFirstItemBeenAdded = False
		if orientation and sizer:
			raise ValueError("Supply either orientation OR sizer. Not both.")
		if orientation and orientation in (wx.VERTICAL, wx.HORIZONTAL):
			self.sizer = wx.BoxSizer(orientation)
		elif sizer and isinstance(sizer, wx.BoxSizer):
			self.sizer = sizer
		else:
			self.sizer = wx.BoxSizer(wx.VERTICAL)
		self.dialogDismissButtonsAdded = False

	def addItem(self, item, **keywordArgs):
		toAdd = item
		if isinstance(item, (ButtonHelper, LabeledControlHelper, PathSelectionHelper, BoxSizerHelper)):
			toAdd = item.sizer
		if isinstance(toAdd, wx.StaticBox):
			box = toAdd
			toAdd = wx.StaticBoxSizer(box, wx.VERTICAL)
		self.sizer.Add(toAdd)
		self.hasFirstItemBeenAdded = True
		return item

	def addLabeledControl(self, labelText, wxCtrlClass, **kwargs):
		parent = self._parent
		if isinstance(self.sizer, wx.StaticBoxSizer):
			parent = self.sizer.GetStaticBox()
		labeledControl = LabeledControlHelper(parent, labelText, wxCtrlClass, **kwargs)
		self.addItem(labeledControl.sizer)
		return labeledControl.control

	def addDialogDismissButtons(self, buttons, separated=False):
		if self.sizer.GetOrientation() != wx.VERTICAL:
			raise NotImplementedError("Adding dialog dismiss buttons to a horizontal BoxSizerHelper is not implemented.")
		if isinstance(buttons, ButtonHelper):
			toAdd = buttons.sizer
		elif isinstance(buttons, (wx.Sizer, wx.Button)):
			toAdd = buttons
		elif isinstance(buttons, int):
			toAdd = self._parent.CreateButtonSizer(buttons)
		else:
			raise NotImplementedError("Unknown type: {}".format(buttons))
		if separated:
			self.addItem(wx.StaticLine(self._parent))
		self.addItem(toAdd)
		self.dialogDismissButtonsAdded = True
		return buttons


def wxCallOnMain(function, *args, **kwargs):
	from wx import _ui

	return _ui.onMain(lambda: function(*args, **kwargs), 10.0)


class SIPABCMeta(type):
	pass
