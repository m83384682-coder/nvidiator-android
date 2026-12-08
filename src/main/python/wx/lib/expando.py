# Nvidiator Android: wx.lib.expando. Covered by the GNU General Public License, version 2.
import wx
from wx._text import TextCtrl

EVT_ETC_LAYOUT_NEEDED = wx.EVT_SIZE


class ExpandoTextCtrl(TextCtrl):
	SetMaxHeight = lambda self, h: None
