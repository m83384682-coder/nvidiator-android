# Nvidiator Android: NVDA's speechViewer for add-ons. Nvidiator has no speech viewer window yet;
# appendText keeps the last spoken lines for add-ons such as Speech History.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import collections

isActive = False
_lines = collections.deque(maxlen=500)


def appendText(text):
	_lines.append(text)


def appendSpeechSequence(sequence):
	appendText(" ".join(s for s in sequence if isinstance(s, str)))


def activate():
	pass


def deactivate():
	pass
