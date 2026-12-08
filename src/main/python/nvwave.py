# Nvidiator Android: NVDA's nvwave.playWaveFile for add-ons. NVDA's own sounds play by name;
# a .wav file shipped inside an add-on plays from its path. decide_playWaveFile works as in NVDA.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import ctypes
import enum
import os
import threading
import weakref

from extensionPoints import Decider
from logHandler import log
from nvidiator import androidApi as _a

#: Lets add-ons stop a wave file from playing (return False), as in NVDA.
decide_playWaveFile = Decider()


def playWaveFile(fileName, asynchronous=True, isSpeechWaveFileCommand=False, **kwargs):
	if not decide_playWaveFile.decide(fileName=fileName, asynchronous=asynchronous, isSpeechWaveFileCommand=isSpeechWaveFileCommand):
		return None
	if os.path.isabs(str(fileName)) and os.path.isfile(str(fileName)):
		_a.playFile(str(fileName))
	else:
		_a.nvwave.playWaveFile(fileName)


class AudioPurpose(enum.Enum):
	SPEECH = enum.auto()
	SOUNDS = enum.auto()


#: NVDA's WavePlayer.getOutputDeviceNames answer: Android chooses the output itself.
DEFAULT_DEVICE_KEY = "default"


def getOutputDeviceNames():
	import builtins

	tr = getattr(builtins, "_", lambda s: s)
	return [(DEFAULT_DEVICE_KEY, tr("Default output device"))]


def outputDeviceNameToID(name, useDefaultIfInvalid=False):
	return 0


def _service():
	try:
		return _a._svc()
	except Exception:
		return None


class WavePlayer:
	"""NVDA's raw audio player. Samples go to an Android AudioTrack on the accessibility stream."""

	#: Every open player, so the add-on system can close them on restart.
	_instances = weakref.WeakSet()

	def __init__(self, channels, samplesPerSec, bitsPerSample, outputDevice=None, closeWhenIdle=False,
			wantDucking=True, buffered=False, purpose=AudioPurpose.SPEECH, *args, **kwargs):
		self.channels = int(channels)
		self.samplesPerSec = int(samplesPerSec)
		self.bitsPerSample = int(bitsPerSample)
		self.outputDevice = outputDevice
		self.closeWhenIdle = closeWhenIdle
		self._volume = 1.0
		self._lock = threading.Lock()
		self._handle = 0
		self._closed = False
		WavePlayer._instances.add(self)

	def _open(self):
		if self._handle or self._closed:
			return self._handle
		svc = _service()
		if svc is None:
			return 0
		try:
			self._handle = int(svc.pyPcmOpen(self.channels, self.samplesPerSec, self.bitsPerSample))
			if self._handle and self._volume != 1.0:
				svc.pyPcmSetVolume(self._handle, float(self._volume))
		except Exception:
			log.debugWarning("Could not open an audio player", exc_info=True)
			self._handle = 0
		return self._handle

	def feed(self, data, size=None, onDone=None):
		"""Plays the samples. data is bytes, or a ctypes buffer with size, as in NVDA."""
		if data is not None and not isinstance(data, (bytes, bytearray, memoryview)):
			data = ctypes.string_at(data, size) if size is not None else bytes(data)
		elif size is not None:
			data = bytes(data[:size])
		with self._lock:
			h = self._open()
			svc = _service()
			if h and svc is not None and data:
				try:
					svc.pyPcmFeed(h, bytes(data))
				except Exception:
					log.debugWarning("Audio feed failed", exc_info=True)
		if onDone is not None:
			try:
				onDone()
			except Exception:
				log.error("WavePlayer onDone callback failed", exc_info=True)

	def sync(self):
		pass

	def idle(self):
		if self.closeWhenIdle:
			self.close()

	def stop(self):
		svc = _service()
		if self._handle and svc is not None:
			try:
				svc.pyPcmStop(self._handle)
			except Exception:
				pass

	def pause(self, switch):
		if switch:
			self.stop()

	def setVolume(self, *, all=None, left=None, right=None):
		vol = all if all is not None else max(left or 0, right or 0)
		self._volume = float(vol)
		svc = _service()
		if self._handle and svc is not None:
			try:
				svc.pyPcmSetVolume(self._handle, self._volume)
			except Exception:
				pass

	def close(self):
		with self._lock:
			svc = _service()
			if self._handle and svc is not None:
				try:
					svc.pyPcmClose(self._handle)
				except Exception:
					pass
			self._handle = 0

	def __del__(self):
		try:
			self.close()
		except Exception:
			pass

	@classmethod
	def _closeAll(cls):
		for p in list(cls._instances):
			p.close()


def playErrorSound():
	playWaveFile("waves\\error.wav")


#: The player NVDA plays wave files with; add-ons sometimes stop it directly.
fileWavePlayer = None
fileWavePlayerThread = None


def decide_playWaveFile_dummy(*a, **k):
	return True
