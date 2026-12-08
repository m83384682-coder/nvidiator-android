# Nvidiator Android: a wxPython compatibility layer for NVDA add-ons.
# NVDA's interface is built with wxPython, which only runs on desktop systems. Many add-ons import wx
# for timers (wx.CallAfter, wx.CallLater, wx.Timer), constants, dialogs and settings panels. This
# module gives them the same names: timers run on a Python "main" thread, and windows are kept as a
# tree of plain Python objects. When an add-on shows a dialog (Show / ShowModal), a message box or a
# settings panel, the tree is sent to the Android side, which draws it with Android controls
# (text, check boxes, lists, edit boxes, number fields, sliders, buttons). Changes and button presses
# come back here, the add-on's own event handlers run, and the screen is updated.
# This is not wxPython: drawing, mouse events, custom painting and native handles do nothing.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import itertools
import queue as _queue
import sys as _sys
import threading as _threading
import time as _time

from logHandler import log as _log

VERSION = (4, 2, 1, "")
VERSION_STRING = "4.2.1"
__version__ = VERSION_STRING
PlatformInfo = ("__WXANDROID__", "nvidiator")
Platform = "__WXANDROID__"


def version():
	return "4.2.1 nvidiator-android (compatibility layer)"


# --- constants ---------------------------------------------------------------------------------
# Values follow wxWidgets 3.2 where add-ons may compare them; the rest only need to be distinct ints.
_CONSTANTS = dict(
	ID_ANY=-1, ID_NONE=-3, ID_SEPARATOR=-2, ID_LOWEST=4999, ID_OPEN=5000, ID_CLOSE=5001, ID_NEW=5002,
	ID_SAVE=5003, ID_SAVEAS=5004, ID_EXIT=5006, ID_UNDO=5007, ID_REDO=5008, ID_HELP=5009, ID_PRINT=5010,
	ID_PREFERENCES=5022, ID_CUT=5031, ID_COPY=5032, ID_PASTE=5033, ID_CLEAR=5034, ID_FIND=5035,
	ID_DELETE=5037, ID_SELECTALL=5039, ID_ABOUT=5014, ID_OK=5100, ID_CANCEL=5101, ID_APPLY=5102,
	ID_YES=5103, ID_NO=5104, ID_STATIC=5105, ID_FORWARD=5106, ID_BACKWARD=5107, ID_DEFAULT=5108,
	ID_MORE=5109, ID_SETUP=5110, ID_RESET=5111, ID_CONTEXT_HELP=5112, ID_YESTOALL=5113,
	ID_NOTOALL=5114, ID_ABORT=5115, ID_RETRY=5116, ID_IGNORE=5117, ID_ADD=5118, ID_REMOVE=5119,
	ID_UP=5120, ID_DOWN=5121, ID_HOME=5122, ID_REFRESH=5123, ID_STOP=5124, ID_INDEX=5125,
	ID_EDIT=5030, ID_HIGHEST=5999,
	YES=0x2, OK=0x4, NO=0x8, YES_NO=0xA, CANCEL=0x10, APPLY=0x20, CLOSE=0x40, OK_DEFAULT=0x0,
	YES_DEFAULT=0x0, NO_DEFAULT=0x80, CANCEL_DEFAULT=0x80000000, HELP=0x1000,
	ICON_EXCLAMATION=0x100, ICON_HAND=0x200, ICON_ERROR=0x200, ICON_STOP=0x200, ICON_WARNING=0x100,
	ICON_QUESTION=0x400, ICON_INFORMATION=0x800, ICON_ASTERISK=0x800, ICON_NONE=0x40000, ICON_AUTH_NEEDED=0x80000,
	CENTRE=0x1, CENTER=0x1, STAY_ON_TOP=0x8000,
	HORIZONTAL=0x4, VERTICAL=0x8, BOTH=0xC,
	LEFT=0x10, RIGHT=0x20, UP=0x40, DOWN=0x80, TOP=0x40, BOTTOM=0x80, NORTH=0x40, SOUTH=0x80,
	WEST=0x10, EAST=0x20, ALL=0xF0,
	EXPAND=0x2000, GROW=0x2000, SHAPED=0x4000, FIXED_MINSIZE=0x8000, RESERVE_SPACE_EVEN_IF_HIDDEN=0x2,
	ALIGN_NOT=0, ALIGN_LEFT=0, ALIGN_TOP=0, ALIGN_CENTER_HORIZONTAL=0x100, ALIGN_CENTRE_HORIZONTAL=0x100,
	ALIGN_RIGHT=0x200, ALIGN_BOTTOM=0x400, ALIGN_CENTER_VERTICAL=0x800, ALIGN_CENTRE_VERTICAL=0x800,
	ALIGN_CENTER=0x900, ALIGN_CENTRE=0x900, ALIGN_MASK=0xF00,
	DEFAULT_DIALOG_STYLE=0x20000000 | 0x800 | 0x1000, DEFAULT_FRAME_STYLE=0x20400E40, RESIZE_BORDER=0x40,
	CAPTION=0x20000000, SYSTEM_MENU=0x800, CLOSE_BOX=0x1000, MAXIMIZE_BOX=0x200, MINIMIZE_BOX=0x400,
	TAB_TRAVERSAL=0x80000, WANTS_CHARS=0x40000, BORDER_NONE=0x200000, BORDER_SIMPLE=0x2000000,
	BORDER_SUNKEN=0x8000000, BORDER_THEME=0x10000000, NO_BORDER=0x200000, CLIP_CHILDREN=0x400000,
	FRAME_NO_TASKBAR=0x2, FRAME_TOOL_WINDOW=0x4, FRAME_FLOAT_ON_PARENT=0x8, DIALOG_NO_PARENT=0x20,
	TE_MULTILINE=0x20, TE_PROCESS_TAB=0x40, TE_PROCESS_ENTER=0x400, TE_PASSWORD=0x800, TE_READONLY=0x10,
	TE_RICH=0x80, TE_RICH2=0x8000, TE_AUTO_URL=0x1000, TE_NOHIDESEL=0x2000, TE_DONTWRAP=0x40000000,
	TE_LEFT=0, TE_CENTER=0x100, TE_CENTRE=0x100, TE_RIGHT=0x200, HSCROLL=0x40000000, VSCROLL=-0x80000000,
	CB_READONLY=0x10, CB_SORT=0x8, CB_DROPDOWN=0x20, CB_SIMPLE=0x4, LB_SINGLE=0, LB_MULTIPLE=0x40,
	LB_EXTENDED=0x80, LB_SORT=0x10, LB_NEEDED_SB=0, LB_HSCROLL=0x40000000,
	CHK_2STATE=0, CHK_3STATE=0x1000, CHK_ALLOW_3RD_STATE_FOR_USER=0x2000,
	CHK_UNCHECKED=0, CHK_CHECKED=1, CHK_UNDETERMINED=2,
	RA_SPECIFY_COLS=0x4, RA_SPECIFY_ROWS=0x8, RB_GROUP=0x4, RB_SINGLE=0x8,
	SL_HORIZONTAL=0x4, SL_VERTICAL=0x8, SL_LABELS=0x20, SL_AUTOTICKS=0x10, SL_MIN_MAX_LABELS=0x2000,
	SL_VALUE_LABEL=0x1000, SL_INVERSE=0x1000000, SP_ARROW_KEYS=0x4000, SP_WRAP=0x8000,
	GA_HORIZONTAL=0x4, GA_VERTICAL=0x8, GA_SMOOTH=0x20,
	BU_LEFT=0x40, BU_RIGHT=0x100, BU_TOP=0x80, BU_BOTTOM=0x200, BU_EXACTFIT=0x1, BU_NOTEXT=0x2,
	ST_NO_AUTORESIZE=0x1, ST_ELLIPSIZE_END=0x10, LI_HORIZONTAL=0x4, LI_VERTICAL=0x8,
	LC_LIST=0x10, LC_REPORT=0x20, LC_VIRTUAL=0x200, LC_ICON=0x4, LC_SMALL_ICON=0x8, LC_SINGLE_SEL=0x4000,
	LC_HRULES=0x800, LC_VRULES=0x1000, LC_NO_HEADER=0x2000, LC_EDIT_LABELS=0x80, LC_SORT_ASCENDING=0x8000,
	LIST_FORMAT_LEFT=0, LIST_FORMAT_RIGHT=1, LIST_FORMAT_CENTRE=2, LIST_FORMAT_CENTER=2,
	LIST_AUTOSIZE=-1, LIST_AUTOSIZE_USEHEADER=-2, LIST_NEXT_ALL=0, LIST_NEXT_ABOVE=1, LIST_NEXT_BELOW=2,
	LIST_STATE_SELECTED=0x4, LIST_STATE_FOCUSED=0x2, LIST_MASK_TEXT=0x1, LIST_MASK_STATE=0x8,
	TR_DEFAULT_STYLE=0x8, TR_HAS_BUTTONS=0x1, TR_HIDE_ROOT=0x800, TR_SINGLE=0, TR_MULTIPLE=0x20,
	NB_TOP=0, NB_LEFT=0x10, BK_DEFAULT=0,
	FD_OPEN=0x1, FD_SAVE=0x2, FD_OVERWRITE_PROMPT=0x4, FD_FILE_MUST_EXIST=0x10, FD_MULTIPLE=0x20,
	FD_CHANGE_DIR=0x80, FD_PREVIEW=0x100, FD_SHOW_HIDDEN=0x200, FD_NO_FOLLOW=0x400,
	FD_DEFAULT_STYLE=0x1, DD_MULTIPLE=0x400, DD_SHOW_HIDDEN=0x800, DD_CHANGE_DIR=0x100, DD_DEFAULT_STYLE=0x20000000, DD_DIR_MUST_EXIST=0x200,
	DD_NEW_DIR_BUTTON=0, CHOICEDLG_STYLE=0x20000000 | 0x14,
	PD_APP_MODAL=0x2, PD_AUTO_HIDE=0x4, PD_CAN_ABORT=0x1, PD_ELAPSED_TIME=0x8, PD_ESTIMATED_TIME=0x10,
	PD_REMAINING_TIME=0x40, PD_SMOOTH=0x20, PD_CAN_SKIP=0x80,
	ITEM_SEPARATOR=-1, ITEM_NORMAL=0, ITEM_CHECK=1, ITEM_RADIO=2, ITEM_DROPDOWN=3,
	NOT_FOUND=-1, DefaultCoord=-1, SIZE_AUTO=3, SIZE_USE_EXISTING=0,
	FONTFAMILY_DEFAULT=70, FONTFAMILY_TELETYPE=76, FONTFAMILY_SWISS=74, FONTSTYLE_NORMAL=90,
	FONTSTYLE_ITALIC=93, FONTWEIGHT_NORMAL=90, FONTWEIGHT_BOLD=92, FONTWEIGHT_LIGHT=91,
	DEFAULT=70, NORMAL=90, BOLD=92, ITALIC=93, MODERN=75, SWISS=74, TELETYPE=76,
	CURSOR_DEFAULT=0, CURSOR_ARROW=1, CURSOR_WAIT=24, CURSOR_HAND=8,
	ACCEL_NORMAL=0, ACCEL_ALT=1, ACCEL_CTRL=2, ACCEL_SHIFT=4, ACCEL_CMD=2,
	MOD_NONE=0, MOD_ALT=1, MOD_CONTROL=2, MOD_SHIFT=4, MOD_WIN=8, MOD_CMD=2,
	TIMER_CONTINUOUS=False, TIMER_ONE_SHOT=True,
	BITMAP_TYPE_ANY=50, BITMAP_TYPE_PNG=15, BITMAP_TYPE_ICO=3, BITMAP_TYPE_BMP=1,
	SHOW_EFFECT_NONE=0, LAYOUT_HORIZONTAL=0, LAYOUT_VERTICAL=1,
	SYS_COLOUR_WINDOW=5, SYS_COLOUR_WINDOWTEXT=8, SYS_COLOUR_BTNFACE=15, SYS_COLOUR_GRAYTEXT=17,
	SYS_DEFAULT_GUI_FONT=17, SYS_SCREEN_X=1, SYS_SCREEN_Y=2,
	KEY_DOWN=0, KEY_UP=1, NavigationKeyEvent_IsForward=1, NavigationKeyEvent_IsBackward=0,
	LANGUAGE_DEFAULT=1, LANGUAGE_ENGLISH=58, LANGUAGE_UNKNOWN=-1,
	EXEC_ASYNC=0, EXEC_SYNC=1, OPEN=1, SAVE=2, OVERWRITE_PROMPT=4, FILE_MUST_EXIST=16, MULTIPLE=32,
)
_CONSTANTS.update({"WXK_" + k: v for k, v in dict(
	BACK=8, TAB=9, RETURN=13, ESCAPE=27, SPACE=32, DELETE=127, START=300, LBUTTON=301, RBUTTON=302,
	CANCEL=303, MBUTTON=304, CLEAR=305, SHIFT=306, ALT=307, CONTROL=308, MENU=309, PAUSE=310,
	CAPITAL=311, END=312, HOME=313, LEFT=314, UP=315, RIGHT=316, DOWN=317, SELECT=318, PRINT=319,
	EXECUTE=320, SNAPSHOT=321, INSERT=322, HELP=323, NUMPAD0=324, MULTIPLY=334, ADD=335, SEPARATOR=336,
	SUBTRACT=337, DECIMAL=338, DIVIDE=339, F1=340, F2=341, F3=342, F4=343, F5=344, F6=345, F7=346,
	F8=347, F9=348, F10=349, F11=350, F12=351, NUMLOCK=364, SCROLL=365, PAGEUP=366, PAGEDOWN=367,
	NUMPAD_ENTER=370, NUMPAD_UP=377, NUMPAD_DOWN=379, WINDOWS_LEFT=393, WINDOWS_RIGHT=394,
	WINDOWS_MENU=395, COMMAND=308, RAW_CONTROL=308,
).items()})
globals().update(_CONSTANTS)

