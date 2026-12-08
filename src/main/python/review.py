# Nvidiator Android: NVDA's review module for add-ons. Android has one review mode: the object
# under the navigator (the item the swipes are on).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import api


def _getObjectPosition(obj):
	return obj.makeTextInfo("all"), obj


modes = [("object", _("Object review"), _getObjectPosition)]
_currentMode = 0


def getCurrentMode():
	return modes[_currentMode][0]


def setCurrentMode(mode, updateReviewPosition=True) -> bool:
	return mode == "object"


def nextMode(prev=False, startMode=None):
	return modes[0][1]


def getPositionForCurrentMode(obj):
	return _getObjectPosition(obj)


def handleCaretMove(pos):
	pass
