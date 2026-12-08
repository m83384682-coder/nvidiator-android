# Nvidiator Android: NVDA's speechDictHandler for add-ons. Dictionaries add-ons create are kept
# and applied to the text add-ons speak through NVDA's speech functions; Nvidiator's own
# speech dictionaries are separate.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import re

ENTRY_TYPE_ANYWHERE = 0
ENTRY_TYPE_WORD = 2
ENTRY_TYPE_REGEXP = 1


class SpeechDictEntry:
	def __init__(self, pattern, replacement, comment="", caseSensitive=True, type=ENTRY_TYPE_ANYWHERE):
		self.pattern, self.replacement, self.comment = pattern, replacement, comment
		self.caseSensitive, self.type = caseSensitive, type
		flags = 0 if caseSensitive else re.IGNORECASE
		if type == ENTRY_TYPE_REGEXP:
			tempPattern = pattern
		elif type == ENTRY_TYPE_WORD:
			tempPattern = r"\b" + re.escape(pattern) + r"\b"
		else:
			tempPattern = re.escape(pattern)
		self.compiled = re.compile(tempPattern, flags)

	def sub(self, text):
		return self.compiled.sub(self.replacement, text)


class SpeechDict(list):
	fileName = None

	def load(self, fileName):
		self.fileName = fileName
		self.clear()
		try:
			with open(fileName, encoding="utf_8_sig") as f:
				comment = ""
				for line in f:
					line = line.rstrip("\r\n")
					if not line or line.startswith("#"):
						comment = line[1:] if line else ""
						continue
					parts = line.split("\t")
					if len(parts) == 4:
						try:
							self.append(SpeechDictEntry(parts[0], parts[1], comment, parts[2] == "1", int(parts[3])))
						except (re.error, ValueError):
							pass
					comment = ""
		except OSError:
			pass

	def save(self, fileName=None):
		fileName = fileName or self.fileName
		if not fileName:
			return
		with open(fileName, "w", encoding="utf_8_sig") as f:
			for e in self:
				if e.comment:
					f.write("#%s\n" % e.comment)
				f.write("%s\t%s\t%s\t%s\n" % (e.pattern, e.replacement, int(e.caseSensitive), e.type))

	def sub(self, text):
		for e in self:
			try:
				text = e.sub(text)
			except re.error:
				pass
		return text


dictionaries = {"default": SpeechDict(), "voice": SpeechDict(), "temp": SpeechDict(), "builtin": SpeechDict()}
dictTypes = ("temp", "voice", "default", "builtin")


def processText(text):
	for t in dictTypes:
		text = dictionaries[t].sub(text)
	return text


def initialize():
	pass


def loadVoiceDict(synth):
	pass
