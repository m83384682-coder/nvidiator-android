package com.irondonkey.nvidiator;

import android.graphics.Color;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.EditorInfo;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.SeekBar;
import android.widget.Spinner;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Builds Android controls for add-on window inputs: edit boxes, number fields, sliders, choice lists,
 * combo boxes, list boxes, check lists, radio groups and report lists.
 * Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
 * Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
 */
final class AddonUiInputs {
    private AddonUiInputs() {}

    /** Returns false for a node type it doesn't know. */
    static boolean add(AddonUiViews v, LinearLayout col, JSONObject n) {
        switch (n.optString("type")) {
            case "edit": edit(v, col, n, false); return true;
            case "number": edit(v, col, n, true); return true;
            case "slider": slider(v, col, n); return true;
            case "choice": choice(v, col, n); return true;
            case "combo":
                if (n.optBoolean("editable", false)) edit(v, col, n, false);
                choice(v, col, n);
                return true;
            case "list": case "table": list(v, col, n); return true;
            case "checklist": checklist(v, col, n); return true;
            case "radiogroup": radiogroup(v, col, n); return true;
            default: return false;
        }
    }

    /** The visible label of an input, unless a static text before it already is its label. */
    private static TextView label(AddonUiViews v, LinearLayout col, JSONObject n) {
        String l = n.optString("label", "");
        if (l.isEmpty() || n.optBoolean("labelFromText", false)) return null;
        TextView t = Ui.text(v.a, col, l);
        t.setTextColor(Ui.FG);
        return t;
    }

    private static void labelFor(TextView label, View target) {
        if (label == null) return;
        if (target.getId() == View.NO_ID) target.setId(View.generateViewId());
        label.setLabelFor(target.getId());
    }