_idCounter = itertools.count(10000)


def NewIdRef(count=1):
	if count == 1:
		return next(_idCounter)
	return [next(_idCounter) for _ in range(count)]


NewId = NewIdRef
WindowIDRef = int


def RegisterId(i):
	pass


def GetTranslation(s, *a):
	return s


def GetStockLabel(i, flags=0):
	return {ID_OK: "OK", ID_CANCEL: "Cancel", ID_YES: "Yes", ID_NO: "No", ID_APPLY: "Apply",
		ID_CLOSE: "Close", ID_HELP: "Help", ID_SAVE: "Save", ID_ADD: "Add", ID_REMOVE: "Remove",
		ID_DELETE: "Delete", ID_EDIT: "Edit", ID_ABOUT: "About", ID_EXIT: "Exit", ID_RESET: "Reset",
		ID_UP: "Up", ID_DOWN: "Down", ID_FIND: "Find", ID_COPY: "Copy", ID_PASTE: "Paste"}.get(i, "")


# --- the main thread: wx.CallAfter, wx.CallLater, wx.Timer ---------------------------------------
_calls = _queue.Queue()
_mainThread = None
_mainLock = _threading.Lock()


def _mainLoop():
	while True:
		fn, a, k = _calls.get()
		if fn is None:
			continue
		try:
			fn(*a, **k)
		except Exception as e:
			_log.error("Error in an add-on's wx callback", exc_info=True)
			_reportCallbackError(fn, e)


