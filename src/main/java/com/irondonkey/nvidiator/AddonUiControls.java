package com.irondonkey.nvidiator;

import android.graphics.Color;
import android.graphics.Paint;
import android.os.Build;
import android.util.TypedValue;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.CompoundButton;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.RadioButton;
import android.widget.TextView;
import android.widget.ToggleButton;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Builds Android controls for the simple add-on window nodes: text, buttons, check boxes, radio
 * buttons, groups, progress bars, links, panels, notebooks and menu items. Input controls are in
 * AddonUiInputs. Each control is bound to its uid so values can be updated in place.
 * Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
 * Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
 */
final class AddonUiControls {
    private AddonUiControls() {}

    static void addAll(AddonUiViews v, LinearLayout col, JSONArray kids, int depth) {
        if (kids == null) return;
        for (int i = 0; i < kids.length(); i++) {
            JSONObject n = kids.optJSONObject(i);
            if (n == null) continue;
            try {
                add(v, col, n, depth);
            } catch (Throwable t) {
                Ui.text(v.a, col, n.optString("label", ""));
            }
        }
        // A static text that labels the next control: let the screen reader announce them together.
        for (int i = 0; i < kids.length(); i++) {
            JSONObject n = kids.optJSONObject(i);
            if (n == null || !n.has("labelFor")) continue;
            View label = v.viewFor(n.optInt("uid"));
            View target = v.viewFor(n.optInt("labelFor"));
            if (label != null && target != null) {
                if (target.getId() == View.NO_ID) target.setId(View.generateViewId());
                label.setLabelFor(target.getId());
            }
        }
    }

    static void common(AddonUiViews v, View view, JSONObject n) {
        view.setEnabled(n.optBoolean("enabled", true));
        String help = n.optString("help", "");
        if (!help.isEmpty() && Build.VERSION.SDK_INT >= 26) view.setTooltipText(help);
    }

