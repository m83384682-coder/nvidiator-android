# Nvidiator Android: wx event handlers, timers, the app object and the Window base class.
# Windows are plain Python objects in a tree. A top-level window that is shown is sent to the
# Android screen through wx._ui as JSON, and presses and changes come back as _uiEvent calls.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import itertools
import queue
import threading

import wx
from logHandler import log

from . import _ui

_uids = itertools.count(1)
# Event types that go up to the parent windows when nobody handles them (command events).
_LOCAL = set()


def _localTypes():
	if not _LOCAL:
		for n in ("EVT_CLOSE", "EVT_SHOW", "EVT_INIT_DIALOG", "EVT_SET_FOCUS", "EVT_KILL_FOCUS", "EVT_SIZE",
				"EVT_PAINT", "EVT_IDLE", "EVT_ACTIVATE", "EVT_WINDOW_DESTROY", "EVT_CHAR_HOOK", "EVT_KEY_DOWN",
				"EVT_KEY_UP", "EVT_CHAR", "EVT_TIMER"):
			_LOCAL.add(getattr(wx, n).typeId)
	return _LOCAL


def runNestedUntil(cond, timeout=None):
	"""On the wx main thread: keep running queued wx calls until cond() is true, so a modal dialog
	can wait for its result while its own handlers still run. Elsewhere: just wait."""
	if wx.IsMainThread():
		while not cond():
			try:
				fn, a, k = wx._calls.get(timeout=0.05)
			except queue.Empty:
				continue
			if fn is None:
				continue
			try:
				fn(*a, **k)
			except Exception as e:
				log.error("Error in an add-on's wx callback", exc_info=True)
				wx._reportCallbackError(fn, e)
		return
	ev = threading.Event()
	while not cond():
		ev.wait(0.05)


class EvtHandler:
	"""Binding and dispatching events, as in wxPython."""

	def _evInit(self):
		if "_handlers" not in self.__dict__:
			self._handlers = []

	def __init__(self, *a, **k):
		self._evInit()

	def Bind(self, event, handler, source=None, id=-1, id2=-1):
		self._evInit()
		self._handlers.append((event.typeId if hasattr(event, "typeId") else event, handler, source, id, id2))

	def Unbind(self, event, source=None, id=-1, id2=-1, handler=None):
		self._evInit()
		t = event.typeId if hasattr(event, "typeId") else event
		before = len(self._handlers)
		self._handlers = [h for h in self._handlers if not (h[0] == t and (handler is None or h[1] == handler)
			and (source is None or h[2] is source))]
		return len(self._handlers) != before

	def _matches(self, h, ev):
		t, fn, source, id1, id2 = h
		if t != ev.GetEventType():
			return False
		obj = ev.GetEventObject()
		if source is not None:
			return source is obj or (getattr(source, "GetId", None) and source.GetId() == ev.GetId())
		if id1 in (-1, None):
			return True
		if id2 not in (-1, None):
			return id1 <= ev.GetId() <= id2
		return id1 == ev.GetId()

	def ProcessEvent(self, ev):
		"""Runs this handler's matching handlers. Returns True when one handled it (did not Skip)."""
		self._evInit()
		for h in list(self._handlers):
			if self._matches(h, ev):
				ev.Skip(False)
				h[1](ev)
				if not ev.GetSkipped():
					return True
		return False

	ProcessWindowEvent = SafelyProcessEvent = ProcessEvent

	def AddPendingEvent(self, ev):
		wx.CallAfter(self.ProcessEvent, ev)

	QueueEvent = AddPendingEvent

	def GetEventHandler(self):
		return self

	def PushEventHandler(self, h):
		pass

	def PopEventHandler(self, deleteHandler=False):
		return None

	def SetEvtHandlerEnabled(self, e):
		pass


PyEvtHandler = EvtHandler


class Timer(EvtHandler):
	"""wx.Timer: Notify() or EVT_TIMER on the main thread."""

	def __init__(self, owner=None, id=-1):
		self._evInit()
		self._owner = owner
		self._id = id if id != -1 else wx.NewIdRef()
		self._interval = 0
		self._oneShot = False
		self._t = None
		self._gen = 0

	def GetId(self):
		return self._id

	def Start(self, milliseconds=-1, oneShot=False):
		self.Stop()
		if milliseconds is not None and milliseconds >= 0:
			self._interval = milliseconds
		self._oneShot = bool(oneShot)
		self._gen += 1
		self._arm(self._gen)
		return True

	def StartOnce(self, milliseconds=-1):
		return self.Start(milliseconds, True)

	def _arm(self, gen):
		t = threading.Timer(max(1, self._interval) / 1000.0, lambda: wx.CallAfter(self._fire, gen))
		t.daemon = True
		self._t = t
		t.start()

	def _fire(self, gen):
		if gen != self._gen or self._t is None:
			return
		if self._oneShot:
			self._t = None
		else:
			self._arm(gen)
		self.Notify()

	def Notify(self):
		ev = wx.Event(wx.EVT_TIMER.typeId, self._id, self)
		if not self.ProcessEvent(ev) and self._owner is not None and hasattr(self._owner, "ProcessEvent"):
			self._owner.ProcessEvent(ev)

	def Stop(self):
		self._gen += 1
		if self._t is not None:
			self._t.cancel()
			self._t = None

	def IsRunning(self):
		return self._t is not None

	def GetInterval(self):
		return self._interval

	Interval = property(GetInterval)

	def IsOneShot(self):
		return self._oneShot

	def SetOwner(self, owner, id=-1):
		self._owner = owner
		if id != -1:
			self._id = id


PyTimer = Timer


class App(EvtHandler):
	_instance = None

	def __init__(self, redirect=False, *a, **k):
		self._evInit()
		App._instance = self
		if hasattr(self, "OnInit"):
			try:
				self.OnInit()
			except Exception:
				log.error("wx.App.OnInit", exc_info=True)

	def MainLoop(self):
		pass

	def ExitMainLoop(self):
		pass

	def GetTopWindow(self):
		return None

	def SetTopWindow(self, w):
		pass

	def IsActive(self):
		return True

	def GetAppName(self):
		return "nvda"

	def Yield(self, *a):
		return True

	def IsMainLoopRunning(self):
		return True

	def SetExitOnFrameDelete(self, v):
		pass


PySimpleApp = App


def GetApp():
	if App._instance is None:
		App._instance = App.__new__(App)
		App._instance._evInit()
	return App._instance


def GetTopLevelWindows():
	return list(_ui._displayed.values())


def GetActiveWindow():
	w = list(_ui._displayed.values())
	return w[-1] if w else None


GetTopLevelParent = lambda win: win._top() if win is not None else None
