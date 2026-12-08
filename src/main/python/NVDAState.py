# Nvidiator Android: NVDA's NVDAState module: where things are kept, and the running state.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import enum
import os
import time


def _appDir():
	return os.environ.get("NVIDIATOR_APPDIR", os.path.dirname(os.path.abspath(__file__)))


class _WritePaths:
	"""Where Nvidiator and add-ons write: the app's own storage."""

	@property
	def configDir(self):
		return os.path.join(os.environ.get("HOME", "/tmp"), "nvidiator-config")

	@property
	def addonsDir(self):
		return os.path.join(self.configDir, "addons")

	@property
	def addonStoreDir(self):
		return os.path.join(self.configDir, "addonStore")

	@property
	def profilesDir(self):
		return os.path.join(self.configDir, "profiles")

	@property
	def scratchpadDir(self):
		return os.path.join(self.configDir, "scratchpad")

	@property
	def speechDictsDir(self):
		return os.path.join(self.configDir, "speechDicts")

	@property
	def voiceDictsDir(self):
		return os.path.join(self.speechDictsDir, "voiceDicts.v1")

	@property
	def nvdaConfigFile(self):
		return os.path.join(self.configDir, "nvda.json")

	@property
	def gesturesConfigFile(self):
		return os.path.join(self.configDir, "gestures.ini")

	@property
	def profileTriggersFile(self):
		return os.path.join(self.configDir, "profileTriggers.ini")

	def getSymbolsConfigFile(self, locale: str) -> str:
		return os.path.join(self.configDir, f"symbols-{locale}.dic")


class _ReadPaths:
	"""Where NVDA's bundled data is read from: the app's assets."""

	@property
	def nvdaDir(self):
		return _appDir()

	@property
	def locale(self):
		return os.path.join(_appDir(), "locale")

	localeDir = locale

	@property
	def coreAddonsDir(self):
		return os.path.join(_appDir(), "addons")

	@property
	def cppjiebaDll(self):
		return ""

	@property
	def cppjiebaDictsDir(self):
		return ""

	@property
	def brailleTablesDir(self):
		return os.path.join(_appDir(), "brailleTables")

	@property
	def waves(self):
		return os.path.join(_appDir(), "waves")


WritePaths = _WritePaths()
ReadPaths = _ReadPaths()


class ReturnCode(enum.IntEnum):
	NORMAL = 0
	ERROR = 1
	UNKNOWN = 2
	INSTALLED = 3


_startTime = time.time()


def isRunningAsSource() -> bool:
	return False


def isRunningAsPortable() -> bool:
	return False


def isRunningOnSecureDesktop() -> bool:
	return False


def _allowDeprecatedAPI() -> bool:
	return True


def isRunning() -> bool:
	return True


def isExitPending() -> bool:
	return False


def getStartTime() -> float:
	return _startTime


def shouldWriteToDisk() -> bool:
	# User symbol editing is not ported yet, so nothing is written.
	return False


ADDON_DICTS_PATH = os.path.join(WritePaths.configDir, "speechDicts", "addonDicts")


class _TrackNVDAInitialization:
	"""As in NVDA. Add-ons load after Nvidiator has started, so initialization is complete."""

	_isNVDAInitialized = True

	@staticmethod
	def markInitializationComplete():
		_TrackNVDAInitialization._isNVDAInitialized = True

	@staticmethod
	def isInitializationComplete() -> bool:
		return _TrackNVDAInitialization._isNVDAInitialized
