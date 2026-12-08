# Nvidiator Android: placeholders for NVDA's Windows-only modules (winUser, winKernel, comtypes,
# NVDAHelper, winAPI, UIAHandler, IAccessibleHandler and the like), so an add-on that imports one
# at the top of its file still loads. Every name in them is a harmless placeholder: calling it
# does nothing and returns another placeholder, a constant reads as 0, and a class can be
# subclassed. Code that really needs Windows does nothing on Android instead of stopping the
# whole add-on; any error it raises later is caught per add-on as usual.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import importlib.abc
import importlib.machinery
import sys
import types

#: Top-level names that only exist in NVDA on Windows. Their submodules are covered too.
WINDOWS_MODULES = {
	"winUser", "winKernel", "winGDI", "winVersion", "winAPI", "winBindings", "winInputHook",
	"winConsoleHandler", "winTypes", "comtypes", "comInterfaces", "comHelper", "NVDAHelper",
	"UIAHandler", "IAccessibleHandler", "JABHandler", "vkCodes", "oleacc", "hwIo", "hwPortUtils",
	"mouseHandler", "watchdog", "virtualBuffers", "displayModel", "screenBitmap", "winsound", "_winapi",
	"msvcrt", "winreg", "_winreg", "win32api", "win32con", "win32gui", "pywintypes", "shlobj",
	"systemUtils", "easeOfAccess", "appModules", "nvdaBuiltin", "COMRegistrationFixes",
	"audioDucking", "mathPres", "magnification", "screenCurtain", "windowUtils",
	"brailleTables", "compoundDocuments", "louis", "louisHelper", "brailleDisplayDrivers", "hwIo",
	"NVDAObjects.window", "NVDAObjects.IAccessible", "NVDAObjects.UIA", "NVDAObjects.JAB",
	"textUtils.uniscribe", "winBindings",
}


class _StubMeta(type):
	"""Placeholder classes: any attribute is another placeholder, numbers read as 0."""

	def __getattr__(cls, name):
		if name.startswith("__") and name.endswith("__"):
			raise AttributeError(name)
		return placeholder(name)

	def __bool__(cls):
		return False

	def __int__(cls):
		return 0

	def __index__(cls):
		return 0

	def __float__(cls):
		return 0.0

	def __iter__(cls):
		return iter(())

	def __len__(cls):
		return 0

	def _zero(cls, *a):
		return 0

	__add__ = __radd__ = __sub__ = __rsub__ = __or__ = __ror__ = __and__ = __rand__ = _zero
	__xor__ = __rxor__ = __lshift__ = __rshift__ = __mul__ = __rmul__ = __invert__ = _zero
	__neg__ = __mod__ = __floordiv__ = __truediv__ = _zero

	def __call__(cls, *args, **kwargs):
		# A few Windows calls whose answer on an Android phone is known.
		if cls.__name__ == "GetSystemMetrics" and args and args[0] in (94, 95):
			return 10  # SM_DIGITIZER / SM_MAXIMUMTOUCHES: a touch screen with up to 10 touches
		return super().__call__(*args, **kwargs)

	def __lt__(cls, other):
		return False

	__gt__ = __le__ = __ge__ = __lt__

	def __eq__(cls, other):
		return cls is other

	def __hash__(cls):
		return id(cls)

	def __repr__(cls):
		return "<Windows-only %s (not on Android)>" % cls.__name__


class Placeholder(metaclass=_StubMeta):
	"""Calling a placeholder (as a function or a class) gives an object that does nothing."""

	def __init__(self, *args, **kwargs):
		pass

	def __getattr__(self, name):
		if name.startswith("__") and name.endswith("__"):
			raise AttributeError(name)
		return placeholder(name)

	def __call__(self, *args, **kwargs):
		return Placeholder()

	def __bool__(self):
		return False

	def __int__(self):
		return 0

	__index__ = __int__

	def __float__(self):
		return 0.0

	def __iter__(self):
		return iter(())

	def __len__(self):
		return 0

	def __str__(self):
		return ""

	def __enter__(self):
		return self

	def __exit__(self, *a):
		return False

	def _zero(self, *a):
		return 0

	__add__ = __radd__ = __sub__ = __rsub__ = __or__ = __ror__ = __and__ = __rand__ = _zero
	__xor__ = __rxor__ = __lshift__ = __rshift__ = __mul__ = __rmul__ = __invert__ = _zero

	# Results of Windows calls compare like 0.
	def __lt__(self, other):
		return 0 < other if isinstance(other, (int, float)) else False

	def __gt__(self, other):
		return 0 > other if isinstance(other, (int, float)) else False

	def __le__(self, other):
		return 0 <= other if isinstance(other, (int, float)) else False

	def __ge__(self, other):
		return 0 >= other if isinstance(other, (int, float)) else False

	def __eq__(self, other):
		return other == 0 if isinstance(other, (int, float)) else self is other

	def __hash__(self):
		return id(self)


_cache = {}


def placeholder(name: str):
	cls = _cache.get(name)
	if cls is None:
		cls = _cache[name] = _StubMeta(str(name), (Placeholder,), {})
	return cls


def isWindowsModule(fullname: str) -> bool:
	parts = fullname.split(".")
	return any(".".join(parts[:i]) in WINDOWS_MODULES for i in range(1, len(parts) + 1))


