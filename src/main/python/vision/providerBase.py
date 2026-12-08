# Nvidiator Android: vision.providerBase, so vision provider add-ons load (Android never starts them).
import driverHandler  # noqa: F401
from autoSettingsUtils.autoSettings import AutoSettings


class VisionEnhancementProviderSettings(AutoSettings):
	@classmethod
	def getId(cls):
		return ""

	@classmethod
	def getDisplayName(cls):
		return ""

	def _get_supportedSettings(self):
		return []


class VisionEnhancementProvider:
	@classmethod
	def getSettings(cls):
		return None

	@classmethod
	def canStart(cls):
		return False

	@classmethod
	def getSettingsPanelClass(cls):
		return None

	@classmethod
	def enableInConfig(cls, enable):
		pass

	@classmethod
	def isEnabledInConfig(cls):
		return False

	def registerEventExtensionPoints(self, extensionPoints):
		pass

	def terminate(self):
		pass
