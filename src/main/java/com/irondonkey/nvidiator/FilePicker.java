// Nvidiator Android: wx's file and folder dialogs for add-ons, on Android's own file picker (the
// Storage Access Framework). Android hands apps content links, not paths, and add-ons want paths,
// so:
//  - open: each chosen file is copied into Nvidiator's storage and its path handed back;
//  - save: Android creates the file where the user chose, the add-on gets a path in Nvidiator's
//    storage, and every time the add-on finishes writing that file it is copied to the chosen place;
//  - folder: the chosen folder is copied into Nvidiator's storage and its path handed back; files the
//    add-on adds or changes there are copied back into the chosen folder (deletions are not, so an
//    add-on can't wipe a user's folder by mistake).
// Python calls pick() from a worker thread and it waits for the user.
// Not affiliated with or endorsed by NV Access. Licensed under the GNU GPL version 2.
package com.irondonkey.nvidiator;

import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.FileObserver;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;
import android.provider.DocumentsContract;
import android.provider.OpenableColumns;
import android.util.Log;
import android.webkit.MimeTypeMap;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

public final class FilePicker {
    private static final String TAG = "NvidiatorFilePicker";
    /** A folder copy stops here, so a huge folder can't fill the phone. */
    static final long MAX_FOLDER_BYTES = 256L * 1024 * 1024;
    static final int MAX_FOLDER_FILES = 5000;
    static final long MAX_FILE_BYTES = 512L * 1024 * 1024;

    private FilePicker() {}

    // --- one request at a time ---------------------------------------------------------------
    static final class Request {
        final int id;
        final JSONObject spec;
        final CountDownLatch done = new CountDownLatch(1);
        volatile JSONObject result = new JSONObject();
        Request(int id, JSONObject spec) { this.id = id; this.spec = spec; }
    }

    private static final AtomicInteger ids = new AtomicInteger(1);
    private static final Map<Integer, Request> pending = new HashMap<>();

    static Request request(int id) { synchronized (pending) { return pending.get(id); } }

    static void finish(int id, JSONObject result) {
        Request r;
        synchronized (pending) { r = pending.remove(id); }
        if (r == null) return;
        if (result != null) r.result = result;
        r.done.countDown();
    }

    static Context context() {
        Context c = NvidiatorService.get();
        if (c == null) c = NvdaPy.appContext;
        return c;
    }

    /**
     * Called from Python. spec: {"mode": "open"|"save"|"dir", "multiple": bool, "extensions": [..],
     * "mimeTypes": [..], "title": "..", "name": ".."}. Returns {"paths": [..]} (empty when cancelled)
     * or {"error": "plain reason"}. Blocks until the user is done; never call it on the main thread.
     */
    public static String pick(String specJson) {
        if (Looper.myLooper() == Looper.getMainLooper()) return err("The file picker can't open from the screen's own thread");
        Context c = context();
        if (c == null) return err("Nvidiator isn't running, so the file picker can't open");
        JSONObject spec;
        try { spec = new JSONObject(specJson == null ? "{}" : specJson); }
        catch (Exception e) { return err("The add-on's file request was not readable"); }
        Request r;
        synchronized (pending) {
            if (!pending.isEmpty()) return err("A file picker is already open");
            r = new Request(ids.getAndIncrement(), spec);
            pending.put(r.id, r);
        }
        try {
            Intent i = new Intent(c, FilePickerActivity.class);
            i.putExtra(FilePickerActivity.EXTRA_ID, r.id);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            c.startActivity(i);
        } catch (Throwable t) {
            Log.e(TAG, "could not open the file picker", t);
            synchronized (pending) { pending.remove(r.id); }
            return err("Android's file picker could not be opened");
        }
        try {
            // An hour is far longer than anyone browses; it just keeps an add-on from waiting forever.
            if (!r.done.await(60, TimeUnit.MINUTES)) {
                synchronized (pending) { pending.remove(r.id); }
                return "{\"paths\":[]}";
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            synchronized (pending) { pending.remove(r.id); }
            return "{\"paths\":[]}";
        }
        return r.result.toString();
    }

    static String err(String reason) {
        try { return new JSONObject().put("error", reason).toString(); }
        catch (Exception e) { return "{\"error\":\"file picker error\"}"; }
    }

    // --- what to ask Android for -------------------------------------------------------------
    static Intent intentFor(JSONObject spec) {
        String mode = spec.optString("mode", "open");
        List<String> mimes = mimeTypes(spec);
        Intent i;
        if ("dir".equals(mode)) {
            i = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                    | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
            return i;
        }
        if ("save".equals(mode)) {
            i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            String name = spec.optString("name", "");
            List<String> exts = strings(spec.optJSONArray("extensions"));
            if (name.isEmpty()) name = exts.isEmpty() ? "untitled.txt" : "untitled." + exts.get(0);
            else if (name.indexOf('.') < 0 && !exts.isEmpty()) name = name + "." + exts.get(0);
            i.setType(mimeForName(name));
            i.putExtra(Intent.EXTRA_TITLE, name);
            i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
            return i;
        }
        i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        if (mimes.isEmpty() || mimes.contains("*/*")) i.setType("*/*");
        else if (mimes.size() == 1) i.setType(mimes.get(0));
        else {
            i.setType("*/*");
            i.putExtra(Intent.EXTRA_MIME_TYPES, mimes.toArray(new String[0]));
        }
        if (spec.optBoolean("multiple", false)) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        return i;
    }

    /** Mime types for the picker's filter. An extension Android has no type for means any file. */
    static List<String> mimeTypes(JSONObject spec) {
        List<String> out = new ArrayList<>(strings(spec.optJSONArray("mimeTypes")));
        for (String ext : strings(spec.optJSONArray("extensions"))) {
            String m = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext.toLowerCase());
            if (m == null) return new ArrayList<>();  // e.g. .nvda-addon, .ini: Android can't filter by it
            if (!out.contains(m)) out.add(m);
        }
        return out;
    }

