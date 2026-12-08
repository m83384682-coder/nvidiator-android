# Nvidiator Android: NVDA's cursorManager for add-ons to subclass. Not used by Nvidiator itself.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import baseObject


class CursorManager(baseObject.ScriptableObject):
	# NVDA's gestures, for add-ons that read or change them (wordNav).
	__gestures = {
		"kb:pageUp": "moveByPage_back",
		"kb:pageDown": "moveByPage_forward",
		"kb:upArrow": "moveByLine_back",
		"kb:downArrow": "moveByLine_forward",
		"kb:leftArrow": "moveByCharacter_back",
		"kb:rightArrow": "moveByCharacter_forward",
		"kb:control+leftArrow": "moveByWord_back",
		"kb:control+rightArrow": "moveByWord_forward",
		"kb:control+upArrow": "moveByParagraph_back",
		"kb:control+downArrow": "moveByParagraph_forward",
		"kb:home": "startOfLine",
		"kb:end": "endOfLine",
		"kb:control+home": "topOfDocument",
		"kb:control+end": "bottomOfDocument",
		"kb:shift+rightArrow": "selectCharacter_forward",
		"kb:shift+leftArrow": "selectCharacter_back",
		"kb:shift+control+rightArrow": "selectWord_forward",
		"kb:shift+control+leftArrow": "selectWord_back",
		"kb:shift+downArrow": "selectLine_forward",
		"kb:shift+upArrow": "selectLine_back",
		"kb:shift+pageDown": "selectPage_forward",
		"kb:shift+pageUp": "selectPage_back",
		"kb:shift+control+downArrow": "selectParagraph_forward",
		"kb:shift+control+upArrow": "selectParagraph_back",
		"kb:shift+end": "selectToEndOfLine",
		"kb:shift+home": "selectToBeginningOfLine",
		"kb:shift+control+end": "selectToBottomOfDocument",
		"kb:shift+control+home": "selectToTopOfDocument",
		"kb:control+a": "selectAll",
		"kb:control+c": "copyToClipboard",
		"kb:NVDA+Control+f": "find",
		"kb:alt+upArrow": "moveBySentence_back",
		"kb:alt+downArrow": "moveBySentence_forward",
	}

	def __init__(self, *args, **kwargs):
		super().__init__()

	def _get_selection(self):
		return getattr(self, "_selection", None)

	def _set_selection(self, info, reason=None):
		self._selection = info

	def _caretMovementScriptHelper(self, gesture, unit, direction=None, posConstant=None, posUnit=None,
			posUnitEnd=False, extraDetail=False, handleSymbols=False):
		pass

	def _selectionMovementScriptHelper(self, unit=None, direction=None, toPosition=None):
		pass


class ReviewCursorManager(CursorManager):
	pass