def _reportCallbackError(fn, exc):
	try:
		import addonHandler

		addonHandler._reportCallbackFailure(fn, exc)
	except Exception:
		pass


def _ensureMain():
	global _mainThread
	with _mainLock:
		if _mainThread is None or not _mainThread.is_alive():
			_mainThread = _threading.Thread(target=_mainLoop, name="wxMain", daemon=True)
			_mainThread.start()


def CallAfter(callableObj, *args, **kw):
	"""Runs callableObj on the main (wx) thread, after the current work, as in wxPython."""
	_ensureMain()
	_calls.put((callableObj, args, kw))


def IsMainThread():
	return _threading.current_thread() is _mainThread


def _drain(timeout=2.0):
	"""Waits until the main thread has run everything queued so far (used by tests)."""
	done = _threading.Event()
	CallAfter(done.set)
	return done.wait(timeout)


class CallLater:
	"""Calls a function once after a delay in milliseconds, on the main thread, as in wxPython."""

	def __init__(self, millis, callableObj, *args, **kwargs):
		self.millis = millis
		self.callable = callableObj
		self.SetArgs(*args, **kwargs)
		self.result = None
		self.hasRun = False
		self._timer = None
		self._gen = 0
		self.Start()

	def SetArgs(self, *args, **kwargs):
		self.args = args
		self.kwargs = kwargs

	def Start(self, millis=None, *args, **kwargs):
		self.Stop()
		if millis is not None:
			self.millis = millis
		if args or kwargs:
			self.SetArgs(*args, **kwargs)
		self._gen += 1
		gen = self._gen
		self.hasRun = False
		self._timer = _threading.Timer(max(0, self.millis) / 1000.0, lambda: CallAfter(self._fire, gen))
		self._timer.daemon = True
		self._timer.start()
		return self

	Restart = Start

	def _fire(self, gen):
		if gen != self._gen or self._timer is None:
			return
		self._timer = None
		self.hasRun = True
		self.result = self.callable(*self.args, **self.kwargs)

	def Stop(self):
		self._gen += 1
		if self._timer is not None:
			self._timer.cancel()
			self._timer = None

	def IsRunning(self):
		return self._timer is not None

	def GetResult(self):
		return self.result

	def HasRun(self):
		return self.hasRun

	def GetInterval(self):
		return self.millis

	def __bool__(self):
		return True


