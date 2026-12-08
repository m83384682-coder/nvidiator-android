# Nvidiator Android: NVDA's config.configSections.registerSection for add-ons.
# Based on NVDA's config/configSections.py, Copyright (C) NV Access Limited. Part of Nvidiator
# Android, an unofficial experimental port of NVDA to Android. Not affiliated with NV Access.
# Covered by the GNU General Public License, version 2.
from typing import Any

from logHandler import log

from .configSpec import confspec

_customSections: dict[str, dict[str, Any]] = {}


def registerSection(sectionName: str, sectionSpec: dict[str, Any], isBaseOnly: bool = False) -> None:
	"""Adds an add-on's section, with its defaults, to config.conf."""
	if not isinstance(sectionSpec, dict):
		raise TypeError("sectionSpec must be a dict")
	if sectionName in confspec:
		log.debugWarning("Registering custom section %r that is already registered." % sectionName)
	confspec[sectionName] = sectionSpec
	_customSections[sectionName] = {"spec": sectionSpec, "isBaseOnly": isBaseOnly}
	if isBaseOnly:
		from . import ConfigManager

		ConfigManager.BASE_ONLY_SECTIONS.add(sectionName)


def unregisterSection(sectionName: str) -> None:
	_customSections.pop(sectionName, None)
