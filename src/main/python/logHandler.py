# Nvidiator Android: stand-in for NVDA's logHandler, sending NVDA's log calls to Android's log.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import logging
import sys

_logger = logging.getLogger("nvda")
if not _logger.handlers:
	_h = logging.StreamHandler(sys.stderr)
	_h.setFormatter(logging.Formatter("NVDA %(levelname)s: %(message)s"))
	_logger.addHandler(_h)
	_logger.setLevel(logging.INFO)


class Logger(logging.Logger):
	"""NVDA's log levels, for code such as config.configFlags that reads them."""

	DEBUG_UNREDACTED = 5
	IO = 12
	DEBUGWARNING = 15
	OFF = 100
	INFO = logging.INFO
	DEBUG = logging.DEBUG
	WARNING = logging.WARNING
	ERROR = logging.ERROR


def _fmt(msg, a):
	# NVDA's log takes one message; add-ons sometimes pass extra arguments or a message with a stray %.
	if not a:
		return str(msg)
	try:
		return str(msg) % a
	except Exception:
		return " ".join(str(x) for x in (msg,) + tuple(a))


class _Log:
	# NVDA's log levels as attributes of log (add-ons write log.isEnabledFor(log.DEBUG)).
	DEBUG_UNREDACTED = Logger.DEBUG_UNREDACTED
	IO = Logger.IO
	DEBUGWARNING = Logger.DEBUGWARNING
	OFF = Logger.OFF
	INFO = logging.INFO
	DEBUG = logging.DEBUG
	WARNING = logging.WARNING
	ERROR = logging.ERROR
	CRITICAL = logging.CRITICAL

	def getEffectiveLevel(self):
		return logging.INFO

	@property
	def level(self):
		return logging.INFO

	def critical(self, msg, *a, **k):
		_logger.critical("%s", _fmt(msg, a), **{x: y for x, y in k.items() if x == "exc_info"})

	def log(self, level, msg, *a, **k):
		if level >= logging.INFO:
			_logger.log(level, "%s", _fmt(msg, a), **{x: y for x, y in k.items() if x == "exc_info"})

	def io(self, msg, *a, **k):
		pass

	def debug(self, msg, *a, **k):
		pass

	def debugWarning(self, msg, *a, **k):
		pass

	def info(self, msg, *a, **k):
		_logger.info("%s", _fmt(msg, a), **{x: y for x, y in k.items() if x == "exc_info"})

	def warning(self, msg, *a, **k):
		_logger.warning("%s", _fmt(msg, a), **{x: y for x, y in k.items() if x == "exc_info"})

	def error(self, msg, *a, **k):
		_logger.error("%s", _fmt(msg, a), **{x: y for x, y in k.items() if x == "exc_info"})

	def exception(self, msg="", *a, **k):
		_logger.exception("%s", _fmt(msg, a))

	def isEnabledFor(self, level):
		return False


log = _Log()
