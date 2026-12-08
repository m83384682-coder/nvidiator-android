# Nvidiator Android: unicodedata2 for add-ons (such as charInfo) that bundle it as a Windows-only
# compiled module. Python's own unicodedata has the same functions, from the Unicode version this
# Python was built with.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
from unicodedata import *  # noqa: F401,F403
from unicodedata import unidata_version, ucd_3_2_0  # noqa: F401