FutureCall = CallLater


# --- events --------------------------------------------------------------------------------------
class PyEventBinder:
	def __init__(self, name, expectedIDs=0):
		self.name = name
		self.typeId = next(_idCounter)
		self.expectedIDs = expectedIDs

	def Bind(self, target, id1, id2, function):
		target.Bind(self, function, id=id1, id2=id2)

	def __call__(self, *args):
		# Old style: wx.EVT_BUTTON(win, id, func)
		if len(args) >= 2 and callable(args[-1]):
			args[0].Bind(self, args[-1], id=args[1] if len(args) > 2 else ID_ANY)

	def __repr__(self):
		return "<wx.%s>" % self.name


def _binder(name):
	b = PyEventBinder(name)
	globals()[name] = b
	return b


for _n in ("EVT_BUTTON EVT_CHECKBOX EVT_CHOICE EVT_COMBOBOX EVT_TEXT EVT_TEXT_ENTER EVT_SPINCTRL "
		"EVT_SPINCTRLDOUBLE EVT_SPIN EVT_SLIDER EVT_SCROLL EVT_SCROLL_CHANGED EVT_COMMAND_SCROLL EVT_MENU "
		"EVT_CLOSE EVT_RADIOBOX EVT_RADIOBUTTON EVT_LISTBOX EVT_LISTBOX_DCLICK EVT_CHECKLISTBOX "
		"EVT_TOGGLEBUTTON EVT_TIMER EVT_CHAR_HOOK EVT_CHAR EVT_KEY_DOWN EVT_KEY_UP EVT_SHOW "
		"EVT_INIT_DIALOG EVT_ACTIVATE EVT_SET_FOCUS EVT_KILL_FOCUS EVT_SIZE EVT_PAINT EVT_IDLE "
		"EVT_LIST_ITEM_SELECTED EVT_LIST_ITEM_ACTIVATED EVT_LIST_ITEM_DESELECTED EVT_LIST_ITEM_FOCUSED "
		"EVT_LIST_ITEM_CHECKED EVT_LIST_ITEM_UNCHECKED "
		"EVT_LIST_KEY_DOWN EVT_LIST_COL_CLICK EVT_TREE_SEL_CHANGED EVT_TREE_ITEM_ACTIVATED "
		"EVT_NOTEBOOK_PAGE_CHANGED EVT_BOOKCTRL_PAGE_CHANGED EVT_HYPERLINK EVT_CONTEXT_MENU "
		"EVT_WINDOW_DESTROY EVT_LEFT_DOWN EVT_LEFT_UP EVT_LEFT_DCLICK EVT_RIGHT_DOWN EVT_MOTION "
		"EVT_ENTER_WINDOW EVT_LEAVE_WINDOW EVT_MOUSEWHEEL EVT_MENU_RANGE EVT_UPDATE_UI EVT_NAVIGATION_KEY "
		"EVT_SEARCHCTRL_SEARCH_BTN EVT_SEARCHCTRL_CANCEL_BTN EVT_COLLAPSIBLEPANE_CHANGED EVT_END_SESSION "
		"EVT_QUERY_END_SESSION EVT_ICONIZE EVT_MAXIMIZE EVT_MOVE EVT_ERASE_BACKGROUND EVT_DATE_CHANGED "
		"EVT_TIME_CHANGED EVT_DIRPICKER_CHANGED EVT_FILEPICKER_CHANGED EVT_COLOURPICKER_CHANGED "
		"EVT_FONTPICKER_CHANGED EVT_TASKBAR_LEFT_DOWN EVT_TASKBAR_LEFT_DCLICK EVT_HTML_LINK_CLICKED").split():
	_binder(_n)
