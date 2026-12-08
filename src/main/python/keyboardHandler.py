# Nvidiator Android: NVDA's keyboardHandler for add-ons. Keys from a hardware keyboard reach
# add-ons as KeyboardInputGesture objects with NVDA's identifiers (kb:NVDA+alt+n);
# KeyboardInputGesture.fromName(...).send() types the key into the focused app where Android allows.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import inputCore

#: Modifier keys held right now, as NVDA tracks them (Nvidiator does not track them).
currentModifiers = set()
lastPassThroughKeyDown = None
keyCounter = 0
_ignoreInjection = 0


def passNextKeyThrough():
	pass


def isNVDAModifierKey(vkCode, extended=False) -> bool:
	return False


def getNVDAModifierKeys():
	return []


def injectRawKeyboardInput(isPress, code, isExtended):
	pass


class KeyboardInputGesture(inputCore.InputGesture):
	"""A key press, named as NVDA names it ("control+c")."""

	NORMAL_MODIFIER_KEYS = {}

	def __init__(self, modifiers=(), vkCode=0, scanCode=0, isExtended=False, identifier=None, displayName=""):
		self.modifiers = set(modifiers or ())
		self.vkCode = vkCode
		self.scanCode = scanCode
		self.isExtended = isExtended
		self.mainKeyName = ""
		super().__init__(identifier or "kb:", displayName)

	@classmethod
	def fromName(cls, name):
		g = cls(identifier="kb:" + name.lower(), displayName=name)
		parts = name.lower().split("+")
		g.mainKeyName = parts[-1]
		g.modifiers = set(parts[:-1])
		return g

	@property
	def isModifier(self):
		return False

	@property
	def isCharacter(self):
		return len(self.mainKeyName) == 1 and not self.modifiers

	def send(self):
		"""Sends the key to the focused app: Android allows only some (back, home, recent apps,
		copy, cut, paste, select all and typing a character into a text field)."""
		from nvidiator import androidApi

		name = "+".join(sorted(self.modifiers) + [self.mainKeyName]) if self.mainKeyName else self.identifiers[0][3:]
		try:
			androidApi._svc().pySendKey(name)
		except Exception:
			pass

	def reportExtra(self):
		pass


class KeyboardInputGestureSource:
	pass


def initialize(*a, **k):
	pass


def terminate():
	pass


def internal_keyDownEvent(vkCode, scanCode, extended, injected):
	"""NVDA's low-level key down handler. Add-ons wrap it (Advanced Audio Themes plays typing sounds);
	Nvidiator calls it for keys it learns about (Enter and Backspace in text fields). Returns True:
	the key goes on to the app."""
	return True


def internal_keyUpEvent(vkCode, scanCode, extended, injected):
	return True


def _notifyKey(vkCode):
	"""Called by Nvidiator when it sees Enter (0x0D) or Backspace (0x08) in a text field; goes
	through the module attribute, so an add-on's wrapper runs."""
	import sys

	mod = sys.modules[__name__]
	try:
		mod.internal_keyDownEvent(vkCode, 0, False, False)
		mod.internal_keyUpEvent(vkCode, 0, False, False)
	except Exception:
		pass
