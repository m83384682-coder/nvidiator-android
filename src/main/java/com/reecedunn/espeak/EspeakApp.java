/*
 * Nvidiator Android: a small stand-in for eSpeak NG's EspeakApp (by Reece H. Dunn and the eSpeak NG
 * contributors, GPL v3+). Nvidiator bundles eSpeak NG's Android engine as its locked-phone voice; the
 * engine keeps its data and settings in device-protected storage so it can speak before the first unlock.
 */
package com.reecedunn.espeak;

import android.content.Context;

public final class EspeakApp {
    private static Context storageContext;

    private EspeakApp() {}

    public static synchronized void init(Context c) {
        if (storageContext == null) {
            storageContext = c.getApplicationContext().createDeviceProtectedStorageContext();
        }
    }

    public static synchronized Context getStorageContext() { return storageContext; }
}
