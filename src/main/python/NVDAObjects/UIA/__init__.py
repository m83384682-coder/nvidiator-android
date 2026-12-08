# Nvidiator Android: NVDAObjects.UIA for add-ons that import it. Android has no UIA objects, so
# nothing is ever an instance of these classes.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from NVDAObjects import Window


class UIA(Window):
	pass


def __getattr__(name):
	"""Other names from NVDA's Windows module are placeholders that do nothing on Android."""
	if name.startswith("__"):
		raise AttributeError(name)
	from nvidiator import winStubs

	return winStubs.placeholder(name)
