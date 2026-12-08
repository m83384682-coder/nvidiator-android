# Nvidiator Android: NVDA's synthDriverHandler for add-ons and synthesizer add-ons.
# SynthDriver, VoiceInfo and LanguageInfo are NVDA's own (copied from NVDA commit af55fb6,
# Copyright (C) 2006-2025 NV Access Limited and contributors). getSynth() returns the synthesizer
# Nvidiator is speaking with: the Android text-to-speech engine chosen in Nvidiator's settings,
# whose rate, pitch and volume add-ons can read and change. Synthesizer add-ons (a synthDrivers
# folder in an add-on) are listed by getSynthList(); one whose check() passes on Android can be
# chosen with setSynth, and Nvidiator then sends speech to its speak().
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from __future__ import annotations

from collections import OrderedDict  # noqa: I001
import importlib
import pkgutil
import sys
from typing import TYPE_CHECKING

import config
import globalVars
from logHandler import log
import languageHandler
import extensionPoints
import driverHandler
from autoSettingsUtils.driverSetting import BooleanDriverSetting, DriverSetting, NumericDriverSetting
from autoSettingsUtils.utils import StringParameterInfo

from abc import abstractmethod

if TYPE_CHECKING:
	from speech.commands import SynthCommand


class LanguageInfo(StringParameterInfo):
	"""Holds information for a particular language"""

	def __init__(self, id):
		"""Given a language ID (locale name) the description is automatically calculated."""
		displayName = languageHandler.getLanguageDescription(id)
		super().__init__(id, displayName)


class VoiceInfo(StringParameterInfo):
	"""Provides information about a single synthesizer voice."""

	def __init__(self, id, displayName, language: str | None = None):
		"""
		@param language: The ID of the language this voice speaks,
			C{None} if not known or the synth implements language separate from voices.
		"""
		self.language = language
		super().__init__(id, displayName)


