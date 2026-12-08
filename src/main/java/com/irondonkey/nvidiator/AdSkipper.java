// NVDroid built-in: YouTube ad skipper. When YouTube shows its "Skip" button on an ad, press it.
// Only reacts to YouTube's own window changes (no polling) and only when the user turned it on.
// Licensed under the GNU GPL version 2.
package com.irondonkey.nvidiator;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.GestureDescription;
import android.content.Context;
import android.graphics.Path;
import android.graphics.Rect;
import android.os.Build;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;

import java.util.List;
import java.util.Locale;

final class AdSkipper {
    static final String ENABLED = "adSkipperEnabled";   // off by default
    static final String ANNOUNCE = "adSkipperAnnounce"; // say "Ad skipped", default on
    static final String YOUTUBE = "com.google.android.youtube";

    private static final String[] SKIP_IDS = {
            YOUTUBE + ":id/skip_ad_button",
            YOUTUBE + ":id/modern_skip_ad_text",
            YOUTUBE + ":id/skip_ad_button_text",
    };
    private static final String[] SKIP_WORDS = {"skip ad", "skip ads", "skip"};

    private static long lastCheck = 0, lastSkip = 0;

    private AdSkipper() {}

    /** Called for every event; returns true when it pressed a Skip button. */
    static boolean onEvent(AccessibilityService svc, AccessibilityEvent e) {
        CharSequence pkg = e.getPackageName();
        if (pkg == null || !YOUTUBE.contentEquals(pkg)) return false;
        int t = e.getEventType();
        if (t != AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED && t != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) return false;
        if (!Prefs.b(svc, ENABLED, false)) return false;
        long now = SystemClock.uptimeMillis();
        if (now - lastCheck < 300 || now - lastSkip < 2000) return false;
        lastCheck = now;
        AccessibilityNodeInfo root = svc.getRootInActiveWindow();
        if (root == null || root.getPackageName() == null || !YOUTUBE.contentEquals(root.getPackageName())) return false;
        AccessibilityNodeInfo skip = find(root);
        if (skip == null) return false;
        if (!press(svc, skip)) return false;
        lastSkip = now;
        return true;
    }

    static boolean announce(Context c) { return Prefs.b(c, ANNOUNCE, true); }

    private static AccessibilityNodeInfo find(AccessibilityNodeInfo root) {
        for (String id : SKIP_IDS) {
            try {
                List<AccessibilityNodeInfo> l = root.findAccessibilityNodeInfosByViewId(id);
                for (AccessibilityNodeInfo n : l) if (n.isVisibleToUser()) return n;
            } catch (Exception ignored) {}
        }
        for (String w : new String[]{"Skip ad", "Skip ads"}) {
            try {
                for (AccessibilityNodeInfo n : root.findAccessibilityNodeInfosByText(w)) {
                    if (n.isVisibleToUser() && isSkipLabel(Nodes.name(n))) return n;
                }
            } catch (Exception ignored) {}
        }
        return null;
    }

    /** Only an exact "Skip" / "Skip ad" / "Skip ads" label, so a video titled "skip ad tutorial" is never pressed. */
    static boolean isSkipLabel(String s) {
        if (s == null) return false;
        String x = s.trim().toLowerCase(Locale.ROOT).replaceAll("[.!\u203a>\u25b6\\s]+$", "");
        for (String w : SKIP_WORDS) if (x.equals(w)) return true;
        return false;
    }

    private static boolean press(AccessibilityService svc, AccessibilityNodeInfo n) {
        for (AccessibilityNodeInfo p = n, prev = null; p != null && p != prev; prev = p, p = p.getParent()) {
            if (p.isClickable() && p.performAction(AccessibilityNodeInfo.ACTION_CLICK)) return true;
            if (p.getPackageName() == null || !YOUTUBE.contentEquals(p.getPackageName())) break;
        }
        if (Build.VERSION.SDK_INT < 24) return false;
        Rect b = new Rect();
        n.getBoundsInScreen(b);
        if (b.isEmpty()) return false;
        Path path = new Path();
        path.moveTo(b.exactCenterX(), b.exactCenterY());
        return svc.dispatchGesture(new GestureDescription.Builder()
                .addStroke(new GestureDescription.StrokeDescription(path, 0, 50)).build(), null, null);
    }
}
