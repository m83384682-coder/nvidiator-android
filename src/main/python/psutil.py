# Nvidiator Android: the parts of psutil that system-monitor add-ons use, read from what Android
# lets an app see (/proc/meminfo, the storage it can reach, the battery). Android does not let
# apps read the whole system's processor use, so cpu_percent gives this app's own share.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import collections
import os
import time

__version__ = "5.9.0-nvidiator"
version_info = (5, 9, 0)

svmem = collections.namedtuple("svmem", "total available percent used free")
sdiskusage = collections.namedtuple("sdiskusage", "total used free percent")
sdiskpart = collections.namedtuple("sdiskpart", "device mountpoint fstype opts")
sbattery = collections.namedtuple("sbattery", "percent secsleft power_plugged")
scpufreq = collections.namedtuple("scpufreq", "current min max")

POWER_TIME_UNKNOWN = -1
POWER_TIME_UNLIMITED = -2


class Error(Exception):
	pass


class AccessDenied(Error):
	pass


class NoSuchProcess(Error):
	pass


def _meminfo():
	out = {}
	try:
		with open("/proc/meminfo") as f:
			for line in f:
				k, v = line.split(":", 1)
				out[k] = int(v.split()[0]) * 1024
	except OSError:
		pass
	return out


def virtual_memory():
	m = _meminfo()
	total = m.get("MemTotal", 0)
	avail = m.get("MemAvailable", m.get("MemFree", 0))
	used = total - avail
	return svmem(total, avail, round(used * 100.0 / total, 1) if total else 0.0, used, m.get("MemFree", 0))


def swap_memory():
	m = _meminfo()
	total, free = m.get("SwapTotal", 0), m.get("SwapFree", 0)
	return collections.namedtuple("sswap", "total used free percent sin sout")(
		total, total - free, free, round((total - free) * 100.0 / total, 1) if total else 0.0, 0, 0)


def _paths():
	paths = ["/data"]
	for p in ("/storage/emulated/0", "/sdcard"):
		if os.path.isdir(p):
			paths.append(p)
			break
	return paths


def disk_partitions(all=False):
	return [sdiskpart(p, p, "", "rw") for p in _paths()]


def disk_usage(path):
	st = os.statvfs(path)
	total = st.f_blocks * st.f_frsize
	free = st.f_bavail * st.f_frsize
	used = total - st.f_bfree * st.f_frsize
	return sdiskusage(total, used, free, round(used * 100.0 / total, 1) if total else 0.0)


def cpu_count(logical=True):
	return os.cpu_count() or 1


_lastCpu = [time.monotonic(), time.process_time()]


def cpu_percent(interval=None, percpu=False):
	"""This app's own processor use since the last call (Android hides the whole system's)."""
	if interval:
		time.sleep(interval)
	now, proc = time.monotonic(), time.process_time()
	dt = now - _lastCpu[0]
	pct = round(max(0.0, (proc - _lastCpu[1]) * 100.0 / dt / cpu_count()), 1) if dt > 0 else 0.0
	_lastCpu[:] = [now, proc]
	return [pct] * cpu_count() if percpu else pct


def cpu_freq(percpu=False):
	try:
		with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq") as f:
			cur = int(f.read()) / 1000.0
	except (OSError, ValueError):
		cur = 0.0
	f = scpufreq(cur, 0.0, 0.0)
	return [f] * cpu_count() if percpu else f


def boot_time():
	try:
		with open("/proc/uptime") as f:
			return time.time() - float(f.read().split()[0])
	except (OSError, ValueError):
		return time.time() - time.monotonic()


def sensors_battery():
	from nvidiator import androidApi

	try:
		pct, plugged = str(androidApi._svc().pyBattery()).split(",")
		return sbattery(float(pct), POWER_TIME_UNKNOWN, plugged == "1")
	except Exception:
		return None


def net_io_counters(pernic=False):
	return collections.namedtuple("snetio", "bytes_sent bytes_recv packets_sent packets_recv errin errout dropin dropout")(
		0, 0, 0, 0, 0, 0, 0, 0)


def pids():
	return [os.getpid()]


class Process:
	def __init__(self, pid=None):
		self.pid = pid or os.getpid()

	def name(self):
		return "nvidiator"

	def memory_info(self):
		return collections.namedtuple("pmem", "rss vms")(0, 0)

	def cpu_percent(self, interval=None):
		return cpu_percent(interval)


def process_iter(attrs=None, ad_value=None):
	return iter([Process()])
