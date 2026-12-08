# Nvidiator Android: NVDA's touchHandler for add-ons. On Android, Nvidiator handles touch
# itself; add-ons see touch gestures as TouchInputGesture with NVDA's identifiers (ts:tap).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import inputCore

availableTouchModes = ["text", "object"]
touchModeLabels = {"text": _("text mode"), "object": _("object mode")}


def touchSupported(debugLog=False) -> bool:
	return True


class TouchInputGesture(inputCore.InputGesture):
	counterNames = ["single", "double", "triple", "quadruple"]

	def __init__(self, preheldTracker=None, tracker=None, mode="object"):
		self.tracker, self.mode = tracker, mode
		super().__init__("ts:tap", "")


class TouchHandler:
	def __init__(self):
		self._curTouchMode = "object"

	def setMode(self, mode):
		self._curTouchMode = mode


handler = TouchHandler()


def setTouchSupport(enable):
	pass


def initialize():
	pass


def terminate():
	pass
