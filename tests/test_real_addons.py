"""Loads real add-ons from the NVDA Add-on Store on the desktop (run with Python 3.11+).

python3 tests/test_real_addons.py [addon-dir]

Installs every .nvda-addon in addon-dir (default ../addon-tests next to the project), restarts
the add-on system, and reports which loaded and which were turned off, with the plain reason.
navSounds must load, open its settings panel, and play a sound through nvwave.WavePlayer.
"""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "main", "python"))
os.environ.setdefault("HOME", tempfile.mkdtemp())
from nvidiator import bridge, androidApi

APPDIR = os.path.join(HERE, "..", "src", "main", "assets", "nvda")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "addon-tests")
fails = 0


def check(label, got, want):
    global fails
    ok = got == want
    if not ok:
        fails += 1
    print(("PASS " if ok else "FAIL ") + label + ": " + repr(got)[:300] + ("" if ok else "  wanted " + repr(want)))


class FakeService:
    def __init__(self):
        self.spoken, self.beeps, self.files, self.pcm = [], [], [], []
        self._next = 0
    def pySpeak(self, text, interrupt): self.spoken.append(text)
    def pyBeep(self, hz, ms, l, r): self.beeps.append((hz, ms))
    def pyPlaySound(self, name): self.files.append(name)
    def pyPlayFile(self, path): self.files.append(path)
    def pyCancelSpeech(self): pass
    def pySpeechMode(self): return "talk"
    def pyPcmOpen(self, ch, rate, bits):
        self._next += 1
        return self._next
    def pyPcmFeed(self, h, data): self.pcm.append((h, len(data)))
    def pyPcmStop(self, h): pass
    def pyPcmClose(self, h): pass
    def pyPcmSetVolume(self, h, v): pass
    def pyGetClip(self): return "clip text"
    def pyCopyToClip(self, t): self.clip = t; return True
    def pyGetFocus(self): return None
    def pyGetNavigator(self): return None
    def pyGetForeground(self): return None


assert bridge.init(APPDIR, "en") == "en"
svc = FakeService()
androidApi.setService(svc)
import addonHandler

tmp = tempfile.mkdtemp()
addonsDir = os.path.join(tmp, "addons")
addonHandler.initialize(addonsDir)
bundles = sorted(f for f in os.listdir(SRC) if f.endswith(".nvda-addon"))
only = os.environ.get("ONLY")
if only:
    bundles = [b for b in bundles if b.startswith(only)]
for b in bundles:
    try:
        addonHandler.installBundle(os.path.join(SRC, b))
    except Exception as e:
        print("INSTALL FAILED", b, e)
failed = json.loads(addonHandler.restart())
running = sorted(a.name for a in addonHandler.getRunningAddons())
print("RUNNING (%d): %s" % (len(running), ", ".join(running)))
for f in failed:
    print("TURNED OFF: %s: %s" % (f["name"], f["reason"]))

if not only or "navSounds".startswith(only):
    check("navSounds running", "navSounds" in running, True)
    import config, gui
    from gui import settingsDialogs
    from wx import _ui as wxui
    titles = [t for _i, t in json.loads(wxui.settingsCategories())]
    print("settings categories from add-ons:", titles)
    check("navSounds settings category", any("avigation" in t or "ound" in t for t in titles), True)
    # A focus event should play a navigation sound through WavePlayer.
    time.sleep(1.5)  # background sound loader
    before = len(svc.pcm)
    addonHandler.dispatchEvent("gainFocus", json.dumps({"cls": "android.widget.Button", "name": "OK", "clickable": True, "focusable": True}))
    time.sleep(0.5)
    check("navSounds played PCM on focus", len(svc.pcm) > before, True)
    from nvidiator import bridge as br
    said = br.describe(json.dumps({"cls": "android.widget.Button", "name": "OK", "clickable": True, "focusable": True}))
    print("describe with navSounds:", repr(said))
    check("navSounds keeps the name", said.startswith("OK"), True)

if not only or "advanced_audio_themes".startswith(only):
    check("advanced_audio_themes running", "advanced_audio_themes" in running, True)
    time.sleep(2.0)  # theme loading
    before = len(svc.pcm), len(svc.files)
    for cls, name in (("android.widget.Button", "OK"), ("android.widget.CheckBox", "Wi-Fi"), ("android.widget.EditText", "Search")):
        addonHandler.dispatchEvent("gainFocus", json.dumps({"cls": cls, "name": name, "clickable": True, "focusable": True, "bounds": [100, 200, 300, 80]}))
        time.sleep(0.6)
    after = len(svc.pcm), len(svc.files)
    print("audio themes: pcm feeds", before[0], "->", after[0], "files", before[1], "->", after[1])
    check("advanced_audio_themes played a sound on focus", after[0] > before[0] or after[1] > before[1], True)

# The pure-Python stand-in for Steam Audio: a sound at the left of the screen is louder on the left.
from nvidiator import addonCompat
import array as _arr
sa = addonCompat._StereoAudio(); sa.initialize(44100)
pcm = _arr.array("h"); pcm.frombytes(sa.process_sound([0.5] * 100, -80.0, 0.0))
check("stereo stand-in pans left", abs(pcm[0]) > abs(pcm[1]) * 3, True)
pcm = _arr.array("h"); pcm.frombytes(sa.process_sound([0.5] * 100, 80.0, 0.0))
check("stereo stand-in pans right", abs(pcm[1]) > abs(pcm[0]) * 3, True)
check("stereo stand-in reverb lengthens the sound", len(sa.apply_reverb(pcm.tobytes())) > len(pcm.tobytes()), True)

print("%d failed" % fails)
sys.exit(1 if fails else 0)
