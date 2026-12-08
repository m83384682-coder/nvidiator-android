# Nvidiator Android: wx.stc (Scintilla) for add-ons with a code or text editor. On Android it is a
# multiline text box (an accessible EditText); styling, margins and markers are accepted and ignored.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from ._text import TextCtrl
from . import PyEventBinder, CommandEvent, NewEventType

STC_STYLE_DEFAULT = 32
STC_STYLE_LINENUMBER = 33
STC_MARGIN_NUMBER = 1
STC_MARGIN_SYMBOL = 0
STC_WRAP_NONE = 0
STC_WRAP_WORD = 1
STC_EOL_CRLF = 0
STC_EOL_CR = 1
STC_EOL_LF = 2
STC_LEX_NULL = 1
STC_LEX_PYTHON = 2
STC_FIND_MATCHCASE = 4
STC_FIND_WHOLEWORD = 2
STC_FIND_REGEXP = 0x00200000
STC_INDIC_SQUIGGLE = 1
STC_CMD_UNDO = 2176
STC_CMD_REDO = 2011

wxEVT_STC_CHANGE = NewEventType()
wxEVT_STC_MODIFIED = NewEventType()
wxEVT_STC_UPDATEUI = NewEventType()
wxEVT_STC_CHARADDED = NewEventType()
wxEVT_STC_SAVEPOINTREACHED = NewEventType()
wxEVT_STC_SAVEPOINTLEFT = NewEventType()
EVT_STC_CHANGE = PyEventBinder(wxEVT_STC_CHANGE, 1)
EVT_STC_MODIFIED = PyEventBinder(wxEVT_STC_MODIFIED, 1)
EVT_STC_UPDATEUI = PyEventBinder(wxEVT_STC_UPDATEUI, 1)
EVT_STC_CHARADDED = PyEventBinder(wxEVT_STC_CHARADDED, 1)
EVT_STC_SAVEPOINTREACHED = PyEventBinder(wxEVT_STC_SAVEPOINTREACHED, 1)
EVT_STC_SAVEPOINTLEFT = PyEventBinder(wxEVT_STC_SAVEPOINTLEFT, 1)


class StyledTextEvent(CommandEvent):
	def GetPosition(self):
		return getattr(self, "_pos", 0)

	def GetKey(self):
		return getattr(self, "_key", 0)


class StyledTextCtrl(TextCtrl):
	def __init__(self, parent=None, id=-1, pos=None, size=None, style=0, name="", *a, **k):
		super().__init__(parent, id, "", style=style | 0x0020)  # wx.TE_MULTILINE
		self._readOnly = False
		self._undo = []
		self._redo = []
		self._savedText = ""

	# --- text, as Scintilla names it
	def SetText(self, t):
		self.SetValue(t)

	def GetText(self):
		return self.GetValue()

	def AddText(self, t):
		p = self.GetInsertionPoint()
		self.Replace(p, p, t)
		self.SetInsertionPoint(p + len(t))

	def InsertText(self, pos, t):
		self.Replace(pos, pos, t)

	def ClearAll(self):
		self.Clear()

	def GetTextLength(self):
		return len(self.GetValue())

	GetLength = GetTextLength

	def GetTextRange(self, a, b):
		return self.GetRange(a, b)

	def GetCurrentPos(self):
		return self.GetInsertionPoint()

	def SetCurrentPos(self, p):
		self.SetInsertionPoint(p)

	GotoPos = SetCurrentPos

	def GetAnchor(self):
		return self.GetSelection()[0]

	def SetAnchor(self, p):
		self.SetSelection(p, self.GetInsertionPoint())

	def GetSelectionStart(self):
		return self.GetSelection()[0]

	def GetSelectionEnd(self):
		return self.GetSelection()[1]

	def GetSelectedText(self):
		return self.GetStringSelection()

	def ReplaceSelection(self, t):
		a, b = self.GetSelection()
		self.Replace(a, b, t)

	def GetLineCount(self):
		return self.GetNumberOfLines()

	def GetLine(self, n):
		lines = self.GetValue().split("\n")
		return lines[n] + ("\n" if n < len(lines) - 1 else "") if 0 <= n < len(lines) else ""

	def LineFromPosition(self, pos):
		return self.GetValue()[:pos].count("\n")

	def PositionFromLine(self, line):
		lines = self.GetValue().split("\n")
		return sum(len(x) + 1 for x in lines[:line])

	def GetLineEndPosition(self, line):
		return self.PositionFromLine(line) + len(self.GetLine(line).rstrip("\n"))

	def GetCurrentLine(self):
		return self.LineFromPosition(self.GetInsertionPoint())

	def GotoLine(self, line):
		self.SetInsertionPoint(self.PositionFromLine(line))

	def GetColumn(self, pos):
		return pos - self.PositionFromLine(self.LineFromPosition(pos))

	def GetCurLine(self):
		line = self.GetCurrentLine()
		return self.GetLine(line), self.GetColumn(self.GetInsertionPoint())

	# --- read-only, undo and save points
	def SetReadOnly(self, ro):
		self._readOnly = bool(ro)
		self.SetEditable(not ro)

	def GetReadOnly(self):
		return self._readOnly

	def CanUndo(self):
		return False

	def CanRedo(self):
		return False

	def Undo(self):
		pass

	def Redo(self):
		pass

	def EmptyUndoBuffer(self):
		pass

	def SetSavePoint(self):
		self._savedText = self.GetValue()

	def GetModify(self):
		return self.GetValue() != self._savedText

	def Copy(self):
		import api

		api.copyToClip(self.GetStringSelection())

	def Paste(self):
		import api

		self.ReplaceSelection(api.getClipData() or "")

	def Cut(self):
		self.Copy()
		self.ReplaceSelection("")

	def FindText(self, minPos, maxPos, text, flags=0):
		v = self.GetValue()
		if flags & STC_FIND_MATCHCASE:
			i = v.find(text, minPos, maxPos)
		else:
			i = v.lower().find(text.lower(), minPos, maxPos)
		return i

	def SearchAnchor(self):
		pass

	def SearchNext(self, flags, text):
		return self.FindText(self.GetInsertionPoint(), len(self.GetValue()), text, flags)

	def EnsureCaretVisible(self):
		pass

	def __getattr__(self, name):
		# Styling, lexers, margins, markers, indicators, folding, colours, zoom, tabs, wrapping and the
		# rest of Scintilla's look: accepted and ignored on Android.
		if name[:3] in ("Set", "Sty", "Mar", "Ind", "Cmd", "Use", "Aut", "Bra", "Cal", "Use", "Fol", "Ann", "Zoo", "Col") or name.startswith(("Start", "Clear", "Begin", "End", "Register")):
			return lambda *a, **k: None
		if name.startswith(("Get", "Is", "Can")):
			return lambda *a, **k: 0
		raise AttributeError(name)
