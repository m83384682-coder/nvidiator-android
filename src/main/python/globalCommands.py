# Nvidiator Android: NVDA's globalCommands for add-ons: the script categories with NVDA's own
# names, and globalCommands.commands, whose scripts add-ons call or wrap. Scripts that have an
# Android meaning do it; the others do nothing.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import time
import types

import baseObject
import inputCore
from inputCore import SCRCAT_BROWSEMODE, SCRCAT_KBEMU, SCRCAT_MISC  # noqa: F401

#: Script category for text review commands.
SCRCAT_TEXTREVIEW = _("Text review")
SCRCAT_OBJECTNAVIGATION = _("Object navigation")
SCRCAT_SYSTEMCARET = _("System caret")
SCRCAT_MOUSE = _("Mouse")
SCRCAT_SPEECH = _("Speech")
SCRCAT_CONFIG = _("Configuration")
SCRCAT_CONFIG_PROFILES = _("Configuration profiles")
SCRCAT_BRAILLE = _("Braille")
SCRCAT_VISION = _("Vision")
SCRCAT_MAGNIFIER = _("Magnifier")
SCRCAT_TOOLS = pgettext("script category", "Tools")
SCRCAT_TOUCH = _("Touch screen")
SCRCAT_FOCUS = _("System focus")
SCRCAT_SYSTEM = _("System status")
SCRCAT_INPUT = _("Input")
SCRCAT_DOCUMENTFORMATTING = _("Document formatting")
SCRCAT_AUDIO = _("Audio")
SCRCAT_REMOTE = pgettext("remote", "Remote Access")
SCRCAT_MATH_NAV = _("Math navigation")


def _say(text):
	import ui

	ui.message(text)


def _noop(self, gesture=None, *args, **kwargs):
	"""This NVDA command does nothing on Android."""


class GlobalCommands(baseObject.ScriptableObject):
	"""NVDA's global commands. Unknown script_ names are commands that do nothing on Android."""

	def __getattr__(self, name):
		if name.startswith("script_"):
			func = types.FunctionType(_noop.__code__, globals(), name)
			func.__doc__ = ""
			func.gestures = ()
			func.category = None
			func.speakOnDemand = False
			func.canPropagate = False
			func.bypassInputHelp = False
			func.allowInSleepMode = False
			func.resumeSayAllMode = None
			return types.MethodType(func, self)
		raise AttributeError(name)

	def script_dateTime(self, gesture=None):
		import scriptHandler

		if scriptHandler.getLastScriptRepeatCount() == 0:
			_say(time.strftime("%X").lstrip("0"))
		else:
			_say(time.strftime("%A, %x"))

	script_dateTime.__doc__ = _("If pressed once, reports the current time. If pressed twice, reports the current date")
	script_dateTime.category = SCRCAT_SYSTEM

	def script_reportCurrentFocus(self, gesture=None):
		from nvidiator import androidApi

		_say(androidApi.describe(androidApi.getFocusObject()) or _("no focus"))

	script_reportCurrentFocus.__doc__ = _("Reports the object with focus. If pressed twice, spells the information")
	script_reportCurrentFocus.category = SCRCAT_FOCUS

	def script_navigatorObject_current(self, gesture=None):
		from nvidiator import androidApi

		_say(androidApi.describe(androidApi.getNavigatorObject()) or _("no navigator object"))

	script_navigatorObject_current.category = SCRCAT_OBJECTNAVIGATION

	def script_title(self, gesture=None):
		from nvidiator import androidApi

		_say(androidApi.describe(androidApi.getForegroundObject()) or _("no title"))

	script_title.category = SCRCAT_FOCUS

	def script_reportClipboardText(self, gesture=None):
		from nvidiator import androidApi

		text = androidApi.getClipData()
		_say(text if text else _("There is no text on the clipboard"))

	script_reportClipboardText.category = SCRCAT_SYSTEM

	def script_say_battery_status(self, gesture=None):
		from nvidiator import androidApi

		androidApi.runCommand("battery")

	script_say_battery_status.category = SCRCAT_SYSTEM

	def script_speechMode(self, gesture=None):
		from nvidiator import androidApi

		androidApi.runCommand("speechMode")

	script_speechMode.category = SCRCAT_SPEECH

	def script_toggleMouseTracking(self, gesture=None):
		_say(_("Mouse tracking") + " " + _("not available"))

	script_toggleMouseTracking.category = SCRCAT_MOUSE


# NVDA's @script decorator gives every script these attributes; add-ons read them (charInfo reuses
# commands.script_review_currentCharacter.gestures).
for _n, _f in list(vars(GlobalCommands).items()):
	if _n.startswith("script_") and callable(_f):
		for _attr, _default in (("gestures", ()), ("speakOnDemand", False), ("canPropagate", False),
				("bypassInputHelp", False), ("allowInSleepMode", False), ("resumeSayAllMode", None)):
			if not hasattr(_f, _attr):
				setattr(_f, _attr, _default)

#: NVDA's global commands object.
commands = GlobalCommands()


class ConfigProfileActivationCommands(baseObject.ScriptableObject):
	pass


configProfileActivationCommands = ConfigProfileActivationCommands()
