# Nvidiator Android: NVDA's brailleInput for add-ons. Nvidiator has no braille keyboard input yet;
# brailleInput.handler takes calls and does nothing.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import extensionPoints

decide_brailleInput = extensionPoints.Decider()


class BrailleInputGesture:
	dots = 0
	space = False


class BrailleInputHandler:
	table = None
	currentModifiers = set()
	bufferBraille = []
	bufferText = ""

	def input(self, dots):
		pass

	def sendChars(self, chars):
		from nvidiator import androidApi

		try:
			androidApi._svc().pyTypeText(str(chars))
		except Exception:
			pass

	def enter(self):
		pass

	def translate(self):
		pass

	def flushBuffer(self):
		pass

	def handleCaretMove(self, obj):
		pass

	def handleGainFocus(self, obj):
		pass


handler = BrailleInputHandler()


def initialize():
	pass


def terminate():
	pass
