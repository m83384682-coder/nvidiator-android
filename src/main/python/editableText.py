# Nvidiator Android: NVDA's editableText.EditableText mix-in for add-ons to subclass. Its caret
# scripts are Nvidiator's own text field commands on Android, so this class has none of its own.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import baseObject


class EditableText(baseObject.ScriptableObject):
	shouldFireCaretMovementFailedEvents = False
	announceNewLineText = True
	announceEntireNewLine = False
	_hasCaretMoved_minWordTimeoutSec = 0.03
	_caretMovementTimeoutMultiplier = 1
	# NVDA's keyboard gestures for text fields, for add-ons that read or change them (wordNav).
	# Nvidiator's own text field commands are its touch and keyboard commands.
	__gestures = {
		"kb:upArrow": "caret_moveByLine",
		"kb:downArrow": "caret_moveByLine",
		"kb:leftArrow": "caret_moveByCharacter",
		"kb:rightArrow": "caret_moveByCharacter",
		"kb:pageUp": "caret_moveByLine",
		"kb:pageDown": "caret_moveByLine",
		"kb:control+leftArrow": "caret_moveByWord",
		"kb:control+rightArrow": "caret_moveByWord",
		"kb:control+upArrow": "caret_previousParagraph",
		"kb:control+downArrow": "caret_nextParagraph",
		"kb:alt+upArrow": "caret_previousSentence",
		"kb:alt+downArrow": "caret_nextSentence",
		"kb:home": "caret_moveByCharacter",
		"kb:end": "caret_moveByCharacter",
		"kb:control+home": "caret_moveByLine",
		"kb:control+end": "caret_moveByLine",
		"kb:delete": "caret_deleteCharacter",
		"kb:shift+delete": "caret_deleteCharacter",
		"kb:numpadDelete": "caret_deleteCharacter",
		"kb:shift+numpadDelete": "caret_deleteCharacter",
		"kb:control+delete": "caret_deleteWord",
		"kb:control+numpadDelete": "caret_deleteWord",
		"kb:backspace": "caret_backspaceCharacter",
		"kb:shift+backspace": "caret_backspaceCharacter",
		"kb:control+backspace": "caret_backspaceWord",
	}

	def _hasCaretMoved(self, bookmark, retryInterval=0.01, timeout=None, origWord=None):
		return (True, None)

	def _caretScriptPostMovedHelper(self, speakUnit, gesture, info=None):
		pass

	def _caretMovementScriptHelper(self, gesture, unit):
		try:
			gesture.send()
		except Exception:
			pass

	def initAutoSelectDetection(self):
		pass

	def detectPossibleSelectionChange(self):
		pass


class EditableTextWithAutoSelectDetection(EditableText):
	pass


class EditableTextWithoutAutoSelectDetection(EditableText):
	pass
