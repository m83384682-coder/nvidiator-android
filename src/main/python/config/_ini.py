# Nvidiator Android: a small reader for NVDA's configuration specification and for configobj-style
# spec strings ("integer(default=50, min=0, max=100)") that add-ons put in config.conf.spec.
# NVDA uses configobj and validate; Android has neither, and only this subset is needed.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import ast
import re

_SECTION = re.compile(r"^(\[+)\s*(.*?)\s*(\]+)\s*$")


def _stripComment(line):
	out, quote = [], None
	for ch in line:
		if quote:
			if ch == quote:
				quote = None
		elif ch in "\"'":
			quote = ch
		elif ch == "#":
			break
		out.append(ch)
	return "".join(out).strip()


def parseSpec(text):
	"""Parses configobj's ini layout ([section], [[subsection]], key = value) into nested dicts."""
	root = {}
	stack = [root]
	for raw in text.splitlines():
		line = _stripComment(raw)
		if not line:
			continue
		m = _SECTION.match(line)
		if m:
			depth = len(m.group(1))
			name = m.group(2).strip("\"'")
			del stack[depth:]
			parent = stack[-1]
			parent[name] = parent.get(name) if isinstance(parent.get(name), dict) else {}
			stack.append(parent[name])
			continue
		if "=" in line:
			key, val = line.split("=", 1)
			stack[-1][key.strip().strip("\"'")] = val.strip()
	return root


class SpecError(ValueError):
	pass


class ValidationData:
	"""Like NVDA's ConfigValidationData: the check's name with its positional and keyword arguments."""

	def __init__(self, validationFuncName, args=(), kwargs=None):
		self.validationFuncName = validationFuncName
		self.args = list(args)
		self.kwargs = dict(kwargs or {})

	def __repr__(self):
		return "ValidationData(%r, %r, %r)" % (self.validationFuncName, self.args, self.kwargs)


def _literal(node):
	if isinstance(node, ast.Constant):
		return node.value
	if isinstance(node, ast.Name):
		return {"True": True, "False": False, "None": None, "true": True, "false": False}.get(node.id, node.id)
	if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
		return -_literal(node.operand)
	if isinstance(node, (ast.List, ast.Tuple)):
		return [_literal(e) for e in node.elts]
	if isinstance(node, ast.Call):  # list(1, 2) inside a spec is a list default
		return [_literal(a) for a in node.args]
	if isinstance(node, ast.Attribute):  # e.g. optionsEnum="Enum" written unquoted
		return ast.unparse(node)
	return ast.literal_eval(node)


_cache = {}
_validatorInstance = None


def _validator():
	global _validatorInstance
	if _validatorInstance is None:
		from configobj.validate import Validator

		_validatorInstance = Validator()
	return _validatorInstance


def parseCheck(spec):
	"""'integer(default=5, min=0)' -> ValidationData('integer', [], {'default': 5, 'min': 0})."""
	if isinstance(spec, ValidationData):
		return spec
	spec = str(spec).strip()
	if spec in _cache:
		return _cache[spec]
	name, args, kwargs = spec, [], {}
	try:
		# configobj's own parser, as NVDA uses: it accepts bare words such as default=1blueSwitch.
		from configobj.validate import Validator

		name, args, kwargs, default = _validator()._parse_with_caching(spec)
		args, kwargs = list(args), dict(kwargs)
		if re.search(r"\bdefault\s*=", spec):
			kwargs["default"] = None if default == "None" else default
	except Exception:
		if "(" in spec and spec.endswith(")"):
			name = spec[: spec.index("(")].strip()
			inner = spec[spec.index("(") + 1 : -1]
			try:
				call = ast.parse("f(%s)" % inner, mode="eval").body
			except SyntaxError:
				raise SpecError("Cannot read the setting spec %r" % spec)
			args = [_literal(a) for a in call.args]
			kwargs = {k.arg: _literal(k.value) for k in call.keywords}
	vd = _cache[spec] = ValidationData(name, args, kwargs)
	return vd


_TRUE = {"true", "yes", "on", "1"}
_FALSE = {"false", "no", "off", "0", ""}


def _bool(v):
	if isinstance(v, bool):
		return v
	if isinstance(v, (int, float)):
		return bool(v)
	s = str(v).strip().lower()
	if s in _TRUE:
		return True
	if s in _FALSE:
		return False
	raise ValueError(v)


def _num(conv, v, kw):
	if isinstance(v, bool):
		v = int(v)
	n = conv(float(v)) if conv is int and isinstance(v, str) and "." in v else conv(v)
	lo, hi = kw.get("min"), kw.get("max")
	if lo is not None and n < conv(lo):
		raise ValueError("below min")
	if hi is not None and n > conv(hi):
		raise ValueError("above max")
	return n


def _aslist(v):
	if isinstance(v, (list, tuple)):
		return list(v)
	if v is None or v == "":
		return []
	return [x.strip() for x in str(v).split(",") if x.strip()]


def convert(vd, value):
	"""Converts a stored value (possibly a string) to the spec's type. Raises ValueError when invalid."""
	name, kw = vd.validationFuncName, vd.kwargs
	if value is None and kw.get("default", "") is None:
		return None
	if name == "boolean":
		return _bool(value)
	if name in ("integer", "int"):
		return _num(int, value, kw)
	if name == "float":
		return _num(float, value, kw)
	if name == "string":
		s = str(value)
		if kw.get("max") is not None and len(s) > int(kw["max"]):
			raise ValueError("too long")
		return s
	if name == "option":
		if value in vd.args:
			return value
		for a in vd.args:
			if str(a) == str(value):
				return a
		raise ValueError("not an option")
	if name in ("int_list",):
		return [int(x) for x in _aslist(value)]
	if name in ("float_list",):
		return [float(x) for x in _aslist(value)]
	if name in ("bool_list",):
		return [_bool(x) for x in _aslist(value)]
	if name in ("string_list", "force_list", "list", "tuple"):
		return [x if not isinstance(x, bytes) else x.decode() for x in _aslist(value)]
	if name == "featureFlag":
		return _featureFlag(vd, value)
	return value  # unknown checks keep the value as it is, like validate's "pass"


def _featureFlag(vd, value):
	from .featureFlag import _validateConfig_featureFlag

	if value is None or value == "":
		value = "default"
	return _validateConfig_featureFlag(
		value,
		optionsEnum=vd.kwargs.get("optionsEnum"),
		behaviorOfDefault=vd.kwargs.get("behaviorOfDefault"),
	)


_NO_DEFAULT = object()


def defaultOf(vd):
	"""The spec's default, converted; _NO_DEFAULT when the spec has none."""
	if "default" not in vd.kwargs:
		if vd.validationFuncName == "featureFlag":
			try:
				return convert(vd, "default")
			except (ValueError, TypeError):
				return _NO_DEFAULT
		if vd.validationFuncName in ("string_list", "int_list", "float_list", "bool_list", "force_list", "list"):
			return []
		return _NO_DEFAULT
	d = vd.kwargs["default"]
	if d is None:
		return None
	try:
		return convert(vd, d)
	except (ValueError, TypeError):
		return d