def makeModule(fullname: str, extra=None) -> types.ModuleType:
	mod = types.ModuleType(fullname)
	mod.__path__ = []  # so "from winAPI import messageWindow" finds submodules
	mod.__nvidiatorPlaceholder__ = True
	mod.__getattr__ = lambda name: _modAttr(fullname, name)
	if extra:
		mod.__dict__.update(extra)
	return mod


def _modAttr(modName, name):
	if name.startswith("__") and name.endswith("__"):
		raise AttributeError(name)
	sub = sys.modules.get(modName + "." + name)
	if sub is not None:
		return sub
	return placeholder(name)


#: Real values a few placeholders should carry, so common checks give sensible answers.
_EXTRAS = {
	"winVersion": lambda: {
		"isWin10": lambda *a, **k: True,
		"isWin8OrLater": lambda *a, **k: True,
		"isFullScreenMagnificationAvailable": lambda: False,
		"isUwpOcrAvailable": lambda: False,
		"getWinVer": lambda: _WinVer(),
		"WIN10": _WinVer(), "WIN11": _WinVer(), "WIN81": _WinVer(), "WIN8": _WinVer(), "WIN7_SP1": _WinVer(),
	},
	"comtypes": lambda: _comtypesExtras(),
	"winUser": lambda: {"getForegroundWindow": lambda: 0, "getKeyState": lambda k: 0,
		"getAsyncKeyState": lambda k: 0, "MessageBox": lambda *a, **k: 0},
	"winsound": lambda: {"MessageBeep": _beep, "Beep": lambda f, ms: _tone(f, ms), "PlaySound": _playSound,
		"SND_ASYNC": 1, "SND_FILENAME": 0x20000, "SND_NODEFAULT": 2, "SND_PURGE": 0x40, "SND_ALIAS": 0x10000,
		"SND_MEMORY": 4, "SND_LOOP": 8, "MB_OK": 0},
}


def _comtypesExtras():
	import ctypes
	import uuid

	class GUID(ctypes.Structure):
		"""comtypes.GUID as a real 16-byte structure, so add-ons can put it in their own structures."""

		_fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16), ("Data3", ctypes.c_uint16),
			("Data4", ctypes.c_ubyte * 8)]

		def __init__(self, name=None):
			super().__init__()
			if name:
				u = uuid.UUID(str(name).strip("{}"))
				ctypes.memmove(ctypes.addressof(self), u.bytes_le, 16)

		def __str__(self):
			return "{%s}" % uuid.UUID(bytes_le=bytes(self)).__str__().upper()

		@classmethod
		def create_new(cls):
			return cls(str(uuid.uuid4()))

	return {"GUID": GUID, "IUnknown": placeholder("IUnknown"), "COMError": type("COMError", (Exception,), {}),
		"HRESULT": ctypes.c_long, "BSTR": ctypes.c_wchar_p}


class _WinVer:
	"""Answers comparisons as if this were the newest Windows, so version checks pass."""

	major, minor, build, releaseName, servicePack, productType = 10, 0, 26100, "Android", "", "workstation"

	def __ge__(self, other):
		return True

	def __gt__(self, other):
		return True

	def __le__(self, other):
		return self is other

	def __lt__(self, other):
		return False

	def __str__(self):
		return "Android"


def _tone(hz, ms):
	try:
		import tones

		tones.beep(hz, ms)
	except Exception:
		pass


def _beep(kind=0):
	_tone(880, 80)


def _playSound(sound, flags=0):
	if isinstance(sound, str) and sound:
		try:
			import nvwave

			nvwave.playWaveFile(sound)
		except Exception:
			pass


class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
	"""Last on sys.meta_path: answers only for Windows-only names nothing else could import."""

	def find_spec(self, fullname, path=None, target=None):
		if not isWindowsModule(fullname):
			return None
		return importlib.machinery.ModuleSpec(fullname, self, is_package=True)

	def create_module(self, spec):
		extra = _EXTRAS.get(spec.name)
		return makeModule(spec.name, extra() if extra else None)

	def exec_module(self, module):
		pass


_finder = _Finder()


def install():
	# Standard modules that pick their Windows code when msvcrt or _winapi imports (subprocess,
	# platform, asyncio, multiprocessing) are imported before the placeholders exist, so they keep
	# their Android (Linux) code.
	for std in ("subprocess", "platform", "shutil", "tempfile", "asyncio", "multiprocessing", "getpass", "uuid"):
		try:
			__import__(std)
		except Exception:
			pass
	if _finder not in sys.meta_path:
		sys.meta_path.append(_finder)
	import ctypes

	# NVDA add-ons often reach Windows through ctypes.windll at the top of a file.
	for name in ("windll", "oledll"):
		if not hasattr(ctypes, name):
			setattr(ctypes, name, placeholder(name))
	for name in ("WinDLL", "OleDLL", "WINFUNCTYPE", "WinError", "FormatError", "GetLastError"):
		if not hasattr(ctypes, name):
			setattr(ctypes, name, placeholder(name))
	import typing

	if not hasattr(typing, "override"):  # Python 3.12's typing.override, used by newer add-ons
		typing.override = lambda func: func
