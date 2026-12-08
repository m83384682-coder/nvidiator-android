# Nvidiator Android: vision.constants, as in NVDA.
from enum import Enum


class Context(str, Enum):
	FOCUS = "focus"
	FOREGROUND = "foreground"
	CARET = "caret"
	BROWSEMODE = "browseMode"
	REVIEW = "review"
	NAVIGATOR = "navigatorObj"
	MOUSE = "mouse"
