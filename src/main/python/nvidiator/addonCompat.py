# Nvidiator Android: small fixes for popular add-ons whose code assumes Windows in one place, applied
# right after the add-on's own module loads. Each fix makes the add-on take the fallback its author
# already wrote (for example "Falling back to simple stereo" when a Windows DLL is missing).
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import importlib.abc
import importlib.machinery
import sys

from logHandler import log


class _NoDll:
	"""Stands in for a Windows audio DLL wrapper: initialize() returns False, so the add-on uses the
	fallback it already has; anything else does nothing."""

	dll = None
	initialized = False

	def initialize(self, *a, **k):
		return False

	def __getattr__(self, name):
		return lambda *a, **k: None


_noDll = _NoDll()


class _StereoAudio:
	"""Stands in for Advanced Audio Themes' Steam Audio wrapper (steam_audio.dll is Windows-only 3D
	audio). Pure Python: equal-power stereo panning by the object's left-right position, a little
	quieter and duller for objects low on the screen, and a light echo reverb. Same calls and return
	values as the add-on's SteamAudio class: process_sound takes mono float samples and returns
	stereo 16-bit bytes; apply_reverb takes and returns stereo 16-bit bytes."""

	dll = None

	def __init__(self):
		self.initialized = False
		self.sample_rate = 44100
		self._reverb = (0.35, 0.25)  # wet mix, decay

	def initialize(self, sample_rate=44100, *a, **k):
		try:
			self.sample_rate = int(sample_rate) or 44100
		except (TypeError, ValueError):
			self.sample_rate = 44100
		self.initialized = True
		return True

	def set_reverb_settings(self, *args, **kwargs):
		# (room size / decay, wet mix) in the add-on's 0..1 ranges, whatever it passes.
		vals = [v for v in list(args) + list(kwargs.values()) if isinstance(v, (int, float))]
		if vals:
			decay = max(0.05, min(0.7, float(vals[0])))
			wet = max(0.0, min(0.6, float(vals[1]) if len(vals) > 1 else 0.3))
			self._reverb = (wet, decay)
		return True

	def process_sound(self, input_buffer, angle_x, angle_y):
		import array
		import math

		if not self.initialized:
			return None
		ax = max(-90.0, min(90.0, float(angle_x)))
		ay = max(-90.0, min(90.0, float(angle_y)))
		pan = (ax + 90.0) / 180.0 * (math.pi / 2)  # 0 = left, pi/2 = right
		gl, gr = math.cos(pan), math.sin(pan)
		height = 0.85 + 0.15 * ((ay + 90.0) / 180.0)  # low on screen: a bit quieter
		gl *= height
		gr *= height
		# Low on the screen also sounds slightly duller: a one-pole low-pass mixed in.
		dull = max(0.0, -ay) / 90.0 * 0.5
		out = array.array("h", bytes(4 * len(input_buffer)))
		prev = 0.0
		i = 0
		for s in input_buffer:
			prev += 0.3 * (s - prev)
			v = s * (1.0 - dull) + prev * dull
			lv = int(v * gl * 32767.0)
			rv = int(v * gr * 32767.0)
			out[i] = 32767 if lv > 32767 else (-32768 if lv < -32768 else lv)
			out[i + 1] = 32767 if rv > 32767 else (-32768 if rv < -32768 else rv)
			i += 2
		return out.tobytes()

	def apply_reverb(self, input_buffer):
		import array

		if not self.initialized:
			return None
		src = array.array("h")
		src.frombytes(bytes(input_buffer[: len(input_buffer) // 2 * 2]))
		wet, decay = self._reverb
		if wet <= 0:
			return bytes(input_buffer)
		# Two echoes per channel (about 37 ms and 53 ms), feeding back with the decay, plus a 0.4 s tail.
		d1 = int(self.sample_rate * 0.037) * 2
		d2 = int(self.sample_rate * 0.053) * 2
		tail = int(self.sample_rate * 0.4) * 2
		n = len(src)
		buf = [0.0] * (n + tail)
		for j in range(n):
			buf[j] = float(src[j])
		for j in range(len(buf)):
			e = 0.0
			if j >= d1:
				e += buf[j - d1] * decay
			if j >= d2:
				e += buf[j - d2] * decay * 0.8
			buf[j] += e * wet
		out = array.array("h", [32767 if v > 32767 else (-32768 if v < -32768 else int(v)) for v in buf])
		return out.tobytes()

	def cleanup(self):
		self.initialized = False

	def __getattr__(self, name):
		return lambda *a, **k: None


_stereo = None


def _getStereo(*a, **k):
	global _stereo
	if _stereo is None:
		_stereo = _StereoAudio()
	return _stereo


def _steamAudio(mod):
	# Advanced Audio Themes (unspoken): steam_audio.dll is Windows-only 3D audio. Without it the add-on
	# raises before its own fallback, so its wrapper is replaced by the pure-Python stereo stand-in.
	if hasattr(mod, "get_steam_audio"):
		mod.get_steam_audio = _getStereo
	if hasattr(mod, "initialize_steam_audio"):
		mod.initialize_steam_audio = lambda *a, **k: _getStereo().initialize(*a, **k)


#: Last parts of module names, and the fix for each.
_FIXES = {
	"unspoken.steam_audio": _steamAudio,
}


def _fixFor(fullname):
	for suffix, fix in _FIXES.items():
		if fullname == suffix or fullname.endswith("." + suffix):
			return fix
	return None


class _Loader(importlib.abc.Loader):
	def __init__(self, inner, fix):
		self._inner = inner
		self._fix = fix

	def create_module(self, spec):
		return self._inner.create_module(spec)

	def exec_module(self, module):
		self._inner.exec_module(module)
		try:
			self._fix(module)
		except Exception:
			log.error("Add-on compatibility fix for %s failed" % module.__name__, exc_info=True)


class _Finder(importlib.abc.MetaPathFinder):
	def find_spec(self, fullname, path, target=None):
		fix = _fixFor(fullname)
		if fix is None:
			return None
		spec = importlib.machinery.PathFinder.find_spec(fullname, path)
		if spec is None or spec.loader is None:
			return None
		spec.loader = _Loader(spec.loader, fix)
		return spec


_finder = _Finder()


# --- Windows paths: add-ons often write "sounds\\click.wav". On Android the backslash is part of the
# file name, so a path with backslashes that does not exist is tried again with slashes.
_pathsPatched = False


def _fixPath(p):
	if isinstance(p, str) and "\\" in p:
		import os

		if not os.path.lexists(p):
			return p.replace("\\", "/")
	return p


def _patchPaths():
	global _pathsPatched
	if _pathsPatched:
		return
	_pathsPatched = True
	import builtins
	import io
	import os
	import os.path

	_open = builtins.open

	def open(file, *a, **k):
		return _open(_fixPath(file), *a, **k)

	builtins.open = open
	io.open = open
	for name in ("exists", "isfile", "isdir", "getsize", "getmtime"):
		orig = getattr(os.path, name)

		def wrap(p, *a, _orig=orig, **k):
			return _orig(_fixPath(p), *a, **k)

		setattr(os.path, name, wrap)
	for name in ("listdir", "stat", "scandir"):
		orig = getattr(os, name)

		def wrap(p=".", *a, _orig=orig, **k):
			return _orig(_fixPath(p), *a, **k)

		setattr(os, name, wrap)


def install():
	if _finder not in sys.meta_path:
		sys.meta_path.insert(0, _finder)
	try:
		_patchPaths()
	except Exception:
		log.error("Windows path support for add-ons failed", exc_info=True)