class SynthDriver(driverHandler.Driver):
	"""
	Abstract base synthesizer driver.
	Each synthesizer driver should be a separate Python module in the root synthDrivers directory
	containing a SynthDriver class
	which inherits from this base class.

	At a minimum, synth drivers must set L{name} and L{description} and override the L{check} method.
	The methods L{speak}, L{cancel} and L{pause} should be overridden as appropriate.
	L{supportedSettings} should be set as appropriate for the settings supported by the synthesiser.
	There are factory functions to create L{autoSettingsUtils.driverSetting.DriverSetting} instances
	for common settings;
	e.g. L{VoiceSetting} and L{RateSetting}.
	Each setting is retrieved and set using attributes named after the setting;
	e.g. the L{voice} attribute is used for the L{voice} setting.
	These will usually be properties.
	L{supportedCommands} should specify what synth commands the synthesizer supports.
	At a minimum, L{IndexCommand} must be supported.
	L{PitchCommand} must also be supported if you want capital pitch change to work;
	support for the pitch setting is not sufficient.
	L{supportedNotifications} should specify what notifications the synthesizer provides.
	Currently, the available notifications are L{synthIndexReached} and L{synthDoneSpeaking}.
	Both of these must be supported.
	@ivar pitch: The current pitch; ranges between 0 and 100.
	@type pitch: int
	@ivar rate: The current rate; ranges between 0 and 100.
	@type rate: int
	@ivar volume: The current volume; ranges between 0 and 100.
	@type volume: int
	@ivar variant: The current variant of the voice.
	@type variant: str
	@ivar availableVariants: The available variants of the voice.
	@type availableVariants: OrderedDict of [L{VoiceInfo} keyed by VoiceInfo's ID
	@ivar inflection: The current inflection; ranges between 0 and 100.
	@type inflection: int
	"""

	#: The name of the synth; must be the original module file name.
	#: @type: str
	name = ""
	#: A description of the synth.
	#: @type: str
	description = ""
	#: The speech commands supported by the synth.
	supportedCommands: set[type["SynthCommand"]] = frozenset()
	#: The notifications provided by the synth.
	#: @type: set of L{extensionPoints.Action} instances
	supportedNotifications = frozenset()
	_configSection = "speech"
	# type information for auto property _get_voice
	# Unique string identifying the current voice.
	voice: str
	# type information for auto property _get_availableVoices
	# OrderedDict of L{VoiceInfo} keyed by VoiceInfo's ID
	availableVoices: OrderedDict[str, VoiceInfo]
	# type information for auto property _get_language
	# the current voice's language
	language: str | None
	# type information for auto property _get_availableLanguages
	# the set of languages available in the availableVoices
	availableLanguages: set[str | None]

	@classmethod
	def LanguageSetting(cls):
		"""Factory function for creating a language setting."""
		return DriverSetting(
			"language",
			# Translators: Label for a setting in voice settings dialog.
			_("&Language"),
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Language"),
		)

	@classmethod
	def VoiceSetting(cls):
		"""Factory function for creating voice setting."""
		return DriverSetting(
			"voice",
			# Translators: Label for a setting in voice settings dialog.
			_("&Voice"),
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Voice"),
		)

	@classmethod
	def VariantSetting(cls):
		"""Factory function for creating variant setting."""
		return DriverSetting(
			"variant",
			# Translators: Label for a setting in voice settings dialog.
			_("V&ariant"),
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Variant"),
		)

	@classmethod
	def RateSetting(cls, minStep=1):
		"""Factory function for creating rate setting."""
		return NumericDriverSetting(
			"rate",
			# Translators: Label for a setting in voice settings dialog.
			_("&Rate"),
			minStep=minStep,
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Rate"),
		)

	@classmethod
	def RateBoostSetting(cls):
		"""Factory function for creating rate boost setting."""
		return BooleanDriverSetting(
			"rateBoost",
			# Translators: This is the name of the rate boost voice toggle
			# which further increases the speaking rate when enabled.
			_("Rate boos&t"),
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Rate boost"),
			availableInSettingsRing=True,
		)

	@classmethod
	def VolumeSetting(cls, minStep=1):
		"""Factory function for creating volume setting."""
		return NumericDriverSetting(
			"volume",
			# Translators: Label for a setting in voice settings dialog.
			_("V&olume"),
			minStep=minStep,
			normalStep=5,
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Volume"),
		)

	@classmethod
	def PitchSetting(cls, minStep=1):
		"""Factory function for creating pitch setting."""
		return NumericDriverSetting(
			"pitch",
			# Translators: Label for a setting in voice settings dialog.
			_("&Pitch"),
			minStep=minStep,
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Pitch"),
		)

	@classmethod
	def InflectionSetting(cls, minStep=1):
		"""Factory function for creating inflection setting."""
		return NumericDriverSetting(
			"inflection",
			# Translators: Label for a setting in voice settings dialog.
			_("&Inflection"),
			minStep=minStep,
			availableInSettingsRing=True,
			# Translators: Label for a setting in synth settings ring.
			displayName=pgettext("synth setting", "Inflection"),
		)

	@classmethod
	def UseWasapiSetting(cls) -> BooleanDriverSetting:
		"""Factory function for creating 'Use WASAPI' setting."""
		return BooleanDriverSetting(
			"useWasapi",
			# Translators: Label for a setting in voice settings dialog.
			# "WASAPI" is an acronym for an audio output framework, and should be translated as-is.
			_("Use modern audio output system (WASAPI)"),
			availableInSettingsRing=False,
			defaultVal=True,
		)

	@classmethod
	def PunctuationSilenceSetting(cls) -> BooleanDriverSetting:
		"""Factory function for creating punctuation silence setting."""
		return BooleanDriverSetting(
			"punctuationSilence",
			# Translators: Label for a setting toggle in voice settings dialog.
			_("Natural pause after punctuation"),
			availableInSettingsRing=False,
			defaultVal=True,
		)

	@abstractmethod
	def speak(self, speechSequence):
		"""
		Speaks the given sequence of text and speech commands.
		@param speechSequence: a list of text strings and SynthCommand objects (such as index and parameter changes).
		@type speechSequence: list of string and L{SynthCommand}
		"""
		raise NotImplementedError

	def cancel(self):
		"""Silence speech immediately."""

	def _get_language(self) -> str | None:
		return self.availableVoices[self.voice].language

	def _set_language(self, language):
		raise NotImplementedError

	def _get_availableLanguages(self) -> set[str | None]:
		return {self.availableVoices[v].language for v in self.availableVoices}

	def _get_voice(self):
		raise NotImplementedError

	def _set_voice(self, value):
		pass

	def _getAvailableVoices(self) -> OrderedDict[str, VoiceInfo]:
		"""fetches an ordered dictionary of voices that the synth supports.
		@returns: an OrderedDict of L{VoiceInfo} instances representing the available voices, keyed by ID
		"""
		raise NotImplementedError

	def _get_availableVoices(self) -> OrderedDict[str, VoiceInfo]:
		if not hasattr(self, "_availableVoices"):
			self._availableVoices = self._getAvailableVoices()
		return self._availableVoices

	#: Typing information for auto-property: _get_rate
	rate: int
	"""Between 0-100"""

	def _get_rate(self) -> int:
		return 0

	def _set_rate(self, value: int):
		pass

	#: Typing information for auto-property: _get_pitch
	pitch: int
	"""Between 0-100"""

	def _get_pitch(self) -> int:
		return 0

	def _set_pitch(self, value: int):
		pass

	#: Typing information for auto-property: _get_volume
	volume: int
	"""Between 0-100"""

	def _get_volume(self) -> int:
		return 0

	def _set_volume(self, value: int):
		pass

	def _get_variant(self):
		raise NotImplementedError

	def _set_variant(self, value):
		pass

	def _getAvailableVariants(self):
		"""fetches an ordered dictionary of variants that the synth supports, keyed by ID
		@returns: an ordered dictionary of L{VoiceInfo} instances representing the available variants
		@rtype: OrderedDict
		"""
		raise NotImplementedError

	def _get_availableVariants(self):
		if not hasattr(self, "_availableVariants"):
			self._availableVariants = self._getAvailableVariants()
		return self._availableVariants

	def _get_inflection(self):
		return 0

	def _set_inflection(self, value):
		pass

	def pause(self, switch):
		"""Pause or resume speech output.
		@param switch: C{True} to pause, C{False} to resume (unpause).
		@type switch: bool
		"""

	def languageIsSupported(self, lang: str | None) -> bool:
		"""Determines if the specified language is supported.
		:param lang: A language code or None.
		:return: ``True`` if the language is supported, ``False`` otherwise.
		"""
		if lang is None:
			return True
		normalizedLang = languageHandler.normalizeLanguage(lang)
		if normalizedLang is None:
			return False
		rootLang = normalizedLang.split("_")[0]
		normalizedAvailableLangs: set[str] = set()
		for availableLang in self.availableLanguages:
			if availableLang is None:
				continue
			normalizedAvailableLang = languageHandler.normalizeLanguage(availableLang)
			if normalizedAvailableLang is None:
				continue
			normalizedAvailableLangs.add(normalizedAvailableLang)
		if normalizedLang in normalizedAvailableLangs:
			return True
		if any(rootLang == availableLang.split("_")[0] for availableLang in normalizedAvailableLangs):  # noqa: SIM103
			return True
		return False

	def initSettings(self):
		firstLoad = not config.conf[self._configSection].isSet(self.name)
		if firstLoad:
			# Create the new section.
			config.conf[self._configSection][self.name] = {}
		# Make sure the config spec is up to date, so the config validator does its work.
		config.conf[self._configSection][self.name].spec.update(self.getConfigSpec())
		# Make sure the instance has attributes for every setting
		for setting in self.supportedSettings:
			if not hasattr(self, setting.id):
				setattr(self, setting.id, setting.defaultVal)
		if firstLoad:
			if self.isSupported("voice"):
				voice = self.voice
			else:
				voice = None
			# We need to call changeVoice here so that required initialisation can be performed.
			changeVoice(self, voice)
			self.saveSettings()  # save defaults
		else:
			self.loadSettings()

	def loadSettings(self, onlyChanged=False):
		# Method override due to specific logic needed when changing a voice.
		c = config.conf[self._configSection][self.name]
		if self.isSupported("voice"):
			voice = c.get("voice", None)
			if not onlyChanged or self.voice != voice:
				try:
					changeVoice(self, voice)
				except:  # noqa: E722
					log.warning("Invalid voice: %s" % voice)  # noqa: UP031
					# Update the configuration with the correct voice.
					c["voice"] = self.voice
					# We need to call changeVoice here so that required initialisation can be performed.
					changeVoice(self, self.voice)
		elif not onlyChanged:
			changeVoice(self, None)
		for s in self.supportedSettings:
			if not s.useConfig or s.id == "voice" or c[s.id] is None:
				continue
			val = c[s.id]
			if onlyChanged and getattr(self, s.id) == val:
				continue
			setattr(self, s.id, val)
		log.debug(
			(
				"Loaded changed settings for SynthDriver {}"
				if onlyChanged
				else "Loaded settings for SynthDriver {}"
			).format(self.name),
		)

	def _get_initialSettingsRingSetting(self):
		supportedSettings = list(self.supportedSettings)
		if not self.isSupported("rate") and len(supportedSettings) > 0:
			# Choose first as an initial one
			for i, s in enumerate(supportedSettings):
				if s.availableInSettingsRing:
					return i
			return None
		for i, s in enumerate(supportedSettings):
			if s.id == "rate":
				return i
		return None


