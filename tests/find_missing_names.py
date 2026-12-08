"""Lists names add-ons use from NVDA modules that Nvidiator's stand-ins do not have yet.

python3.11 tests/find_missing_names.py [unpacked-addons-dir] [addon-name-prefix]
A static scan: "from mod import a, b" and "mod.attr" for modules Nvidiator provides.
"""
import importlib, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "main", "python"))
os.environ.setdefault("HOME", tempfile.mkdtemp())
from nvidiator import bridge
bridge.init(os.path.join(HERE, "..", "src", "main", "assets", "nvda"), "en")
from nvidiator import winStubs

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "addon-tests", "all")
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
FROM = re.compile(r"^\s*from\s+([A-Za-z_][\w.]*)\s+import\s+\(?([^#\n]*(?:\n[^)#]*\))?)", re.M)
IMPORT = re.compile(r"^\s*import\s+([A-Za-z_][\w.]*)(?:\s+as\s+(\w+))?", re.M)
missing = {}


def ours(mod):
    if winStubs.isWindowsModule(mod):
        return None
    try:
        m = importlib.import_module(mod)
    except Exception:
        return None
    f = getattr(m, "__file__", "") or ""
    return m if "src/main/python" in f.replace(os.sep, "/") and "/wx/" not in f else None


for addon in sorted(os.listdir(SRC)):
    if ONLY and not addon.startswith(ONLY):
        continue
    for root, ds, fs in os.walk(os.path.join(SRC, addon)):
        for f in fs:
            if not f.endswith(".py"):
                continue
            s = open(os.path.join(root, f), errors="ignore").read()
            aliases = {}
            for mod, alias in IMPORT.findall(s):
                aliases[alias or mod] = mod
            for mod, names in FROM.findall(s):
                m = ours(mod)
                if m is None:
                    continue
                for n in re.split(r"[,()\s]+", names):
                    n = n.split(" as ")[0].strip()
                    if n and n != "*" and n.isidentifier() and not hasattr(m, n):
                        try:
                            importlib.import_module(mod + "." + n)
                        except Exception:
                            missing.setdefault(mod + "." + n, set()).add(addon)
            for name, mod in aliases.items():
                m = ours(mod)
                if m is None:
                    continue
                for attr in set(re.findall(r"\b%s\.([A-Za-z_]\w*)" % re.escape(name), s)):
                    if not hasattr(m, attr):
                        try:
                            importlib.import_module(mod + "." + attr)
                        except Exception:
                            missing.setdefault(mod + "." + attr, set()).add(addon)
for k in sorted(missing, key=lambda k: (-len(missing[k]), k)):
    print("%-55s %s" % (k, ", ".join(sorted(missing[k]))))
