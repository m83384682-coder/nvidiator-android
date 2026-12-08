# Nvidiator Android: NVDA's gui.nvdaControls basics for add-on settings panels.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.

import wx


class SelectOnFocusSpinCtrl(wx.SpinCtrl):
	pass


class EnhancedInputSlider(wx.Slider):
	pass


class CustomCheckListBox(wx.CheckListBox):
	pass


class AutoWidthColumnListCtrl(wx.ListCtrl):
	def __init__(self, parent, id=wx.ID_ANY, autoSizeColumn="LAST", itemTextCallable=None, pos=None, size=None,
			style=wx.LC_REPORT):
		super().__init__(parent, id, style=style)
		self._itemTextCallable = itemTextCallable


class AutoWidthColumnCheckListCtrl(AutoWidthColumnListCtrl):
	def __init__(self, parent, id=wx.ID_ANY, autoSizeColumn="LAST", itemTextCallable=None, pos=None, size=None,
			style=wx.LC_REPORT):
		super().__init__(parent, id, autoSizeColumn, itemTextCallable, style=style)
		self._checked = set()

	def IsChecked(self, i):
		return i in self._checked

	def CheckItem(self, i, check=True):
		(self._checked.add if check else self._checked.discard)(i)
		self._changed()

	def GetCheckedItems(self):
		return tuple(sorted(self._checked))

	def SetCheckedItems(self, items):
		self._checked = set(items)
		self._changed()

	CheckedItems = property(GetCheckedItems, SetCheckedItems)


class DPIScaledDialog(wx.Dialog):
	pass


class MessageDialog(wx.Dialog):
	"""NVDA's own message dialog: a message and OK (and Cancel for warnings)."""

	DIALOG_TYPE_STANDARD = 1
	DIALOG_TYPE_WARNING = 2
	DIALOG_TYPE_ERROR = 3

	def __init__(self, parent, title, message, dialogType=DIALOG_TYPE_STANDARD):
		super().__init__(parent, title=title)
		wx.StaticText(self, label=message)
		self._addButtons(None)

	def _addButtons(self, buttonHelper):
		ok = wx.Button(self, wx.ID_OK)
		ok.SetDefault()
		ok.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.OK))


class _ContinueCancelDialog(MessageDialog):
	pass


class TabbableScrolledPanel(wx.ScrolledPanel if hasattr(wx, "ScrolledPanel") else wx.Panel):
	pass


class ListCtrlAccessible:
	pass
