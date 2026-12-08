# Nvidiator Android: vision.visionHandlerExtensionPoints, as in NVDA.
from extensionPoints import Action


class EventExtensionPoints:
	def __init__(self):
		self.post_objectUpdate = Action()
		self.post_focusChange = Action()
		self.post_foregroundChange = Action()
		self.post_caretMove = Action()
		self.post_browseModeMove = Action()
		self.post_reviewMove = Action()
		self.post_mouseMove = Action()
		self.post_coreCycle = Action()
