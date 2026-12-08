# Nvidiator Android: wx.lib.intctrl. Covered by the GNU General Public License, version 2.
import wx
from wx._text import SpinCtrl

EVT_INT = wx.EVT_SPINCTRL


class IntCtrl(SpinCtrl):
	def __init__(self, parent=None, id=-1, value=0, pos=None, size=None, style=0, validator=None, min=None,
			max=None, *a, **k):
		super().__init__(parent, id, min=-(2 ** 31) if min is None else min, max=2 ** 31 - 1 if max is None else max,
			initial=value)

	SetLimited = SetNoneAllowed = SetLongAllowed = SetBounds = lambda self, *a: None
