# Nvidiator Android: NVDAObjects.window for add-ons that import it. Its Windows-only submodules
# (winword, excel, edit, scintilla, ...) are placeholders, so "from NVDAObjects.window import winword"
# works and nothing is ever an instance of their classes.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from . import Window  # noqa: F401


def __getattr__(name):
	"""Other names from NVDA's Windows module are placeholders that do nothing on Android."""
	if name.startswith("__"):
		raise AttributeError(name)
	from nvidiator import winStubs

	return winStubs.placeholder(name)

# Windows-only submodules (winword, scintilla, excel, ...) are found as placeholders.
__path__ = []