    static String mimeForName(String name) {
        int dot = name.lastIndexOf('.');
        String m = dot < 0 ? null : MimeTypeMap.getSingleton().getMimeTypeFromExtension(name.substring(dot + 1).toLowerCase());
        return m == null ? "application/octet-stream" : m;
    }

    static List<String> strings(JSONArray a) {
        List<String> out = new ArrayList<>();
        if (a == null) return out;
        for (int i = 0; i < a.length(); i++) {
            String s = a.optString(i, "");
            if (!s.isEmpty()) out.add(s);
        }
        return out;
    }

    // --- turning Android's answer into paths ---------------------------------------------------
    /** Runs on a worker thread after the picker answered. */
    static JSONObject resultFor(Context c, JSONObject spec, Intent data) throws Exception {
        JSONArray paths = new JSONArray();
        JSONObject out = new JSONObject().put("paths", paths);
        if (data == null) return out;
        String mode = spec.optString("mode", "open");
        ContentResolver cr = c.getContentResolver();
        File base = new File(new File(c.getFilesDir(), "picked"), String.valueOf(System.currentTimeMillis()));
        if ("dir".equals(mode)) {
            Uri tree = data.getData();
            if (tree == null) return out;
            try {
                cr.takePersistableUriPermission(tree, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            } catch (Exception ignored) {}
            String rootDoc = DocumentsContract.getTreeDocumentId(tree);
            Uri rootUri = DocumentsContract.buildDocumentUriUsingTree(tree, rootDoc);
            String name = safeName(displayName(cr, rootUri, "folder"));
            File local = new File(base, name);
            if (!local.mkdirs() && !local.isDirectory()) throw new IOException("could not make a folder for the copy");
            int[] count = {0};
            long[] bytes = {0};
            boolean complete = copyTree(cr, tree, rootDoc, local, count, bytes);
            FolderSync.watch(c, tree, rootDoc, local);
            paths.put(local.getAbsolutePath());
            if (!complete) out.put("warning", "The folder is large, so only part of it was copied");
            return out;
        }
        if ("save".equals(mode)) {
            Uri doc = data.getData();
            if (doc == null) return out;
            try { cr.takePersistableUriPermission(doc, Intent.FLAG_GRANT_WRITE_URI_PERMISSION); }
            catch (Exception ignored) {}
            String name = safeName(displayName(cr, doc, spec.optString("name", "untitled")));
            File local = new File(base, name);
            local.getParentFile().mkdirs();
            // If the chosen file already has content (the user picked an existing file to replace),
            // start from it, so an add-on that appends or reads first sees what's there.
            try { copyIn(cr, doc, local); } catch (Exception e) { new FileOutputStream(local).close(); }
            FileSync.watch(c, local, doc);
            paths.put(local.getAbsolutePath());
            return out;
        }
        List<Uri> uris = new ArrayList<>();
        if (data.getClipData() != null) {
            for (int i = 0; i < data.getClipData().getItemCount(); i++) uris.add(data.getClipData().getItemAt(i).getUri());
        } else if (data.getData() != null) uris.add(data.getData());
        for (int i = 0; i < uris.size(); i++) {
            Uri u = uris.get(i);
            String name = safeName(displayName(cr, u, "file"));
            File local = new File(uris.size() > 1 ? new File(base, String.valueOf(i)) : base, name);
            local.getParentFile().mkdirs();
            copyIn(cr, u, local);
            paths.put(local.getAbsolutePath());
        }
        return out;
    }

    static String displayName(ContentResolver cr, Uri u, String fallback) {
        try (Cursor q = cr.query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (q != null && q.moveToFirst() && !q.isNull(0)) {
                String s = q.getString(0);
                if (s != null && !s.isEmpty()) return s;
            }
        } catch (Exception ignored) {}
        String last = u.getLastPathSegment();
        if (last != null) {
            int slash = Math.max(last.lastIndexOf('/'), last.lastIndexOf(':'));
            last = last.substring(slash + 1);
            if (!last.isEmpty()) return last;
        }
        return fallback;
    }

    static String safeName(String s) {
        String n = s.replace('/', '_').replace('\0', '_').trim();
        if (n.isEmpty() || n.equals(".") || n.equals("..")) n = "file";
        return n;
    }

    static void copyIn(ContentResolver cr, Uri u, File dest) throws IOException {
        try (InputStream in = cr.openInputStream(u); OutputStream out = new FileOutputStream(dest)) {
            if (in == null) throw new IOException("no data");
            pump(in, out, MAX_FILE_BYTES);
        }
    }

    static long pump(InputStream in, OutputStream out, long limit) throws IOException {
        byte[] buf = new byte[65536];
        long total = 0;
        int n;
        while ((n = in.read(buf)) > 0) {
            total += n;
            if (total > limit) throw new IOException("the file is too big");
            out.write(buf, 0, n);
        }
        return total;
    }

    /** Copies a folder the user chose. Returns false when the size limit cut it short. */
    static boolean copyTree(ContentResolver cr, Uri tree, String docId, File dest, int[] count, long[] bytes) {
        Uri children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, docId);
        String[] cols = {DocumentsContract.Document.COLUMN_DOCUMENT_ID, DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE, DocumentsContract.Document.COLUMN_SIZE};
        boolean complete = true;
        try (Cursor q = cr.query(children, cols, null, null, null)) {
            while (q != null && q.moveToNext()) {
                String id = q.getString(0);
                String name = safeName(q.getString(1) == null ? id : q.getString(1));
                String mime = q.getString(2);
                long size = q.isNull(3) ? 0 : q.getLong(3);
                File f = new File(dest, name);
                if (DocumentsContract.Document.MIME_TYPE_DIR.equals(mime)) {
                    f.mkdirs();
                    if (!copyTree(cr, tree, id, f, count, bytes)) complete = false;
                    continue;
                }
                if (count[0] >= MAX_FOLDER_FILES || bytes[0] + size > MAX_FOLDER_BYTES) { complete = false; continue; }
                try (InputStream in = cr.openInputStream(DocumentsContract.buildDocumentUriUsingTree(tree, id));
                     OutputStream out = new FileOutputStream(f)) {
                    if (in == null) continue;
                    bytes[0] += pump(in, out, MAX_FOLDER_BYTES - bytes[0]);
                    count[0]++;
                } catch (IOException e) {
                    Log.w(TAG, "could not copy " + name, e);
                    complete = false;
                }
            }
        } catch (Exception e) {
            Log.w(TAG, "could not list a folder", e);
            complete = false;
        }
        return complete;
    }

