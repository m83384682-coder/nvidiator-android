# Nvidiator Android: NVDA's config package for add-ons and the ported modules.
# config.conf works like NVDA's: every section and key of NVDA's configSpec has its default,
# add-ons add their own sections with config.conf.spec["name"] = {...} or
# config.configSections.registerSection, read and write values by name, and config.conf.save()
# keeps them. NVDA's profiles are not ported: there is one profile, the normal configuration.
# Part of Nvidiator Android, an unofficial experimental port of NVDA (NonVisual Desktop Access)
# to Android. Based on NVDA's config/__init__.py, Copyright (C) NV Access Limited and contributors.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import contextlib
import enum
import json
import os
import threading

from extensionPoints import Action
from logHandler import log

from . import _ini
from .configSpec import confspec, latestSchemaVersion  # noqa: F401

#: Notified after a profile switch, and after Nvidiator pushes changed settings from Android.
post_configProfileSwitch = Action()
pre_configProfileSwitch = Action()
pre_configSave = Action()
post_configSave = Action()
pre_configReset = Action()
post_configReset = Action()
#: Nvidiator: notified with section, key and value when an add-on changes a value, so the
#: Android side can follow settings it owns.
post_configValueChanged = Action()

isAppX = False


def isInstalledCopy() -> bool:
	return True


def _configDir() -> str:
	import NVDAState

	return NVDAState.WritePaths.configDir


def getUserDefaultConfigPath(useInstalledPathIfExists=False) -> str:
	return _configDir()


def getInstalledUserConfigPath():
	return _configDir()


def getScratchpadDir(ensureExists: bool = False) -> str:
	path = os.path.join(_configDir(), "scratchpad")
	if ensureExists:
		os.makedirs(path, exist_ok=True)
	return path


def getStartAfterLogon() -> bool:
	return True


def getStartOnLogonScreen() -> bool:
	return True


def canStartOnSecureScreens() -> bool:
	return False


class _Profile(dict):
	"""A profile's values. The normal configuration has name None, as in NVDA."""

	name = None
	filename = None
	manual = False
	triggered = False


def _jsonable(o):
	if hasattr(o, "behaviorOfDefault") and hasattr(o, "value"):  # FeatureFlag
		return o.value.name.lower()
	if isinstance(o, enum.Enum):
		return o.value
	if isinstance(o, (set, tuple)):
		return list(o)
	return str(o)