wxEVT_COMMAND_BUTTON_CLICKED = EVT_BUTTON.typeId
wxEVT_BUTTON = EVT_BUTTON.typeId
wxEVT_CHECKBOX = EVT_CHECKBOX.typeId
wxEVT_TEXT = EVT_TEXT.typeId
wxEVT_CHOICE = EVT_CHOICE.typeId
wxEVT_MENU = EVT_MENU.typeId
wxEVT_CLOSE_WINDOW = EVT_CLOSE.typeId
_binderByType = {b.typeId: b for b in list(globals().values()) if isinstance(b, PyEventBinder)}


def NewEventType():
	return next(_idCounter)


class Event:
	def __init__(self, eventType=None, id=0, obj=None, string="", selection=-1, intValue=0, checked=False, keyCode=0):
		self._type = eventType
		self._id = id
		self._obj = obj
		self._string = string
		self._sel = selection
		self._int = intValue
		self._checked = checked
		self._key = keyCode
		self._skipped = False
		self._vetoed = False
		self.ClientData = None

	def GetEventObject(self):
		return self._obj

	def SetEventObject(self, o):
		self._obj = o

	EventObject = property(GetEventObject, SetEventObject)

	def GetId(self):
		return self._id

	def SetId(self, i):
		self._id = i

	Id = property(GetId, SetId)

	def GetEventType(self):
		return self._type.typeId if isinstance(self._type, PyEventBinder) else self._type

	def GetString(self):
		return self._string

	def SetString(self, s):
		self._string = s

	String = property(GetString, SetString)

	def GetSelection(self):
		return self._sel

	Selection = property(GetSelection)

	def GetInt(self):
		return self._int

	def SetInt(self, i):
		self._int = i

	def GetPosition(self):
		return self._int

	def IsChecked(self):
		return self._checked

	def GetIndex(self):
		return self._sel

	def GetItem(self):
		return self._sel

	def GetText(self):
		return self._string

	def GetKeyCode(self):
		return self._key

	GetUnicodeKey = GetKeyCode
	GetRawKeyCode = GetKeyCode

	def GetModifiers(self):
		return 0

	def HasAnyModifiers(self):
		return False

	def ControlDown(self):
		return False

	ShiftDown = AltDown = CmdDown = MetaDown = RawControlDown = ControlDown

	def IsCommandEvent(self):
		return True

	def Skip(self, skip=True):
		self._skipped = skip

	def GetSkipped(self):
		return self._skipped

	def Veto(self, veto=True):
		self._vetoed = veto

	def GetVeto(self):
		return self._vetoed

	def CanVeto(self):
		return True

	def Allow(self):
		self._vetoed = False

	def IsAllowed(self):
		return not self._vetoed

	def GetURL(self):
		return getattr(self._obj, "_url", "")

	def GetClientData(self):
		return self.ClientData

	def GetDirection(self):
		return True

	def GetActive(self):
		return True

	def StopPropagation(self):
		return 0

	def ResumePropagation(self, level):
		pass

	def Clone(self):
		return self


CommandEvent = PyCommandEvent = PyEvent = KeyEvent = CloseEvent = MenuEvent = ListEvent = Event
TimerEvent = TreeEvent = NotebookEvent = BookCtrlEvent = SpinEvent = ScrollEvent = Event
FocusEvent = ShowEvent = InitDialogEvent = ContextMenuEvent = MouseEvent = SizeEvent = Event
ActivateEvent = IdleEvent = UpdateUIEvent = NavigationKeyEvent = HyperlinkEvent = Event


def PostEvent(dest, event):
	CallAfter(dest.ProcessEvent, event)


# --- helpers -------------------------------------------------------------------------------------
class Size(tuple):
	def __new__(cls, w=-1, h=-1):
		if isinstance(w, (tuple, list)):
			w, h = w
		return tuple.__new__(cls, (w, h))

	width = property(lambda s: s[0])
	height = property(lambda s: s[1])
	x = width
	y = height

	def GetWidth(self):
		return self[0]

	def GetHeight(self):
		return self[1]

	Get = lambda self: tuple(self)


Point = Size
DefaultSize = Size(-1, -1)
DefaultPosition = Point(-1, -1)
DefaultSpan = (1, 1)
GBPosition = GBSpan = Size


class Rect(tuple):
	def __new__(cls, x=0, y=0, w=0, h=0):
		return tuple.__new__(cls, (x, y, w, h))


class _Inert:
	"""Accepts any call; used for drawing-related objects that have no meaning here."""

	def __init__(self, *a, **k):
		pass

	def __getattr__(self, name):
		if name.startswith("__"):
			raise AttributeError(name)
		return _noop

	def __bool__(self):
		return True


def _noop(*a, **k):
	return None


#: Colour names wx knows, for wx.Colour("red") and the colour dialog's list.
_COLOUR_NAMES = {
	"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
	"yellow": (255, 255, 0), "cyan": (0, 255, 255), "magenta": (255, 0, 255), "orange": (255, 165, 0),
	"purple": (128, 0, 128), "pink": (255, 192, 203), "brown": (165, 42, 42), "grey": (128, 128, 128),
	"gray": (128, 128, 128), "light grey": (192, 192, 192), "light gray": (192, 192, 192),
	"dark grey": (64, 64, 64), "dark gray": (64, 64, 64), "navy": (0, 0, 128), "maroon": (128, 0, 0),
	"olive": (128, 128, 0), "teal": (0, 128, 128), "lime": (0, 255, 0), "gold": (255, 215, 0),
	"silver": (192, 192, 192), "violet": (238, 130, 238), "turquoise": (64, 224, 208),
}
C2S_NAME = 1
C2S_CSS_SYNTAX = 2
C2S_HTML_SYNTAX = 4


