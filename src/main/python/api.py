# Nvidiator Android: NVDA's api module for add-ons. Objects are NVDA objects (NVDAObjects.NVDAObject)
# describing the Android item, with NVDA's role, states, name and value; obj.parent, obj.children
# and the navigator follow the live Android items.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import os
import re

import globalVars
from nvidiator import androidApi as _a
from nvidiator.androidApi import copyToClip, getClipData  # noqa: F401


def _wrap(node):
	from NVDAObjects import NVDAObject

	return NVDAObject.fromAndroidNode(node)


def _placeholder():
	"""NVDA always has a focus and a foreground (at least the desktop); before Android reports one,
	add-ons get an empty object instead of None."""
	from NVDAObjects import NVDAObject

	return NVDAObject(name="", node=None)


def getFocusObject():
	"""The object with input focus, as in NVDA."""
	obj = globalVars.focusObject
	if obj is not None:
		return obj
	try:
		obj = _wrap(_a.getFocusObject())
	except Exception:
		obj = None
	return obj if obj is not None else _placeholder()


def setFocusObject(obj) -> bool:
	"""Records obj as the focus. On Android, moving input focus is the app's own business."""
	if obj is None:
		return False
	globalVars.focusObject = obj
	return True


def getFocusAncestors():
	obj = getFocusObject()
	out = []
	while obj is not None:
		obj = obj.parent
		if obj is not None:
			out.insert(0, obj)
		if len(out) > 60:
			break
	return out


def getForegroundObject():
	obj = globalVars.foregroundObject
	if obj is not None:
		return obj
	try:
		obj = _wrap(_a.getForegroundObject())
	except Exception:
		obj = None
	return obj if obj is not None else _placeholder()


def setForegroundObject(obj) -> bool:
	globalVars.foregroundObject = obj
	return obj is not None


def getNavigatorObject():
	"""The object the swipes are on (Android's accessibility focus), as NVDA's navigator object."""
	try:
		obj = _wrap(_a.getNavigatorObject())
	except Exception:
		obj = None
	return obj if obj is not None else getFocusObject()


def setNavigatorObject(obj, isFocus=False) -> bool:
	node = getattr(obj, "_node", obj)
	if node is None:
		return False
	try:
		return _a.setNavigatorObject(node)
	except Exception:
		return False


def getCaretPosition():
	"""The caret's text position in the focused object, as NVDA's api.getCaretPosition."""
	obj = getFocusObject()
	if obj is None:
		raise RuntimeError("No focus object")
	return obj.makeTextInfo("caret")


def getCaretObject():
	return getFocusObject()


def getReviewPosition():
	"""The review cursor: on Android, the text of the navigator object."""
	obj = getNavigatorObject()
	if obj is None:
		return None
	return obj.makeTextInfo("all")


def setReviewPosition(reviewPosition, clearNavigatorObject=True, isCaret=False, isMouse=False) -> bool:
	globalVars.reviewPosition = reviewPosition
	return True


def getMouseObject():
	"""Android has no mouse pointer; the object under the finger is the navigator object."""
	return globalVars.mouseObject or getNavigatorObject()


def setMouseObject(obj):
	globalVars.mouseObject = obj


def getDesktopObject():
	"""The top of the object tree: the active window's root, as Android shows it. Its location is the
	whole screen, as NVDA's desktop object covers all displays."""
	obj = globalVars.desktopObject or getForegroundObject()
	if obj is not None and getattr(obj, "location", None) is None:
		from locationHelper import RectLTWH

		try:
			w, h = _a.screenSize()
		except Exception:
			w, h = 0, 0
		obj.location = RectLTWH(0, 0, w or 1080, h or 2400)
	return obj


def setDesktopObject(obj):
	globalVars.desktopObject = obj


def getStatusBar():
	return None


def getStatusBarText(obj=None):
	return ""


def processPendingEvents(processEventQueue=True):
	pass


def isTypingProtected() -> bool:
	"""True in a password field, so add-ons do not echo what is typed."""
	import controlTypes

	obj = getFocusObject()
	return obj is not None and controlTypes.State.PROTECTED in obj.states


def isNVDAObject(obj) -> bool:
	from NVDAObjects import NVDAObject

	return isinstance(obj, NVDAObject)


def isObjectInActiveTreeInterceptor(obj) -> bool:
	return False


def getCurrentURL() -> str:
	"""The web address shown in the browser's address bar, when Nvidiator can see one."""
	return globalVars.currentURL or ""


def postFocusOrURLChange(*args, **kwargs):
	pass


def filterFileName(name: str) -> str:
	"""A file name without characters Windows (and Android storage) forbid, as in NVDA."""
	return re.sub(r'[\\/:*?"<>|]', "_", name)


def copyToClipWithNotify(text: str) -> bool:
	return copyToClip(text, notify=True)


def getCursorPos():
	return (0, 0)


def moveMouseToNVDAObject(obj):
	pass


def getStatusBarPath():
	return os.devnull
