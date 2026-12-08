# Nvidiator Android: NVDAObjects.behaviors for add-ons. These are NVDA's behaviour mix-ins by
# name, so add-ons can subclass them and check isinstance against them. Nvidiator's own objects do
# not use them yet.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from NVDAObjects import NVDAObject
from editableText import EditableText as _EditableTextMixin


class ProgressBar(NVDAObject):
	"""NVDA's progress bar behaviour: beeps or speaks as the value changes, by NVDA's settings."""

	progressValueCache = {}

	def event_valueChange(self):
		import config
		import tones
		import ui

		pbConf = config.conf["presentation"]["progressBarUpdates"]
		output = pbConf["progressBarOutputMode"]
		try:
			percentage = float(str(self.value).strip("%\0"))
		except (TypeError, ValueError):
			return
		key = id(self)
		if output in ("beep", "both"):
			minHz, maxHz = pbConf["beepMinHZ"], pbConf["beepMinHZ"] * 2 ** (36 / 12.0)
			tones.beep(minHz + percentage / 100.0 * (maxHz - minHz), 40)
		if output in ("speak", "both"):
			last = self.progressValueCache.get(key)
			if last is None or abs(percentage - last) >= pbConf["speechPercentageInterval"]:
				self.progressValueCache[key] = percentage
				ui.message("%d%%" % percentage)


class Dialog(NVDAObject):
	@classmethod
	def getDialogText(cls, obj, allowFocusedDescendants=True):
		return ""


class EditableText(_EditableTextMixin, NVDAObject):
	pass


class EditableTextWithAutoSelectDetection(EditableText):
	pass


class EditableTextWithoutAutoSelectDetection(EditableText):
	pass


class EditableTextWithSuggestions(NVDAObject):
	def event_suggestionsOpened(self):
		pass

	def event_suggestionsClosed(self):
		pass


class InputFieldWithSuggestions(NVDAObject):
	pass


class LiveText(NVDAObject):
	def startMonitoring(self):
		pass

	def stopMonitoring(self):
		pass


class Terminal(LiveText, EditableText):
	pass


class EnhancedTermTypedCharSupport(Terminal):
	pass


class KeyboardHandlerBasedTypedCharSupport(EnhancedTermTypedCharSupport):
	pass


class CandidateItem(NVDAObject):
	pass


class RowWithFakeNavigation(NVDAObject):
	pass


class RowWithoutCellObjects(NVDAObject):
	pass


class TextMonitor(NVDAObject):
	pass


class ToolTip(NVDAObject):
	pass


class Notification(NVDAObject):
	pass


class EditableTextBase(EditableText):
	pass


class WebDialog(NVDAObject):
	pass


class FocusableUnfocusableContainer(NVDAObject):
	pass
