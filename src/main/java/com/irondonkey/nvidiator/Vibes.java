// NVDroid built-in: Vibes. Short haptic feedback for focus moves, gestures, errors and edges.
// Licensed under the GNU GPL version 2.
package com.irondonkey.nvidiator;

import android.content.Context;
import android.os.Build;
import android.os.SystemClock;
import android.os.VibrationEffect;
import android.os.Vibrator;

final class Vibes {
    static final String ENABLED = "vibesEnabled";      // off by default: it is an add-on the user turns on
    static final String STRENGTH = "vibesStrength";    // 0 light, 1 medium, 2 strong
    static final String ON_FOCUS = "vibesFocus";
    static final String ON_GESTURE = "vibesGesture";
    static final String ON_ERROR = "vibesError";
    static final String ON_EDGE = "vibesEdge";

    enum Kind { FOCUS, GESTURE, ERROR, EDGE }

    private static Context app;
    private static Vibrator vibrator;
    private static long lastAt = 0;

    private Vibes() {}

    static void init(Context c) {
        app = c.getApplicationContext();
        vibrator = (Vibrator) app.getSystemService(Context.VIBRATOR_SERVICE);
    }

    static boolean enabled(Context c) { return Prefs.b(c, ENABLED, false); }

    static void buzz(Kind k) {
        if (app == null || vibrator == null || !vibrator.hasVibrator() || !enabled(app)) return;
        String key;
        switch (k) {
            case FOCUS: key = ON_FOCUS; break;
            case GESTURE: key = ON_GESTURE; break;
            case ERROR: key = ON_ERROR; break;
            default: key = ON_EDGE; break;
        }
        if (!Prefs.b(app, key, true)) return;
        long now = SystemClock.uptimeMillis();
        if (k == Kind.FOCUS && now - lastAt < 40) return;   // a burst of focus moves is one tick
        lastAt = now;
        int strength = Prefs.i(app, STRENGTH, 1);
        int amp = strength == 0 ? 60 : strength == 1 ? 140 : 255;
        long[] pattern;
        switch (k) {
            case FOCUS: pattern = new long[]{0, 12}; break;
            case GESTURE: pattern = new long[]{0, 25}; break;
            case ERROR: pattern = new long[]{0, 60, 60, 60}; break;
            default: pattern = new long[]{0, 40, 40, 15}; break;
        }
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                int[] amps = new int[pattern.length];
                for (int i = 1; i < amps.length; i += 2) amps[i] = amp;
                vibrator.vibrate(VibrationEffect.createWaveform(pattern, amps, -1));
            } else {
                vibrator.vibrate(pattern, -1);
            }
        } catch (Throwable ignored) {}
    }
}
