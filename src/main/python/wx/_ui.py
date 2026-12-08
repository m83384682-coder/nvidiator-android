# Nvidiator Android: the bridge between the wx window tree and the Android screen that draws it.
# A shown top-level window (dialog, frame, message box, settings panel, popup menu) is registered
# here by its key (the window's uid). The Java AddonUiActivity asks for a JSON snapshot of the
# window, draws it with Android controls, and sends changes and presses back through event().
# The add-on's handlers run on the wx main thread. Errors are caught and reported in plain words.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import json
import sys
import threading

from logHandler import log

#: key -> top-level window currently on screen.
_displayed = {}
#: Keys opened and closed, for tests and for running without Android.
opened = []
closed = []
_lock = threading.Lock()
_pending = {}
_javaClass = None
_javaTried = False
#: The last plain error per key, shown once on the screen.
_errors = {}


def _java():
	global _javaClass, _javaTried
	if not _javaTried:
		_javaTried = True
		try:
			from java import jclass

			_javaClass = jclass("com.irondonkey.nvidiator.AddonUiActivity")
		except Exception:
			_javaClass = None
	return _javaClass


def onAndroidUiThread():
	"""True when called on Android's UI thread, where waiting for a dialog would freeze the phone."""
	if _java() is None:
		return False
	try:
		from java import jclass

		Looper = jclass("android.os.Looper")
		return Looper.myLooper() is not None and Looper.myLooper().equals(Looper.getMainLooper())
	except Exception:
		return False


def _wx():
	return sys.modules["wx"]


def onMain(fn, timeout=3.0):
	"""Runs fn on the wx main thread and returns its result (directly when already there)."""
	wx = _wx()
	if wx.IsMainThread():
		return fn()
	box = {}
	done = threading.Event()

	def run():
		try:
			box["r"] = fn()
		except BaseException as e:
			box["e"] = e
		finally:
			done.set()

	wx.CallAfter(run)
	if not done.wait(timeout):
		raise TimeoutError("the add-on is busy")
	if "e" in box:
		raise box["e"]
	return box.get("r")


def display(win):
	key = win._uid
	with _lock:
		already = key in _displayed
		_displayed[key] = win
	if already:
		changed(win)
		return
	opened.append(key)
	j = _java()
	if j is not None:
		try:
			j.open(key)
		except Exception:
			log.error("Could not open an add-on window", exc_info=True)


def undisplay(win):
	key = win._uid
	with _lock:
		if _displayed.pop(key, None) is None:
			return
	closed.append(key)
	_errors.pop(key, None)
	j = _java()
	if j is not None:
		try:
			j.close(key)
		except Exception:
			log.error("Could not close an add-on window", exc_info=True)


def isDisplayed(win):
	return win._uid in _displayed


def changed(win):
	"""A window changed: tell the screen to fetch a new snapshot (at most every 80 ms)."""
	try:
		top = win._top()
	except Exception:
		return
	key = getattr(top, "_uid", None)
	if key not in _displayed or _java() is None:
		return
	with _lock:
		if key in _pending:
			return
		t = threading.Timer(0.08, _refresh, (key,))
		t.daemon = True
		_pending[key] = t
	t.start()


def _refresh(key):
	with _lock:
		_pending.pop(key, None)
	j = _java()
	if j is not None and key in _displayed:
		try:
			j.refresh(key)
		except Exception:
			pass


def snapshot(key):
	"""The window as JSON for the Android screen. Never raises."""
	key = int(key)
	win = _displayed.get(key)
	if win is None:
		return json.dumps({"closed": True, "uid": key})
	try:
		try:
			node = onMain(win._json, 2.0)
		except TimeoutError:
			node = win._json()
		err = _errors.pop(key, None)
		if err:
			node["error"] = err
		return json.dumps(node)
	except Exception as e:
		log.error("Add-on window snapshot failed", exc_info=True)
		return json.dumps({"type": "dialog", "uid": key, "title": "", "children": [], "error": _plain(e)})


def _plain(exc):
	try:
		import addonHandler

		return addonHandler._plainReason(exc)
	except Exception:
		return "%s: %s" % (type(exc).__name__, exc)


def _find(win, uid):
	if win._uid == uid:
		return win
	for c in list(win._uiChildren()):
		f = _find(c, uid)
		if f is not None:
			return f
	return None


def reportError(win, exc, where=""):
	"""An add-on handler failed: log it, speak and show a plain reason, keep the screen reader going."""
	log.error("Add-on window handler failed %s" % where, exc_info=True)
	reason = _plain(exc)
	try:
		key = win._top()._uid
		_errors[key] = reason
	except Exception:
		pass
	try:
		import ui

		ui.message(reason)
	except Exception:
		pass


def event(key, uid, kind, value=""):
	"""A change or press from the Android screen. Runs the add-on's handlers on the wx main thread,
	waits up to 1.5 seconds for them, and returns the new snapshot. Never raises."""
	key = int(key)
	uid = int(uid)
	kind = str(kind)
	value = "" if value is None else str(value)
	win = _displayed.get(key)
	if win is None:
		return json.dumps({"closed": True, "uid": key})
	done = threading.Event()

	def run():
		try:
			target = _find(win, uid) if uid != key else win
			if target is None:
				return
			target._uiEvent(kind, value)
		except Exception as e:
			reportError(win, e, "(%s %s)" % (kind, uid))
		finally:
			done.set()

	_wx().CallAfter(run)
	done.wait(1.5)
	return snapshot(key)


# --- settings panels added by add-ons ----------------------------------------------------------
def settingsCategories():
	"""JSON list of [index, title] of the settings panels add-ons added to NVDA's settings."""
	try:
		from gui import settingsDialogs

		out = []
		builtin = set(getattr(settingsDialogs, "_BUILTIN_PANELS", ()))
		for i, cls in enumerate(list(settingsDialogs.NVDASettingsDialog.categoryClasses)):
			if cls in builtin:
				continue
			out.append([i, str(getattr(cls, "title", cls.__name__) or cls.__name__)])
		return json.dumps(out)
	except Exception:
		log.error("settingsCategories", exc_info=True)
		return "[]"


def openSettingsPanel(index, title=""):
	"""Opens an add-on's settings panel in a host dialog. Returns its key, or a JSON error string."""
	from gui import settingsDialogs

	try:
		cls = settingsDialogs.NVDASettingsDialog.categoryClasses[int(index)]
		if title and str(getattr(cls, "title", "")) != title:
			for c in settingsDialogs.NVDASettingsDialog.categoryClasses:
				if str(getattr(c, "title", "")) == title:
					cls = c
					break
		host = onMain(lambda: settingsDialogs._PanelHost(cls), 5.0)
		host._showHosted()
		return str(host._uid)
	except Exception as e:
		log.error("Opening an add-on settings panel failed", exc_info=True)
		return json.dumps({"error": _plain(e)})


def openPanelClass(cls):
	from gui import settingsDialogs

	host = onMain(lambda: settingsDialogs._PanelHost(cls), 5.0)
	host._showHosted()
	return host
