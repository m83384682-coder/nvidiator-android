# Nvidiator Android: the parts of NVDA's speech package add-ons use most, speaking through the
# Android service. speak() runs NVDA's speech extension points (pre_speech, filter_speechSequence)
# and plays the wave and beep commands in a sequence, so speech and sound add-ons can work.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from nvidiator import androidApi as _a

from . import commands, extensions  # noqa: F401
from .commands import BaseCallbackCommand, BeepCommand, WaveFileCommand  # noqa: F401


import enum

from .priorities import Spri, SpeechPriority  # noqa: F401


class SpeechMode(enum.IntEnum):
	off = 0
	beeps = 1
	talk = 2
	onDemand = 3

	@property
	def displayString(self):
		return {0: pgettext("speechModes", "off"), 1: pgettext("speechModes", "beeps"),
			2: pgettext("speechModes", "talk"), 3: pgettext("speechModes", "on-demand")}[int(self)]


_MODES = {"off": SpeechMode.off, "beeps": SpeechMode.beeps, "talk": SpeechMode.talk}


def getState():
	try:
		return _MODES.get(str(_a.speech.getState()), SpeechMode.talk)
	except Exception:
		return SpeechMode.talk


def processSequence(seq):
	"""Runs NVDA's pre_speech and filter_speechSequence on a sequence. Returns the new sequence."""
	seq = list(seq)
	extensions.pre_speech.notify(speechSequence=seq, symbolLevel=None, priority=Spri.NORMAL)
	return list(extensions.filter_speechSequence.apply(seq))


def playSequence(seq, interrupt=False):
	"""Speaks the text in a sequence and plays its wave and beep commands, in order."""
	text = []

	def flush():
		nonlocal interrupt
		if text:
			_a._speak(" ".join(text), interrupt)
			text.clear()
			interrupt = False

	for item in seq:
		if isinstance(item, str):
			if item.strip():
				text.append(item)
		elif isinstance(item, WaveFileCommand):
			flush()
			import nvwave

			nvwave.playWaveFile(item.fileName)
		elif isinstance(item, BeepCommand):
			flush()
			import tones

			tones.beep(item.hz, item.length, item.left, item.right)
		elif isinstance(item, BaseCallbackCommand):
			flush()
			try:
				item.run()
			except Exception:
				from logHandler import log

				log.error("Speech callback failed", exc_info=True)
	flush()


def speak(speechSequence, symbolLevel=None, priority=None, *args, **kwargs):
	if isinstance(speechSequence, str):
		speechSequence = [speechSequence]
	seq = processSequence(speechSequence)
	import synthDriverHandler

	if synthDriverHandler._usesAddonSynth():  # a synthesizer add-on speaks instead
		try:
			synthDriverHandler.getSynth().speak(seq)
			return
		except Exception:
			from logHandler import log

			log.error("The synthesizer add-on failed to speak; using Android speech", exc_info=True)
	playSequence(seq, interrupt=priority == Spri.NOW)


def speakMessage(text, *args, **kwargs):
	speak([text])


def speakText(text, *args, **kwargs):
	speak([text])


def speakSpelling(text, *args, **kwargs):
	_a.speech.speakSpelling(text)


def cancelSpeech():
	_a.speech.cancelSpeech()
	extensions.speechCanceled.notify()


def pauseSpeech(switch):
	extensions.post_speechPaused.notify(switch=switch)


def getObjectPropertiesSpeech(obj, reason=None, _prefixSpeechCommand=None, **allowedProperties):
	"""The words NVDA says for an object's properties, from Nvidiator's NVDA object."""
	from controlTypes import OutputReason

	reason = reason or OutputReason.QUERY
	props = {}
	for name in ("name", "role", "roleText", "value", "states", "description", "positionInfo"):
		if allowedProperties.get(name, True) and getattr(obj, name, None) not in (None, ""):
			props[name] = getattr(obj, name)
	if "positionInfo" in props:
		info = props.pop("positionInfo") or {}
		for k, v in info.items():
			props["positionInfo_" + k] = v
	parts = speech.getPropertiesSpeech(reason, **props)
	return [p for p in parts if p]


def getObjectSpeech(obj, reason=None, *args, **kwargs):
	return getObjectPropertiesSpeech(obj, reason)


def speakObjectProperties(obj, reason=None, priority=None, **allowedProperties):
	speak(getObjectPropertiesSpeech(obj, reason, **allowedProperties), priority=priority)


def speakObject(obj, reason=None, _prefixSpeechCommand=None, priority=None):
	speakObjectProperties(obj, reason, priority=priority)


def getTextInfoSpeech(info, useCache=True, formatConfig=None, unit=None, reason=None, *args, **kwargs):
	text = getattr(info, "text", "") or ""
	yield [text] if text else []


def speakTextInfo(info, useCache=True, formatConfig=None, unit=None, reason=None, *args, priority=None, **kwargs):
	for seq in getTextInfoSpeech(info, useCache, formatConfig, unit, reason):
		if seq:
			speak(seq, priority=priority)
	return True


