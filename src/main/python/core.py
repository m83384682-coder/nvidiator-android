# Nvidiator Android: NVDA's core module for add-ons: callLater, postNvdaStartup, restart and the
# start-up and shut-down checks add-ons make. NVDA's own start-up is the Android service.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import threading

import extensionPoints

#: Notified once the screen reader has started and loaded its add-ons, as in NVDA.
postNvdaStartup = extensionPoints.Action()
#: Notified before the screen reader stops or restarts its runtime.
preNvdaShutdown = extensionPoints.Action()

_timers = set()
_lock = threading.Lock()
_started = False
mainThreadId = None


class NVDANotInitializedError(Exception):
	pass


class _CallLater:
	"""Like wx.CallLater: runs the callable on the main thread after delay milliseconds."""

	def __init__(self, delay, callable, *args, **kwargs):
		self._callable, self._args, self._kwargs = callable, args, kwargs
		self.result = None
		self._timer = threading.Timer(max(0, delay) / 1000.0, self._fire)
		self._timer.daemon = True
		with _lock:
			_timers.add(self)
		self._timer.start()

	def _fire(self):
		with _lock:
			_timers.discard(self)
		import wx

		wx.CallAfter(self._run)

	def _run(self):
		self.result = self._callable(*self._args, **self._kwargs)

	def Stop(self):
		self._timer.cancel()
		with _lock:
			_timers.discard(self)

	def IsRunning(self):
		return self._timer.is_alive()

	def Restart(self, delay=None, *args, **kwargs):
		self.Stop()
		self.__init__(delay if delay is not None else self._timer.interval * 1000, self._callable,
			*(args or self._args), **(kwargs or self._kwargs))

	Start = Restart

	def GetResult(self):
		return self.result


def callLater(delay, callable, *args, **kwargs):
	"""NVDA's core.callLater: callable runs on the main thread after delay milliseconds."""
	return _CallLater(delay, callable, *args, **kwargs)


def _cancelAllTimers():
	with _lock:
		timers = list(_timers)
	for t in timers:
		t.Stop()


def requestPump(immediate=False):
	pass


def isMainThread() -> bool:
	import wx

	return wx.IsMainThread()


def _notifyStarted():
	"""Called by the add-on system once every add-on is loaded."""
	global _started
	_started = True
	postNvdaStartup.notify()


def restart(disableAddons=False, debugLogging=False):
	"""Restarts the screen reader's runtime (add-ons, configuration, speech), as NVDA restarts."""
	from nvidiator import androidApi

	androidApi.requestRestart()


def restartUnsafely():
	restart()


def triggerNVDAExit(newNVDA=None) -> bool:
	"""Add-ons cannot stop the Android screen reader; this restarts its runtime instead."""
	restart()
	return True


def resetConfiguration(factoryDefaults=False):
	import config

	config.conf.reset(factoryDefaults=factoryDefaults)


def doStartupDialogs():
	pass


class NewNVDAInstance:
	def __init__(self, filePath=None, parameters=None, directory=None):
		self.filePath, self.parameters, self.directory = filePath, parameters, directory
