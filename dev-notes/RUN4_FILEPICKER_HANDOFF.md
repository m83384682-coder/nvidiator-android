# Run 4 handoff: real file pickers, drag and drop, colour/font/find dialogs

Status: code written, desktop test written, APK NOT rebuilt, nothing tested on a phone.

## New / changed files (nvidiator-android/src/main)
- python/wx/_files.py (new): wildcard -> extensions, pick() that calls FilePicker.java from a worker thread and runs the wx nested loop while waiting; speaks errors; testPicker hook for desktop tests.
- python/wx/_dialogs.py: FileDialog, DirDialog, FileSelector, DirSelector, Load/SaveFileSelector now open Android's picker. Only PrintDialog/PageSetupDialog still return Cancel.
- python/wx/_pickers.py (new): ColourDialog, FontDialog, FindReplaceDialog (events go to parent), ColourData/FontData/FindReplaceData, FontEnumerator, File/Dir/Colour/FontPickerCtrl, DropTarget/FileDropTarget/TextDropTarget/DataObjectComposite/FileDataObject, DropSource (returns DragCancel), DragAcceptFiles + EVT_DROP_FILES. A window with a drop target gets a "Drop files: choose files" button (opens picker) or "Drop text: paste from clipboard".
- python/wx/_node.py: emits the drop button after a control/window that has a drop target.
- python/wx/__init__.py: real Colour (names, #hex, rgb()), real Font, FD_/DD_ constants; removed inert names now provided by _pickers.
- python/wx/_windows.py: imports from _pickers.
- python/wx/_text.py: SpinCtrl init used builtins min/max (shadowed by min=/max= params).
- java/.../FilePicker.java (new): SAF open (copies into files/picked/), save (CREATE_DOCUMENT + FileObserver copies back on every write), folder (OPEN_DOCUMENT_TREE, copies in with 256 MB / 5000 file cap, copies adds/changes back, never deletes).
- java/.../FilePickerActivity.java (new) + AndroidManifest.xml entry (translucent, not exported).
- tests/test_wx_files.py (new desktop test).

## Not verified
- Final result of tests/test_wx_files.py and the regression suites after the last fixes was not confirmed.
- Java not compiled; APK not built or signed.

## Next steps
1. Run tests/test_wx_files.py and the existing suites; fix failures.
2. Build the APK, check the Java compiles, install, try an add-on's Browse button.
3. Queued for the final stage: Add-on Store "Built-ins" section with two bundled globalPlugin add-ons:
   - Vibes: haptics through Vibrator (focus, gestures, errors, edges), own settings panel (on/off, strength/pattern).
   - Auto skipper: YouTube only (com.google.android.youtube), event-driven on window content changes, find the Skip ad/Skip ads node by view id or label, ACTION_CLICK, tap its bounds as fallback, no polling, settings toggle, optional "Ad skipped" announcement.
