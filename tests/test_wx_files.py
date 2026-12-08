"""Desktop tests for Nvidiator's wx file pickers, drag and drop, and colour/font/find dialogs.

python3 tests/test_wx_files.py

Android's file picker is replaced by a fake that answers like FilePicker.java does (a list of local
paths), so this checks the wx side: FileDialog, DirDialog, FileSelector, the picker controls, a
FileDropTarget getting files from the "Drop files" button, a TextDropTarget getting clipboard text,
and the colour, font and find dialogs.
"""
import json, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "main", "python"))
os.environ.setdefault("HOME", tempfile.mkdtemp())
from nvidiator import bridge, androidApi

APPDIR = os.path.join(HERE, "..", "src", "main", "assets", "nvda")
fails = 0


def check(label, got, want):
    global fails
    ok = got == want
    if not ok:
        fails += 1
    print(("PASS " if ok else "FAIL ") + label + ": " + repr(got)[:200] + ("" if ok else "  wanted " + repr(want)))


class FakeService:
    def __init__(self):
        self.spoken = []
    def pySpeak(self, text, interrupt): self.spoken.append(text)
    def pyBeep(self, *a): pass
    def pyPlaySound(self, name): pass
    def pyPlayFile(self, path): pass
    def pyCancelSpeech(self): pass
    def pySpeechMode(self): return "talk"
    def pyGetClip(self): return "text from the clipboard"
    def pyCopyToClip(self, t): return True


assert bridge.init(APPDIR, "en") == "en"
svc = FakeService()
androidApi.setService(svc)
import wx
from wx import _files, _ui

tmp = tempfile.mkdtemp()
sample = os.path.join(tmp, "notes.txt")
open(sample, "w").write("hello")
sample2 = os.path.join(tmp, "more.txt")
open(sample2, "w").write("more")
requests = []
answer = {"paths": [sample]}


def fakePicker(req):
    requests.append(req)
    time.sleep(0.05)
    return dict(answer)


_files.testPicker = fakePicker


def onMain(fn, timeout=5):
    box = {}
    done = threading.Event()
    def run():
        try:
            box["v"] = fn()
        except Exception as e:
            import traceback; traceback.print_exc()
            box["e"] = e
        done.set()
    wx.CallAfter(run)
    done.wait(timeout)
    if "e" in box:
        raise box["e"]
    return box.get("v")


# --- wildcard parsing --------------------------------------------------------------------------
check("wildcard groups", _files.parseWildcard("Text files (*.txt)|*.txt|Logs|*.log;*.out"),
      [("Text files (*.txt)", ["*.txt"]), ("Logs", ["*.log", "*.out"])])
check("extensions, chosen group first", _files.extensionsFor("Text|*.txt|Logs|*.log;*.out", 1), ["log", "out", "txt"])
check("any file", _files.extensionsFor("Text|*.txt|All|*.*"), [])
check("filter index of a path", _files.filterIndexFor("Text|*.txt|Logs|*.log", "/x/a.log"), 1)

