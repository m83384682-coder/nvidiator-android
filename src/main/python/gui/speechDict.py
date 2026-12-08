# Nvidiator Android: NVDA's gui.speechDict for add-ons: the speech dictionary dialogs by name.
# Nvidiator's own speech dictionaries are in its Android settings.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from .settingsDialogs import DictionaryDialog  # noqa: F401
import wx


class DictionaryEntryDialog(wx.Dialog):
	TYPE_LABELS = {0: _("&Anywhere"), 2: _("Whole &word"), 1: _("Regular &expression")}

	def __init__(self, parent=None, title=_("Edit Dictionary Entry"), *args, **kwargs):
		super().__init__(parent, title=title)
		self.patternTextCtrl = wx.TextCtrl(self)
		self.replacementTextCtrl = wx.TextCtrl(self)
		self.commentTextCtrl = wx.TextCtrl(self)
		self.caseSensitiveCheckBox = wx.CheckBox(self, label=_("Case &sensitive"))

	def getType(self):
		return 0

	def setType(self, type):
		pass
