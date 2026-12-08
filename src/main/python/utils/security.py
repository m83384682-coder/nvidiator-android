# Nvidiator Android: NVDA's utils.security for add-ons. Android's lock screen is handled by the
# service itself, so every script is safe to run here and getSafeScripts lists none.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import extensionPoints

post_sessionLockStateChanged = extensionPoints.Action()


def getSafeScripts():
	"""Scripts NVDA allows on the Windows lock screen. Not used on Android."""
	return set()


def isRunningOnSecureDesktop() -> bool:
	return False


def isLockScreenModeActive() -> bool:
	from nvidiator import androidApi

	try:
		return bool(androidApi._svc().pyIsLocked())
	except Exception:
		return False


def isWindowAboveWindowMatchesCond(window, otherWindow, matchCond):
	return False


def isObjectAboveLockScreen(obj) -> bool:
	return False


def _isSecureObjectWhileLockScreenActivated(obj, shouldLog=True) -> bool:
	return False


def objectBelowLockScreenAndWindowsIsLocked(obj, shouldLog=True) -> bool:
	return False


def warnSessionLockStateUnknown():
	pass
