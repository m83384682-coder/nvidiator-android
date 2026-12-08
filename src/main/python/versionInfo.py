# Nvidiator Android: NVDA's versionInfo for add-ons. Nvidiator follows NVDA 2025.3, so add-ons
# compare against that version.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
from buildVersion import *  # noqa: F401, F403
from buildVersion import formatBuildVersionString, version, version_year, version_major, version_minor, version_build  # noqa: F401

longName = _("NonVisual Desktop Access")
description = _("A free and open source screen reader for Microsoft Windows")
url = "https://www.nvaccess.org/"
copyrightYears = "2006-2025"
copyright = _("Copyright (C) {years} NVDA Contributors").format(years=copyrightYears)
publisher = "NV Access"
aboutMessage = _("Nvidiator Android: an unofficial experimental port of NVDA to Android. Not affiliated with NV Access.")
updateVersionType = None
isTestVersion = False
isUpdate = False
