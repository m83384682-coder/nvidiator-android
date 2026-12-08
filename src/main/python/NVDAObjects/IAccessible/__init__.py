# Nvidiator Android: NVDAObjects.IAccessible for add-ons that import it. Android has no IAccessible
# objects, so nothing is ever an instance of these classes; submodules (chromium, ia2TextMozilla,
# adobeAcrobat, ...) are placeholders.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from NVDAObjects import Window


class IAccessible(Window):
	pass


class WindowRoot(IAccessible):
	pass


class IA2TextTextInfo:
	pass


def getNVDAObjectFromEvent(hwnd, objectID, childID):
	return None


def getNVDAObjectFromPoint(x, y):
	return None


def __getattr__(name):
	"""Other names from NVDA's Windows module are placeholders that do nothing on Android."""
	if name.startswith("__"):
		raise AttributeError(name)
	from nvidiator import winStubs

	return winStubs.placeholder(name)
