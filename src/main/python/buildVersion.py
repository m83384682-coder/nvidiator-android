# Nvidiator Android: NVDA's buildVersion for add-ons. Nvidiator follows NVDA 2025.3.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
name = "NVDA"
version_year = 2025
version_major = 3
version_minor = 0
version_build = 0
versionWithoutBuild = "%d.%d.%d" % (version_year, version_major, version_minor)
version = "%d.%d" % (version_year, version_major)
version_detailed = versionWithoutBuild
updateVersionType = None


def formatBuildVersionString():
	return version_detailed


def formatVersionForGUI(year, major, minor):
	return "%d.%d.%d" % (year, major, minor) if minor else "%d.%d" % (year, major)