_curSynth: SynthDriver | None = None

synthIndexReached = extensionPoints.Action()
synthDoneSpeaking = extensionPoints.Action()
synthChanged = extensionPoints.Action()
pre_synthSpeak = extensionPoints.Action()


def _svc():
	from nvidiator import androidApi

	return androidApi._svc()


class AndroidSynthDriver(SynthDriver):
	"""The Android text-to-speech engine Nvidiator speaks with, as an NVDA synthesizer."""

	name = "android"
	description = "Android text-to-speech"
	supportedSettings = (
		SynthDriver.RateSetting(),
		SynthDriver.PitchSetting(),
		SynthDriver.VolumeSetting(),
	)
	supportedCommands = frozenset()
	supportedNotifications = frozenset()

	@classmethod
	def check(cls):
		return True

	def __init__(self):
		super().__init__()

	def _param(self, key, default=50):
		try:
			return int(_svc().pyGetSpeechParam(key))
		except Exception:
			return default

	def _setParam(self, key, value):
		try:
			_svc().pySetSpeechParam(key, int(value))
		except Exception:
			log.debugWarning("Could not set speech %s" % key, exc_info=True)

	def _get_rate(self):
		return self._param("rate")

	def _set_rate(self, v):
		self._setParam("rate", v)

	def _get_pitch(self):
		return self._param("pitch")

	def _set_pitch(self, v):
		self._setParam("pitch", v)

	def _get_volume(self):
		return self._param("volume", 100)

	def _set_volume(self, v):
		self._setParam("volume", v)

	def _get_voice(self):
		try:
			return str(_svc().pyGetSpeechParam("voice") or "")
		except Exception:
			return ""

	def _get_availableVoices(self):
		return OrderedDict()

	def _get_language(self):
		return languageHandler.getLanguage()

	def speak(self, speechSequence):
		import speech

		speech.playSequence(speechSequence)

	def cancel(self):
		from nvidiator import androidApi

		androidApi.speech.cancelSpeech()

	def pause(self, switch):
		pass

	def loadSettings(self, onlyChanged=False):
		pass

	def saveSettings(self):
		pass


