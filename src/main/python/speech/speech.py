# Nvidiator Android: NVDA's speech.speech module. It is the same module object as
# nvidiator.speechPort, so an add-on that replaces speech.speech.getPropertiesSpeech (as
# Navigation Sounds and Unspoken do, to play a sound instead of speaking a role) changes what
# Nvidiator itself says for every item.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import sys

from nvidiator import speechPort as _port

sys.modules[__name__] = _port