class ConfigManager:
	"""NVDA's configuration manager, with one profile."""

	BASE_ONLY_SECTIONS = {"general", "update", "upgrade", "development", "addonStore"}

	def __init__(self):
		self.spec = confspec
		self._lock = threading.RLock()
		self.baseConfig = _Profile()
		self.profiles = [self.baseConfig]
		self.validator = _Validator()
		self.rootSection = None
		self._dirty = False
		self._loaded = False

	# --- files ----------------------------------------------------------------------------------

	@property
	def fileName(self) -> str:
		return os.path.join(_configDir(), "nvda.json")

	def load(self):
		"""Reads the saved values. Called when the screen reader starts."""
		with self._lock:
			self._loaded = True
			try:
				with open(self.fileName, encoding="utf-8") as f:
					data = json.load(f)
			except FileNotFoundError:
				return
			except (OSError, ValueError):
				log.error("The saved configuration could not be read; using defaults", exc_info=True)
				return
			if isinstance(data, dict):
				_merge(self.baseConfig, data)

	def save(self):
		with self._lock:
			pre_configSave.notify()
			path = self.fileName
			try:
				os.makedirs(os.path.dirname(path), exist_ok=True)
				tmp = path + ".tmp"
				with open(tmp, "w", encoding="utf-8") as f:
					json.dump(_pruned(self.baseConfig), f, default=_jsonable, ensure_ascii=False, indent=1)
				os.replace(tmp, path)
				self._dirty = False
			except OSError:
				log.error("Could not save the configuration", exc_info=True)
				raise
			post_configSave.notify()

	def reset(self, factoryDefaults=False):
		with self._lock:
			pre_configReset.notify(factoryDefaults=factoryDefaults)
			self.baseConfig.clear()
			if not factoryDefaults:
				self.load()
			post_configReset.notify(factoryDefaults=factoryDefaults)
			post_configProfileSwitch.notify(prevConf=None)

	# --- values ---------------------------------------------------------------------------------

	def _root(self):
		return AggregatedSection(self, (), self.spec, [self.baseConfig])

	def __getitem__(self, key):
		return self._root()[key]

	def __setitem__(self, key, val):
		self._root()[key] = val

	def __contains__(self, key):
		return key in self._root()

	def __iter__(self):
		return iter(self._root())

	def get(self, key, default=None):
		return self._root().get(key, default)

	def setdefault(self, key, default=None):
		return self._root().setdefault(key, default)

	def keys(self):
		return [k for k in self._root()]

	def items(self):
		return self._root().items()

	def dict(self):
		return self._root().dict()

	# --- profiles (one profile only) -------------------------------------------------------------

	def listProfiles(self):
		return []

	def getActiveProfile(self):
		return self.baseConfig

	def getProfile(self, name):
		if name is None:
			return self.baseConfig
		raise KeyError(name)

	def _getProfile(self, name, load=True):
		return self.getProfile(name)

	def manualActivateProfile(self, name):
		if name is not None:
			raise ValueError("Configuration profiles are not available in Nvidiator")

	def createProfile(self, name):
		raise ValueError("Configuration profiles are not available in Nvidiator")

	deleteProfile = renameProfile = createProfile

	@contextlib.contextmanager
	def atomicProfileSwitch(self):
		yield

	def suspendProfileTriggers(self):
		pass

	resumeProfileTriggers = disableProfileTriggers = enableProfileTriggers = suspendProfileTriggers
	saveProfileTriggers = suspendProfileTriggers

	@property
	def profileTriggersEnabled(self):
		return False

	# --- specs ----------------------------------------------------------------------------------

	def _getSpecFromKeyPath(self, keyPath):
		if not keyPath:
			raise ValueError("Key path not provided")
		spec = self.spec
		for key in keyPath:
			spec = spec[key]
		return spec

	def _getConfigValidation(self, spec):
		return _ini.parseCheck(spec)

	def getConfigValidation(self, keyPath):
		"""The check for a key, with .validationFuncName, .args and .kwargs, as in NVDA."""
		return self._getConfigValidation(self._getSpecFromKeyPath(keyPath))

	def getConfigValue(self, *keyPath):
		sect = self
		for key in keyPath:
			sect = sect[key]
		return sect

	def setConfigValue(self, *keyPath, value):
		sect = self
		for key in keyPath[:-1]:
			sect = sect[key]
		sect[keyPath[-1]] = value

	def _getConfigValueRange(self, *keyPath):
		vd = self.getConfigValidation(keyPath)
		return vd.kwargs.get("min"), vd.kwargs.get("max")

	def valueToPercentage(self, *keyPath) -> int:
		lo, hi = self._getConfigValueRange(*keyPath)
		val = self.getConfigValue(*keyPath)
		return round((val - lo) / (hi - lo) * 100) if hi != lo else 0

	def percentageToValue(self, *keyPath, percentage: int):
		lo, hi = self._getConfigValueRange(*keyPath)
		return lo + (hi - lo) * percentage / 100


_MISSING = object()


def _pruned(d):
	"""A copy without the empty sections that reading defaults leaves behind."""
	out = {}
	for k, v in d.items():
		if isinstance(v, dict):
			v = _pruned(v)
			if not v:
				continue
		out[k] = v
	return out


def _merge(dst, src):
	for k, v in src.items():
		if isinstance(v, dict):
			sub = dst.get(k)
			if not isinstance(sub, dict):
				sub = dst[k] = {}
			_merge(sub, v)
		else:
			dst[k] = v


class _Validator:
	"""The bits of validate.Validator that add-ons call."""

	def get_default_value(self, spec):
		d = _ini.defaultOf(_ini.parseCheck(spec))
		if d is _ini._NO_DEFAULT:
			raise KeyError(spec)
		return d

	def check(self, spec, value, missing=False):
		vd = _ini.parseCheck(spec)
		if missing:
			return self.get_default_value(spec)
		return _ini.convert(vd, value)


