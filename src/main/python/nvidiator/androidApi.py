# Nvidiator Android: the Android stand-ins for NVDA's api, speech, tones, ui and nvwave modules,
# for use from the Python console. They call back into the running AccessibilityService.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
#
# focus, nav, fg and caretObj are real android.view.accessibility.AccessibilityNodeInfo objects,
# so in the console you can call any Java method on them through Chaquopy, for example
# nav.getText(), nav.getClassName(), nav.getChildCount() or nav.performAction(16) (click).

import types

#: The NvidiatorService Java object, set by the service when it starts.
_service = None


def setService(service):
	global _service
	_service = service


def _svc():
	if _service is None:
		raise RuntimeError("The Nvidiator screen reader is not running")
	return _service


# --- api ---------------------------------------------------------------------------------


def getFocusObject():
	"""The node with input focus (AccessibilityNodeInfo), like NVDA's api.getFocusObject()."""
	return _svc().pyGetFocus() if _service else None


def getNavigatorObject():
	"""The node the swipes are on (the accessibility focus), like api.getNavigatorObject()."""
	return _svc().pyGetNavigator() if _service else None


def getForegroundObject():
	"""The root node of the active window, like api.getForegroundObject()."""
	return _svc().pyGetForeground() if _service else None


def getCaretObject():
	"""The focused editable node, or the focus object."""
	return getFocusObject()


def getFocusAncestors():
	"""The ancestors of the focus, root first, like api.getFocusAncestors()."""
	obj = getFocusObject()
	out = []
	while obj is not None:
		obj = obj.getParent()
		if obj is not None:
			out.insert(0, obj)
	return out


def snapshot(name):
	"""The object as it was when the NVDA menu or the console was opened (NVDA's snapshot)."""
	return _svc().pySnapshot(name) if _service else None


def setNavigatorObject(obj):
	"""Move the navigator (accessibility focus) to a node and speak it."""
	return bool(_svc().pyNavigateTo(obj))


def describe(obj=None) -> str:
	"""What the screen reader would say for a node (the navigator object by default)."""
	if obj is None:
		obj = getNavigatorObject()
	return str(_svc().pyDescribe(obj)) if obj is not None else ""


def getClipData() -> str:
	"""The clipboard's text, as NVDA's api.getClipData(). Raises OSError when there is none, like
	NVDA does when the clipboard holds no text, so add-ons' own error handling still works."""
	text = _svc().pyGetClip()
	if text is None:
		raise OSError("There is no text on the clipboard")
	return str(text)


def copyToClip(text: str, notify: bool = False) -> bool:
	"""Puts text on the clipboard, as NVDA's api.copyToClip. With notify, says "Copied to clipboard"
	(or that it failed), as NVDA does."""
	if not isinstance(text, str) or len(text) == 0:
		return False
	ok = bool(_svc().pyCopyToClip(text))
	if notify:
		try:
			import ui

			if ok:
				ui.reportTextCopiedToClipboard(text)
			else:
				ui.message(_("Unable to copy"))
		except Exception:
			pass
	return ok


# --- speech ------------------------------------------------------------------------------


def _speak(text, interrupt=False):
	_svc().pySpeak(str(text), bool(interrupt))


speech = types.SimpleNamespace(
	speakMessage=lambda text: _speak(text),
	speakText=lambda text: _speak(text),
	speak=lambda seq: _speak(" ".join(str(s) for s in seq if isinstance(s, str))),
	speakSpelling=lambda text: _svc().pySpell(str(text)),
	cancelSpeech=lambda: _svc().pyCancelSpeech(),
	getState=lambda: str(_svc().pySpeechMode()),
)


# --- ui ----------------------------------------------------------------------------------

ui = types.SimpleNamespace(
	message=lambda text, *a, **k: _speak(text),
	reviewMessage=lambda text, *a, **k: _speak(text),
)


# --- tones and nvwave --------------------------------------------------------------------


def _beep(hz: float, length: int, left: int = 50, right: int = 50, **kwargs):
	_svc().pyBeep(float(hz), int(length), int(left), int(right))


tones = types.SimpleNamespace(beep=_beep)


def _playWaveFile(fileName: str, asynchronous: bool = True, **kwargs):
	"""Plays one of NVDA's sounds by name, e.g. nvwave.playWaveFile('waves\\\\start.wav')."""
	name = str(fileName).replace("\\", "/").split("/")[-1]
	if name.endswith(".wav"):
		name = name[:-4]
	_svc().pyPlaySound(name)


nvwave = types.SimpleNamespace(playWaveFile=_playWaveFile)


def playFile(path: str) -> None:
	"""Plays a .wav file from a path, e.g. a sound shipped inside an add-on."""
	_svc().pyPlayFile(str(path))


# --- runtime and commands ----------------------------------------------------------------


def requestRestart() -> None:
	"""Asks the service to restart the screen reader's runtime (Restart NVDA)."""
	_svc().pyRequestRestart()


def runCommand(name: str) -> bool:
	"""Runs one of Nvidiator's own commands by name (e.g. "battery", "speechMode", "nvdaMenu")."""
	return bool(_svc().pyRunCommand(str(name)))


# --- acting on the screen, for add-ons that click --------------------------------------


def tap(x: int, y: int, longPress: bool = False) -> bool:
	"""Taps (or long-presses) the screen at x, y in screen pixels, with dispatchGesture."""
	return bool(_svc().pyTap(int(x), int(y), bool(longPress)))


def doAction(node, action: str = "click") -> bool:
	"""Clicks (or long-clicks) an Android item with its accessibility action."""
	return bool(_svc().pyDoAction(node, str(action)))


def screenSize():
	"""(width, height) of the screen in pixels."""
	s = str(_svc().pyScreenSize() or "0,0").split(",")
	return int(s[0]), int(s[1])
