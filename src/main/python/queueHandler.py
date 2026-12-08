# Nvidiator Android: NVDA's queueHandler for add-ons. Queued functions run one at a time on the
# add-on main thread (the same thread as wx.CallAfter), as NVDA runs them on its main thread.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import queue


class _Queue:
	def __init__(self, name):
		self.name = name

	def __repr__(self):
		return "<queue %s>" % self.name


eventQueue = _Queue("eventQueue")
generatorQueue = _Queue("generatorQueue")


def queueFunction(q, func, *args, _immediate=False, **kwargs):
	import wx

	wx.CallAfter(func, *args, **kwargs)


def registerGeneratorObject(generatorObj):
	"""Runs a generator a step at a time on the main thread, as NVDA's generator queue does."""
	import wx

	def step():
		try:
			next(generatorObj)
		except StopIteration:
			return
		wx.CallAfter(step)

	wx.CallAfter(step)


def cancelGeneratorObject(generatorObjID):
	pass


def isPendingItems(q=None):
	return False


def pumpAll():
	pass


queue = queue  # noqa: PLW0127 (NVDA's module also exposes the queue module)
