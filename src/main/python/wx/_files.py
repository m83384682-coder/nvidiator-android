# Nvidiator Android: wx's file and folder pickers, drag and drop targets and picker controls,
# backed by Android's own file picker (the Storage Access Framework).
#
# Android doesn't give apps file paths, so the Java side (FilePicker.java) does this:
# - open: copies each chosen file into Nvidiator's own storage and hands back that path;
# - save: hands back a path in Nvidiator's own storage and copies the file to the place the user
#   chose each time the add-on writes it;
# - folder: copies the chosen folder into Nvidiator's own storage, hands back that path, and copies
#   files the add-on adds or changes back to the chosen folder.
# The add-on gets ordinary paths it can open, read and write with plain Python.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access or the wxPython project. Covered by the GNU General Public License, version 2.

import fnmatch
import json
import os
import threading

from logHandler import log

#: Desktop tests set this to a callable(request dict) -> result dict instead of Android's picker.
testPicker = None

_JAVA_CLASS = "com.irondonkey.nvidiator.FilePicker"


def parseWildcard(wildcard):
	"""wx wildcard text -> [(description, [patterns])]. "Text (*.txt)|*.txt|All (*.*)|*.*" has two
	groups; a bare "*.txt;*.log" is one group."""
	wildcard = str(wildcard or "").strip()
	if not wildcard:
		return [("", ["*"])]
	parts = wildcard.split("|")
	if len(parts) == 1:
		return [("", [p.strip() for p in parts[0].split(";") if p.strip()] or ["*"])]
	groups = []
	for i in range(0, len(parts) - 1, 2):
		pats = [p.strip() for p in parts[i + 1].split(";") if p.strip()] or ["*"]
		groups.append((parts[i].strip(), pats))
	return groups or [("", ["*"])]


def extensionsFor(wildcard, filterIndex=0):
	"""File name extensions the picker should offer, or [] for any file. All the wildcard's groups
	count, because Android's picker has no filter list: the add-on's chosen group comes first."""
	groups = parseWildcard(wildcard)
	if 0 <= filterIndex < len(groups):
		groups = [groups[filterIndex]] + groups[:filterIndex] + groups[filterIndex + 1:]
	exts = []
	for _desc, pats in groups:
		for p in pats:
			base = os.path.basename(p)
			if base in ("*", "*.*") or not base.startswith("*.") or any(c in base[2:] for c in "*?["):
				return []  # any file, or a pattern Android can't filter by
			ext = base[2:].lower()
			if ext not in exts:
				exts.append(ext)
	return exts


def filterIndexFor(wildcard, path):
	name = os.path.basename(path or "").lower()
	for i, (_desc, pats) in enumerate(parseWildcard(wildcard)):
		if any(fnmatch.fnmatch(name, p.lower()) for p in pats):
			return i
	return 0


def _plain(exc):
	try:
		import addonHandler

		return addonHandler._plainReason(exc)
	except Exception:
		return "%s: %s" % (type(exc).__name__, exc)


def _ask(req):
	if testPicker is not None:
		return testPicker(dict(req))
	from java import jclass

	return json.loads(str(jclass(_JAVA_CLASS).pick(json.dumps(req))))


def available():
	if testPicker is not None:
		return True
	try:
		from java import jclass

		jclass(_JAVA_CLASS)
		return True
	except Exception:
		return False


def pick(mode="open", multiple=False, extensions=(), title="", name="", mimeTypes=()):
	"""Opens Android's file picker and waits for the user. Returns a list of local paths (empty when
	the user cancelled or the picker failed). On the wx main thread the add-on's other wx calls keep
	running while it waits, as they do during wx's own modal dialogs. Never raises."""
	import wx
	from ._base import runNestedUntil
	from . import _ui

	if _ui.onAndroidUiThread():
		log.warning("File picker asked for on Android's UI thread: refused, it would freeze the phone")
		return []
	req = {
		"mode": mode, "multiple": bool(multiple), "extensions": list(extensions or ()),
		"mimeTypes": list(mimeTypes or ()), "title": str(title or ""), "name": str(name or ""),
	}
	result = {}
	done = threading.Event()

	def work():
		try:
			result.update(_ask(req) or {})
		except Exception as e:
			log.error("Android file picker failed", exc_info=True)
			result["error"] = _plain(e)
		finally:
			done.set()

	threading.Thread(target=work, name="wxFilePicker", daemon=True).start()
	if wx.IsMainThread():
		runNestedUntil(done.is_set)
	else:
		done.wait()
	err = result.get("error") or result.get("warning")
	if err:
		try:
			import ui

			ui.message(str(err))
		except Exception:
			pass
	return [str(p) for p in result.get("paths") or [] if p]


def pickText():
	"""Text for a text drop target: what's on the clipboard (Android can't drag text into a dialog
	from another app, but it can paste)."""
	try:
		from nvidiator import androidApi

		return androidApi.getClipData()
	except Exception:
		return ""
