# Nvidiator Android: NVDA's treeInterceptorHandler for add-ons. Android has no browse-mode
# document buffers, so no object has a tree interceptor; add-ons that subclass TreeInterceptor
# or check obj.treeInterceptor still load.
# Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
# Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
import baseObject
import extensionPoints

runningTable = set()
post_browseModeStateChange = extensionPoints.Action()


class TreeInterceptor(baseObject.ScriptableObject):
	shouldTrapNonCommandGestures = False
	isReady = True
	passThrough = False

	def __init__(self, rootNVDAObject=None):
		super().__init__()
		self.rootNVDAObject = rootNVDAObject

	def terminate(self):
		pass

	def __contains__(self, obj):
		return False


class DocumentTreeInterceptor(TreeInterceptor):
	pass


class RootProxyTextInfo:
	pass


def getTreeInterceptor(obj):
	return None


def update(obj, force=False):
	return None


def cleanup():
	pass
