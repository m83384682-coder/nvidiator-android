# Nvidiator Android: NVDA's speech.sayAll for add-ons. Say all on Android is Nvidiator's own
# read-from-here command; SayAllHandler starts and stops it and reports whether it is running.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import enum


class CURSOR(enum.IntEnum):
	CARET = 0
	REVIEW = 1
	TABLE = 2


def _speak(seq, *args, **kwargs):
	import speech

	speech.speak(seq, *args, **kwargs)


class _SayAllHandler:
	def __init__(self):
		self._running = False
		import speech.speechWithoutPauses as _swp

		#: NVDA's SpeechWithoutPauses for say all; add-ons wrap its speak method.
		self.speechWithoutPausesInstance = _swp.SpeechWithoutPauses(speakFunc=_speak)

	def isRunning(self) -> bool:
		return self._running

	def stop(self):
		from nvidiator import androidApi

		if self._running:
			androidApi.speech.cancelSpeech()
		self._running = False

	def readObjects(self, obj, startedFromScript=False):
		self.readText(CURSOR.REVIEW)

	def readText(self, cursor=CURSOR.CARET, startPos=None, nextLineFunc=None, shouldUpdateCaret=True,
			startedFromScript=False):
		from nvidiator import androidApi

		self._running = bool(androidApi.runCommand("sayAll"))

	def getLastReason(self):
		return None


#: NVDA's say all handler.
SayAllHandler = _SayAllHandler()


def initialize(*args, **kwargs):
	pass