class Colour(_Inert):
	def __init__(self, r=0, g=0, b=0, a=255, *args, **k):
		self._ok = True
		if isinstance(r, Colour):
			r, g, b, a = r.r, r.g, r.b, r.a
		elif isinstance(r, (tuple, list)):
			vals = list(r) + [255]
			r, g, b, a = vals[:4]
		elif isinstance(r, str):
			r, g, b, a = self._parse(r)
		elif r is None:
			r = g = b = 0
			self._ok = False
		self.r, self.g, self.b, self.a = int(r), int(g), int(b), int(a)

	def _parse(self, text):
		t = text.strip().lower()
		if t.startswith("#") and len(t) in (7, 9):
			try:
				v = [int(t[i:i + 2], 16) for i in range(1, len(t), 2)]
				return (v + [255])[:4]
			except ValueError:
				pass
		if t.startswith("rgb"):
			import re

			nums = [int(float(x)) for x in re.findall(r"[0-9.]+", t)]
			if len(nums) >= 3:
				return (nums + [255])[:4]
		if t in _COLOUR_NAMES:
			return list(_COLOUR_NAMES[t]) + [255]
		self._ok = False
		return 0, 0, 0, 255

	def Get(self, includeAlpha=True):
		return (self.r, self.g, self.b, self.a) if includeAlpha else (self.r, self.g, self.b)

	def Set(self, r=0, g=0, b=0, a=255):
		self.__init__(r, g, b, a)

	def Red(self):
		return self.r

	def Green(self):
		return self.g

	def Blue(self):
		return self.b

	def Alpha(self):
		return self.a

	def IsOk(self):
		return self._ok

	def GetRGB(self):
		return self.r | (self.g << 8) | (self.b << 16)

	def SetRGB(self, v):
		self.r, self.g, self.b = v & 255, (v >> 8) & 255, (v >> 16) & 255

	GetRGBA = GetRGB

	def GetAsString(self, flags=C2S_NAME | C2S_CSS_SYNTAX):
		if flags & C2S_NAME:
			for name, rgb in _COLOUR_NAMES.items():
				if rgb == (self.r, self.g, self.b) and self.a == 255:
					return name
		if flags & C2S_HTML_SYNTAX:
			return "#%02X%02X%02X" % (self.r, self.g, self.b)
		return "rgb(%d, %d, %d)" % (self.r, self.g, self.b)

	def GetLuminance(self):
		return (0.299 * self.r + 0.587 * self.g + 0.114 * self.b) / 255.0

	def ChangeLightness(self, ialpha):
		f = ialpha / 100.0
		return Colour(*(max(0, min(255, int(c * f))) for c in (self.r, self.g, self.b)))

	def __eq__(self, other):
		try:
			return tuple(Colour(other).Get(True)) == self.Get(True)
		except Exception:
			return False

	def __ne__(self, other):
		return not self.__eq__(other)

	def __hash__(self):
		return hash(self.Get(True))

	def __iter__(self):
		return iter(self.Get(True))

	def __len__(self):
		return 4

	def __getitem__(self, i):
		return self.Get(True)[i]

	def __repr__(self):
		return "wx.Colour%r" % (self.Get(True),)


Color = Colour
BLACK = Colour(0, 0, 0)
WHITE = Colour(255, 255, 255)
RED = Colour(255, 0, 0)
GREEN = Colour(0, 255, 0)
BLUE = Colour(0, 0, 255)
YELLOW = Colour(255, 255, 0)
CYAN = Colour(0, 255, 255)
LIGHT_GREY = Colour(192, 192, 192)
NullColour = Colour(None)