    // --- copying the add-on's writes back --------------------------------------------------------
    private static Handler syncHandler;

    static synchronized Handler syncHandler() {
        if (syncHandler == null) {
            HandlerThread t = new HandlerThread("NvidiatorFileSync");
            t.start();
            syncHandler = new Handler(t.getLooper());
        }
        return syncHandler;
    }

    static void copyOut(ContentResolver cr, File src, Uri doc) {
        try (InputStream in = new FileInputStream(src); OutputStream out = cr.openOutputStream(doc, "wt")) {
            if (out == null) throw new IOException("no stream");
            pump(in, out, MAX_FILE_BYTES);
        } catch (Exception e) {
            Log.w(TAG, "could not copy " + src.getName() + " back", e);
        }
    }

    /** Copies one saved file to the place the user chose each time the add-on finishes writing it. */
    static final class FileSync extends FileObserver {
        private static final List<FileObserver> live = new ArrayList<>();
        private final Context app;
        private final File file;
        private final Uri doc;

        @SuppressWarnings("deprecation")
        private FileSync(Context c, File file, Uri doc) {
            super(file.getParentFile().getAbsolutePath(), CLOSE_WRITE | MOVED_TO);
            this.app = c.getApplicationContext();
            this.file = file;
            this.doc = doc;
        }