class AggregatedSection:
	"""A section of the configuration: reads saved values or the spec's defaults, writes values."""

	def __init__(self, manager, path, spec, profiles):
		self.manager = manager
		self.path = tuple(path)
		self._spec = spec if isinstance(spec, dict) else {}
		self.profiles = profiles

	@property
	def spec(self):
		return self._spec

	@spec.setter
	def spec(self, val):
		parent = self.manager.spec
		for key in self.path[:-1]:
			parent = parent.setdefault(key, {})
		if self.path:
			parent[self.path[-1]] = val
		else:
			self.manager.spec = val
		self._spec = val

	@property
	def _data(self):
		return self.profiles[0]

	def _subData(self, key, create):
		val = self._data.get(key, _MISSING)
		if isinstance(val, dict):
			return val
		if create:
			val = self._data[key] = {}
			return val
		return None

	def __getitem__(self, key, checkValidity=True):
		spec = self._spec.get(key)
		if spec is None and isinstance(self._spec.get("__many__"), dict):
			# NVDA's [[__many__]]: e.g. config.conf["speech"][synthName] exists for every synthesizer.
			spec = dict(self._spec["__many__"])
			self._spec[key] = spec
		val = self._data.get(key, _MISSING)
		if isinstance(val, dict) or (val is _MISSING and isinstance(spec, dict)):
			sub = self._subData(key, create=True)
			if not isinstance(spec, dict):
				spec = self._spec[key] = {} if spec is None else spec
			return AggregatedSection(self.manager, self.path + (key,), spec, [sub])
		if val is not _MISSING:
			if spec is None or not checkValidity:
				return val
			vd = _ini.parseCheck(spec)
			try:
				return _ini.convert(vd, val)
			except (ValueError, TypeError):
				d = _ini.defaultOf(vd)
				return val if d is _ini._NO_DEFAULT else d
		if spec is not None:
			try:
				d = _ini.defaultOf(_ini.parseCheck(spec))
			except _ini.SpecError:
				log.error("Bad setting spec for %s: %r" % (".".join(self.path + (key,)), spec))
				raise KeyError(key)
			if d is not _ini._NO_DEFAULT:
				return d
		raise KeyError(key)

	def __setitem__(self, key, val):
		if isinstance(val, (dict, AggregatedSection)):
			sect = self[key] if key in self else None
			if sect is None or not isinstance(sect, AggregatedSection):
				self._data[key] = {}
				sect = self[key]
			for k, v in (val.items() if isinstance(val, dict) else val.items()):
				sect[k] = v
			return
		spec = self._spec.get(key)
		if isinstance(spec, str):
			try:
				val = _ini.convert(_ini.parseCheck(spec), val)
			except (ValueError, TypeError, _ini.SpecError):
				pass  # NVDA stores it and falls back to the default when it is read
		with self.manager._lock:
			old = self._data.get(key, _MISSING)
			self._data[key] = val
			self.manager._dirty = True
		if old != val:
			try:
				post_configValueChanged.notify(path=self.path, key=key, value=val)
			except Exception:
				log.error("config change handler failed", exc_info=True)

	def __delitem__(self, key):
		self._data.pop(key, None)

	def __contains__(self, key):
		try:
			self[key]
			return True
		except KeyError:
			return False

	def get(self, key, default=None):
		try:
			return self[key]
		except KeyError:
			return default

	def setdefault(self, key, default=None):
		if key not in self:
			self[key] = default if default is not None else {}
		return self[key]

	def isSet(self, key):
		return key in self._data and not isinstance(self._data[key], dict)

	def __iter__(self):
		seen = []
		for k in list(self._spec) + list(self._data):
			if k == "__many__":
				continue
			if k not in seen and k in self:
				seen.append(k)
		return iter(seen)

	def keys(self):
		return list(self)

	def __len__(self):
		return sum(1 for _ in self.__iter__())

	def __bool__(self):
		return True

	def items(self):
		return [(k, self[k]) for k in self]

	def values(self):
		return [self[k] for k in self]

	def copy(self):
		return self.dict()

	def dict(self):
		out = {}
		for k, v in self.items():
			out[k] = v.dict() if isinstance(v, AggregatedSection) else v
		return out

	def update(self, other=(), **kw):
		for k, v in dict(other, **kw).items():
			self[k] = v

	def __repr__(self):
		return "<AggregatedSection %s>" % ".".join(self.path)


#: The configuration add-ons and the ported modules read, as in NVDA.
conf = ConfigManager()

# NVDA's older module-level helpers that some add-ons still call.


def saveConfig():
	conf.save()


def loadConfig():
	pass


def initialize():
	conf.load()


def saveOnExit():
	if conf["general"]["saveConfigurationOnExit"]:
		try:
			conf.save()
		except Exception:
			pass


class ProfileTrigger:
	"""NVDA's profile trigger. Profiles are not ported, so enter and exit do nothing."""

	spec = None

	def enter(self):
		pass

	def exit(self):
		pass

	def __enter__(self):
		self.enter()

	def __exit__(self, *a):
		self.exit()


class AllowUiaInChromium(enum.Enum):
	_DEFAULT = 0
	WHEN_NECESSARY = 1
	YES = 2
	NO = 3


from . import configSections, configFlags, featureFlag  # noqa: E402, F401
