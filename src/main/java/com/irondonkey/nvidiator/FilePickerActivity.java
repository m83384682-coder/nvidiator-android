// Nvidiator Android: a see-through screen that opens Android's file picker for an add-on's wx file
// or folder dialog, waits for the user's choice and hands it to FilePicker. The copying happens on a
// worker thread, so a big file never freezes the phone.
// Not affiliated with or endorsed by NV Access. Licensed under the GNU GPL version 2.
package com.irondonkey.nvidiator;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.util.Log;

import org.json.JSONObject;

public class FilePickerActivity extends Activity {
    static final String EXTRA_ID = "pickId";
    private static final int PICK = 41;
    private int id;
    private boolean launched;
    private boolean answered;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().getDecorView().setImportantForAccessibility(android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        id = getIntent().getIntExtra(EXTRA_ID, -1);
        launched = b != null && b.getBoolean("launched", false);
        FilePicker.Request r = FilePicker.request(id);
        if (r == null) { answered = true; finish(); return; }
        if (launched) return;  // the screen was recreated (a rotation) while the picker was open
        try {
            startActivityForResult(FilePicker.intentFor(r.spec), PICK);
            launched = true;
        } catch (Exception e) {
            Log.w("NvidiatorFilePicker", "no file picker", e);
            answer(errorResult("This phone has no file picker for that"));
            finish();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("launched", launched);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != PICK) return;
        FilePicker.Request r = FilePicker.request(id);
        if (r == null || res != RESULT_OK || data == null) {
            answer(null);  // cancelled
            finish();
            overridePendingTransition(0, 0);
            return;
        }
        answered = true;
        Context app = getApplicationContext();
        JSONObject spec = r.spec;
        int pickId = id;
        new Thread(() -> {
            JSONObject result;
            try { result = FilePicker.resultFor(app, spec, data); }
            catch (Throwable t) {
                Log.w("NvidiatorFilePicker", "could not copy the chosen file", t);
                result = errorResult("The chosen file could not be read: " + (t.getMessage() == null ? t.getClass().getSimpleName() : t.getMessage()));
            }
            FilePicker.finish(pickId, result);
        }, "NvidiatorFilePick").start();
        finish();
        overridePendingTransition(0, 0);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (isFinishing() && !answered) answer(null);
    }

    private void answer(JSONObject result) {
        answered = true;
        FilePicker.finish(id, result);
    }

    private static JSONObject errorResult(String reason) {
        try { return new JSONObject().put("error", reason); }
        catch (Exception e) { return new JSONObject(); }
    }
}