_curSynth: SynthDriver | None = None
#: Synthesizer drivers by name: Android's engine, and those from synthesizer add-ons.
_drivers: dict = {"android": AndroidSynthDriver}
_audioOutputDevice = None


def initialize():
	global _curSynth
	if _curSynth is None:
		_curSynth = AndroidSynthDriver()


def changeVoice(synth, voice):
	if voice:
		synth.voice = voice


def _getSynthDriver(name: str) -> type[SynthDriver]:
	if name in _drivers:
		return _drivers[name]
	return importlib.import_module("synthDrivers.%s" % name).SynthDriver


def _scanAddonDrivers():
	try:
		import synthDrivers
	except ImportError:
		return
	for loader, name, isPkg in pkgutil.iter_modules(synthDrivers.__path__):
		if name.startswith("_") or name in _drivers:
			continue
		try:
			_drivers[name] = _getSynthDriver(name)
		except Exception:
			log.error("Error while importing SynthDriver %s" % name, exc_info=True)


def getSynthList() -> list[tuple[str, str]]:
	"""(name, description) of every synthesizer that works here: Android's, then add-on ones."""
	_scanAddonDrivers()
	out = []
	for name, drv in _drivers.items():
		try:
			if drv.check():
				out.append((drv.name or name, drv.description or name))
		except Exception:
			log.debugWarning("Synthesizer %s failed its check" % name, exc_info=True)
	return out


def getSynth() -> SynthDriver | None:
	if _curSynth is None:
		initialize()
	return _curSynth


def getSynthInstance(name: str, asDefault: bool = False):
	newSynth = _getSynthDriver(name)()
	if not isinstance(newSynth, AndroidSynthDriver):
		newSynth.initSettings()
	return newSynth


defaultSynthPriorityList = ["android"]


def setSynth(name: str | None, isFallback: bool = False, **kwargs) -> bool:
	"""Switches to a synthesizer. Speech then goes to its speak(); "android" (or None) goes back
	to the Android engine."""
	global _curSynth
	name = name or "android"
	try:
		newSynth = getSynthInstance(name)
	except Exception:
		log.error("Could not use the synthesizer %s" % name, exc_info=True)
		return False
	old = _curSynth
	_curSynth = newSynth
	if old is not None and old is not newSynth and not isinstance(old, AndroidSynthDriver):
		try:
			old.terminate()
		except Exception:
			log.debugWarning("Old synthesizer failed to stop", exc_info=True)
	synthChanged.notify(synth=newSynth, audioOutputDevice=None, isFallback=isFallback)
	return True


def findAndSetNextSynth(currentSynthName: str, **kwargs) -> bool:
	return setSynth("android", isFallback=True)


def handlePostConfigProfileSwitch(resetSpeechIfNeeded=True):
	pass


def isDebugForSynthDriver():
	return False


def _usesAddonSynth() -> bool:
	"""True when speech should go to a synthesizer add-on instead of the Android engine."""
	return _curSynth is not None and not isinstance(_curSynth, AndroidSynthDriver)
