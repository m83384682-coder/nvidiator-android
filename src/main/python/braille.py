# Nvidiator Android: NVDA's braille module for add-ons. Nvidiator has no braille display support,
# so braille.handler takes messages and does nothing with them; add-ons that also show their
# text in braille keep working with speech.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import extensionPoints

filter_displaySize = extensionPoints.Filter()
filter_displayDimensions = extensionPoints.Filter()
displaySizeChanged = extensionPoints.Action()
displayChanged = extensionPoints.Action()
pre_writeCells = extensionPoints.Action()
decide_enabled = extensionPoints.Decider()

roleLabels = {}
positiveStateLabels = {}
negativeStateLabels = {}
landmarkLabels = {}


class BrailleDisplayDriver:
	name = "noBraille"
	description = _("No braille")
	numCells = 0

	@classmethod
	def check(cls):
		return cls.name == "noBraille"

	def display(self, cells):
		pass

	def terminate(self):
		pass


class Region:
	def __init__(self):
		self.rawText = ""
		self.brailleCells = []

	def update(self):
		pass


class TextRegion(Region):
	def __init__(self, text):
		super().__init__()
		self.rawText = text


class NVDAObjectRegion(Region):
	def __init__(self, obj, appendText=""):
		super().__init__()
		self.obj = obj


class ReviewNVDAObjectRegion(NVDAObjectRegion):
	pass


class TextInfoRegion(Region):
	def __init__(self, obj):
		super().__init__()
		self.obj = obj


class CursorManagerRegion(TextInfoRegion):
	pass


class ReviewTextInfoRegion(TextInfoRegion):
	pass


class BrailleBuffer:
	def __init__(self, handler=None):
		self.regions = []

	def update(self):
		pass


class BrailleHandler:
	display = BrailleDisplayDriver()
	displaySize = 0
	enabled = False

	def __init__(self):
		self.mainBuffer = BrailleBuffer()
		self.messageBuffer = BrailleBuffer()
		self.buffer = self.mainBuffer
		self.tether = "focus"

	def message(self, text):
		pass

	def handleGainFocus(self, obj, shouldAutoTether=True):
		pass

	def handleCaretMove(self, obj, shouldAutoTether=True):
		pass

	def handleUpdate(self, obj):
		pass

	def handleReviewMove(self, shouldAutoTether=True):
		pass

	def handlePendingCaretUpdate(self):
		pass

	def setTether(self, tether, auto=False):
		self.tether = tether

	def getTether(self):
		return self.tether

	def setDisplayByName(self, name, isFallback=False, detected=None):
		return name == "noBraille"

	def terminate(self):
		pass


#: NVDA's braille handler.
handler = BrailleHandler()


def getDisplayList(excludeNegativeChecks=True):
	return [("noBraille", _("No braille"))]


def initialize():
	pass


def terminate():
	pass
