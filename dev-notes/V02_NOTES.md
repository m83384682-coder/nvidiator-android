# v0.2 working notes (context saver)
Project: /home/sprite/nvdroid/nvidiator-android ; publish: /home/sprite/gh-publish/nvidiator-android (git, deploy key remote)
Release workflow template from v0.1: /home/sprite/gh-publish/nv-rel01/release.yml + notes.md

## TODO
- [ ] README tested-by-author note
- [ ] auto-scroll setting (moveInFlow end -> ACTION_SCROLL_FORWARD/BACKWARD, then refetch)
- [ ] console bigger input, buttons always visible
- [ ] gestures L-R clear edit, R-L paste
- [ ] gesture customization (Input gestures screen)
- [ ] add-on manager (Python addonHandler shims, import .nvda-addon zip, warn)
- [ ] more sounds (dialogs etc.)
- [ ] welcome dialog verbatim first run
- [ ] extra settings list
- [ ] BUG screen locked announce (SCREEN_OFF/ON/USER_PRESENT receiver)
- [ ] BUG PIN entry quiet (password text change from<0, keyguard)
- [ ] BUG speech interrupt on double tap / hold (setting default ON)
- [ ] other quirks
- [ ] versionCode/versionName bump
- [ ] tests, build, checks, publish, verify

## Done log

## Session 2 progress (continue task, 2026-11-10 23:45)
- DONE: bridge UI strings for welcome, Input gestures, Add-on Store, new settings (_UI_PSTRINGS for pgettext).
- DONE: Python add-on support: addonHandler.py rewritten (install/enable/disable/remove/restart, load globalPlugins,
  plain failure reasons, auto-disable on load or script error, state in .state.json), stand-ins: inputCore,
  scriptHandler, globalPluginHandler, appModuleHandler, garbageHandler, ui, speech, tones, nvwave, api.
  androidApi.playFile -> needs Java pyPlayFile.  tests/test_addons.py passes (0 failed).
- NEXT: Java wiring in NvidiatorService (TapTracker, GestureMap, new commands, lock receiver, PIN fix,
  addon init + gestures), new activities (Welcome, InputGestures, AddonStore), settings categories, console layout.

