# Nvidiator Android: wx.html stand-in. An HtmlWindow is drawn as its text without tags.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import html as _html
import re

import wx

from ._controls import StaticText

HW_SCROLLBAR_AUTO = HW_DEFAULT_STYLE = HW_SCROLLBAR_NEVER = HW_NO_SELECTION = 0
EVT_HTML_LINK_CLICKED = wx.EVT_HTML_LINK_CLICKED


def _text(markup):
	t = re.sub(r"(?is)<(script|style).*?</\1>", "", str(markup))
	t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</div>|</tr>", "\n", t)
	return _html.unescape(re.sub(r"<[^>]+>", "", t)).strip()


class HtmlWindow(StaticText):
	def SetPage(self, markup):
		self.SetLabel(_text(markup))
		return True

	def AppendToPage(self, markup):
		self.SetLabel(self._label + _text(markup))
		return True

	LoadPage = LoadFile = lambda self, *a: False
	SetBorders = SetFonts = SetStandardFonts = SetRelatedFrame = SetRelatedStatusBar = lambda self, *a: None

	def ToText(self):
		return self._label

	GetPageText = ToText


class HtmlLinkInfo:
	def __init__(self, href="", target=""):
		self._h = href

	def GetHref(self):
		return self._h


HtmlLinkEvent = wx.Event
