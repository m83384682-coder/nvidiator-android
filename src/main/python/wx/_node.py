# Nvidiator Android: drawing-only wx.Window methods (no-ops here) and the JSON the Android screen draws.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import wx

from ._window import Window, _plainLabel


def _none(self, *a, **k):
	return None


def _true(self, *a, **k):
	return True


def _size(self, *a, **k):
	return wx.Size(400, 300)


def _point(self, *a, **k):
	return wx.Point(0, 0)


for _n in ("Layout Fit FitInside SetSize SetClientSize SetMinSize SetMaxSize SetInitialSize SetSizeHints "
		"SetPosition Move Centre Center CenterOnScreen CentreOnScreen CentreOnParent CenterOnParent Refresh "
		"Update Freeze Thaw SetBackgroundColour SetForegroundColour SetOwnBackgroundColour SetOwnForegroundColour "
		"SetFont SetOwnFont SetCursor SetIcon SetIcons Raise Lower CaptureMouse ReleaseMouse SetScrollbars "
		"SetScrollRate SetupScrolling Scroll EnableScrolling SetVirtualSize SetBackgroundStyle SetDoubleBuffered "
		"SetTransparent SetAutoLayout SetExtraStyle SetThemeEnabled SetWindowVariant SetLayoutDirection "
		"SetAcceleratorTable SetDropTarget DragAcceptFiles WarpPointer InvalidateBestSize PostSizeEvent "
		"SendSizeEvent ClearBackground RefreshRect ScrollChildIntoView SetMinClientSize SetMaxClientSize "
		"SetHelpTextForId SetFocusIgnoringChildren Maximize Iconize Restore RequestUserAttention SetStatusText "
		"SetStatusWidths SetStatusBar SetToolBar SetMenuBar ShowFullScreen SetDefaultItem SetTmpDefaultItem "
		"Navigate NavigateIn MoveAfterInTabOrder MoveBeforeInTabOrder SetCanFocus SetEscapeIdRef").split():
	if not hasattr(Window, _n):
		setattr(Window, _n, _none)
for _n in ("GetSize GetClientSize GetBestSize GetMinSize GetMaxSize GetVirtualSize GetEffectiveMinSize "
		"GetBestVirtualSize GetMinClientSize GetTextExtent GetFullTextExtent GetCharSize").split():
	setattr(Window, _n, _size)
for _n in "GetPosition GetScreenPosition ClientToScreen ScreenToClient GetViewStart ConvertDialogToPixels".split():
	setattr(Window, _n, _point)
for _n in "AcceptsFocus AcceptsFocusFromKeyboard CanAcceptFocus IsTopLevel_ IsDoubleBuffered".split():
	setattr(Window, _n, _true)
Window.GetCharHeight = lambda self: 16
Window.GetCharWidth = lambda self: 8
Window.GetHandle = lambda self: 0
Window.GetFont = lambda self: wx.Font()
Window.GetBackgroundColour = lambda self: wx.Colour()
Window.GetForegroundColour = lambda self: wx.Colour()
Window.GetRect = lambda self: wx.Rect((0, 0, 400, 300))
Window.GetScreenRect = Window.GetRect
Window.GetClientRect = Window.GetRect
Window.FromDIP = lambda self, v, *a: v
Window.ToDIP = Window.FromDIP
Window.GetContentScaleFactor = lambda self: 1.0
Window.GetDPIScaleFactor = Window.GetContentScaleFactor
Window.IsTopLevel = lambda self: self._topLevel
Window.Size = property(_size)
Window.Position = property(_point)
Window.ClientSize = property(_size)


# --- JSON for the Android screen ----------------------------------------------------------------
def _sizerWindows(sizer, out, seen):
	"""Windows in a sizer, in order, descending into sub-sizers (static boxes come before their items)."""
	for item in list(getattr(sizer, "_items", [])):
		w = item.GetWindow()
		if w is not None:
			if w._uid not in seen:
				seen.add(w._uid)
				out.append(w)
			continue
		sub = item.GetSizer()
		if sub is not None:
			box = getattr(sub, "_box", None)
			if box is not None and box._uid not in seen:
				seen.add(box._uid)
				out.append(box)
			_sizerWindows(sub, out, seen)


def orderedChildren(win):
	"""The window's own children in reading order: sizer order first, the rest in creation order."""
	kids = [c for c in win._children if not c._destroyed]
	sizer = win._sizer
	if sizer is None:
		return kids
	inSizer = []
	_sizerWindows(sizer, inSizer, set())
	mine = set(id(c) for c in kids)
	ordered = [w for w in inSizer if id(w) in mine]
	placed = set(id(w) for w in ordered)
	return ordered + [c for c in kids if id(c) not in placed]


_INPUTS = {"edit", "number", "slider", "choice", "combo", "list", "checklist", "table"}


def _hasDrop(win):
	return win.__dict__.get("_dropTarget") is not None or bool(win.__dict__.get("_acceptFiles"))


def childNodes(win):
	out = []
	for c in orderedChildren(win):
		if not c._shown:
			continue
		try:
			n = c._node()
		except Exception as e:
			n = {"type": "text", "uid": c._uid, "label": "(%s could not be shown: %s)" % (type(c).__name__, e)}
		if n is not None:
			out.append(n)
			if "children" not in n and c.__dict__.get("_dropButton") is not None and _hasDrop(c):
				out.append(c.__dict__["_dropButton"]._node())  # a list or edit box with a drop target
	if win.__dict__.get("_dropButton") is not None and _hasDrop(win):
		out.append(win.__dict__["_dropButton"]._node())
	# A static text right before an unlabeled input names it, as NVDA's LabeledControlHelper does.
	for i in range(len(out) - 1):
		a, b = out[i], out[i + 1]
		if a.get("type") == "text" and b.get("type") in _INPUTS and not b.get("label"):
			b["label"] = a.get("label", "").rstrip(":").strip()
			b["labelFromText"] = True
			a["labelFor"] = b["uid"]
	return out


def baseNode(win, kind=None):
	n = {"type": kind or win._kind, "uid": win._uid, "label": _plainLabel(win._label)}
	if not win.IsEnabled():
		n["enabled"] = False
	if win._help or win._tip:
		n["help"] = win._help or win._tip
	return n


def _node(self):
	n = baseNode(self)
	n["children"] = childNodes(self)
	return n


Window._node = _node
