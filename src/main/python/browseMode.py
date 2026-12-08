# Nvidiator Android: NVDA's browseMode for add-ons. Android apps and web views are read with
# Nvidiator's own single-letter navigation, so these classes exist for add-ons to subclass and
# check against; the elements list is not ported.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import treeInterceptorHandler
import cursorManager

REASON_QUICKNAV = "quickNav"


class BrowseModeTreeInterceptor(treeInterceptorHandler.TreeInterceptor):
	scriptCategory = _("Browse mode")
	disableAutoPassThrough = False
	# NVDA's browse mode gestures, for add-ons that add to them (quick navigation keys). Nvidiator's
	# web navigation is its own touch commands, so these are bindings without scripts here.
	__gestures = {
		"kb:NVDA+f7": "elementsList",
		"kb:enter": "activatePosition",
		"kb:numpadEnter": "activatePosition",
		"kb:space": "activatePosition",
		"kb:NVDA+shift+space": "toggleSingleLetterNav",
		"kb:escape": "disablePassThrough",
		"kb:control+enter": "passThrough",
		"kb:shift+enter": "passThrough",
		"kb:alt+upArrow": "collapseOrExpandControl",
		"kb:alt+downArrow": "collapseOrExpandControl",
		"kb:tab": "tab",
		"kb:shift+tab": "shiftTab",
		"kb:control+alt+downArrow": "nextColumn",
	}

	@classmethod
	def addQuickNav(cls, itemType, key, nextDoc, nextError, prevDoc, prevError, readUnit=None):
		pass

	def _quickNavScript(self, gesture, itemType, direction, errorMessage, readUnit):
		pass

	def shouldPassThrough(self, obj, reason=None):
		return False

	def event_gainFocus(self, obj, nextHandler):
		nextHandler()

	def event_treeInterceptor_gainFocus(self):
		pass

	def getAlternativeScript(self, gesture, script):
		return script


class BrowseModeDocumentTreeInterceptor(cursorManager.CursorManager, BrowseModeTreeInterceptor,
		treeInterceptorHandler.DocumentTreeInterceptor):
	def event_gainFocus(self, obj, nextHandler):
		nextHandler()

	def event_treeInterceptor_gainFocus(self):
		pass

	def getAlternativeScript(self, gesture, script):
		return script


class ElementsListDialog:
	ELEMENT_TYPES = ()

	def __init__(self, document=None):
		self.document = document


class TextInfoQuickNavItem:
	def __init__(self, itemType, document, textInfo):
		self.itemType, self.document, self.textInfo = itemType, document, textInfo


def mergeQuickNavItemIterators(iterators, direction="next"):
	for it in iterators:
		yield from it
