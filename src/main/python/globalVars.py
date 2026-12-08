# Nvidiator Android: stand-in for NVDA's globalVars module.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
# appDir points at the folder the Java side copies NVDA's locale data into
# (symbols.dic, characterDescriptions.dic and nvda.mo for each language), so NVDA's code
# finds it at appDir/locale/<lang>/ exactly as on Windows.
import os

appDir = os.environ.get("NVIDIATOR_APPDIR", os.path.dirname(os.path.abspath(__file__)))


class _AppArgs:
	"""NVDA's command line options. Nvidiator is never started from a command line."""

	secure = False
	disableAddons = False
	launcher = False
	minimal = False
	quit = False
	check_running = False
	logFileName = ""
	logLevel = 0
	configPath = ""
	language = "en"
	noLogging = False
	debugLogging = False
	changeScreenReaderFlag = True
	easeOfAccess = False
	createPortable = False
	createPortableSilent = False
	install = False
	installSilent = False
	servicePipeName = None
	portablePath = None


appArgs = _AppArgs()
unknownAppArgs = []
appPid = 0
startTime = 0
exitCode = 0
focusDifferenceLevel = None
focusAncestors = []
focusObject = None
foregroundObject = None
mouseObject = None
navigatorObject = None
reviewPosition = None
reviewPositionObj = None
lastProgressValue = 0
mouseOldX = None
mouseOldY = None
settingsRing = None
speechDictionaryProcessing = True

desktopObject = None
currentURL = ""
