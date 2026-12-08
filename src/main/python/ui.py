# Nvidiator Android: NVDA's ui module for add-ons, speaking through the Android service.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from nvidiator import androidApi as _a  # noqa: F401


def _say(text):
	import speech

	speech.speakMessage(str(text))


def message(text, *args, **kwargs):
	_say(text)


def reviewMessage(text, *args, **kwargs):
	_say(text)


def browseableMessage(message, title=None, *args, **kwargs):
	"""NVDA opens a browseable window; Nvidiator speaks the message instead."""
	_say(message)


def reportTextCopiedToClipboard(text=None):
	"""Says that text was copied, as NVDA 2024.4 and later do."""
	if text is None:
		_say(_("Unable to copy"))
		return
	if len(text) < 1024:
		_say(_("Copied to clipboard: {text}").format(text=text))
	else:
		_say(_("Copied to clipboard"))


def delayedMessage(text, *args, **kwargs):
	import core

	core.callLater(100, _say, text)


def browseableMessage(message, title=None, isHtml=False, closeButton=False, copyButton=False, sanitizeHtmlFunc=None):
	"""NVDA opens a window to read the message in; Nvidiator shows it in a readable dialog."""
	from nvidiator import androidApi

	text = message
	if isHtml:
		import html as _html
		import re as _re

		text = _html.unescape(_re.sub(r"<[^>]+>", " ", message))
		text = _re.sub(r"[ \t]+", " ", text)
	try:
		if androidApi._svc().pyShowText(str(title or ""), str(text)):
			return
	except Exception:
		pass
	_say(text)
