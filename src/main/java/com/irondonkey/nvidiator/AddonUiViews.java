package com.irondonkey.nvidiator;

import android.graphics.Color;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Draws an add-on window snapshot (see wx/_ui.py) on an AddonUiActivity. When only values changed it
 * updates the controls in place, so typing and screen reader focus are not disturbed; when the
 * window's controls changed it redraws and puts focus back on the same control.
 * Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
 * Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
 */
final class AddonUiViews {
    interface Binding { void update(JSONObject n); }

    static final int ERR = Color.rgb(0xFF, 0x8A, 0x80);
    final AddonUiActivity a;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ScrollView sv;
    private final LinearLayout root;
    private final Map<Integer, Binding> bindings = new HashMap<>();
    private final Map<Integer, View> viewsByUid = new HashMap<>();
    private final Map<Integer, Runnable> pending = new LinkedHashMap<>();
    private final Map<Integer, String[]> pendingArgs = new HashMap<>();
    private String lastSig = null;
    private int lastFocusKey = -1;
    int lastTouched = -1;
    private TextView errorView;
    boolean updating = false;

    AddonUiViews(AddonUiActivity a) {
        this.a = a;
        sv = new ScrollView(a);
        sv.setBackgroundColor(Ui.BG);
        sv.setFillViewport(true);
        root = new LinearLayout(a);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = dp(16);
        root.setPadding(p, p, p, p);
        sv.addView(root, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        a.setContentView(sv);
    }

    int dp(int v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, a.getResources().getDisplayMetrics());
    }

    void showMessage(String text) {
        root.removeAllViews();
        bindings.clear();
        viewsByUid.clear();
        lastSig = null;
        TextView t = Ui.text(a, root, text);
        t.setTextColor(Ui.FG);
        t.announceForAccessibility(text);
    }

    // --- sending ------------------------------------------------------------------------------------

    /** A press: typed text still waiting is sent first, so the add-on sees it before the press. */
    void press(int uid, String kind, String value) {
        lastTouched = uid;
        flush();
        a.send(uid, kind, value);
    }

    /** Typing and dragging: sent after a short pause, newest value only. */
    void later(int uid, String kind, String value) {
        lastTouched = uid;
        Runnable old = pending.remove(uid);
        if (old != null) main.removeCallbacks(old);
        pendingArgs.put(uid, new String[] {kind, value});
        Runnable r = () -> {
            pending.remove(uid);
            String[] args = pendingArgs.remove(uid);
            if (args != null) a.send(uid, args[0], args[1]);
        };
        pending.put(uid, r);
        main.postDelayed(r, 350);
    }

    boolean hasPending(int uid) { return pending.containsKey(uid); }

    void flush() {
        for (Map.Entry<Integer, Runnable> e : new LinkedHashMap<>(pending).entrySet()) {
            main.removeCallbacks(e.getValue());
            e.getValue().run();
        }
    }

    void cancelPending() {
        for (Runnable r : pending.values()) main.removeCallbacks(r);
        pending.clear();
        pendingArgs.clear();
    }

    // --- drawing ------------------------------------------------------------------------------------

    void bind(int uid, View v, Binding b) {
        if (v != null) {
            viewsByUid.put(uid, v);
            v.setTag(uid);
        }
        if (b != null) bindings.put(uid, b);
    }

    View viewFor(int uid) { return viewsByUid.get(uid); }

    void draw(JSONObject o) {
        String title = o.optString("title", "");
        a.setTitle(title.isEmpty() ? a.getString(R.string.app_name) : title);
        String sig = signature(o);
        String error = o.optString("error", "");
        if (sig.equals(lastSig)) {
            updating = true;
            try { updateAll(o.optJSONArray("children")); } finally { updating = false; }
            setError(error);
        } else {
            int keep = lastTouched;
            boolean first = lastSig == null;
            rebuild(o, title);
            setError(error);
            lastSig = sig;
            if (!first && keep >= 0 && viewFor(keep) != null) focus(keep);
            else if (first) focusFirst(o);
        }
        int f = o.optInt("focus", -1);
        if (f >= 0 && f != lastFocusKey) {
            lastFocusKey = f;
            focus(f);
        }
    }