def getSpellingSpeech(text, locale=None, useCharacterDescriptions=False):
	yield from text


def isBlank(text):
	return not text or set(text) <= set(" \t\r\n\x0b\x0c")


def getIndentationSpeech(indentation, formatConfig):
	return []


def speakSelectionChange(oldInfo, newInfo, *args, **kwargs):
	pass


def speakPreselectedText(text, *args, **kwargs):
	speak([text])


def setSpeechMode(newMode):
	from nvidiator import androidApi

	try:
		androidApi._svc().pySetSpeechMode({0: "off", 1: "beeps", 2: "talk", 3: "onDemand"}[int(newMode)])
	except Exception:
		pass


def getSpeechMode():
	return SpeechMode(getState())


class SpeakTextInfoState:
	def __init__(self, obj=None):
		self.objRef = obj


IDT_BASE_FREQUENCY = 220
IDT_TONE_DURATION = 80
IDT_MAX_SPACES = 72
RE_INDENTATION_CONVERT = __import__("re").compile(r"(?P<char>\s)(?P=char)*", __import__("re").UNICODE)


def getIndentToneDuration():
	return IDT_TONE_DURATION




def getCurrentLanguage() -> str:
	"""The language speech is in, as NVDA's speech.getCurrentLanguage ("en_US" style)."""
	import languageHandler

	try:
		import synthDriverHandler

		lang = synthDriverHandler.getSynth().language
		if lang:
			return lang
	except Exception:
		pass
	return languageHandler.getLanguage()


def processText(locale, text, symbolLevel, normalize=False):
	"""Applies speech dictionaries and symbol pronunciation to text, as NVDA's speech.processText."""
	import characterProcessing
	import speechDictHandler

	text = speechDictHandler.processText(text)
	try:
		text = characterProcessing.processSpeechSymbols(locale, text, symbolLevel)
	except Exception:
		pass
	return text


def getControlFieldSpeech(attrs, ancestorAttrs, fieldType, formatConfig=None, extraDetail=False, reason=None):
	"""Speech for entering or leaving a control field in a document: its role and name."""
	if fieldType not in ("start_addedToControlFieldStack", "start_relative"):
		return []
	props = {}
	if attrs.get("role") is not None:
		props["role"] = attrs.get("role")
	if attrs.get("name"):
		props["name"] = attrs.get("name")
	if not props:
		return []
	from controlTypes import OutputReason

	return speech.getPropertiesSpeech(reason or OutputReason.CARET, **props)


def getFormatFieldSpeech(attrs, attrsCache=None, formatConfig=None, reason=None, unit=None, extraDetail=False,
		initialFormat=False):
	return []


def _getTextInfoSpeech_considerSpelling(unit, onlyInitialFields, textWithFields, reason, speechSequence,
		language, *args, **kwargs):
	text = " ".join(t for t in textWithFields if isinstance(t, str))
	if unit == "character":
		yield from (list(c) for c in getSpellingSpeech(text, language))
	elif text:
		yield [text]


def _getSelectionMessageSpeech(message, text):
	return [message.format(text) if "{" in message else message + " " + text]


def spellTextInfo(info, useCharacterDescriptions=False, priority=None):
	speakSpelling(getattr(info, "text", ""), useCharacterDescriptions=useCharacterDescriptions, priority=priority)


def _speakSpellingGen(text, locale=None, useCharacterDescriptions=False):
	yield from getSpellingSpeech(text, locale, useCharacterDescriptions)


def _caretMovementScriptHelper(*args, **kwargs):
	pass


def clearTypedWordBuffer():
	pass


from . import types, sayAll  # noqa: E402, F401
from .types import SpeechSequence  # noqa: E402, F401
from . import speech  # noqa: E402 (nvidiator.speechPort under NVDA's name)

# speech.speech holds the same functions as speech in NVDA; add-ons call either.
_STATE = {"speechMode": None}
for _name in ("speak", "speakMessage", "speakText", "speakSpelling", "cancelSpeech", "pauseSpeech", "SpeechMode",
		"getState", "getObjectPropertiesSpeech", "getObjectSpeech", "speakObjectProperties", "speakObject",
		"getTextInfoSpeech", "speakTextInfo", "getSpellingSpeech", "isBlank", "getIndentationSpeech",
		"speakSelectionChange", "speakPreselectedText", "setSpeechMode", "getSpeechMode", "SpeakTextInfoState",
		"IDT_BASE_FREQUENCY", "IDT_TONE_DURATION", "IDT_MAX_SPACES", "RE_INDENTATION_CONVERT", "getIndentToneDuration",
		"Spri", "getCurrentLanguage", "processText", "getControlFieldSpeech", "getFormatFieldSpeech",
		"_getTextInfoSpeech_considerSpelling", "_getSelectionMessageSpeech", "spellTextInfo", "_speakSpellingGen",
		"clearTypedWordBuffer"):
	if not hasattr(speech, _name):
		setattr(speech, _name, globals()[_name])