    static void add(AddonUiViews v, LinearLayout col, JSONObject n, int depth) {
        String type = n.optString("type");
        int uid = n.optInt("uid");
        switch (type) {
            case "text": {
                TextView t = Ui.text(v.a, col, n.optString("label"));
                t.setTextColor(Ui.FG);
                v.bind(uid, t, x -> t.setText(x.optString("label")));
                break;
            }
            case "button":
            case "menuitem": {
                if (n.has("checked")) { check(v, col, n, "click"); break; }
                Button b = Ui.button(v.a, col, buttonLabel(v, n), view -> v.press(uid, "click", ""));
                common(v, b, n);
                v.bind(uid, b, x -> { b.setText(buttonLabel(v, x)); b.setEnabled(x.optBoolean("enabled", true)); });
                break;
            }
            case "check":
                check(v, col, n, "check");
                break;
            case "radio": {
                RadioButton r = new RadioButton(v.a);
                style(v, r, n.optString("label"));
                r.setChecked(n.optBoolean("checked"));
                r.setOnClickListener(view -> v.press(uid, "check", "1"));
                common(v, r, n);
                col.addView(r, full());
                v.bind(uid, r, x -> { r.setChecked(x.optBoolean("checked")); r.setText(x.optString("label")); r.setEnabled(x.optBoolean("enabled", true)); });
                break;
            }
            case "box": {
                LinearLayout inner = group(v, col, n.optString("label"), uid);
                addAll(v, inner, n.optJSONArray("children"), depth + 1);
                break;
            }
            case "line": {
                View line = new View(v.a);
                line.setBackgroundColor(Ui.DIM);
                line.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, v.dp(1)));
                lp.setMargins(0, v.dp(8), 0, v.dp(8));
                col.addView(line, lp);
                break;
            }
            case "gauge": {
                if (!n.optString("label").isEmpty()) Ui.text(v.a, col, n.optString("label"));
                ProgressBar pb = new ProgressBar(v.a, null, android.R.attr.progressBarStyleHorizontal);
                pb.setMax(Math.max(1, n.optInt("max", 100)));
                pb.setProgress(n.optInt("value"));
                pb.setContentDescription(n.optString("label"));
                col.addView(pb, full());
                v.bind(uid, pb, x -> { pb.setMax(Math.max(1, x.optInt("max", 100))); pb.setProgress(x.optInt("value")); });
                break;
            }
            case "link": {
                TextView t = Ui.text(v.a, col, n.optString("label"));
                t.setTextColor(Color.rgb(0x9E, 0xC9, 0xFF));
                t.setPaintFlags(t.getPaintFlags() | Paint.UNDERLINE_TEXT_FLAG);
                t.setClickable(true);
                t.setFocusable(true);
                t.setMinHeight(v.dp(48));
                t.setOnClickListener(view -> v.press(uid, "click", ""));
                common(v, t, n);
                v.bind(uid, t, x -> t.setText(x.optString("label")));
                break;
            }
            case "notebook":
                notebook(v, col, n, depth);
                break;
            case "panel":
                if (!n.optString("label").isEmpty()) Ui.heading(v.a, col, n.optString("label"), 18);
                addAll(v, col, n.optJSONArray("children"), depth);
                break;
            default:
                if (!AddonUiInputs.add(v, col, n)) {
                    if (!n.optString("label").isEmpty()) Ui.text(v.a, col, n.optString("label"));
                    addAll(v, col, n.optJSONArray("children"), depth);
                }
        }
    }

    static String buttonLabel(AddonUiViews v, JSONObject n) {
        switch (n.optString("stock", "")) {
            case "ok": return v.a.getString(android.R.string.ok);
            case "cancel": return v.a.getString(android.R.string.cancel);
            case "yes": return v.a.getString(android.R.string.yes);
            case "no": return v.a.getString(android.R.string.no);
            default: return n.optString("label");
        }
    }

    private static void check(AddonUiViews v, LinearLayout col, JSONObject n, String kind) {
        int uid = n.optInt("uid");
        final CompoundButton c;
        if (n.optBoolean("toggle", false)) {
            ToggleButton tb = new ToggleButton(v.a);
            tb.setTextOn(n.optString("label"));
            tb.setTextOff(n.optString("label"));
            c = tb;
        } else {
            c = new CheckBox(v.a);
        }
        style(v, c, n.optString("label"));
        c.setChecked(n.optBoolean("checked"));
        c.setOnClickListener(view -> v.press(uid, kind, c.isChecked() ? "1" : "0"));
        common(v, c, n);
        col.addView(c, full());
        v.bind(uid, c, x -> {
            if (c.isChecked() != x.optBoolean("checked")) c.setChecked(x.optBoolean("checked"));
            c.setText(x.optString("label"));
            c.setEnabled(x.optBoolean("enabled", true));
        });
    }

    private static void notebook(AddonUiViews v, LinearLayout col, JSONObject n, int depth) {
        int uid = n.optInt("uid");
        JSONArray items = n.optJSONArray("items");
        int sel = n.optInt("selection", -1);
        LinearLayout tabs = new LinearLayout(v.a);
        tabs.setOrientation(LinearLayout.VERTICAL);
        col.addView(tabs, full());
        int count = items == null ? 0 : items.length();
        for (int i = 0; i < count; i++) {
            final int idx = i;
            Button b = new Button(v.a);
            b.setAllCaps(false);
            b.setText(items.optString(i));
            b.setSelected(i == sel);
            b.setTextColor(Color.WHITE);
            b.setBackgroundColor(i == sel ? Ui.ACCENT : Color.rgb(0x2A, 0x2A, 0x33));
            if (Build.VERSION.SDK_INT >= 30) b.setStateDescription(i == sel ? v.a.getString(R.string.addon_tab_selected) : null);
            b.setOnClickListener(view -> v.press(uid, "page", String.valueOf(idx)));
            LinearLayout.LayoutParams lp = full();
            lp.setMargins(0, v.dp(2), 0, v.dp(2));
            tabs.addView(b, lp);
        }
        if (count > 0) v.bind(uid, tabs, null);
        LinearLayout page = new LinearLayout(v.a);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(v.dp(8), v.dp(8), 0, 0);
        col.addView(page, full());
        addAll(v, page, n.optJSONArray("children"), depth + 1);
    }

    static LinearLayout group(AddonUiViews v, LinearLayout col, String label, int uid) {
        if (label != null && !label.isEmpty()) {
            TextView h = Ui.heading(v.a, col, label, 18);
            v.bind(uid, h, x -> h.setText(x.optString("label")));
        }
        LinearLayout inner = new LinearLayout(v.a);
        inner.setOrientation(LinearLayout.VERTICAL);
        inner.setPadding(v.dp(12), 0, 0, v.dp(6));
        col.addView(inner, full());
        return inner;
    }

    static void style(AddonUiViews v, TextView t, String label) {
        t.setText(label);
        t.setTextColor(Ui.FG);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        t.setMinHeight(v.dp(48));
    }

    static LinearLayout.LayoutParams full() {
        return new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
    }
}
