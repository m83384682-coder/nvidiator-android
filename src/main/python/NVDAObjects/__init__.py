# Nvidiator Android: NVDA objects for add-ons. Each one describes an Android on-screen item with
# NVDA's own properties (role, states, name, value, description, positionInfo), built with the
# same role and state mapping Nvidiator speaks with. Their properties are a snapshot; parent,
# children, next and previous follow the live Android items.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import baseObject
import controlTypes  # noqa: F401 (add-ons read NVDAObjects.controlTypes, as in NVDA)
import textInfos  # noqa: F401


class NVDAObject(baseObject.ScriptableObject):
	def __init__(self, role=None, states=None, name="", value=None, description="", windowClassName="",
			appName="", positionInfo=None, roleText=None, node=None, parent=None):
		super().__init__()
		import controlTypes

		self.role = role if role is not None else controlTypes.Role.UNKNOWN
		self.states = set(states or ())
		self.name = name or ""
		self.value = value
		self.description = description or ""
		self.windowClassName = windowClassName or ""
		self.positionInfo = positionInfo or {}
		self.roleText = roleText
		self.keyboardShortcut = ""
		self.location = None
		self.isFocusable = True
		self.hasFocus = True
		self.processID = 0
		self.windowHandle = 0
		self.windowControlID = 0
		if parent is not None:
			self.parent = parent
		self.treeInterceptor = None
		self._node = node
		import appModuleHandler

		self.appModule = appModuleHandler.AppModule(appName=appName)

	@property
	def roleTextOrName(self):
		return self.roleText or self.role.displayString

	def __repr__(self):
		return "<NVDAObject role=%s name=%r>" % (getattr(self.role, "name", self.role), self.name)

	# --- the live Android item behind this object -------------------------------------------

	@classmethod
	def fromAndroidNode(cls, node):
		"""An NVDA object for a live AccessibilityNodeInfo, or None."""
		if node is None:
			return None
		import json

		from nvidiator import androidApi

		try:
			info = json.loads(str(androidApi._svc().pyNodeJson(node)))
		except Exception:
			info = {}
		return cls.fromNodeInfo(info, node=node)

	def __getattr__(self, name):
		# Lazy tree properties from the Android item, so obj.parent and obj.children work.
		if name in ("parent", "children", "firstChild", "lastChild", "next", "previous", "childCount"):
			return self._tree(name)
		raise AttributeError(name)

	def _tree(self, name):
		node = self.__dict__.get("_node")
		if node is None:
			return [] if name == "children" else (0 if name == "childCount" else None)
		try:
			if name == "parent":
				return NVDAObject.fromAndroidNode(node.getParent())
			count = node.getChildCount()
			if name == "childCount":
				return count
			if name == "children":
				return [c for c in (NVDAObject.fromAndroidNode(node.getChild(i)) for i in range(count)) if c]
			if name == "firstChild":
				return NVDAObject.fromAndroidNode(node.getChild(0)) if count else None
			if name == "lastChild":
				return NVDAObject.fromAndroidNode(node.getChild(count - 1)) if count else None
			parent = node.getParent()
			if parent is None:
				return None
			for i in range(parent.getChildCount()):
				if parent.getChild(i) == node:
					j = i + 1 if name == "next" else i - 1
					if 0 <= j < parent.getChildCount():
						return NVDAObject.fromAndroidNode(parent.getChild(j))
					return None
		except Exception:
			return None
		return None

	def makeTextInfo(self, position="all"):
		import textInfos

		return _ObjectTextInfo(self, position)

	def doAction(self, index=None):
		"""Clicks the item, as NVDA's default action."""
		from nvidiator import androidApi

		node = self.__dict__.get("_node")
		if node is None or not androidApi.doAction(node, "click"):
			raise NotImplementedError

	def setFocus(self):
		from nvidiator import androidApi

		node = self.__dict__.get("_node")
		if node is not None:
			androidApi.doAction(node, "focus")

	def scrollIntoView(self):
		pass

	@property
	def isInForeground(self):
		return True

	def reportFocus(self):
		import speech
		from controlTypes import OutputReason

		speech.speakObject(self, OutputReason.FOCUS)

	def event_gainFocus(self):
		self.reportFocus()

	@classmethod
	def fromNodeInfo(cls, n: dict, node=None):
		"""An NVDA object for a node as Nodes.toJson describes it."""
		from nvidiator import androidRoles

		props = androidRoles.propertiesForNode(n)
		pos = {}
		if props.get("positionInfo_indexInGroup"):
			pos["indexInGroup"] = props["positionInfo_indexInGroup"]
			pos["similarItemsInGroup"] = props.get("positionInfo_similarItemsInGroup", 0)
		if props.get("positionInfo_level"):
			pos["level"] = props["positionInfo_level"]
		obj = cls(
			role=props.get("role"),
			states=props.get("states"),
			name=props.get("name", ""),
			value=props.get("value"),
			description=props.get("description", ""),
			windowClassName=n.get("cls", ""),
			appName=n.get("pkg", ""),
			positionInfo=pos,
			roleText=props.get("roleText"),
			node=node,
		)
		b = n.get("bounds")
		if b and len(b) == 4:
			from locationHelper import RectLTWH

			obj.location = RectLTWH(*[int(v) for v in b])
		return obj


class _ObjectTextInfo:
	"""The object's text as a TextInfo, for add-ons that read obj.makeTextInfo(...).text."""

	def __init__(self, obj, position):
		self.obj = obj
		self.text = " ".join(str(p) for p in (obj.name, obj.value) if p)
		self.bookmark = 0

	def copy(self):
		return _ObjectTextInfo(self.obj, "all")

	def expand(self, unit):
		pass

	def collapse(self, end=False):
		pass

	def move(self, unit, direction, endPoint=None):
		return 0

	def compareEndPoints(self, other, which):
		return 0

	def getTextWithFields(self, formatConfig=None):
		return [self.text]

	def updateCaret(self):
		pass

	def updateSelection(self):
		pass

	@property
	def isCollapsed(self):
		return not self.text

	@property
	def NVDAObjectAtStart(self):
		return self.obj


# NVDA's Windows object classes, so add-ons that import them still load. Android items are never
# instances of these, so checks such as isinstance(obj, IAccessible) are simply False.
class Window(NVDAObject):
	pass


from . import behaviors  # noqa: E402, F401 (NVDAObjects.behaviors, as add-ons reach it)


def _makeTextInfoClass():
	import textInfos
	import textInfos.offsets

	class NVDAObjectTextInfo(textInfos.offsets.OffsetsTextInfo):
		"""As in NVDA: text review of an object's basic text (its name, value and so on)."""

		locationText = None
		encoding = None

		def _get_unit_mouseChunk(self):
			return textInfos.UNIT_STORY

		def _getStoryText(self):
			obj = self.obj
			return getattr(obj, "basicText", None) or " ".join(
				x for x in (getattr(obj, "name", ""), getattr(obj, "value", "")) if x
			)

		def _getStoryLength(self):
			return len(self._getStoryText())

		def allowMoveToUnitOffsetPastEnd(self, unit):
			return False

	return NVDAObjectTextInfo


def __getattr__(name):
	# Built on first use: textInfos imports parts of NVDAObjects' world.
	if name == "NVDAObjectTextInfo":
		cls = _makeTextInfoClass()
		globals()[name] = cls
		return cls
	raise AttributeError(name)
