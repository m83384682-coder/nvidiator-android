# Nvidiator Android: wx.lib.newevent. Covered by the GNU General Public License, version 2.
import wx


def NewEvent():
	t = wx.NewEventType()
	binder = wx.PyEventBinder("EVT_CUSTOM_%d" % t)
	binder.typeId = t

	class _Ev(wx.Event):
		def __init__(self, **kw):
			super().__init__(t)
			self.__dict__.update(kw)

	return _Ev, binder


def NewCommandEvent():
	t = wx.NewEventType()
	binder = wx.PyEventBinder("EVT_CUSTOMCMD_%d" % t)
	binder.typeId = t

	class _Ev(wx.Event):
		def __init__(self, id=0, **kw):
			super().__init__(t, id)
			self.__dict__.update(kw)

	return _Ev, binder
