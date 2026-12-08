package com.irondonkey.nvidiator;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import org.json.JSONObject;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * A window, dialog or menu made by an NVDA add-on with wx (v0.3). Python keeps the window
 * (wx/_ui.py); this screen gets it as JSON, draws it with real Android controls (AddonUiViews) and
 * sends presses and changes back on a worker thread, never on Android's UI thread. Back means Cancel.
 * An add-on error is shown in plain words; it never crashes the screen reader.
 * Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
 * Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
 */
public class AddonUiActivity extends Activity {
    private static final String TAG = "Nvidiator";
    static final String EXTRA_KEY = "key";
    private static final ExecutorService worker = Executors.newSingleThreadExecutor();
    private static final Handler main = new Handler(Looper.getMainLooper());
    private static final Map<Integer, AddonUiActivity> live = new HashMap<>();
    private static final Set<Integer> closedEarly = new HashSet<>();

    private int key;
    private boolean closedByPython = false;
    private AddonUiViews views;

    // --- called from Python (any thread) --------------------------------------------------------

    /** wx showed a top-level window: open a screen for it. */
    public static void open(int key) {
        main.post(() -> {
            synchronized (live) { closedEarly.remove(key); }
            Context c = NvidiatorService.get();
            if (c == null) c = NvdaPy.appContext;
            if (c == null) { Log.w(TAG, "no context to open add-on window"); return; }
            try {
                Intent i = new Intent(c, AddonUiActivity.class);
                i.putExtra(EXTRA_KEY, key);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                c.startActivity(i);
            } catch (Throwable t) {
                Log.e(TAG, "could not open add-on window", t);
            }
        });
    }

    /** wx hid or destroyed the window: close its screen. */
    public static void close(int key) {
        main.post(() -> {
            AddonUiActivity a;
            synchronized (live) {
                a = live.get(key);
                if (a == null) closedEarly.add(key);
            }
            if (a != null) {
                a.closedByPython = true;
                a.finish();
            }
        });
    }

    /** The window changed: fetch a new snapshot and redraw. */
    public static void refresh(int key) {
        AddonUiActivity a;
        synchronized (live) { a = live.get(key); }
        if (a != null) a.fetch();
    }

    // --- lifecycle ----------------------------------------------------------------------------------

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        key = getIntent().getIntExtra(EXTRA_KEY, -1);
        boolean early;
        synchronized (live) {
            early = closedEarly.remove(key);
            if (!early) live.put(key, this);
        }
        views = new AddonUiViews(this);
        if (early || key < 0) {
            closedByPython = true;
            finish();
            return;
        }
        views.showMessage(NvdaPy.msg("loading", "Loading"));
        fetch();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
    }

    @Override
    public void onBackPressed() {
        send(key, "cancel", "");
    }

    @Override
    protected void onDestroy() {
        synchronized (live) {
            if (live.get(key) == this) live.remove(key);
        }
        if (!closedByPython && isFinishing() && key >= 0) {
            final int k = key;
            // Left without Back or a button (for example the task was removed): Python treats it as Cancel.
            worker.execute(() -> call("event", k, k, "closed", ""));
        }
        if (views != null) views.cancelPending();
        super.onDestroy();
    }

    // --- talking to Python ----------------------------------------------------------------------

    /** Calls wx._ui on the worker thread's behalf. Returns the JSON text, or null when Python failed. */
    private static String call(String fn, Object... args) {
        try {
            if (!NvdaPy.ready()) return null;
            return NvdaPy.module("wx._ui").callAttr(fn, args).toString();
        } catch (Throwable t) {
            Log.e(TAG, "add-on window call " + fn + " failed", t);
            return null;
        }
    }

    void fetch() {
        final int k = key;
        worker.execute(() -> {
            String json = call("snapshot", k);
            main.post(() -> show(json));
        });
    }

    /** Sends a press or change; the reply is the new snapshot, drawn when it comes back. */
    void send(int uid, String kind, String value) {
        final int k = key;
        worker.execute(() -> {
            String json = call("event", k, uid, kind, value == null ? "" : value);
            main.post(() -> show(json));
        });
    }

    private void show(String json) {
        if (isFinishing() || isDestroyed()) return;
        if (json == null) {
            views.showMessage(NvdaPy.ready()
                    ? NvdaPy.msg("addonWindowFailed", "This add-on window couldn't be shown. The add-on may have stopped working.")
                    : NvdaPy.msg("pythonNotReady", "NVDA's Python part isn't running, so this add-on window can't be shown."));
            return;
        }
        try {
            JSONObject o = new JSONObject(json);
            if (o.optBoolean("closed", false)) {
                closedByPython = true;
                finish();
                return;
            }
            views.draw(o);
        } catch (Throwable t) {
            Log.e(TAG, "add-on window draw failed", t);
            views.showMessage(NvdaPy.msg("addonWindowFailed", "This add-on window couldn't be shown. The add-on may have stopped working."));
        }
    }
}