class Font(_Inert):
	"""A font description (Android draws its own text; the colour/font dialogs and add-ons can still
	read and set face, size, bold and italic)."""

	def __init__(self, *a, **k):
		self._size = 12
		self._face = ""
		self._bold = False
		self._italic = False
		self._underline = False
		self._family = 70
		if a and isinstance(a[0], Font):
			o = a[0]
			self._size, self._face, self._bold, self._italic = o._size, o._face, o._bold, o._italic
			self._underline, self._family = o._underline, o._family
			return
		args = list(a)
		if args and isinstance(args[0], (int, float)) and not isinstance(args[0], bool):
			self._size = int(args[0])
			if len(args) > 1:
				self._family = args[1]
			if len(args) > 2:
				self._italic = args[2] == 93
			if len(args) > 3:
				self._bold = args[3] == 92
			if len(args) > 4:
				self._underline = bool(args[4])
			if len(args) > 5 and isinstance(args[5], str):
				self._face = args[5]
		self._size = int(k.get("pointSize", self._size) or 12)
		self._face = str(k.get("faceName", k.get("face", self._face)) or "")
		if "weight" in k:
			self._bold = k["weight"] == 92
		if "style" in k:
			self._italic = k["style"] == 93
		self._underline = bool(k.get("underline", self._underline))

	def IsOk(self):
		return True

	def GetPointSize(self):
		return self._size

	def SetPointSize(self, s):
		self._size = int(s)

	def GetFaceName(self):
		return self._face

	def SetFaceName(self, f):
		self._face = str(f)
		return True

	def GetWeight(self):
		return 92 if self._bold else 90

	def SetWeight(self, w):
		self._bold = w == 92

	def GetStyle(self):
		return 93 if self._italic else 90

	def SetStyle(self, s):
		self._italic = s == 93

	def GetUnderlined(self):
		return self._underline

	def SetUnderlined(self, u):
		self._underline = bool(u)

	def GetFamily(self):
		return self._family

	def SetFamily(self, f):
		self._family = f

	def GetNativeFontInfoDesc(self):
		return "%s;%d;%s;%s" % (self._face, self._size, int(self._bold), int(self._italic))

	GetNativeFontInfoUserDesc = GetNativeFontInfoDesc

	def SetNativeFontInfo(self, desc):
		try:
			face, size, bold, italic = str(desc).split(";")[:4]
			self._face, self._size, self._bold, self._italic = face, int(size), bold == "1", italic == "1"
			return True
		except Exception:
			return False

	SetNativeFontInfoUserDesc = SetNativeFontInfo

	def Bold(self):
		f = Font(self)
		f._bold = True
		return f

	MakeBold = Bold

	def Italic(self):
		f = Font(self)
		f._italic = True
		return f

	MakeItalic = Italic

	def Larger(self):
		f = Font(self)
		f._size = int(round(f._size * 1.2))
		return f

	MakeLarger = Larger

	def Smaller(self):
		f = Font(self)
		f._size = max(1, int(round(f._size / 1.2)))
		return f

	MakeSmaller = Smaller

	def Scaled(self, x=1.0):
		f = Font(self)
		f._size = max(1, int(round(f._size * x)))
		return f

	def __eq__(self, o):
		return isinstance(o, Font) and self.GetNativeFontInfoDesc() == o.GetNativeFontInfoDesc()

	def __hash__(self):
		return hash(self.GetNativeFontInfoDesc())


NORMAL_FONT = SMALL_FONT = SWISS_FONT = ITALIC_FONT = NullFont = Font()
FontInfo = Font


class Bitmap(_Inert):
	def IsOk(self):
		return False

	def GetSize(self):
		return Size(0, 0)


Icon = Image = BitmapBundle = Cursor = Pen = Brush = Region = ImageList = Bitmap
NullBitmap = NullIcon = NullImage = Bitmap()
BitmapFromImage = EmptyBitmap = Bitmap
CursorFromImage = Bitmap


class ArtProvider:
	@staticmethod
	def GetBitmap(*a, **k):
		return Bitmap()

	GetIcon = GetBitmap
	GetBitmapBundle = GetBitmap

	def __init__(self, *a, **k):
		pass

	Push = staticmethod(_noop)


ART_INFORMATION = ART_WARNING = ART_ERROR = ART_QUESTION = ART_FOLDER = ART_HELP = ART_OTHER = "art"
ART_MESSAGE_BOX = ART_BUTTON = ART_MENU = ART_TOOLBAR = ART_FILE_OPEN = ART_FILE_SAVE = "art"


class SystemSettings:
	@staticmethod
	def GetColour(i):
		return Colour()

	@staticmethod
	def GetFont(i):
		return Font()

	@staticmethod
	def GetMetric(i, win=None):
		return 1000


class AcceleratorEntry(_Inert):
	pass


class AcceleratorTable(_Inert):
	pass


NullAcceleratorTable = AcceleratorTable()


class Validator(_Inert):
	def Clone(self):
		return self

	def Validate(self, win):
		return True

	def TransferToWindow(self):
		return True

	def TransferFromWindow(self):
		return True


PyValidator = Validator
DefaultValidator = Validator()


class Locale(_Inert):
	def GetName(self):
		return "en"

	GetCanonicalName = GetName

	def GetLanguage(self):
		return LANGUAGE_DEFAULT

	def IsOk(self):
		return True

	@staticmethod
	def FindLanguageInfo(*a):
		return None


def GetLocale():
	return Locale()


class DateTime:
	def __init__(self, *a):
		self._t = _time.time()

	@classmethod
	def Now(cls):
		return cls()

	UNow = Today = Now

	def GetTicks(self):
		return int(self._t)

	def Format(self, fmt="%c", *a):
		return _time.strftime(fmt, _time.localtime(self._t))

	FormatISODate = lambda self: self.Format("%Y-%m-%d")
	FormatISOTime = lambda self: self.Format("%H:%M:%S")

	def IsValid(self):
		return True


class StopWatch:
	def __init__(self):
		self._s = _time.monotonic()

	def Start(self, t=0):
		self._s = _time.monotonic() - t / 1000.0

	def Time(self):
		return int((_time.monotonic() - self._s) * 1000)

	TimeInMicro = lambda self: self.Time() * 1000
	Pause = Resume = _noop


class WindowDisabler(_Inert):
	pass


class BusyCursor(_Inert):
	def __enter__(self):
		return self

	def __exit__(self, *a):
		return False


BusyInfo = BusyCursor


def BeginBusyCursor(*a):
	pass


EndBusyCursor = BeginBusyCursor


def Bell():
	try:
		import tones

		tones.beep(880, 80)
	except Exception:
		pass


def Yield(*a, **k):
	return True


SafeYield = YieldIfNeeded = Yield


def Sleep(s):
	_time.sleep(s)


def MilliSleep(ms):
	_time.sleep(ms / 1000.0)


MicroSleep = lambda us: _time.sleep(us / 1e6)