    private void rebuild(JSONObject o, String title) {
        cancelPending();
        root.removeAllViews();
        bindings.clear();
        viewsByUid.clear();
        if (!title.isEmpty()) Ui.heading(a, root, title, 22);
        errorView = Ui.text(a, root, "");
        errorView.setTextColor(ERR);
        errorView.setVisibility(View.GONE);
        JSONArray menus = o.optJSONArray("menus");
        if (menus != null && menus.length() > 0) {
            LinearLayout row = new LinearLayout(a);
            row.setOrientation(LinearLayout.HORIZONTAL);
            root.addView(row);
            for (int i = 0; i < menus.length(); i++) {
                JSONObject m = menus.optJSONObject(i);
                final int idx = m.optInt("index", i);
                android.widget.Button b = new android.widget.Button(a);
                b.setText(m.optString("label"));
                b.setAllCaps(false);
                b.setOnClickListener(v -> press(o.optInt("uid"), "menu", String.valueOf(idx)));
                row.addView(b);
            }
        }
        AddonUiControls.addAll(this, root, o.optJSONArray("children"), 0);
        String status = o.optString("status", "");
        if (!status.isEmpty()) {
            TextView st = Ui.text(a, root, status);
            if (Build.VERSION.SDK_INT >= 19) st.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        }
    }

    private void setError(String error) {
        if (errorView == null) return;
        String old = errorView.getText().toString();
        if (error.isEmpty()) {
            errorView.setVisibility(View.GONE);
            errorView.setText("");
            return;
        }
        errorView.setText(error);
        errorView.setVisibility(View.VISIBLE);
        if (!error.equals(old)) errorView.announceForAccessibility(error);
    }

    private void updateAll(JSONArray kids) {
        if (kids == null) return;
        for (int i = 0; i < kids.length(); i++) {
            JSONObject n = kids.optJSONObject(i);
            if (n == null) continue;
            Binding b = bindings.get(n.optInt("uid", -1));
            if (b != null) {
                try { b.update(n); } catch (Throwable ignored) { }
            }
            updateAll(n.optJSONArray("children"));
        }
    }

    /** What decides a redraw: the controls and their items, not their values or labels. */
    static String signature(JSONObject o) {
        StringBuilder sb = new StringBuilder();
        sig(o, sb);
        return sb.toString();
    }

    private static void sig(JSONObject n, StringBuilder sb) {
        sb.append('(').append(n.optString("type")).append(n.optInt("uid"));
        JSONArray items = n.optJSONArray("items");
        if (items != null) sb.append('[').append(items.toString()).append(']');
        if (n.has("hidden")) sb.append('h').append(n.opt("hidden"));
        if (n.optBoolean("multiple", false)) sb.append('m');
        if (n.has("menus")) sb.append(n.opt("menus"));
        if (n.has("status")) sb.append('s');
        if (n.optBoolean("multiline", false)) sb.append('M');
        if (n.optBoolean("password", false)) sb.append('P');
        if (n.has("labelFor")) sb.append('l');
        JSONArray kids = n.optJSONArray("children");
        if (kids != null) for (int i = 0; i < kids.length(); i++) {
            JSONObject c = kids.optJSONObject(i);
            if (c != null) sig(c, sb);
        }
        sb.append(')');
    }

    private void focusFirst(JSONObject o) {
        // Screen reader starts on the title heading, like NVDA reading a new dialog.
        if (root.getChildCount() > 0) {
            View v = root.getChildAt(0);
            v.post(() -> v.performAccessibilityAction(AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS, null));
        }
    }

    void focus(int uid) {
        View v = viewFor(uid);
        if (v == null) return;
        v.post(() -> {
            if (v instanceof EditText) v.requestFocus();
            v.performAccessibilityAction(AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS, null);
            sv.requestChildFocus(v, v);
        });
    }
}