    private static void edit(AddonUiViews v, LinearLayout col, JSONObject n, boolean number) {
        int uid = n.optInt("uid");
        boolean combo = "combo".equals(n.optString("type"));
        TextView lab = label(v, col, n);
        EditText e = new EditText(v.a);
        e.setTextColor(Ui.FG);
        e.setHintTextColor(Ui.DIM);
        e.setText(n.optString("value", ""));
        int type = InputType.TYPE_CLASS_TEXT;
        if (number) {
            type = InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_SIGNED;
            if (n.optBoolean("decimals", false)) type |= InputType.TYPE_NUMBER_FLAG_DECIMAL;
            e.setHint(n.optString("min") + " – " + n.optString("max"));
        } else if (n.optBoolean("password", false)) {
            type |= InputType.TYPE_TEXT_VARIATION_PASSWORD;
        } else if (n.optBoolean("multiline", false)) {
            type |= InputType.TYPE_TEXT_FLAG_MULTI_LINE;
            e.setMinLines(3);
        }
        if (n.optBoolean("readonly", false)) {
            e.setInputType(InputType.TYPE_NULL);
            e.setTextIsSelectable(true);
        } else {
            e.setInputType(type);
        }
        if (!number && !n.optString("hint").isEmpty()) e.setHint(n.optString("hint"));
        if (!n.optBoolean("multiline", false)) {
            e.setImeOptions(EditorInfo.IME_ACTION_DONE);
            e.setOnEditorActionListener((tv, id, ev) -> {
                v.press(uid, "enter", "");
                return false;
            });
        }
        final String kind = number ? "value" : "text";
        e.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            public void onTextChanged(CharSequence s, int a, int b, int c) { }
            public void afterTextChanged(Editable s) { if (!v.updating) v.later(uid, kind, s.toString()); }
        });
        AddonUiControls.common(v, e, n);
        col.addView(e, AddonUiControls.full());
        labelFor(lab, e);
        // An editable combo box has two parts with one uid: the list owns the binding, so keep the edit's own.
        if (!combo) v.bind(uid, e, x -> {
            String now = x.optString("value", "");
            if (e.hasFocus() && v.hasPending(uid)) return;
            if (!e.getText().toString().equals(now)) {
                e.setText(now);
                e.setSelection(e.getText().length());
            }
            e.setEnabled(x.optBoolean("enabled", true));
        });
    }

    private static void slider(AddonUiViews v, LinearLayout col, JSONObject n) {
        int uid = n.optInt("uid");
        final int min = n.optInt("min", 0);
        TextView lab = label(v, col, n);
        SeekBar s = new SeekBar(v.a);
        s.setMax(Math.max(1, n.optInt("max", 100) - min));
        s.setProgress(n.optInt("value", 0) - min);
        s.setMinimumHeight(v.dp(48));
        s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar b, int p, boolean fromUser) {
                if (fromUser && !v.updating) v.later(uid, "value", String.valueOf(p + min));
            }
            public void onStartTrackingTouch(SeekBar b) { }
            public void onStopTrackingTouch(SeekBar b) { v.flush(); }
        });
        AddonUiControls.common(v, s, n);
        col.addView(s, AddonUiControls.full());
        labelFor(lab, s);
        v.bind(uid, s, x -> {
            if (v.hasPending(uid)) return;
            s.setMax(Math.max(1, x.optInt("max", 100) - x.optInt("min", 0)));
            s.setProgress(x.optInt("value", 0) - x.optInt("min", 0));
            s.setEnabled(x.optBoolean("enabled", true));
        });
    }

    private static List<String> items(JSONObject n) {
        List<String> out = new ArrayList<>();
        JSONArray a = n.optJSONArray("items");
        if (a != null) for (int i = 0; i < a.length(); i++) out.add(a.optString(i));
        return out;
    }

    private static void choice(AddonUiViews v, LinearLayout col, JSONObject n) {
        int uid = n.optInt("uid");
        boolean editable = n.optBoolean("editable", false);
        TextView lab = editable ? null : label(v, col, n);
        Spinner sp = new Spinner(v.a);
        ArrayAdapter<String> ad = new ArrayAdapter<String>(v.a, android.R.layout.simple_spinner_item, items(n)) {
            @Override public View getView(int p, View cv, ViewGroup parent) {
                View r = super.getView(p, cv, parent);
                if (r instanceof TextView) ((TextView) r).setTextColor(Ui.FG);
                return r;
            }
        };
        ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        sp.setAdapter(ad);
        final int[] cur = {n.optInt("selection", -1)};
        if (cur[0] >= 0 && cur[0] < ad.getCount()) sp.setSelection(cur[0], false);
        sp.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            public void onItemSelected(AdapterView<?> p, View view, int pos, long id) {
                if (v.updating || pos == cur[0]) return;
                if (cur[0] < 0 && pos == 0 && !sp.hasWindowFocus()) { return; }
                cur[0] = pos;
                v.press(uid, "select", String.valueOf(pos));
            }
            public void onNothingSelected(AdapterView<?> p) { }
        });
        sp.setMinimumHeight(v.dp(48));
        if (editable) sp.setContentDescription(n.optString("label"));
        AddonUiControls.common(v, sp, n);
        col.addView(sp, AddonUiControls.full());
        labelFor(lab, sp);
        View edit = editable ? col.getChildAt(col.getChildCount() - 2) : null;
        v.bind(uid, editable && edit != null ? edit : sp, x -> {
            int s = x.optInt("selection", -1);
            cur[0] = s;
            if (s >= 0 && s < ad.getCount() && sp.getSelectedItemPosition() != s) sp.setSelection(s, false);
            sp.setEnabled(x.optBoolean("enabled", true));
            if (edit instanceof EditText && !v.hasPending(uid)) {
                EditText e = (EditText) edit;
                String now = x.optString("value", "");
                if (!e.getText().toString().equals(now)) e.setText(now);
            }
        });
    }

    private static LinearLayout box(AddonUiViews v, LinearLayout col, JSONObject n, int count) {
        LinearLayout box = AddonUiControls.group(v, col, n.optString("label"), n.optInt("uid"));
        box.setAccessibilityDelegate(new View.AccessibilityDelegate() {
            @Override public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                super.onInitializeAccessibilityNodeInfo(host, info);
                info.setCollectionInfo(AccessibilityNodeInfo.CollectionInfo.obtain(count, 1, false));
            }
        });
        return box;
    }

    private static void list(AddonUiViews v, LinearLayout col, JSONObject n) {
        int uid = n.optInt("uid");
        List<String> it = items(n);
        boolean multi = n.optBoolean("multiple", false);
        LinearLayout box = box(v, col, n, it.size());
        List<TextView> rows = new ArrayList<>();
        for (int i = 0; i < it.size(); i++) {
            final int idx = i;
            TextView r = multi ? new CheckBox(v.a) : new TextView(v.a);
            AddonUiControls.style(v, r, it.get(i));
            r.setPadding(v.dp(8), v.dp(10), v.dp(8), v.dp(10));
            r.setClickable(true);
            r.setFocusable(true);
            r.setOnClickListener(view -> v.press(uid, "select", String.valueOf(idx)));
            r.setOnLongClickListener(view -> { v.press(uid, "activate", String.valueOf(idx)); return true; });
            r.setAccessibilityDelegate(new View.AccessibilityDelegate() {
                @Override public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                    super.onInitializeAccessibilityNodeInfo(host, info);
                    info.setCollectionItemInfo(AccessibilityNodeInfo.CollectionItemInfo.obtain(idx, 1, 0, 1, false, host.isSelected()));
                    info.addAction(new AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_LONG_CLICK,
                            v.a.getString(R.string.addon_activate)));
                }
            });
            box.addView(r, AddonUiControls.full());
            rows.add(r);
        }
        AddonUiControls.common(v, box, n);
        Binding.apply(rows, n, multi);
        v.bind(uid, rows.isEmpty() ? box : rows.get(Math.max(0, n.optInt("selection", 0)) % rows.size()), x -> Binding.apply(rows, x, multi));
    }

    /** Shows which list rows are selected. */
    static final class Binding {
        static void apply(List<TextView> rows, JSONObject n, boolean multi) {
            Set<Integer> sel = new HashSet<>();
            JSONArray s = n.optJSONArray("selected");
            if (multi && s != null) for (int i = 0; i < s.length(); i++) sel.add(s.optInt(i));
            else sel.add(n.optInt("selection", -1));
            for (int i = 0; i < rows.size(); i++) {
                TextView r = rows.get(i);
                boolean on = sel.contains(i);
                r.setSelected(on);
                if (r instanceof CheckBox) ((CheckBox) r).setChecked(on);
                else r.setBackgroundColor(on ? Ui.ACCENT : Color.TRANSPARENT);
            }
        }
    }

    private static void checklist(AddonUiViews v, LinearLayout col, JSONObject n) {
        int uid = n.optInt("uid");
        List<String> it = items(n);
        LinearLayout box = box(v, col, n, it.size());
        List<CheckBox> boxes = new ArrayList<>();
        JSONArray checked = n.optJSONArray("checked");
        for (int i = 0; i < it.size(); i++) {
            final int idx = i;
            CheckBox c = new CheckBox(v.a);
            AddonUiControls.style(v, c, it.get(i));
            c.setChecked(checked != null && checked.optBoolean(i));
            c.setOnClickListener(view -> v.press(uid, "checkitem", idx + ":" + (c.isChecked() ? "1" : "0")));
            box.addView(c, AddonUiControls.full());
            boxes.add(c);
        }
        v.bind(uid, boxes.isEmpty() ? box : boxes.get(0), x -> {
            JSONArray ch = x.optJSONArray("checked");
            for (int i = 0; i < boxes.size(); i++) boxes.get(i).setChecked(ch != null && ch.optBoolean(i));
        });
    }

    private static void radiogroup(AddonUiViews v, LinearLayout col, JSONObject n) {
        int uid = n.optInt("uid");
        List<String> it = items(n);
        LinearLayout box = AddonUiControls.group(v, col, n.optString("label"), -1);
        RadioGroup g = new RadioGroup(v.a);
        box.addView(g, AddonUiControls.full());
        Set<Integer> hidden = new HashSet<>();
        JSONArray h = n.optJSONArray("hidden");
        if (h != null) for (int i = 0; i < h.length(); i++) hidden.add(h.optInt(i));
        List<RadioButton> rs = new ArrayList<>();
        for (int i = 0; i < it.size(); i++) {
            final int idx = i;
            RadioButton r = new RadioButton(v.a);
            AddonUiControls.style(v, r, it.get(i));
            r.setId(View.generateViewId());
            r.setVisibility(hidden.contains(i) ? View.GONE : View.VISIBLE);
            g.addView(r);
            r.setChecked(i == n.optInt("selection", -1));
            r.setOnClickListener(view -> v.press(uid, "select", String.valueOf(idx)));
            rs.add(r);
        }
        AddonUiControls.common(v, g, n);
        v.bind(uid, rs.isEmpty() ? g : rs.get(0), x -> {
            int s = x.optInt("selection", -1);
            if (s >= 0 && s < rs.size() && !rs.get(s).isChecked()) rs.get(s).setChecked(true);
        });
    }
}