def GetMousePosition():
	return Point(0, 0)


def GetDisplaySize():
	return Size(1080, 2340)


def GetKeyState(key):
	return False


def GetOsVersion():
	return (0, 0, 0)


def GetOsDescription():
	return "Android"


def GetUserId():
	return "user"


def GetHomeDir():
	import os

	return os.environ.get("HOME", "/")


def LaunchDefaultBrowser(url, flags=0):
	try:
		from nvidiator import androidApi

		return bool(androidApi._svc().pyOpenUrl(str(url)))
	except Exception:
		_log.error("Could not open %s" % url, exc_info=True)
		return False


def Execute(*a, **k):
	return 0


def Shell(*a, **k):
	return False


def CallAfterIdle(fn, *a, **k):
	CallAfter(fn, *a, **k)


# --- clipboard -----------------------------------------------------------------------------------
class DataObject:
	pass


class TextDataObject(DataObject):
	def __init__(self, text=""):
		self._t = text

	def GetText(self):
		return self._t

	def SetText(self, t):
		self._t = t

	Text = property(GetText, SetText)


class DataFormat(_Inert):
	pass


DF_TEXT = DF_UNICODETEXT = 1
DF_FILENAME = 15
BitmapDataObject = CustomDataObject = TextDataObject
# FileDataObject, DataObjectComposite and DataObjectSimple come from _pickers (drag and drop).


class Clipboard:
	def Open(self):
		return True

	def Close(self):
		pass

	def IsOpened(self):
		return True

	def Flush(self):
		return True

	def Clear(self):
		self.SetData(TextDataObject(""))

	def SetData(self, data):
		from nvidiator import androidApi

		return bool(androidApi.copyToClip(data.GetText() if hasattr(data, "GetText") else str(data)))

	AddData = SetData

	def GetData(self, data):
		from nvidiator import androidApi

		try:
			data.SetText(androidApi.getClipData())
			return True
		except Exception:
			return False

	def IsSupported(self, fmt):
		return True

	def __enter__(self):
		return self

	def __exit__(self, *a):
		return False


TheClipboard = Clipboard()


# --- windows and controls ------------------------------------------------------------------------
from ._windows import *  # noqa: E402,F401,F403
from ._windows import _ui  # noqa: E402,F401

# Submodules add-ons import as attributes (wx.adv.HyperlinkCtrl, wx.lib..., wx.html.HtmlWindow).
from . import adv, html, lib  # noqa: E402,F401

try:
	from . import dataview, grid, html2, richtext  # noqa: F401
except Exception:
	pass


def __getattr__(name):
	# Unknown upper-case names are flags or ids: give each a stable, distinct number. Unknown event
	# binders get a binder. Anything else is a real missing feature and raises as usual.
	if name.startswith("EVT_"):
		return _binder(name)
	if name.isupper() and not name.startswith("__"):
		v = 1 << (20 + (sum(map(ord, name)) % 10))
		globals()[name] = v
		return v
	if name[:1].isupper() and name in _INERT_NAMES:
		cls = type(name, (_Inert,), {"__doc__": "wx.%s does nothing on Android." % name})
		globals()[name] = cls
		return cls
	raise AttributeError("module 'wx' has no attribute %r (Nvidiator's wx layer does not include it)" % name)


class _Inert:
	"""A desktop-only wx class (drag and drop, drawing, cursors): it can be made, subclassed and
	called, and does nothing on Android."""

	def __init__(self, *args, **kwargs):
		pass

	def __getattr__(self, name):
		if name.startswith("__"):
			raise AttributeError(name)
		return lambda *a, **k: None

	def IsOk(self):
		return False

	def __bool__(self):
		return False


#: Desktop-only wx names that become inert classes instead of stopping an add-on.
_INERT_NAMES = {
	"BitmapDataObject", "CustomDataObject",
	"DataFormat", "Bitmap", "Image", "Icon", "IconBundle", "Cursor", "BusyCursor", "BusyInfo", "DC",
	"PaintDC", "ClientDC", "WindowDC", "ScreenDC", "MemoryDC", "BufferedDC", "BufferedPaintDC", "AutoBufferedPaintDC",
	"GraphicsContext", "Font", "Colour", "Brush", "Pen", "Region", "Mask", "ImageList", "ArtProvider",
	"ToolTip", "Accessible", "Sound", "Caret", "Overlay", "StatusBar", "ToolBar", "MenuBar", "AcceleratorTable",
	"AcceleratorEntry", "TaskBarIcon", "SplashScreen", "Printer", "PrintData", "PrintDialog", "PageSetupDialog",
	"StaticBitmap",
	"BitmapButton", "AnimationCtrl", "MediaCtrl", "Joystick", "PowerResource", "Display", "Locale",
	"FileHistory", "Config", "FileConfig", "StandardPaths", "SingleInstanceChecker", "Process", "Execute",
	"Notebook", "Choicebook", "Listbook", "Toolbook", "Treebook", "SplitterWindow", "SashWindow",
	"ScrollBar", "Gauge", "Slider", "SpinButton", "CommandProcessor", "HelpProvider", "SimpleHelpProvider",
	"ContextHelpButton", "PopupWindow", "PopupTransientWindow", "MiniFrame", "MDIParentFrame", "MDIChildFrame",
	"WindowDisabler", "EventLoopActivator", "GUIEventLoop", "LogNull", "Log", "LogStderr", "PyCommandEvent",
}