        static void watch(Context c, File file, Uri doc) {
            FileSync s = new FileSync(c, file, doc);
            synchronized (live) { live.add(s); }  // FileObservers stop when they're garbage collected
            s.startWatching();
        }

        @Override
        public void onEvent(int event, String path) {
            if (path == null || !path.equals(file.getName())) return;
            syncHandler().removeCallbacksAndMessages(this);
            syncHandler().postAtTime(() -> copyOut(app.getContentResolver(), file, doc), this,
                    android.os.SystemClock.uptimeMillis() + 300);
        }
    }

    /** Copies files the add-on adds or changes in a picked folder back into the user's folder. */
    static final class FolderSync {
        private static final List<FileObserver> live = new ArrayList<>();
        final Context app;
        final Uri tree;
        final String rootDoc;
        final File root;

        private FolderSync(Context c, Uri tree, String rootDoc, File root) {
            this.app = c.getApplicationContext();
            this.tree = tree;
            this.rootDoc = rootDoc;
            this.root = root;
        }

        static void watch(Context c, Uri tree, String rootDoc, File root) {
            FolderSync s = new FolderSync(c, tree, rootDoc, root);
            s.watchDir(root);
        }

        void watchDir(File dir) {
            Dir d = new Dir(dir);
            synchronized (live) { live.add(d); }
            d.startWatching();
            File[] kids = dir.listFiles();
            if (kids != null) for (File k : kids) if (k.isDirectory()) watchDir(k);
        }

        final class Dir extends FileObserver {
            final File dir;

            @SuppressWarnings("deprecation")
            Dir(File dir) {
                super(dir.getAbsolutePath(), CLOSE_WRITE | MOVED_TO | CREATE);
                this.dir = dir;
            }

            @Override
            public void onEvent(int event, String path) {
                if (path == null) return;
                File f = new File(dir, path);
                if ((event & CREATE) != 0) {
                    if (f.isDirectory()) {
                        syncHandler().post(() -> { docFor(f, true); watchDir(f); });
                    }
                    return;
                }
                if (!f.isFile()) return;
                Object token = f.getAbsolutePath();
                syncHandler().removeCallbacksAndMessages(token);
                syncHandler().postAtTime(() -> {
                    Uri doc = docFor(f, false);
                    if (doc != null) copyOut(app.getContentResolver(), f, doc);
                }, token, android.os.SystemClock.uptimeMillis() + 300);
            }
        }

        /** The user's document for a local file or folder, made when it's new. Runs on the sync thread. */
        Uri docFor(File local, boolean isDir) {
            String rel = root.toURI().relativize(local.toURI()).getPath();
            if (rel.endsWith("/")) rel = rel.substring(0, rel.length() - 1);
            if (rel.isEmpty() || rel.startsWith("..")) return null;
            ContentResolver cr = app.getContentResolver();
            String parentId = rootDoc;
            String[] parts = rel.split("/");
            for (int i = 0; i < parts.length; i++) {
                boolean last = i == parts.length - 1;
                boolean dir = !last || isDir;
                String id = childId(cr, parentId, parts[i]);
                if (id == null) {
                    try {
                        Uri parent = DocumentsContract.buildDocumentUriUsingTree(tree, parentId);
                        Uri made = DocumentsContract.createDocument(cr, parent,
                                dir ? DocumentsContract.Document.MIME_TYPE_DIR : mimeForName(parts[i]), parts[i]);
                        if (made == null) return null;
                        id = DocumentsContract.getDocumentId(made);
                    } catch (Exception e) {
                        Log.w(TAG, "could not add " + rel + " to the chosen folder", e);
                        return null;
                    }
                }
                parentId = id;
            }
            return DocumentsContract.buildDocumentUriUsingTree(tree, parentId);
        }

        String childId(ContentResolver cr, String parentId, String name) {
            Uri children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, parentId);
            try (Cursor q = cr.query(children, new String[]{DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                    DocumentsContract.Document.COLUMN_DISPLAY_NAME}, null, null, null)) {
                while (q != null && q.moveToNext()) if (name.equals(q.getString(1))) return q.getString(0);
            } catch (Exception ignored) {}
            return null;
        }
    }
}
