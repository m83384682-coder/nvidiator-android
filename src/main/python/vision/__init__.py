# Nvidiator Android: NVDA's vision framework, for add-ons that import it. Android draws its own
# focus highlight and has no screen curtain or magnifier for NVDA to drive, so the handler takes
# NVDA's calls and does nothing with them.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from . import constants, providerBase, visionHandlerExtensionPoints  # noqa: F401


class VisionHandler:
	def __init__(self):
		self.providers = {}
		self.extensionPoints = visionHandlerExtensionPoints.EventExtensionPoints()

	def getProviderList(self, *args, **kwargs):
		return []

	def getProviderInfo(self, providerId):
		return None

	def getProviderInstance(self, providerInfo):
		return None

	def getActiveProviderInfos(self):
		return []

	def getActiveProviderInstances(self):
		return []

	def initializeProvider(self, *args, **kwargs):
		return False

	def terminateProvider(self, *args, **kwargs):
		return True

	def terminate(self):
		pass

	def __getattr__(self, name):
		# handleGainFocus, handleCaretMove, handleReviewMove, handleMouseMove, handleForeground,
		# handleConfigProfileSwitch and the rest: nothing to draw on Android.
		if name.startswith("handle"):
			return lambda *args, **kwargs: None
		raise AttributeError(name)


handler = VisionHandler()


def initialize():
	pass


def terminate():
	pass


def _isDebug():
	return False
