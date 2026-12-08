# Nvidiator Android: NVDA's textUtils.uniscribe. NVDA asks Windows' Uniscribe for character
# boundaries; this splits at base characters, keeping combining marks, variation selectors and
# zero-width joiner sequences with the character before them.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import unicodedata
from typing import Generator


def _joins(ch: str, prev: str) -> bool:
	if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Mc"):
		return True
	o = ord(ch)
	if 0xFE00 <= o <= 0xFE0F or 0x1F3FB <= o <= 0x1F3FF or 0xE0020 <= o <= 0xE007F or o == 0x200D:
		return True
	return prev == "\u200d"


def splitAtCharacterBoundaries(text: str) -> Generator[str, None, None]:
	if not text:
		return
	cur = text[0]
	for ch in text[1:]:
		if _joins(ch, cur[-1]):
			cur += ch
		else:
			yield cur
			cur = ch
	yield cur