# --- FileDialog open ---------------------------------------------------------------------------
def openDialog():
    d = wx.FileDialog(None, "Import", wildcard="Text (*.txt)|*.txt", style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
    r = d.ShowModal()
    return r, d.GetPath(), d.GetFilename(), d.GetDirectory(), d.GetPaths()

r = onMain(openDialog)
check("open: OK", r[0], wx.ID_OK)
check("open: path", r[1], sample)
check("open: file name", r[2], "notes.txt")
check("open: folder", r[3], tmp)
check("open: request", (requests[-1]["mode"], requests[-1]["extensions"], requests[-1]["title"]), ("open", ["txt"], "Import"))
check("open: file readable", open(r[1]).read(), "hello")

# multiple
answer = {"paths": [sample, sample2]}
def openMany():
    d = wx.FileDialog(None, "Pick", style=wx.FD_OPEN | wx.FD_MULTIPLE)
    return d.ShowModal(), d.GetPaths(), d.GetFilenames()
r = onMain(openMany)
check("multiple: paths", r[1], [sample, sample2])
check("multiple: names", r[2], ["notes.txt", "more.txt"])
check("multiple: asked for many", requests[-1]["multiple"], True)

# cancel
answer = {"paths": []}
check("cancel: ID_CANCEL", onMain(lambda: wx.FileDialog(None, "x").ShowModal()), wx.ID_CANCEL)

# error: spoken, returns cancel, add-on keeps going
answer = {"error": "The chosen file could not be read: boom"}
svc.spoken.clear()
check("error: ID_CANCEL", onMain(lambda: wx.FileDialog(None, "x").ShowModal()), wx.ID_CANCEL)
check("error: spoken", any("boom" in s for s in svc.spoken), True)

# save
saved = os.path.join(tmp, "out", "export.csv")
os.makedirs(os.path.dirname(saved))
answer = {"paths": [saved]}
def saveDialog():
    d = wx.FileDialog(None, "Export", defaultFile="export", wildcard="CSV|*.csv", style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
    return d.ShowModal(), d.GetPath()
r = onMain(saveDialog)
check("save: path", r, (wx.ID_OK, saved))
check("save: request", (requests[-1]["mode"], requests[-1]["name"], requests[-1]["extensions"]), ("save", "export", ["csv"]))

# DirDialog, DirSelector, FileSelector
answer = {"paths": [tmp]}
r = onMain(lambda: (lambda d: (d.ShowModal(), d.GetPath()))(wx.DirDialog(None, "Folder")))
check("folder: path", r, (wx.ID_OK, tmp))
check("folder: mode", requests[-1]["mode"], "dir")
check("DirSelector", onMain(lambda: wx.DirSelector("Where?")), tmp)
answer = {"paths": [sample]}
check("FileSelector", onMain(lambda: wx.FileSelector("Open", default_extension="txt")), sample)
check("FileSelector extension", requests[-1]["extensions"], ["txt"])
check("LoadFileSelector", onMain(lambda: wx.LoadFileSelector("profile", ".ini")), sample)
answer = {"paths": []}
check("FileSelector cancel", onMain(lambda: wx.FileSelector("Open")), "")

# a picker opened from a dialog's own button handler, as add-ons do
answer = {"paths": [sample]}
class ImportDialog(wx.Dialog):
    def __init__(self):
        super().__init__(None, title="Importer")
        self.path = wx.TextCtrl(self)
        self.browse = wx.Button(self, label="Browse...")
        self.browse.Bind(wx.EVT_BUTTON, self.onBrowse)
    def onBrowse(self, evt):
        with wx.FileDialog(self, "Choose", wildcard="*.txt") as d:
            if d.ShowModal() == wx.ID_OK:
                self.path.SetValue(d.GetPath())

dlg = onMain(ImportDialog)
onMain(lambda: dlg.Show())
key = dlg._uid
_ui._displayed[key] = dlg
_ui.event(key, dlg.browse._uid, "click")
time.sleep(0.4)
check("browse button fills the path", onMain(lambda: dlg.path.GetValue()), sample)

# --- picker controls -----------------------------------------------------------------------------
gotEvents = []
class PickerPanel(wx.Dialog):
    def __init__(self):
        super().__init__(None, title="Pickers")
        self.fp = wx.FilePickerCtrl(self, message="Sound file", wildcard="*.wav")
        self.dp = wx.DirPickerCtrl(self, message="Folder")
        self.cp = wx.ColourPickerCtrl(self, colour=wx.Colour(255, 0, 0))
        self.fp.Bind(wx.EVT_FILEPICKER_CHANGED, lambda e: gotEvents.append(("file", e.GetPath())))
        self.dp.Bind(wx.EVT_DIRPICKER_CHANGED, lambda e: gotEvents.append(("dir", e.GetPath())))

pp = onMain(PickerPanel)
onMain(lambda: pp.Show())
_ui._displayed[pp._uid] = pp
node = json.loads(_ui.snapshot(pp._uid))
labels = [c.get("label") for c in node["children"]]
check("picker labels", labels[:3], ["Sound file: None", "Folder: None", "Colour: red"])
answer = {"paths": [sample]}
_ui.event(pp._uid, pp.fp._uid, "click")
time.sleep(0.4)
check("file picker path", onMain(lambda: pp.fp.GetPath()), sample)
check("file picker asked for .wav", requests[-1]["extensions"], ["wav"])
answer = {"paths": [tmp]}
_ui.event(pp._uid, pp.dp._uid, "click")
time.sleep(0.4)
check("picker events", gotEvents, [("file", sample), ("dir", tmp)])
node = json.loads(_ui.snapshot(pp._uid))
check("picker label after choosing", node["children"][0]["label"], "Sound file: notes.txt")

# --- drag and drop ---------------------------------------------------------------------------------
dropped = []
class Dropper(wx.FileDropTarget):
    def OnDropFiles(self, x, y, filenames):
        dropped.append(list(filenames))
        return True

class TextDropper(wx.TextDropTarget):
    def OnDropText(self, x, y, text):
        dropped.append(text)
        return True

class DropDialog(wx.Dialog):
    def __init__(self):
        super().__init__(None, title="Drop here")
        self.list = wx.ListBox(self, choices=["a"])
        self.list.SetDropTarget(Dropper())
        self.text = wx.TextCtrl(self)
        self.text.SetDropTarget(TextDropper())

dd = onMain(DropDialog)
onMain(lambda: dd.Show())
_ui._displayed[dd._uid] = dd
node = json.loads(_ui.snapshot(dd._uid))
kinds = [(c["type"], c.get("label")) for c in node["children"]]
check("drop buttons follow their controls", [k[0] for k in kinds], ["list", "button", "edit", "button"])
check("file drop label", kinds[1][1], "Drop files: choose files")
check("text drop label", kinds[3][1], "Drop text: paste from clipboard")
answer = {"paths": [sample, sample2]}
_ui.event(dd._uid, node["children"][1]["uid"], "click")
time.sleep(0.4)
check("files dropped", dropped[:1], [[sample, sample2]])
check("drop asked for many files", requests[-1]["multiple"], True)
_ui.event(dd._uid, node["children"][3]["uid"], "click")
time.sleep(0.4)
check("text dropped", dropped[1:], ["text from the clipboard"])

# DragAcceptFiles + EVT_DROP_FILES
dropEvents = []
class AcceptDialog(wx.Dialog):
    def __init__(self):
        super().__init__(None, title="Accept")
        self.DragAcceptFiles(True)
        self.Bind(wx.EVT_DROP_FILES, lambda e: dropEvents.append(e.GetFiles()))
ad = onMain(AcceptDialog)
onMain(lambda: ad.Show())
_ui._displayed[ad._uid] = ad
node = json.loads(_ui.snapshot(ad._uid))
answer = {"paths": [sample]}
_ui.event(ad._uid, node["children"][-1]["uid"], "click")
time.sleep(0.4)
check("EVT_DROP_FILES", dropEvents, [[sample]])

# a composite data object, as some add-ons use
class CompositeTarget(wx.DropTarget):
    def __init__(self):
        super().__init__()
        self.files = wx.FileDataObject()
        self.textObj = wx.TextDataObject()
        comp = wx.DataObjectComposite()
        comp.Add(self.files)
        comp.Add(self.textObj)
        self.SetDataObject(comp)
    def OnData(self, x, y, d):
        self.GetData()
        dropped.append(self.files.GetFilenames())
        return d
ct = CompositeTarget()
ct._deliver(files=[sample])
check("composite drop", dropped[-1], [sample])
check("drag source cancels", wx.DropSource(None).DoDragDrop(), wx.DragCancel)

# --- colour, font, find ---------------------------------------------------------------------------
check("colour by name", wx.Colour("orange").Get(False), (255, 165, 0))
check("colour html", wx.Colour("#102030").GetAsString(wx.C2S_HTML_SYNTAX), "#102030")
check("colour equality", wx.Colour(1, 2, 3) == (1, 2, 3, 255), True)

def colourDialog():
    data = wx.ColourData()
    data.SetColour(wx.Colour(0, 0, 255))
    d = wx.ColourDialog(None, data)
    d._names.SetSelection(d._names.GetItems().index("green"))
    d._onName(None)
    d.TransferDataFromWindow()
    return d.GetColourData().GetColour().Get(False)
check("colour dialog picks a name", onMain(colourDialog), (0, 255, 0))

def fontDialog():
    data = wx.FontData()
    data.SetInitialFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
    d = wx.FontDialog(None, data)
    d._bold.SetValue(True)
    d._size.SetValue(18)
    d.TransferDataFromWindow()
    f = d.GetFontData().GetChosenFont()
    return f.GetPointSize(), f.GetWeight() == wx.FONTWEIGHT_BOLD
check("font dialog", onMain(fontDialog), (18, True))

found = []
class Viewer(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Viewer")
        self.Bind(wx.EVT_FIND, lambda e: found.append(("find", e.GetFindString(), bool(e.GetFlags() & wx.FR_DOWN))))
        self.Bind(wx.EVT_FIND_NEXT, lambda e: found.append(("next", e.GetFindString())))
        self.Bind(wx.EVT_FIND_CLOSE, lambda e: found.append(("close",)))
v = onMain(Viewer)
def findIt():
    data = wx.FindReplaceData(wx.FR_DOWN)
    fd = wx.FindReplaceDialog(v, data, "Find")
    fd._findCtl.SetValue("donkey")
    fd._findBtn._uiEvent("click", "")
    fd._findBtn._uiEvent("click", "")
    fd._closeFind()
    return data.GetFindString()
check("find dialog data", onMain(findIt), "donkey")
check("find events reach the parent", found, [("find", "donkey", True), ("next", "donkey"), ("close",)])

# printing still answers Cancel
check("print dialog cancels", onMain(lambda: wx.PrintDialog(None).ShowModal()), wx.ID_CANCEL)

print("\n%d failed" % fails if fails else "\nall passed")
sys.exit(1 if fails else 0)