## Session 3 (finish task, 2026-11-11 00:20) - recorded from session 2 result
Session 2 ALSO did Java wiring in NvidiatorService (uncompiled): WhatsApp double-tap/hold interrupt (TapTracker),
custom gestures (GestureMap, addon gestures first, menu fallback swipe down-right), new commands (clear edit, paste,
copy, cut, select all, scroll fwd/back, toggles autoscroll/interrupt/saycap), auto-scroll, lock screen announcements
(Screen off/Screen locked/Unlocked), PIN star on unanswered key press + navigator stays on key + digit->dot not 2nd char,
cap pitch/cap/beep, typed-character interrupt, connected/disconnected/copy/paste sounds.
Backup of service pre-session2: /home/sprite/nvdroid/NvidiatorService.java.pre-session2
NEXT: InputGestures + AddonStore activities (referenced), compile, PIN lightweight review, addon events, welcome,
settings categories, console layout, extras, README, version 0.2, release.
- S3 DONE: InputGesturesActivity + AddonStoreActivity written, manifest entries, duplicate methods removed; assembleDebug BUILD SUCCESSFUL (23s).
- S3 DONE: PIN lightweight: cached star text (no python per key), one star per press (dedupe fallback vs late password event), click never delayed.
- S3 DONE: add-on events (gainFocus/loseFocus/becomeNavigatorObject/foreground/stateChange/valueChange/nameChange) via eventHandler.py + NVDAObjects stand-ins; speech package (extensions pre_speech/filter_speechSequence, commands Wave/Beep); nvwave decide_playWaveFile + abs wav paths; tones decide_beep; Java: Addons.wants/event/speakThrough/refreshWanted; service speak() routes via python only when hooks; pySpeak->speakDirect. tests/test_soundpack.py passes.
- S3 DONE: settings categories (list -> panel, Back returns), console bigger box + 2 button rows, WelcomeActivity (first run; checkbox default off thereafter). Compiles.
- S3 DONE: read clipboard (ClipboardActivity, NVDA+C), sleep mode per app (NVDA+Shift+S), current x2 = spell. Existing: speechMode, symbolLevel, time/date, battery, title, text review char/word/line. NOT DONE -> 0.3: speech dictionaries.
- S3 DONE: menu entries for Input gestures (Preferences) / Add-on Store (Tools); version 0.2.0 (code 2); README updated in gh-publish; APKs built + signed (dd3efeea) + align 16 ok; tests 39/9/36/28 pass. NEXT: sync to gh-publish, scan, push, release.
- S3 RELEASED: v0.2 pre-release https://github.com/m83384682-coder/nvidiator-android/releases/tag/v0.2 (main 6879b36). Assets downloaded back, byte-identical. Temp branch deleted; only main + tags v0.1, v0.2.
## V03 (task 'Nvidiator Android v0.3 + release', started 2026-11-11 00:57)
Priority: 9 direct boot core, 1 PIN (Android's own feedback, faster), 2 faster scroll, 6 wrap/next-element (default ON),
8 multiline console, 4 add-on compat (wx/gui/config spec/etc + real sound add-on), then 5 web tables, 3 sounds, 7 NVDA touches, 10 dicts.
Plan 9: Prefs -> device-protected storage (migrate); Python only after unlock (ACTION_USER_UNLOCKED); cache messages json in DE storage;
 bundle eSpeak NG TtsService (com.reecedunn.espeak, directBootAware, libttsespeak.so from /home/sprite/espeak-ng/android build) as fallback engine when locked.
- V03 log:
  - DONE (compiles): 9 direct boot: Prefs in DE storage (+migration), service+NvdaMenuActivity directBootAware, Python/add-ons start on ACTION_USER_UNLOCKED,
    messages cache json in DE, bundled eSpeak NG TtsService (com.reecedunn.espeak, jniLibs libttsespeak.so, raw/espeakdata.zip), Speech falls back to own engine
    when engine fails/5s timeout, handover to phone synth after unlock (waits for current utterance).
  - DONE: 1 PIN: speak Android's reported char (digit or dot) at once, fallback star after 180ms only if no event.
  - DONE: 2 scroll: whenScrolled() reacts to TYPE_VIEW_SCROLLED (+40ms settle), 350ms fallback.
  - DONE: 6 wrapNext pref (default on) FlowLogic.edgeTarget, Nodes.inWebView, settings + command wrapNext.
  - DONE: 8 console list of line TextViews, ConsoleFormat (tests/java/run.sh: 31 pass).

## TODO 0.3
- NVDA speech dictionaries (default + temporary) with NVDA's dialog wording.
- Device testing feedback for 0.2 (add-ons on device, PIN, tap interrupt, auto-scroll, clipboard, sleep).
  - IN PROGRESS 4: python/wx/__init__.py written (constants, CallAfter main thread, CallLater, events, helpers, clipboard).
    NEXT: python/wx/_windows.py (Window tree, controls, sizers, dialogs, menus, _ui bridge -> Java AddonUiActivity renders JSON,
    events back via wx._ui.event on new threads), wx/adv.py html.py lib/, gui package (mainFrame, settingsDialogs.SettingsPanel/NVDASettingsDialog.categoryClasses,
    guiHelper, message, nvdaControls), config.conf spec+add-on sections persisted, nvwave.WavePlayer -> Java pyPlayPcm (AudioTrack),
    speech.speech.getPropertiesSpeech hook, queueHandler/core/versionInfo/buildVersion/textInfos/keyboardHandler/braille stand-ins.
    navSounds (addon-tests/navSounds.nvda-addon, v from store) MUST load and play sounds (user asked explicitly). Add-on UIs must be usable (user asked).
    Test add-ons downloaded to /home/sprite/nvdroid/addon-tests/*.nvda-addon (sha256 verified).
  - build1 (after items 9,1,2,6,8) assembleDebug EXIT 0.
## V03 job 1 (continue) log, 2026-11-11 02:06
  - saved wx/_base.py (EvtHandler, Timer, App, runNestedUntil nested loop for modal on wx main thread)
  - saved wx/_window.py (Window tree, ids, labels, Show/Enable/Destroy/SetFocus, _fire/_dispatch up parents, Close)
  - saved wx/_node.py (layout no-ops, JSON: orderedChildren by sizer, childNodes, static text labels next input)
  - saved wx/_sizers.py (Sizer/BoxSizer/StaticBoxSizer(_box)/Grid*/StdDialogButtonSizer, order only)
  - saved wx/_controls.py, _text.py, _lists.py, _listctrl.py, _toplevel.py (Frame/Dialog, ShowModal nested loop, EndModal, Back=cancel button), _containers.py (Panel/ScrolledPanel/Notebook), _menus.py (Menu/MenuBar/popup screen), _dialogs.py (MessageBox/TextEntry/SingleChoice/Progress/File=cancel), _windows.py (re-exports + TreeCtrl)
  - saved wx/adv.py, wx/html.py, wx/lib/* (scrolledpanel, expando, intctrl, buttons, mixins.listctrl, newevent). Smoke test OK: dialog JSON, text/check/select/OK events, ShowModal result, MessageBox from other thread + Back=No, PopupMenu on main thread -> EVT_MENU.
  - JSON node types: dialog/frame/menu (top: uid,title,modal,children,menus,status,focus,error) ; text(labelFor) button(default,stock) check(toggle) radio box(children) line gauge(value,max) link(url) edit(value,multiline,password,readonly,hint) number(value,min,max,decimals) slider choice(items,selection) combo(+value,editable) list(+multiple,selected) checklist(+checked[]) radiogroup(+hidden) table(items,columns) notebook(items,selection,children=[page]) panel(children) menuitem(checked,submenu). Common: uid,label,enabled(false only),help.
  - Event kinds Java->_ui.event: click, check(1/0), text, enter, value, select(i), activate(i), checkitem(i:1/0), page(i), cancel(Back), closed(screen gone), menu(i for menubar).
  - saved Java AddonUiActivity (open/close/refresh statics, worker thread, Back=cancel, closed on destroy), AddonUiViews (in-place update by signature, debounced text, focus restore), AddonUiControls, AddonUiInputs; manifest + strings addon_activate/addon_tab_selected; NvdaPy.appContext
  - saved gui/__init__.py (mainFrame prePopup/postPopup/popupSettingsDialog, sysTrayIcon tools/preferences menus + addonItems/runItem, runScriptModalDialog, contextHelp/dpiScalingHelper/blockAction), gui/guiHelper.py, gui/message.py, gui/settingsDialogs.py (SettingsPanel, SettingsDialog, NVDASettingsDialog.categoryClasses, _PanelHost OK=isValid/onSave/postSave/conf.save, Cancel/Back=onDiscard), gui/nvdaControls.py
  - SettingsActivity: addAddonCategories() buttons from _ui.settingsCategories ([i,title]) -> openSettingsPanel(i,title) on a thread, error Toast; string addon_settings_failed
## V03 job 1 run 3 (2026-11-16 11:05) "back in business"
Order: finish job 1 (config.conf add-on sections, nvwave.WavePlayer->pyPlayPcm, stand-ins queueHandler/core/versionInfo/buildVersion/textInfos/keyboardHandler/braille, navSounds load test, tests, compile)
then tester bugs: 3 paste, 2 add-on clipboard api, 6 VIBRATE perm, 4 lift-to-type double letters, 7 NVDA menu as overlay (not activity), 1 missed web elements,
5 eSpeak synth in synth dropdown + synthDriverHandler stubs, 8 all NVDA settings with NVDA categories/wording.
- NEW item 9 (user): replace "Restart speech" button with "Restart NVDA": play exit sound then start sound, restart whole runtime (Python, add-ons, config, speech)
  while service stays alive (no silent gap); TalkBack fallback + 15 s auto-off safety must keep working across restart.
- run3 saved: config/ package (configSpec.py copied from NVDA af55fb6 + _ini.py reader/validator, __init__.py ConfigManager/AggregatedSection one profile, nvda.json persistence,
  configSections.registerSection, configFlags/featureFlag/featureFlagEnums copied + __future__ annotations, logHandler.Logger levels). old config.py at /tmp/old_config.py (gone after reboot; content = small dict).
- run3: tests/test_real_addons.py installs all 26 store add-ons from ../addon-tests and reports running/turned off (ONLY=prefix env to filter). First result: 2/26 running.
  addonHandler.initialize now loads config.conf first.
- NEW items (user, run3): 10 click add-ons (mouseHandler/winUser.mouse_event/setCursorPos/doAction -> ACTION_CLICK or dispatchGesture tap),
  11 OCR add-ons (contentRecognition/screenBitmap -> takeScreenshot API30 + on-device text recognition, results like NVDA's recognition result),
  12 official Add-on Store UI (browse/search/details/install from NV Access store data, NVDA wording) + install from external source; warn Windows-specific add-ons may fail,
  13 make famous add-ons work. User's local test: 3/26 running. Quick wins listed: globalCommands core braille versionInfo queueHandler keyboardHandler speech.types
  speechViewer speechDictHandler treeInterceptorHandler browseMode touchHandler NVDAObjects.behaviors IAccessible.WindowRoot globalVars.appArgs yaml(PyYAML pure) _winapi.
- run3 saved: nvidiator/winStubs.py (meta-path placeholders for Windows-only modules + ctypes.windll + typing.override; installed in bridge.init),
  PcmPlayer.java + service pyPcmOpen/Feed/Stop/Close/SetVolume, nvwave.WavePlayer real (AudioPurpose, getOutputDeviceNames, _closeAll).
- run3: vendored configobj+validate (BSD) and PyYAML pure python (MIT) into src/main/python (THIRD_PARTY.md). queueHandler core versionInfo buildVersion globalCommands stand-ins; androidApi requestRestart/runCommand/tap/doAction/screenSize (Java py* side TODO). PRIORITY now: navSounds + advanced_audio_themes.
- run3: copied NVDA autoSettingsUtils, driverHandler, speech/commands.py (upstream), speech/types.py, priorities.py, textInfos/__init__.py, utils/urlUtils.py, locationHelper.py (3.12 'type' stmts rewritten); synthDriverHandler (NVDA SynthDriver + AndroidSynthDriver proxy pyGet/SetSpeechParam TODO Java; add-on synthDrivers path); core.postNvdaStartup notified after load; NVDAObjects exposes controlTypes/textInfos. test: 4/26. next: speech.speech module, sayAll, globalVars.appArgs, stand-ins.
- run3: speech/speech.py (= speechPort module), speech/sayAll.py, speech pkg upstream Spri/SpeechMode, callbacks run, getObjectPropertiesSpeech etc. injected; keyboardHandler braille treeInterceptorHandler browseMode cursorManager speechViewer speechDictHandler touchHandler stand-ins; globalVars.appArgs etc. test: 11/26.
- run3: navSounds RUNS: 4/4 checks pass (running, settings category, PCM on focus, 'OK' spoken with sound instead of role). Fix was config/_ini.parseCheck using vendored configobj Validator parser (bare words like default=1blueSwitch) + wx Dialog context manager. test_addons Windows-module failure test now uses win32com.
- NEW final-stage bugs (user): 14 'unknown' said instead of window name; 15 dialogs NVDA-style '<title> dialog' + description text; 16 a bit faster overall.
- run3: stand-ins NVDAObjects.window/IAccessible/UIA (module __getattr__ placeholders, WindowRoot, submodules via winStubs), NVDAObjects/behaviors.py, editableText.py, brailleInput.py, utils/security.py, psutil.py shim (/proc/meminfo, statvfs, battery via pyBattery), languageHandler installedTranslation/getLanguageDescription(pyLanguageName), eventHandler.FocusLossCancellableSpeechCommand.
- NEW low-priority bugs (user): 17 Speech Viewer feedback loop: don't speak/log the viewer's own window changes; 18 'copy last spoken phrase' command + gesture (NVDA wording).
- run3: api.py rewritten (NVDAObject.fromAndroidNode via pyNodeJson, live parent/children/next/previous, doAction->pyDoAction click, makeTextInfo), androidApi copyToClip(notify)/getClipData raises OSError when empty (tester bug 2 python side), ui.reportTextCopiedToClipboard/browseableMessage(pyShowText). gui.settingsDialogs NVDA panel classes + SpeechSymbolsDialog etc. tests/find_missing_names.py (noisy). test: 13/26, navSounds 4/4.
- run3: textUtils (upstream + own uniscribe.py splitter), textInfos/offsets.py, NVDAState rewritten (ReadPaths/WritePaths props), speech getCurrentLanguage/processText/getControlFieldSpeech..., tones.SAMPLE_RATE, scriptHandler extras, NVDAObjects.behaviors attr. test: 15/26 navSounds 4/4.
- run3: config __many__ sections, comtypes.GUID real struct, review.py, gui/speechDict.py, api.getCaretPosition, speech/speechWithoutPauses.py (upstream) + SayAllHandler.speechWithoutPausesInstance, gui.message NVDA ReturnCode/Button/DefaultButton enums, behaviors.ProgressBar.event_valueChange. test: 18/26.
- run5 (2026-11-16 16:45): tests wx_files 48/0, addons 36/0, soundpack 28/0, bridge 39/0, console 9/0; real add-ons 20/26 (navSounds check4 crashed via phoneticPunctuation focus None); assembleDebug EXIT 0 at start.
- run5: Java py* side done (pyNodeJson+bounds, pyDoAction, pyTap dispatchGesture, pyScreenSize, pyRunCommand, pyRequestRestart, pyBattery, pyLanguageName, pyIsLocked, pyOpenUrl, pySetSpeechMode, pyShowText->AboutActivity showText, pyGet/SetSpeechParam, pySendKey, pyTypeText). Restart NVDA (restartNvda: exit sound, add-ons stop, config, speech restart, add-ons start, start sound), menu hint 'Restarts NVDA.'. Compiles.
- run5: api placeholder focus/foreground, NVDAObject.location from bounds, desktop location=screen; vision pkg; unicodedata2 alias + py3xx-win dir; inputCore.decide_executeGesture; NVDA Preferences menu items (Settings, Speech dictionaries submenu...). emoticons + resourceMonitor RUN.
- run5: objLocTones, wordNav, charInfo now RUN (getAvailableAddons generator, NVDAObjectTextInfo, documentBase, NVDAState._TrackNVDAInitialization, built-in settings panel classes in categoryClasses (hidden from list), editableText/cursorManager __gestures, inputCore.InputManager+manager with executeGesture wrapping, wx.stc, diffHandler). audio themes: subprocess _winapi.
- run5: 26/26 real add-ons RUN. advanced_audio_themes: addonCompat import hook replaces steam_audio wrapper with pure-Python _StereoAudio (equal-power pan by x, height volume/lowpass, echo reverb); logHandler.log has DEBUG etc; keyboardHandler.internal_keyDownEvent; browseMode/cursorManager bits. Test checks added (focus sound, pan L/R, reverb).
- run5: Addon isPending*/isEnabled etc; log formatting robust; ListCtrl EnableCheckBoxes/CheckItem/IsItemChecked (shown as checklist, EVT_LIST_ITEM_CHECKED); GetSystemMetrics(94/95)=10 touch, placeholder results compare as 0 (enhancedTouchGestures onInstall ok); backslash add-on paths retried with / (open, os.path.*, os.listdir/stat/scandir). Remaining add-on errors: Unspoken-ng OpenAL soft_oal.dll -> speech-only (degraded, still runs); phoneticPunctuation x audio themes speak-wrapper clash (add-on vs add-on, also on Windows).
